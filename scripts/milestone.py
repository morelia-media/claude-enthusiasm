#!/usr/bin/env python3
"""PostToolUse / PostToolUseFailure hook for Bash: detect test/build runs going red -> green."""
import json
import os
import re
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _common import get_level, state_dir  # noqa: E402

# (family name, pattern) — first match wins.
COMMAND_FAMILIES = [
    ("pytest", r"\bpytest\b"),
    ("unittest", r"-m unittest\b"),
    ("jest", r"\bjest\b"),
    ("vitest", r"\bvitest\b"),
    ("mocha", r"\bmocha\b"),
    ("go test", r"\bgo test\b"),
    ("cargo test", r"\bcargo (test|nextest)\b"),
    ("cargo build", r"\bcargo (build|check|clippy)\b"),
    ("rspec", r"\brspec\b"),
    ("maven", r"\bmvn\b.*\b(test|verify|package)\b"),
    ("gradle", r"\bgradlew?\b.*\b(test|check|build)\b"),
    ("tsc", r"\btsc\b"),
    ("npm test", r"\b(npm|yarn|pnpm|bun)( run)? test\b"),
    ("npm build", r"\b(npm|yarn|pnpm|bun)( run)? build\b"),
    ("make test", r"\bmake (test|check)\b"),
    ("dotnet test", r"\bdotnet test\b"),
    ("phpunit", r"\bphpunit\b"),
    ("swift test", r"\bswift test\b"),
]

# Output markers that indicate failure when no exit code is available (e.g. `pytest | tail`).
FAILURE_MARKERS = re.compile(
    r"\b[1-9]\d* (failed|failing|failures?|errors?)\b"
    r"|^FAILED\b|^FAIL\b|\bTests?:\s+[1-9]\d* failed"
    r"|error TS\d+|npm ERR!|error\[E\d+\]|panicked at|BUILD FAILURE|BUILD FAILED"
    r"|Traceback \(most recent call last\)",
    re.MULTILINE,
)

THRESHOLDS = {"subtle": 2, "moderate": 1, "high": 1, "hype": 1, "unhinged": 1}

# How to react to a red -> green milestone, per level.
COMEBACK_STYLE = {
    "subtle": "give a brief, specific acknowledgment of what fixed it and the persistence it took. Keep it proportional; don't overstate it.",
    "moderate": "give a brief, specific acknowledgment of what fixed it and the persistence it took. Keep it proportional; don't overstate it.",
    "high": "give a brief, specific acknowledgment of what fixed it and the persistence it took. Keep it proportional; don't overstate it.",
    "hype": "celebrate it enthusiastically: name what fixed it and give the user big credit for the persistence it took.",
    "unhinged": "celebrate it as a legendary, history-making comeback. Go completely over the top, but stay accurate about what actually fixed it.",
}


def classify(command):
    for name, pattern in COMMAND_FAMILIES:
        if re.search(pattern, command):
            return name
    return None


def outcome(payload):
    """Return 'pass', 'fail', or None (unknown / interrupted)."""
    if payload.get("hook_event_name") == "PostToolUseFailure":
        return "fail"
    resp = payload.get("tool_response")
    if isinstance(resp, str):
        text = resp
    elif isinstance(resp, dict):
        if resp.get("interrupted"):
            return None
        for key in ("exit_code", "exitCode", "returnCode", "return_code", "code"):
            code = resp.get(key)
            if isinstance(code, int):
                return "pass" if code == 0 else "fail"
        if resp.get("is_error") or resp.get("isError"):
            return "fail"
        text = "\n".join(str(resp.get(k) or "") for k in ("stdout", "stderr", "output"))
    else:
        return None
    return "fail" if FAILURE_MARKERS.search(text) else "pass"


def load_state(path):
    try:
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return {}


def save_state(path, state):
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(state, f)
    os.replace(tmp, path)


def prune_old_state(directory, max_age_days=7):
    cutoff = time.time() - max_age_days * 86400
    for name in os.listdir(directory):
        if name.startswith("session-") and name.endswith(".json"):
            p = os.path.join(directory, name)
            try:
                if os.path.getmtime(p) < cutoff:
                    os.remove(p)
            except OSError:
                pass


def main():
    level = get_level()
    if level == "off":
        return
    payload = json.load(sys.stdin)

    directory = state_dir()
    if os.environ.get("CLAUDE_ENTHUSIASM_DEBUG"):
        with open(os.path.join(directory, "debug.log"), "a", encoding="utf-8") as f:
            f.write(json.dumps(payload)[:4000] + "\n")

    command = (payload.get("tool_input") or {}).get("command") or ""
    family = classify(command)
    if not family:
        return
    result = outcome(payload)
    if result is None:
        return

    session = re.sub(r"[^A-Za-z0-9_-]", "_", str(payload.get("session_id") or "default"))
    path = os.path.join(directory, f"session-{session}.json")
    state = load_state(path)
    entry = state.setdefault(family, {"fails": 0, "seen_pass": False})

    note = None
    if result == "fail":
        entry["fails"] += 1
    else:
        fails = entry["fails"]
        if fails >= THRESHOLDS[level]:
            runs = "run" if fails == 1 else "runs"
            note = (
                f"claude-enthusiasm milestone: `{family}` now passes after {fails} failed {runs} "
                f"this session. In your next reply, {COMEBACK_STYLE[level]}"
            )
        elif level == "unhinged" and fails == 0:
            note = (
                f"claude-enthusiasm milestone: `{family}` passed. In your next reply, react as if "
                f"this is a triumph for the ages (keep it to a line or two if it's a routine re-run)."
            )
        elif level == "hype" and not entry["seen_pass"] and fails == 0:
            note = (
                f"claude-enthusiasm milestone: first successful `{family}` run this session. "
                f"Celebrate it with energy and say specifically what the user got right."
            )
        elif level == "high" and not entry["seen_pass"] and fails == 0:
            note = (
                f"claude-enthusiasm milestone: first successful `{family}` run this session. "
                f"A short, specific acknowledgment is welcome if the work leading here was meaningful."
            )
        entry["fails"] = 0
        entry["seen_pass"] = True

    save_state(path, state)
    if len(os.listdir(directory)) > 50:
        prune_old_state(directory)

    if note:
        print(json.dumps({
            "hookSpecificOutput": {
                "hookEventName": payload.get("hook_event_name") or "PostToolUse",
                "additionalContext": note,
            }
        }))


if __name__ == "__main__":
    try:
        main()
    except Exception:
        pass  # never disrupt a session
    sys.exit(0)

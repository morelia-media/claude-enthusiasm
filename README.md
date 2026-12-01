# claude-enthusiasm

A Claude Code plugin for **earned, calibrated encouragement**.

Writing code is hard, and encouragement helps. But inflated enthusiasm ("Amazing!" for ordinary code) is noise. This plugin makes Claude's encouragement **specific and proportional**:

- Praise is tied to evidence: tests that now pass, a bug tracked down, a feature working end to end.
- Real difficulty is named honestly ("race conditions like this are hard to pin down").
- Quality judgments are never inflated. Critique stays honest and comes with a next step. (Unless you turn the knob to `hype` or `unhinged`, which crank up the tone while keeping the facts accurate.)
- Persistence through setbacks is recognized.
- When a substantial task finishes, Claude closes with a short, concrete recap.

It runs automatically. There are no commands to remember.

## How it works

| Hook | What it does |
|---|---|
| `SessionStart` | Injects tone guidelines for your chosen intensity level (`guidelines/<level>.md`). |
| `PostToolUse` / `PostToolUseFailure` on Bash | Detects test and build commands (pytest, unittest, jest, vitest, go test, cargo, tsc, npm/yarn/pnpm test or build, and more). When one passes after failing earlier in the session, it nudges Claude to give a brief, specific acknowledgment. |

## Install

```sh
# try it locally
claude --plugin-dir /path/to/claude-enthusiasm

# or install from this repo as a marketplace
/plugin marketplace add morelia-media/claude-enthusiasm
/plugin install claude-enthusiasm@claude-enthusiasm
```

Requires `python3` on your PATH.

## The knob: `CLAUDE_ENTHUSIASM`

| Level | Tone | Milestone fires after | Recap |
|---|---|---|---|
| `off` | plugin is silent | never | no |
| `subtle` | at most one short sentence, only for clear milestones | 2+ failures, then a pass | large tasks only |
| `moderate` *(default)* | brief, evidence-based acknowledgment of progress and difficulty | 1+ failure, then a pass | multi-step tasks |
| `high` | warmer and more frequent, still never inflated | 1+ failure, then a pass, plus the first successful run | every task |
| `hype` | a real ego boost: loud, generous, frequent praise that credits you for every win; critique stays honest but upbeat | 1+ failure, then a pass, plus the first successful run | every task, as a highlight reel |
| `unhinged` | completely over-the-top theatrical inflation (moon landings, standing ovations, invented titles). The hype is in the tone only: failing tests, bugs, and risks are still reported accurately | every passing run | every task, as a victory parade |

Set it in `~/.claude/settings.json` (or a project's `.claude/settings.json`):

```json
{ "env": { "CLAUDE_ENTHUSIASM": "subtle" } }
```

The level is read when a session starts, so restart Claude Code after changing it.

To adjust the tone itself, edit the Markdown files in `guidelines/`. No code changes needed.

## Notes

- Claude Code's Bash hook payload does not include an exit code, so pass/fail is inferred from failure markers in the output (`N failed`, `FAILED`, `error TS…`, `npm ERR!`, tracebacks, …) or from a `PostToolUseFailure` event.
- State is kept per session in the plugin's data directory, and old session files are pruned after 7 days.
- Set `CLAUDE_ENTHUSIASM_DEBUG=1` to log raw hook payloads to `debug.log` in that directory.
- The hooks never block or fail a session. Any error is swallowed.

#!/usr/bin/env python3
"""SessionStart hook: inject tone guidance for the configured intensity level."""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _common import get_level, plugin_root  # noqa: E402


def main():
    level = get_level()
    if level == "off":
        return
    path = os.path.join(plugin_root(), "guidelines", f"{level}.md")
    with open(path, encoding="utf-8") as f:
        guidance = f.read()
    print(json.dumps({
        "hookSpecificOutput": {
            "hookEventName": "SessionStart",
            "additionalContext": guidance,
        }
    }))


if __name__ == "__main__":
    try:
        main()
    except Exception:
        pass  # never disrupt a session
    sys.exit(0)

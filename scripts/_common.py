"""Shared helpers for claude-enthusiasm hooks."""
import os
import tempfile

LEVELS = ("off", "subtle", "moderate", "high", "hype", "unhinged")
DEFAULT_LEVEL = "moderate"


def get_level():
    """Read the intensity knob from CLAUDE_ENTHUSIASM; unknown values fall back to the default."""
    value = os.environ.get("CLAUDE_ENTHUSIASM", "").strip().lower()
    return value if value in LEVELS else DEFAULT_LEVEL


def plugin_root():
    return os.environ.get("CLAUDE_PLUGIN_ROOT") or os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def state_dir():
    base = os.environ.get("CLAUDE_PLUGIN_DATA") or os.path.join(tempfile.gettempdir(), "claude-enthusiasm")
    os.makedirs(base, exist_ok=True)
    return base

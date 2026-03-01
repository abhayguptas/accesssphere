"""Mode utilities for the unified accessibility app."""

from typing import Literal, cast


Mode = Literal["guide", "calm"]

MODE_DISPLAY_NAMES: dict[Mode, str] = {
    "guide": "Navigation Assistant",
    "calm": "Wellness Coach",
}

MODE_ENDPOINTS: dict[Mode, str] = {
    "guide": "/navigation_assistant",
    "calm": "/wellness_coach",
}


def normalize_mode(value: str, default: Mode = "guide") -> Mode:
    mode = value.strip().lower()
    if mode in MODE_DISPLAY_NAMES:
        return cast(Mode, mode)
    return default


def mode_from_call_id(call_id: str, default: Mode = "guide") -> Mode:
    call_id = (call_id or "").strip().lower()
    for mode in MODE_DISPLAY_NAMES:
        if call_id.startswith(f"{mode}-"):
            return mode
    return default

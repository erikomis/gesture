"""Unit tests for GestureMapper."""

import pytest

from gestures.gesture_mapper import GestureMapper


PROFILE_A = {
    "_name": "Media",
    "fist": "pause_music",
    "open_hand": "play_music",
    "thumb_up": "volume_up",
    "victory": "switch_profile",
    "pinch": "mouse_mode_on",
}

PROFILE_B = {
    "_name": "System",
    "fist": "lock_screen",
    "thumb_up": "brightness_up",
    "victory": "switch_profile",
}


# ── Construction ──────────────────────────────────────────────────────────────

def test_requires_at_least_one_profile():
    with pytest.raises(ValueError):
        GestureMapper([])


def test_single_profile():
    mapper = GestureMapper([PROFILE_A])
    assert mapper.map("fist") == "pause_music"


# ── map() ─────────────────────────────────────────────────────────────────────

def test_map_known_gesture():
    mapper = GestureMapper([PROFILE_A])
    assert mapper.map("open_hand") == "play_music"


def test_map_none_returns_none():
    mapper = GestureMapper([PROFILE_A])
    assert mapper.map(None) is None


def test_map_unknown_gesture_returns_none():
    mapper = GestureMapper([PROFILE_A])
    assert mapper.map("point_up") is None


def test_map_uses_active_profile():
    mapper = GestureMapper([PROFILE_A, PROFILE_B])
    assert mapper.map("fist") == "pause_music"   # Profile A is active
    mapper.switch_profile()
    assert mapper.map("fist") == "lock_screen"   # Profile B now active


# ── switch_profile() ──────────────────────────────────────────────────────────

def test_switch_profile_cycles_forward():
    mapper = GestureMapper([PROFILE_A, PROFILE_B])
    assert mapper.profile_name == "Media"
    name = mapper.switch_profile()
    assert name == "System"
    assert mapper.profile_name == "System"


def test_switch_profile_wraps_around():
    mapper = GestureMapper([PROFILE_A, PROFILE_B])
    mapper.switch_profile()   # → B
    mapper.switch_profile()   # → A (wraps)
    assert mapper.profile_name == "Media"


def test_switch_profile_single_profile():
    """Cycling with a single profile stays on the same profile."""
    mapper = GestureMapper([PROFILE_A])
    name = mapper.switch_profile()
    assert name == "Media"


# ── profile_name ──────────────────────────────────────────────────────────────

def test_profile_name_from_key():
    mapper = GestureMapper([PROFILE_A])
    assert mapper.profile_name == "Media"


def test_profile_name_fallback_when_no_name_key():
    mapper = GestureMapper([{"fist": "pause_music"}])
    assert mapper.profile_name == "Profile 1"


# ── special commands pass through ─────────────────────────────────────────────

def test_switch_profile_command_is_mappable():
    mapper = GestureMapper([PROFILE_A])
    assert mapper.map("victory") == "switch_profile"


def test_mouse_mode_command_is_mappable():
    mapper = GestureMapper([PROFILE_A])
    assert mapper.map("pinch") == "mouse_mode_on"

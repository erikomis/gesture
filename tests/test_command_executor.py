"""Unit tests for CommandExecutor."""

from unittest.mock import MagicMock, patch

import pytest

from commands.command_executor import CommandExecutor, COMMAND_MAP, SPECIAL_COMMANDS


@pytest.fixture
def executor():
    return CommandExecutor()


# ── COMMAND_MAP completeness ──────────────────────────────────────────────────

def test_command_map_has_all_media_commands():
    for cmd in ("play_music", "pause_music", "next_track", "prev_track"):
        assert cmd in COMMAND_MAP, f"Missing media command: {cmd}"


def test_command_map_has_all_volume_commands():
    for cmd in ("volume_up", "volume_down"):
        assert cmd in COMMAND_MAP


def test_command_map_has_all_brightness_commands():
    for cmd in ("brightness_up", "brightness_down"):
        assert cmd in COMMAND_MAP


def test_command_map_has_scroll_commands():
    for cmd in ("scroll_up", "scroll_down"):
        assert cmd in COMMAND_MAP, f"Missing scroll command: {cmd}"


def test_command_map_has_workspace_commands():
    for cmd in ("mission_control", "next_space", "prev_space"):
        assert cmd in COMMAND_MAP, f"Missing workspace command: {cmd}"


def test_command_map_has_system_commands():
    for cmd in ("screenshot", "lock_screen", "open_browser", "next_tab", "prev_tab"):
        assert cmd in COMMAND_MAP


def test_special_commands_not_in_command_map():
    """switch_profile and mouse_mode_on are handled by GestureService, not here."""
    for cmd in SPECIAL_COMMANDS:
        assert cmd not in COMMAND_MAP


# ── execute() success path ────────────────────────────────────────────────────

def test_execute_calls_mapped_function(executor):
    mock_fn = MagicMock(return_value=None)
    with patch.dict(COMMAND_MAP, {"volume_up": mock_fn}):
        result = executor.execute("volume_up")
    mock_fn.assert_called_once()
    assert result is True


def test_execute_returns_true_on_success(executor):
    with patch.dict(COMMAND_MAP, {"screenshot": MagicMock()}):
        assert executor.execute("screenshot") is True


# ── execute() failure paths ───────────────────────────────────────────────────

def test_execute_unknown_command_returns_false(executor):
    assert executor.execute("does_not_exist") is False


def test_execute_handles_exception_gracefully(executor):
    """If the command function raises, execute() must catch it and return False."""
    broken_fn = MagicMock(side_effect=RuntimeError("simulated hardware failure"))
    with patch.dict(COMMAND_MAP, {"volume_up": broken_fn}):
        result = executor.execute("volume_up")
    assert result is False


def test_execute_empty_string_returns_false(executor):
    assert executor.execute("") is False


# ── All registered functions are callable ────────────────────────────────────

def test_all_command_map_values_are_callable():
    for name, fn in COMMAND_MAP.items():
        assert callable(fn), f"COMMAND_MAP['{name}'] is not callable"

import logging
from . import spotify_commands, system_commands

logger = logging.getLogger(__name__)

# Commands handled internally by GestureService — not dispatched here
SPECIAL_COMMANDS = {"switch_profile", "mouse_mode_on"}

COMMAND_MAP = {
    # Media
    "play_music":      spotify_commands.play_music,
    "pause_music":     spotify_commands.pause_music,
    "next_track":      spotify_commands.next_track,
    "prev_track":      spotify_commands.prev_track,
    "open_spotify":    spotify_commands.open_spotify,
    # Volume & display
    "volume_up":       system_commands.volume_up,
    "volume_down":     system_commands.volume_down,
    "brightness_up":   system_commands.brightness_up,
    "brightness_down": system_commands.brightness_down,
    # Apps & UI
    "open_browser":    system_commands.open_browser,
    "next_tab":        system_commands.next_tab,
    "prev_tab":        system_commands.prev_tab,
    # System
    "screenshot":      system_commands.screenshot,
    "lock_screen":     system_commands.lock_screen,
    # Scroll
    "scroll_up":       system_commands.scroll_up,
    "scroll_down":     system_commands.scroll_down,
    # Workspace (macOS)
    "mission_control": system_commands.mission_control,
    "next_space":      system_commands.next_space,
    "prev_space":      system_commands.prev_space,
}


class CommandExecutor:
    def execute(self, command: str) -> bool:
        func = COMMAND_MAP.get(command)
        if func is None:
            logger.warning("Unknown command: %s", command)
            return False
        try:
            func()
            logger.info("Executed: %s", command)
            return True
        except Exception as exc:
            logger.error("Failed to execute %s: %s", command, exc)
            return False

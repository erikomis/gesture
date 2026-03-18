import datetime
import os
import platform
import subprocess


def volume_up():
    if platform.system() == "Darwin":
        subprocess.run(
            ["osascript", "-e",
             "set volume output volume (output volume of (get volume settings) + 10)"],
            check=False,
        )
    else:
        import pyautogui
        pyautogui.press("volumeup")


def volume_down():
    if platform.system() == "Darwin":
        subprocess.run(
            ["osascript", "-e",
             "set volume output volume (output volume of (get volume settings) - 10)"],
            check=False,
        )
    else:
        import pyautogui
        pyautogui.press("volumedown")


def brightness_up():
    if platform.system() == "Darwin":
        # F2 key = brightness up on MacBook keyboards (key code 113)
        subprocess.run(
            ["osascript", "-e", "tell application \"System Events\" to key code 113"],
            check=False,
        )
    else:
        import pyautogui
        pyautogui.press("brightnessup")


def brightness_down():
    if platform.system() == "Darwin":
        # F1 key = brightness down on MacBook keyboards (key code 107)
        subprocess.run(
            ["osascript", "-e", "tell application \"System Events\" to key code 107"],
            check=False,
        )
    else:
        import pyautogui
        pyautogui.press("brightnessdown")


def screenshot():
    ts = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
    path = os.path.expanduser(f"~/Desktop/screenshot_{ts}.png")
    # -x = no sound, -i = interactive would be nice but we capture full screen
    subprocess.run(["screencapture", "-x", path], check=False)


def next_tab():
    import pyautogui
    pyautogui.hotkey("ctrl", "tab")


def prev_tab():
    import pyautogui
    pyautogui.hotkey("ctrl", "shift", "tab")


def open_browser():
    if platform.system() == "Darwin":
        subprocess.Popen(["open", "https://www.google.com"])
    elif platform.system() == "Windows":
        subprocess.Popen(["start", "https://www.google.com"], shell=True)
    else:
        subprocess.Popen(["xdg-open", "https://www.google.com"])


def lock_screen():
    if platform.system() == "Darwin":
        subprocess.run(
            ["osascript", "-e",
             'tell application "System Events" to keystroke "q" '
             'using {command down, control down}'],
            check=False,
        )
    elif platform.system() == "Windows":
        subprocess.run(["rundll32.exe", "user32.dll,LockWorkStation"], check=False)
    else:
        subprocess.run(["gnome-screensaver-command", "--lock"], check=False)


def scroll_up():
    import pyautogui
    pyautogui.scroll(5)


def scroll_down():
    import pyautogui
    pyautogui.scroll(-5)


def mission_control():
    """Open Mission Control (macOS only)."""
    if platform.system() == "Darwin":
        # Ctrl+Up is the default Mission Control shortcut
        subprocess.run(
            ["osascript", "-e",
             "tell application \"System Events\" to key code 126 using {control down}"],
            check=False,
        )


def next_space():
    """Switch to the next Space/desktop (macOS only)."""
    if platform.system() == "Darwin":
        subprocess.run(
            ["osascript", "-e",
             "tell application \"System Events\" to key code 124 using {control down}"],
            check=False,
        )


def prev_space():
    """Switch to the previous Space/desktop (macOS only)."""
    if platform.system() == "Darwin":
        subprocess.run(
            ["osascript", "-e",
             "tell application \"System Events\" to key code 123 using {control down}"],
            check=False,
        )

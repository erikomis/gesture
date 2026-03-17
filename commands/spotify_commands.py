import subprocess
import platform


def _osascript(script: str):
    subprocess.run(["osascript", "-e", script], check=False)


def play_music():
    system = platform.system()
    if system == "Darwin":
        _osascript('tell application "Spotify" to play')
    else:
        import pyautogui
        pyautogui.press("playpause")


def pause_music():
    system = platform.system()
    if system == "Darwin":
        _osascript('tell application "Spotify" to pause')
    else:
        import pyautogui
        pyautogui.press("playpause")


def next_track():
    system = platform.system()
    if system == "Darwin":
        _osascript('tell application "Spotify" to next track')
    else:
        import pyautogui
        pyautogui.press("nexttrack")


def prev_track():
    system = platform.system()
    if system == "Darwin":
        _osascript('tell application "Spotify" to previous track')
    else:
        import pyautogui
        pyautogui.press("prevtrack")


def open_spotify():
    system = platform.system()
    if system == "Darwin":
        subprocess.Popen(["open", "-a", "Spotify"])
    elif system == "Windows":
        subprocess.Popen(["start", "spotify:"], shell=True)
    else:
        subprocess.Popen(["spotify"])

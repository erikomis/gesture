import pyautogui

# Prevent pyautogui from raising an exception when cursor reaches a screen corner
pyautogui.FAILSAFE = False


class MouseController:
    """
    Maps normalized hand-landmark coordinates (0..1) to screen cursor position.

    Uses an exponential moving average so the cursor moves smoothly even when
    MediaPipe landmarks jitter slightly between frames.
    """

    # 0 = instant (no smoothing), 1 = frozen. ~0.4 feels natural.
    SMOOTHING = 0.40

    def __init__(self):
        self.screen_w, self.screen_h = pyautogui.size()
        self._sx: float = self.screen_w / 2
        self._sy: float = self.screen_h / 2
        self._pressing = False

    def move(self, norm_x: float, norm_y: float):
        """Move cursor. norm_x/norm_y are MediaPipe landmark coords (0..1)."""
        # Flip X — webcam is mirrored, so right hand should move cursor right
        tx = (1.0 - norm_x) * self.screen_w
        ty = norm_y * self.screen_h

        self._sx = self._sx * self.SMOOTHING + tx * (1 - self.SMOOTHING)
        self._sy = self._sy * self.SMOOTHING + ty * (1 - self.SMOOTHING)

        pyautogui.moveTo(int(self._sx), int(self._sy))

    def press(self):
        if not self._pressing:
            pyautogui.mouseDown()
            self._pressing = True

    def release(self):
        if self._pressing:
            pyautogui.mouseUp()
            self._pressing = False

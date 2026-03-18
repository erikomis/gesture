import logging
import subprocess
import time
from collections import deque

import cv2

from core import Camera, GestureDetector, GestureClassifier, MouseController
from gestures import GestureMapper
from commands import CommandExecutor

logger = logging.getLogger(__name__)

# Human-readable labels and icons shown in macOS notifications
_NOTIFICATION_LABELS: dict[str, tuple[str, str]] = {
    "play_music":        ("▶",  "Playing"),
    "pause_music":       ("⏸",  "Paused"),
    "next_track":        ("⏭",  "Next Track"),
    "prev_track":        ("⏮",  "Previous Track"),
    "volume_up":         ("🔊", "Volume Up"),
    "volume_down":       ("🔉", "Volume Down"),
    "open_spotify":      ("🎵", "Opening Spotify"),
    "open_browser":      ("🌐", "Opening Browser"),
    "lock_screen":       ("🔒", "Locking Screen"),
    "screenshot":        ("📸", "Screenshot Saved to Desktop"),
    "brightness_up":     ("☀️", "Brightness Up"),
    "brightness_down":   ("🌙", "Brightness Down"),
    "next_tab":          ("→",  "Next Tab"),
    "prev_tab":          ("←",  "Previous Tab"),
    "scroll_up":         ("↑",  "Scroll Up"),
    "scroll_down":       ("↓",  "Scroll Down"),
    "mission_control":   ("⬆",  "Mission Control"),
    "next_space":        ("⇥",  "Next Space"),
    "prev_space":        ("⇤",  "Previous Space"),
}


class GestureService:
    """
    Orchestrates all modules: capture → detect → classify → map → execute.

    Supports two operating modes:
      - Gesture mode  : standard discrete gesture → command pipeline
      - Mouse mode    : continuous hand tracking drives the system cursor
                        (enter via 'mouse_mode_on', exit with a fist)
    """

    def __init__(
        self,
        camera: Camera,
        detector: GestureDetector,
        classifier: GestureClassifier,
        mapper: GestureMapper,
        executor: CommandExecutor,
        cooldown: float = 1.5,
        stability_frames: int = 8,
        show_preview: bool = True,
    ):
        self.camera = camera
        self.detector = detector
        self.classifier = classifier
        self.mapper = mapper
        self.executor = executor
        self.cooldown = cooldown
        self.stability_frames = stability_frames
        self.show_preview = show_preview

        self._gesture_buffer: deque[str | None] = deque(maxlen=stability_frames)
        self._last_execution_time: float = 0.0
        self._last_fired_gesture: str | None = None

        self._fps_times: deque[float] = deque(maxlen=30)
        self._history: deque[str] = deque(maxlen=5)

        self._mouse_mode = False
        self._mouse = MouseController()

    # ------------------------------------------------------------------
    # Main loop
    # ------------------------------------------------------------------

    def run(self):
        logger.info("Gesture Control System started. Press 'q' to quit.")
        try:
            while True:
                frame = self.camera.get_frame()
                if frame is None:
                    logger.warning("Empty frame received.")
                    continue

                self._fps_times.append(time.monotonic())
                landmarks, annotated = self.detector.detect(frame)

                if self._mouse_mode:
                    self._tick_mouse(landmarks, annotated)
                else:
                    self._tick_gesture(landmarks, annotated)

                if self.show_preview:
                    cv2.imshow("Gesture Control", annotated)
                    if cv2.waitKey(1) & 0xFF == ord("q"):
                        break
        finally:
            self._mouse.release()
            cv2.destroyAllWindows()
            logger.info("Gesture Control System stopped.")

    # ------------------------------------------------------------------
    # Gesture mode
    # ------------------------------------------------------------------

    def _tick_gesture(self, landmarks, frame):
        gesture = self.classifier.classify(landmarks) if landmarks else None
        self._gesture_buffer.append(gesture)

        stable = self._stable_gesture()
        command = self.mapper.map(stable) if stable else None

        if command:
            now = time.monotonic()
            if stable != self._last_fired_gesture or now - self._last_execution_time >= self.cooldown:
                self._dispatch(stable, command)
                self._last_execution_time = now
                self._last_fired_gesture = stable

        if self.show_preview:
            self._draw_gesture_overlay(frame, stable, command)

    def _dispatch(self, gesture: str, command: str):
        if command == "switch_profile":
            name = self.mapper.switch_profile()
            self._gesture_buffer.clear()
            self._last_fired_gesture = None
            self._history.appendleft(f"→ Profile: {name}")
            self._notify("Gesture Control", f"Profile: {name}")
            logger.info("Profile → %s", name)

        elif command == "mouse_mode_on":
            self._mouse_mode = True
            self._gesture_buffer.clear()
            self._history.appendleft("→ Mouse mode ON")
            self._notify("Gesture Control", "Mouse mode — pinch=click  fist=exit")
            logger.info("Mouse mode ON")

        else:
            self.executor.execute(command)
            self._history.appendleft(f"{gesture} → {command}")
            icon, label = _NOTIFICATION_LABELS.get(command, ("", command))
            self._notify(f"{icon} Gesture Control", label)

    # ------------------------------------------------------------------
    # Mouse mode
    # ------------------------------------------------------------------

    def _tick_mouse(self, landmarks, frame):
        if landmarks:
            lm = landmarks.landmark
            # lm[9] = middle finger MCP — closest to the palm centre, most stable
            self._mouse.move(lm[9].x, lm[9].y)

            if self._is_pinch(lm):
                self._mouse.press()
            else:
                self._mouse.release()

            if self._is_fist(lm):
                self._mouse.release()
                self._mouse_mode = False
                self._gesture_buffer.clear()
                self._history.appendleft("→ Mouse mode OFF")
                self._notify("Gesture Control", "Gesture mode restored")
                logger.info("Mouse mode OFF")

        if self.show_preview:
            self._draw_mouse_overlay(frame)

    # ------------------------------------------------------------------
    # Overlay drawing
    # ------------------------------------------------------------------

    def _draw_gesture_overlay(self, frame, gesture, command):
        h, w = frame.shape[:2]
        fps = self._current_fps()

        # Bottom banner
        overlay = frame.copy()
        cv2.rectangle(overlay, (0, h - 70), (w, h), (0, 0, 0), -1)
        cv2.addWeighted(overlay, 0.55, frame, 0.45, 0, frame)

        cv2.putText(frame, f"Gesture: {gesture or 'none'}", (10, h - 45),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 255, 0), 2)
        cv2.putText(frame, f"Command: {command or 'none'}", (10, h - 15),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 200, 255), 2)

        # Stability bar (top-left)
        filled = sum(1 for g in self._gesture_buffer if g == gesture and g is not None)
        bar_w = 120
        ratio = filled / self.stability_frames if self.stability_frames else 0
        cv2.rectangle(frame, (10, 10), (10 + bar_w, 24), (50, 50, 50), -1)
        cv2.rectangle(frame, (10, 10), (10 + int(bar_w * ratio), 24), (0, 220, 100), -1)
        cv2.putText(frame, "stability", (10, 38),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.4, (160, 160, 160), 1)

        # Active profile (below stability bar)
        cv2.putText(frame, f"Profile: {self.mapper.profile_name}", (10, 58),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.45, (255, 200, 50), 1)

        # FPS (top-right)
        fps_text = f"FPS: {fps:.1f}"
        (tw, _), _ = cv2.getTextSize(fps_text, cv2.FONT_HERSHEY_SIMPLEX, 0.5, 1)
        cv2.putText(frame, fps_text, (w - tw - 10, 22),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.5, (190, 190, 190), 1)

        # Command history (right side, fades out)
        for i, entry in enumerate(self._history):
            alpha = max(0.2, 1.0 - i * 0.2)
            c = int(170 * alpha)
            cv2.putText(frame, entry, (w - 230, 45 + i * 20),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.38, (c, c, c), 1)

    def _draw_mouse_overlay(self, frame):
        h, w = frame.shape[:2]
        overlay = frame.copy()
        cv2.rectangle(overlay, (0, 0), (w, 32), (0, 0, 160), -1)
        cv2.addWeighted(overlay, 0.65, frame, 0.35, 0, frame)
        cv2.putText(
            frame,
            "MOUSE MODE   |   pinch = click   |   fist = exit",
            (10, 21),
            cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 255, 255), 1,
        )

    # ------------------------------------------------------------------
    # Helpers
    # ------------------------------------------------------------------

    def _stable_gesture(self) -> str | None:
        if len(self._gesture_buffer) < self.stability_frames:
            return None
        values = set(self._gesture_buffer)
        return values.pop() if len(values) == 1 else None

    def _current_fps(self) -> float:
        if len(self._fps_times) < 2:
            return 0.0
        elapsed = self._fps_times[-1] - self._fps_times[0]
        return (len(self._fps_times) - 1) / elapsed if elapsed > 0 else 0.0

    def _is_pinch(self, lm) -> bool:
        # Scale-invariant: same threshold as GestureClassifier._is_pinch
        scale_dx = lm[0].x - lm[9].x
        scale_dy = lm[0].y - lm[9].y
        scale = (scale_dx ** 2 + scale_dy ** 2) ** 0.5
        if scale < 1e-6:
            return False
        dx = lm[4].x - lm[8].x
        dy = lm[4].y - lm[8].y
        return (dx ** 2 + dy ** 2) ** 0.5 < scale * 0.30

    def _is_fist(self, lm) -> bool:
        tips = [8, 12, 16, 20]
        pips = [6, 10, 14, 18]
        return all(lm[tip].y > lm[pip].y for tip, pip in zip(tips, pips))

    @staticmethod
    def _notify(title: str, message: str):
        subprocess.Popen(
            ["osascript", "-e",
             f'display notification "{message}" with title "{title}"'],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )

class GestureClassifier:
    """
    Classifies hand landmarks into named gestures.

    All distance thresholds are normalized by the hand scale
    (wrist → middle MCP distance) so detection works regardless of
    how close or far the hand is from the camera.

    Landmark indices (MediaPipe):
      0  WRIST
      1-4   THUMB  (CMC, MCP, IP, TIP)
      5-8   INDEX  (MCP, PIP, DIP, TIP)
      9-12  MIDDLE (MCP, PIP, DIP, TIP)
      13-16 RING   (MCP, PIP, DIP, TIP)
      17-20 PINKY  (MCP, PIP, DIP, TIP)
    """

    FINGER_TIPS = [8, 12, 16, 20]
    FINGER_PIPS = [6, 10, 14, 18]
    FINGER_MCPS = [5,  9, 13, 17]

    def classify(self, landmarks) -> str | None:
        lm = landmarks.landmark

        # Normalize all thresholds by wrist→middle-MCP distance
        scale = self._dist(lm, 0, 9)
        if scale < 1e-6:
            return None

        fingers_up = self._fingers_up(lm)
        n_up = sum(fingers_up)

        # --- Open hand: all 4 fingers extended ---
        if n_up == 4:
            return "open_hand"

        # --- Thumb up / down ---
        # Allow up to 1 finger ambiguously up (detection noise when curling fingers).
        # Checked before pinch so a folded index near the thumb doesn't steal the gesture.
        if n_up <= 1:
            if self._thumb_up(lm, scale):
                return "thumb_up"
            if self._thumb_down(lm, scale):
                return "thumb_down"

        # --- Pinch: only when index is somewhat extended (not folded into a fist) ---
        index_extended = lm[8].y < lm[6].y  # index tip above PIP = finger is open-ish
        if index_extended and self._is_pinch(lm, scale):
            return "pinch"

        # --- Fist: no fingers up, thumb not sticking out ---
        if n_up == 0 and not self._thumb_extended(lm, scale):
            return "fist"

        # --- Victory: index + middle up, ring + pinky down ---
        if fingers_up == [True, True, False, False]:
            return "victory"

        # --- Rock: index + pinky up, middle + ring down ---
        if fingers_up == [True, False, False, True]:
            return "rock"

        # --- Point: only index up ---
        # Require a significant horizontal offset so direction is unambiguous.
        # scale * 0.3 filters out "finger pointing up" from "finger pointing sideways".
        if fingers_up == [True, False, False, False]:
            dx = lm[8].x - lm[5].x   # tip.x - MCP.x
            dy = lm[8].y - lm[5].y   # tip.y - MCP.y (negative = pointing up)
            if dx > scale * 0.30:
                return "point_right"
            if dx < -scale * 0.30:
                return "point_left"
            # Finger pointing straight up (clear vertical displacement, minimal horizontal)
            if dy < -scale * 0.30:
                return "point_up"
            return None

        return None

    # ------------------------------------------------------------------
    # Helpers
    # ------------------------------------------------------------------

    def _dist(self, lm, a: int, b: int) -> float:
        dx = lm[a].x - lm[b].x
        dy = lm[a].y - lm[b].y
        return (dx * dx + dy * dy) ** 0.5

    def _fingers_up(self, lm) -> list[bool]:
        """A finger is 'up' when its tip is above its PIP joint (in image coords)."""
        return [lm[tip].y < lm[pip].y
                for tip, pip in zip(self.FINGER_TIPS, self.FINGER_PIPS)]

    def _thumb_extended(self, lm, scale: float) -> bool:
        """True when thumb tip is far from the index MCP — thumb is sticking out."""
        return self._dist(lm, 4, 5) > scale * 0.45

    def _thumb_up(self, lm, scale: float) -> bool:
        """Thumb tip clearly above the thumb IP joint, and thumb is extended."""
        return (
            lm[4].y < lm[3].y - scale * 0.25
            and self._thumb_extended(lm, scale)
        )

    def _thumb_down(self, lm, scale: float) -> bool:
        """Thumb tip clearly below the thumb IP joint, and thumb is extended."""
        return (
            lm[4].y > lm[3].y + scale * 0.25
            and self._thumb_extended(lm, scale)
        )

    def _is_pinch(self, lm, scale: float) -> bool:
        """Thumb tip and index tip are close relative to hand size."""
        return self._dist(lm, 4, 8) < scale * 0.30

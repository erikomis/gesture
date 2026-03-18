"""
Unit tests for GestureClassifier.

All tests use synthetic landmarks with explicitly chosen (x, y) coordinates
that satisfy (or violate) each geometric condition in the classifier.

Coordinate convention (MediaPipe): y increases downward, range [0, 1].
Scale = dist(lm[0], lm[9])  (wrist → middle MCP).

Base hand layout:
  lm[0]  WRIST         (0.50, 0.80)
  lm[9]  MIDDLE MCP    (0.50, 0.60)   → scale = 0.20

Finger layout indices:
  Index  : MCP=5  PIP=6  DIP=7  TIP=8
  Middle : MCP=9  PIP=10 DIP=11 TIP=12
  Ring   : MCP=13 PIP=14 DIP=15 TIP=16
  Pinky  : MCP=17 PIP=18 DIP=19 TIP=20
  Thumb  : CMC=1  MCP=2  IP=3   TIP=4
"""

import math
from dataclasses import dataclass, field

import pytest

from core.gesture_classifier import GestureClassifier


# ── Helpers ──────────────────────────────────────────────────────────────────

@dataclass
class _Pt:
    x: float
    y: float
    z: float = 0.0


class _Landmarks:
    def __init__(self, pts: list[_Pt]):
        self.landmark = pts


def _base() -> list[_Pt]:
    """
    Return 21 landmarks for a relaxed fist (all fingers folded, thumb not extended).

    scale = dist(lm[0], lm[9]) = 0.20
    """
    pts = [_Pt(0.5, 0.5)] * 21  # placeholder; overwritten below
    # WRIST
    pts[0]  = _Pt(0.50, 0.80)
    # THUMB (folded – tip close to index MCP, not high/low)
    pts[1]  = _Pt(0.38, 0.76)  # CMC
    pts[2]  = _Pt(0.32, 0.71)  # MCP
    pts[3]  = _Pt(0.30, 0.65)  # IP
    pts[4]  = _Pt(0.36, 0.63)  # TIP  – near index MCP (not extended)
    # INDEX (folded: tip.y > pip.y)
    pts[5]  = _Pt(0.42, 0.65)  # MCP
    pts[6]  = _Pt(0.41, 0.68)  # PIP
    pts[7]  = _Pt(0.41, 0.74)  # DIP
    pts[8]  = _Pt(0.41, 0.79)  # TIP  (below PIP → folded)
    # MIDDLE (folded)
    pts[9]  = _Pt(0.50, 0.60)  # MCP  ← used for scale
    pts[10] = _Pt(0.50, 0.68)  # PIP
    pts[11] = _Pt(0.50, 0.74)  # DIP
    pts[12] = _Pt(0.50, 0.79)  # TIP
    # RING (folded)
    pts[13] = _Pt(0.58, 0.63)  # MCP
    pts[14] = _Pt(0.58, 0.70)  # PIP
    pts[15] = _Pt(0.58, 0.75)  # DIP
    pts[16] = _Pt(0.58, 0.79)  # TIP
    # PINKY (folded)
    pts[17] = _Pt(0.64, 0.66)  # MCP
    pts[18] = _Pt(0.65, 0.72)  # PIP
    pts[19] = _Pt(0.65, 0.77)  # DIP
    pts[20] = _Pt(0.65, 0.80)  # TIP
    return list(pts)  # copy


def _lm(pts: list[_Pt]) -> _Landmarks:
    return _Landmarks(pts)


def _dist(a: _Pt, b: _Pt) -> float:
    return math.hypot(a.x - b.x, a.y - b.y)


# ── Fixtures ──────────────────────────────────────────────────────────────────

@pytest.fixture
def clf():
    return GestureClassifier()


SCALE = 0.20  # dist(lm[0], lm[9]) with base hand


# ── Tests: None / edge cases ──────────────────────────────────────────────────

def test_no_landmarks_returns_none(clf):
    """GestureService guards against None before calling classify().
    The classifier expects a real landmark object; passing None raises AttributeError.
    Callers must check `if landmarks` before calling classify().
    """
    with pytest.raises(AttributeError):
        clf.classify(None)


def test_zero_scale_returns_none(clf):
    """If all landmarks collapse to the same point, scale ≈ 0 → None."""
    pts = [_Pt(0.5, 0.5)] * 21
    assert clf.classify(_lm(pts)) is None


# ── Tests: open_hand ──────────────────────────────────────────────────────────

def test_open_hand(clf):
    """All 4 fingertips above their PIP joints → open_hand."""
    pts = _base()
    # Raise all 4 fingertips above their PIPs
    pts[8]  = _Pt(0.42, 0.40)  # index tip above pip (0.68)
    pts[12] = _Pt(0.50, 0.36)  # middle tip above pip (0.68)
    pts[16] = _Pt(0.58, 0.40)  # ring tip above pip (0.70)
    pts[20] = _Pt(0.65, 0.44)  # pinky tip above pip (0.72)
    assert clf.classify(_lm(pts)) == "open_hand"


# ── Tests: fist ───────────────────────────────────────────────────────────────

def test_fist(clf):
    """All fingertips below PIPs and thumb not extended → fist."""
    pts = _base()
    # Verify thumb is NOT extended: dist(lm[4], lm[5]) <= scale*0.45
    assert _dist(pts[4], pts[5]) <= SCALE * 0.45
    assert clf.classify(_lm(pts)) == "fist"


# ── Tests: thumb_up ───────────────────────────────────────────────────────────

def test_thumb_up(clf):
    """Thumb tip clearly above IP and extended, all other fingers down → thumb_up."""
    pts = _base()
    # Thumb tip well above IP: tip.y < ip.y - scale*0.25
    pts[3] = _Pt(0.28, 0.65)   # IP
    pts[4] = _Pt(0.25, 0.50)   # TIP  (0.50 < 0.65 - 0.05 = 0.60 ✓)
    # Thumb extended: dist(lm[4], lm[5]) > scale*0.45 = 0.09
    assert _dist(pts[4], pts[5]) > SCALE * 0.45
    assert clf.classify(_lm(pts)) == "thumb_up"


def test_thumb_up_requires_extension(clf):
    """Thumb tip above IP but NOT extended → should not return thumb_up."""
    pts = _base()
    pts[3] = _Pt(0.42, 0.67)   # IP near index MCP
    pts[4] = _Pt(0.41, 0.57)   # TIP above IP but very close to index MCP → not extended
    # dist(lm[4], lm[5]) = dist((0.41,0.57),(0.42,0.65)) ≈ 0.081 < 0.09 → NOT extended
    assert _dist(pts[4], pts[5]) <= SCALE * 0.45
    result = clf.classify(_lm(pts))
    assert result != "thumb_up"


# ── Tests: thumb_down ─────────────────────────────────────────────────────────

def test_thumb_down(clf):
    """Thumb tip clearly below IP and extended → thumb_down."""
    pts = _base()
    pts[3] = _Pt(0.28, 0.63)   # IP
    pts[4] = _Pt(0.25, 0.78)   # TIP  (0.78 > 0.63 + 0.05 = 0.68 ✓)
    assert _dist(pts[4], pts[5]) > SCALE * 0.45
    assert clf.classify(_lm(pts)) == "thumb_down"


# ── Tests: pinch ─────────────────────────────────────────────────────────────

def test_pinch(clf):
    """Thumb tip and index tip very close, index somewhat extended → pinch."""
    pts = _base()
    # Index: tip above PIP (extended)
    pts[6] = _Pt(0.41, 0.68)   # PIP stays down
    pts[8] = _Pt(0.41, 0.62)   # TIP above PIP (0.62 < 0.68 ✓)
    # Thumb tip very close to index tip: dist < scale*0.30 = 0.06
    pts[4] = _Pt(0.42, 0.61)   # dist((0.42,0.61),(0.41,0.62)) ≈ 0.014 ✓
    assert _dist(pts[4], pts[8]) < SCALE * 0.30
    assert clf.classify(_lm(pts)) == "pinch"


def test_pinch_requires_index_extended(clf):
    """If index is folded (tip below PIP) pinch should not fire."""
    pts = _base()
    # Thumb close to index tip, but index is folded (tip.y > pip.y)
    pts[6] = _Pt(0.41, 0.60)   # PIP
    pts[8] = _Pt(0.41, 0.78)   # TIP below PIP → folded
    pts[4] = _Pt(0.42, 0.77)   # Thumb tip near index tip
    assert _dist(pts[4], pts[8]) < SCALE * 0.30
    result = clf.classify(_lm(pts))
    assert result != "pinch"


# ── Tests: victory ────────────────────────────────────────────────────────────

def test_victory(clf):
    """Index + middle up, ring + pinky down → victory."""
    pts = _base()
    pts[8]  = _Pt(0.42, 0.38)  # index tip above pip
    pts[12] = _Pt(0.50, 0.35)  # middle tip above pip
    # ring and pinky remain folded (from base)
    assert clf.classify(_lm(pts)) == "victory"


# ── Tests: rock ───────────────────────────────────────────────────────────────

def test_rock(clf):
    """Index + pinky up, middle + ring down → rock."""
    pts = _base()
    pts[8]  = _Pt(0.42, 0.38)  # index up
    pts[20] = _Pt(0.65, 0.46)  # pinky up (above pip 0.72)
    # middle and ring remain folded
    assert clf.classify(_lm(pts)) == "rock"


# ── Tests: point_right / point_left / point_up ───────────────────────────────

def test_point_right(clf):
    """Only index up, tip significantly to the right of MCP → point_right."""
    pts = _base()
    pts[5] = _Pt(0.42, 0.65)   # INDEX MCP
    pts[6] = _Pt(0.44, 0.67)   # PIP
    pts[8] = _Pt(0.54, 0.64)   # TIP right of MCP; dx = 0.12 > scale*0.30=0.06 ✓
    # tip above PIP: 0.64 < 0.67 ✓
    # no other fingers up, thumb neutral
    assert clf.classify(_lm(pts)) == "point_right"


def test_point_left(clf):
    """Only index up, tip significantly to the left of MCP → point_left."""
    pts = _base()
    pts[5] = _Pt(0.50, 0.65)   # INDEX MCP (centre)
    pts[6] = _Pt(0.50, 0.67)   # PIP
    # TIP far left: dx = 0.28-0.50 = -0.22 < -0.06 ✓
    # dist(thumb_tip, index_tip) = dist((0.36,0.63),(0.28,0.64)) ≈ 0.08 > scale*0.30=0.06 → no pinch
    pts[8] = _Pt(0.28, 0.64)
    assert clf.classify(_lm(pts)) == "point_left"


def test_point_up(clf):
    """Only index up, tip straight above MCP with little horizontal offset → point_up."""
    pts = _base()
    pts[5] = _Pt(0.42, 0.65)   # INDEX MCP
    pts[6] = _Pt(0.42, 0.67)   # PIP
    pts[8] = _Pt(0.42, 0.44)   # TIP straight up; dy = 0.44-0.65 = -0.21 < -0.06 ✓
    # dx = 0.42-0.42 = 0.00 — no horizontal offset
    assert clf.classify(_lm(pts)) == "point_up"


def test_point_ambiguous_returns_none(clf):
    """Index pointing at a diagonal (no clear direction) → None."""
    pts = _base()
    pts[5] = _Pt(0.42, 0.65)
    pts[6] = _Pt(0.44, 0.67)
    # Tip barely above PIP, small dx and small dy — no clear direction
    pts[8] = _Pt(0.43, 0.66)   # tip only just above PIP; dy = 0.66-0.65 = 0.01, not < -0.06
    # tip.y=0.66 < pip.y=0.67 → finger technically "up" per _fingers_up
    # dx=0.01 < 0.06, dy=0.01 not < -0.06 → should return None
    assert clf.classify(_lm(pts)) is None


# ── Tests: scale invariance ───────────────────────────────────────────────────

def test_open_hand_scale_invariant(clf):
    """open_hand must work regardless of hand distance (scale)."""
    for scale_factor in (0.5, 1.0, 2.0):
        pts = _base()
        # Rescale the whole hand around lm[0]
        origin_x, origin_y = pts[0].x, pts[0].y
        scaled = []
        for p in pts:
            scaled.append(_Pt(
                origin_x + (p.x - origin_x) * scale_factor,
                origin_y + (p.y - origin_y) * scale_factor,
            ))
        # Raise all 4 fingertips (relative positions preserved)
        scaled[8]  = _Pt(scaled[5].x,  scaled[5].y - 0.25 * scale_factor)
        scaled[12] = _Pt(scaled[9].x,  scaled[9].y - 0.28 * scale_factor)
        scaled[16] = _Pt(scaled[13].x, scaled[13].y - 0.25 * scale_factor)
        scaled[20] = _Pt(scaled[17].x, scaled[17].y - 0.22 * scale_factor)
        assert clf.classify(_lm(scaled)) == "open_hand", \
            f"open_hand failed at scale_factor={scale_factor}"

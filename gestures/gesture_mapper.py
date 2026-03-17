from typing import Optional


class GestureMapper:
    """
    Maps gesture names → command names with multi-profile support.

    Profiles are plain dicts loaded from YAML files. Each dict may contain
    a '_name' key for display purposes; all other keys are gesture→command pairs.
    Profiles are cycled in order when 'switch_profile' is dispatched.
    """

    def __init__(self, profiles: list[dict]):
        if not profiles:
            raise ValueError("At least one profile is required.")
        self._profiles = profiles
        self._index = 0

    def map(self, gesture: Optional[str]) -> Optional[str]:
        if gesture is None:
            return None
        return self._current.get(gesture)

    def switch_profile(self) -> str:
        """Advance to the next profile and return its display name."""
        self._index = (self._index + 1) % len(self._profiles)
        return self.profile_name

    @property
    def profile_name(self) -> str:
        return self._current.get("_name", f"Profile {self._index + 1}")

    @property
    def _current(self) -> dict:
        return self._profiles[self._index]

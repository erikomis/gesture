import logging
import sys
from pathlib import Path

import yaml

from core import Camera, GestureDetector, GestureClassifier
from gestures import GestureMapper
from commands import CommandExecutor
from services import GestureService

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    handlers=[logging.StreamHandler(sys.stdout)],
)
logger = logging.getLogger(__name__)


def load_config(path: str = "config/gestures.yaml") -> dict:
    with open(path) as f:
        return yaml.safe_load(f)


def load_profiles(directory: str = "profiles") -> list[dict]:
    """Load all YAML files from the profiles/ directory, sorted alphabetically."""
    profile_dir = Path(directory)
    profiles = []
    for path in sorted(profile_dir.glob("*.yaml")):
        with open(path) as f:
            profiles.append(yaml.safe_load(f))
    if not profiles:
        raise RuntimeError(f"No profiles found in '{directory}/'")
    logger.info("Loaded %d profile(s): %s",
                len(profiles), [p.get("_name", path.stem) for p in profiles])
    return profiles


def main():
    config = load_config()
    profiles = load_profiles()

    cam_cfg = config.get("camera", {})
    det_cfg = config.get("detection", {})

    camera = Camera(
        device_id=cam_cfg.get("device_id", 0),
        width=cam_cfg.get("width", 640),
        height=cam_cfg.get("height", 480),
        fps=cam_cfg.get("fps", 30),
    )
    detector = GestureDetector(
        min_detection_confidence=det_cfg.get("min_detection_confidence", 0.7),
        min_tracking_confidence=det_cfg.get("min_tracking_confidence", 0.7),
        max_num_hands=det_cfg.get("max_num_hands", 1),
    )
    classifier = GestureClassifier()
    mapper = GestureMapper(profiles)
    executor = CommandExecutor()

    service = GestureService(
        camera=camera,
        detector=detector,
        classifier=classifier,
        mapper=mapper,
        executor=executor,
        cooldown=config.get("cooldown", 1.5),
        stability_frames=config.get("stability_frames", 8),
        show_preview=True,
    )

    try:
        service.run()
    finally:
        camera.release()
        detector.close()


if __name__ == "__main__":
    main()

"""Generate a deterministic color example for teaching."""

import cv2
import numpy as np

from .pipeline import Image


def sample() -> Image:
    """Return three separate dark grooves under a mild lighting gradient."""
    rng = np.random.default_rng(2026)
    light = np.linspace(-10, 10, 192) + rng.normal(0, 1, (128, 192))
    image = np.clip(light[..., None] + (145, 175, 205), 0, 255).astype(np.uint8)
    for y in (32, 64, 96):
        cv2.line(image, (26, y), (165, y), (50, 65, 80), 5)
    return image

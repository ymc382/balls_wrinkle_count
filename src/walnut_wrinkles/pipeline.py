"""Local CPU image processing stages shared by the CLI and Notebook."""

from dataclasses import dataclass, replace
from math import cos, isfinite, radians
from pathlib import Path

import cv2
import numpy as np
from numpy.typing import NDArray
from skimage.filters import sato
from skimage.morphology import skeletonize

from .tracing import Trace, trace_lines

Image = NDArray[np.uint8]


@dataclass(frozen=True)
class Settings:
    """Pixel-based settings for the teaching pipeline."""

    method: str = "ridge"
    threshold: int | None = None
    sigmas: tuple[float, ...] = (1, 2, 3)
    bright: bool = False
    denoise: str = "gaussian"
    illumination: float = 0
    clahe: bool = False
    opening: int = 0
    closing: int = 0
    erosion: int = 0
    dilation: int = 0
    min_area: int = 10
    margin: int = 4
    connectivity: int = 8
    min_length: float = 12
    min_branch: float = 5
    max_gap: float = 5
    max_angle: float = 45
    adaptive: bool = False

    def __post_init__(self) -> None:
        if self.method not in ("ridge", "intensity") or self.denoise not in (
            "none",
            "gaussian",
            "median",
        ):
            raise ValueError("Unknown detection or denoising method")
        if (
            self.connectivity not in (4, 8)
            or not self.sigmas
            or any(not isfinite(sigma) or sigma <= 0 for sigma in self.sigmas)
        ):
            raise ValueError("Expected 4 or 8 neighbors and positive ridge scales")
        if self.threshold is not None and not 0 <= self.threshold <= 255:
            raise ValueError("Threshold must be in [0, 255]")
        sizes = (
            self.opening,
            self.closing,
            self.erosion,
            self.dilation,
            self.min_area,
            self.margin,
            self.min_length,
            self.min_branch,
            self.max_gap,
            self.illumination,
        )
        if any(not isfinite(size) or size < 0 for size in sizes):
            raise ValueError("Sizes must be finite and nonnegative")
        if not 0 <= self.max_angle < 90:
            raise ValueError("Maximum angle must be in [0, 90) degrees")


@dataclass
class Analysis:
    """Intermediate images and both ways of counting the detected lines."""

    gray: Image
    corrected: Image
    score: Image
    binary: Image
    cleaned: Image
    skeleton: Image
    components: int
    trace: Trace

    @property
    def count(self) -> int:
        """Estimated number of distinct traced lines."""
        return len(self.trace.lines)


def read_image(path: Path, *, mask: bool = False) -> Image:
    """Decode a local image while preserving grayscale input for validation."""
    mode = cv2.IMREAD_GRAYSCALE if mask else cv2.IMREAD_UNCHANGED
    image = cv2.imdecode(np.frombuffer(path.read_bytes(), np.uint8), mode)
    if image is None:
        raise ValueError("Could not decode image")
    return image


def style_transform(image: Image) -> Image:
    """Convert a color BGR or BGRA image to grayscale before detection."""
    if image.dtype != np.uint8 or image.ndim != 3 or image.shape[2] not in (3, 4):
        raise ValueError("Expected an 8-bit color image")
    if min(image.shape[:2]) < 3:
        raise ValueError("Image is too small")
    code = cv2.COLOR_BGR2GRAY if image.shape[2] == 3 else cv2.COLOR_BGRA2GRAY
    return cv2.cvtColor(image, code)


def preprocess(gray: Image, settings: Settings, *, noise_kernel: int = 3) -> Image:
    """Apply the selected smoothing and optional illumination correction."""
    result = gray
    if settings.denoise == "gaussian":
        result = cv2.GaussianBlur(result, (noise_kernel, noise_kernel), 0)
    elif settings.denoise == "median":
        result = cv2.medianBlur(result, noise_kernel)
    if settings.illumination:
        values = result.astype(np.float32)
        background = cv2.GaussianBlur(values, (0, 0), settings.illumination)
        result = np.clip(values - background + 128, 0, 255).astype(np.uint8)
    if settings.clahe:
        result = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8, 8)).apply(result)
    return result


def line_response(image: Image, settings: Settings) -> Image:
    """Return an 8-bit score whose high values indicate potential grooves."""
    if settings.method == "intensity":
        return image if settings.bright else 255 - image
    response = sato(
        image.astype(np.float32) / 255,
        settings.sigmas,
        black_ridges=not settings.bright,
    )
    return np.clip(response * 255, 0, 255).astype(np.uint8)


def analysis_region(shape: tuple[int, int], mask: Image | None, margin: int) -> Image:
    """Prepare a region and remove pixels adjacent to its boundary."""
    if mask is not None and mask.shape != shape:
        raise ValueError("Mask must match image dimensions")
    region = np.ones(shape, np.uint8) if mask is None else (mask != 0).astype(np.uint8)
    if margin:
        kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * margin + 1,) * 2)
        region = cv2.erode(
            region, kernel, borderType=cv2.BORDER_CONSTANT, borderValue=0
        )
    if not region.any():
        raise ValueError("Analysis region is empty after applying the margin")
    return region


def binarize(score: Image, region: Image, threshold: int | None) -> Image:
    """Threshold the score, computing Otsu's cutoff within the region if needed."""
    if threshold is None:
        threshold, _ = cv2.threshold(
            score[region != 0], 0, 255, cv2.THRESH_BINARY | cv2.THRESH_OTSU
        )
    return ((score > threshold) & (region != 0)).astype(np.uint8)


def _adaptive_settings(settings: Settings, region: Image) -> tuple[Settings, float]:
    # Length thresholds grow linearly; area thresholds grow with the square.
    _, _, width, height = cv2.boundingRect(region)
    scale = max(1.0, max(width, height) / 800)
    return replace(
        settings,
        sigmas=tuple(sigma * scale for sigma in settings.sigmas),
        margin=round(settings.margin * scale),
        min_area=round(settings.min_area * scale**2),
        min_length=settings.min_length * scale,
        min_branch=settings.min_branch * scale,
        max_gap=settings.max_gap * scale,
        illumination=settings.illumination * scale,
    ), scale


def _adaptive_threshold(score: Image, region: Image, method: str) -> int:
    values = score[region != 0]
    otsu, _ = cv2.threshold(values, 0, 255, cv2.THRESH_BINARY | cv2.THRESH_OTSU)
    median = np.median(values)
    mad = np.median(np.abs(values - median))
    floor = 3 if method == "ridge" else 0
    return min(255, int(max(otsu, median + 4 * 1.4826 * mad, floor)))


def clean_mask(binary: Image, region: Image, settings: Settings) -> Image:
    """Apply morphology and remove components below the configured area."""
    result = binary
    for size, operation in (
        (settings.erosion, cv2.MORPH_ERODE),
        (settings.dilation, cv2.MORPH_DILATE),
        (settings.opening, cv2.MORPH_OPEN),
        (settings.closing, cv2.MORPH_CLOSE),
    ):
        if size:
            kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (size, size))
            result = cv2.morphologyEx(result, operation, kernel) & region
    _, labels, stats, _ = cv2.connectedComponentsWithStats(
        result, connectivity=settings.connectivity
    )
    keep = stats[:, cv2.CC_STAT_AREA] >= settings.min_area
    keep[0] = False
    return keep[labels].astype(np.uint8)


def analyze(
    image: Image, settings: Settings = Settings(), mask: Image | None = None
) -> Analysis:
    """Analyze a walnut image and retain the teaching stages in memory."""
    gray = style_transform(image)
    noise_kernel = 3
    if settings.adaptive:
        settings, scale = _adaptive_settings(
            settings, analysis_region(gray.shape, mask, 0)
        )
        noise_kernel = 2 * round(scale) + 1
    region = analysis_region(gray.shape, mask, settings.margin)
    corrected = preprocess(gray, settings, noise_kernel=noise_kernel)
    score = line_response(corrected, settings)
    threshold = settings.threshold
    if settings.adaptive and threshold is None:
        threshold = _adaptive_threshold(score, region, settings.method)
    binary = binarize(score, region, threshold)
    cleaned = clean_mask(binary, region, settings)
    components, _ = cv2.connectedComponents(cleaned, connectivity=settings.connectivity)
    skeleton = skeletonize(cleaned).astype(np.uint8)

    def gap_allowed(p: tuple[int, int], q: tuple[int, int]) -> bool:
        steps = max(abs(p[0] - q[0]), abs(p[1] - q[1]))
        ys = np.rint(np.linspace(p[0], q[0], steps + 1)).astype(int)
        xs = np.rint(np.linspace(p[1], q[1], steps + 1)).astype(int)
        return bool(region[ys, xs].all() and not skeleton[ys[1:-1], xs[1:-1]].any())

    trace = trace_lines(
        map(tuple, np.argwhere(skeleton).tolist()),
        connectivity=settings.connectivity,
        min_length=settings.min_length,
        min_branch=settings.min_branch,
        max_gap=settings.max_gap,
        direction_cos=cos(radians(settings.max_angle)),
        gap_allowed=gap_allowed,
    )
    return Analysis(
        gray, corrected, score, binary, cleaned, skeleton, components - 1, trace
    )


def overlay(image: Image, trace: Trace) -> Image:
    """Draw numbered traces, endpoints and junctions on a copy of the image."""
    canvas = (
        cv2.cvtColor(image, cv2.COLOR_BGRA2BGR) if image.shape[2] == 4 else image.copy()
    )
    for i, segments in enumerate(trace.lines, 1):
        for path in segments:
            cv2.polylines(
                canvas,
                [np.array([(x, y) for y, x in path], np.int32)],
                False,
                (50, 220, 50),
                1,
                cv2.LINE_AA,
            )
        y, x = segments[0][len(segments[0]) // 2]
        cv2.putText(
            canvas,
            str(i),
            (x, y),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.45,
            (0, 255, 255),
            1,
            cv2.LINE_AA,
        )
    for y, x in trace.endpoints:
        cv2.circle(canvas, (x, y), 2, (255, 170, 0), -1)
    for y, x in trace.junctions:
        cv2.circle(canvas, (x, y), 3, (0, 80, 255), -1)
    return canvas

import json
import shutil
import sys
from pathlib import Path

sys.path.insert(0, str(Path.cwd() / "src"))
import cv2
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

from walnut_wrinkles.pipeline import Settings, analysis_region, analyze, read_image

source = read_image(Path("data/blog_analysis/style_sources/manga.png"))
settings = Settings()
result = analyze(source, settings)
region = analysis_region(result.gray.shape, None, settings.margin)
threshold, _ = cv2.threshold(
    result.score[region != 0], 0, 255, cv2.THRESH_BINARY | cv2.THRESH_OTSU
)
assert (result.components, result.count, result.trace.ambiguous) == (281, 247, True)
planes = [
    ("manga_step_01_gray.png", result.gray, 255),
    ("manga_step_02_gaussian.png", result.corrected, 255),
    ("manga_step_03_sato.png", result.score, max(1, int(result.score.max()))),
    ("manga_step_04_binary.png", result.binary, 1),
    ("manga_step_05_cleaned.png", result.cleaned, 1),
    ("manga_step_06_skeleton.png", result.skeleton, 1),
]
out = Path("data/blog_analysis")
asset = Path("docs/assets/blog")
for name, plane, vmax in planes:
    if (out / name).exists() or (asset / name).exists():
        raise FileExistsError(name)
for name, plane, vmax in planes:
    plt.imsave(out / name, plane, cmap="gray", vmin=0, vmax=vmax)
    shutil.copy2(out / name, asset / name)
print(
    json.dumps(
        {
            "threshold": threshold,
            "sato_max": int(result.score.max()),
            "components": result.components,
            "count": result.count,
            "ambiguous": result.trace.ambiguous,
            "images": len(planes),
        }
    )
)

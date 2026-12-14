import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path.cwd() / "src"))
import cv2
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

from walnut_wrinkles.pipeline import Settings, analyze, overlay, read_image

source = Path("data/blog_analysis/style_sources/manga.png")
out = Path("data/blog_analysis")
image = read_image(source)
settings = Settings()
result = analyze(image, settings)
print(
    json.dumps(
        {
            "image_shape": image.shape,
            "components": result.components,
            "count": result.count,
            "ambiguous": result.trace.ambiguous,
            "settings": "defaults, whole image, margin 4",
        },
        ensure_ascii=False,
    )
)
items = [
    ("1 Input (manga)", cv2.cvtColor(image, cv2.COLOR_BGR2RGB), None),
    ("2 Grayscale + Gaussian", result.corrected, "gray"),
    ("3 Sato response", result.score, "gray"),
    ("4 Threshold", result.binary, "gray"),
    ("5 Cleaned mask", result.cleaned, "gray"),
    ("6 Skeleton", result.skeleton, "gray"),
]
fig, axes = plt.subplots(2, 3, figsize=(15, 8), layout="constrained")
for ax, (title, plane, cmap) in zip(axes.ravel(), items):
    ax.imshow(plane, cmap=cmap)
    ax.set_title(title)
    ax.axis("off")
fig.savefig(out / "manga_stages.png", dpi=130)
plt.close(fig)
fig, ax = plt.subplots(figsize=(12, 8), layout="constrained")
ax.imshow(cv2.cvtColor(overlay(image, result.trace), cv2.COLOR_BGR2RGB))
ax.set_title(
    f"Traced lines: {result.count}; connected components: {result.components}; ambiguous: {result.trace.ambiguous}"
)
ax.axis("off")
fig.savefig(out / "manga_trace.png", dpi=130)
plt.close(fig)

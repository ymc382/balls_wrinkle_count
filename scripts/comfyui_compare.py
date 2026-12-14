"""Submit a local, built-in-node ComfyUI img2img comparison workflow."""

import argparse
import json
import sys
import urllib.error
import urllib.request
import uuid
from pathlib import Path


class NoRedirect(urllib.request.HTTPRedirectHandler):
    """Reject redirects, including redirects away from loopback."""

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        raise urllib.error.HTTPError(
            req.full_url, code, "Redirect forbidden", headers, fp
        )


def workflow(image: str, checkpoint: str, seed: int, denoise: float) -> dict:
    """Build an img2img graph using only ComfyUI built-in nodes."""

    def node(kind, **inputs):
        return {"class_type": kind, "inputs": inputs}

    return {
        "1": node("CheckpointLoaderSimple", ckpt_name=checkpoint),
        "2": node("LoadImage", image=image),
        "3": node("VAEEncode", pixels=["2", 0], vae=["1", 2]),
        "4": node(
            "CLIPTextEncode",
            text="illustration of a walnut, clear grooves, simple shading",
            clip=["1", 1],
        ),
        "5": node("CLIPTextEncode", text="blur, text, extra objects", clip=["1", 1]),
        "6": node(
            "KSampler",
            model=["1", 0],
            positive=["4", 0],
            negative=["5", 0],
            latent_image=["3", 0],
            seed=seed,
            steps=20,
            cfg=7.0,
            sampler_name="euler",
            scheduler="normal",
            denoise=denoise,
        ),
        "7": node("VAEDecode", samples=["6", 0], vae=["1", 2]),
        "8": node("SaveImage", images=["7", 0], filename_prefix="walnut_compare"),
    }


def main() -> int:
    """Upload one image and queue the comparison job on loopback."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("image", type=Path)
    parser.add_argument(
        "--checkpoint", default="v15PrunedEmaonly_v15PrunedEmaonly.safetensors"
    )
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--denoise", type=float, default=0.3)
    parser.add_argument("--port", type=int, default=8188)
    args = parser.parse_args()
    if (
        not 0 <= args.seed <= 2**64 - 1
        or not 0 < args.denoise <= 1
        or not 1 <= args.port <= 65535
    ):
        parser.error("Invalid seed, denoise, or port")
    if args.image.suffix.lower() not in {".png", ".jpg", ".jpeg"}:
        parser.error("Input must be PNG or JPEG")
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}), NoRedirect())
    base = f"http://127.0.0.1:{args.port}"
    boundary = uuid.uuid4().hex
    name = f"walnut_{uuid.uuid4().hex}{args.image.suffix.lower()}"
    try:
        data = args.image.read_bytes()
        body = (
            f'--{boundary}\r\nContent-Disposition: form-data; name="image"; filename="{name}"\r\nContent-Type: application/octet-stream\r\n\r\n'.encode()
            + data
            + f"\r\n--{boundary}--\r\n".encode()
        )
        request = urllib.request.Request(
            base + "/upload/image",
            data=body,
            headers={"Content-Type": f"multipart/form-data; boundary={boundary}"},
        )
        with opener.open(request, timeout=30) as response:
            uploaded = json.load(response)
        if (
            uploaded.get("name") != name
            or uploaded.get("subfolder", "")
            or uploaded.get("type") != "input"
        ):
            raise ValueError("Unexpected upload response; no workflow submitted")
        graph = workflow(name, args.checkpoint, args.seed, args.denoise)
        request = urllib.request.Request(
            base + "/prompt",
            data=json.dumps({"prompt": graph}).encode(),
            headers={"Content-Type": "application/json"},
        )
        with opener.open(request, timeout=30) as response:
            result = json.load(response)
        if not result.get("prompt_id"):
            raise ValueError("Server did not return a prompt ID")
        print(
            json.dumps(
                {
                    "prompt_id": result["prompt_id"],
                    "uploaded_image": name,
                    "checkpoint": args.checkpoint,
                    "seed": args.seed,
                    "denoise": args.denoise,
                },
                indent=2,
            )
        )
        return 0
    except urllib.error.HTTPError as error:
        detail = error.read().decode("utf-8", errors="replace")
        print(
            f"ComfyUI submission failed: HTTP {error.code}: {detail}", file=sys.stderr
        )
        return 1
    except (OSError, ValueError, KeyError) as error:
        print(f"ComfyUI submission failed: {error}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())

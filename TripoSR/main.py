#!/usr/bin/env python3
"""
TripoSR 3D Reconstruction - Command Line Interface
Generate 3D mesh from a single image.
"""
import os, sys

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, BASE_DIR)
os.environ["HF_ENDPOINT"] = "https://hf-mirror.com"

import argparse
import logging
import time
from pathlib import Path

import numpy as np
import rembg
import torch
from PIL import Image

from tsr.system import TSR
from tsr.utils import remove_background, resize_foreground

logging.basicConfig(
    format="%(asctime)s - %(levelname)s - %(message)s", level=logging.INFO
)
logger = logging.getLogger(__name__)

MODEL_DIR = os.path.join(BASE_DIR, "pretrained_models")

# For PyInstaller: exe is in dist/, look for models next to exe
if not os.path.isdir(MODEL_DIR):
    MODEL_DIR = os.path.join(os.path.dirname(os.path.abspath(sys.argv[0])), "pretrained_models")
if not os.path.isdir(MODEL_DIR):
    MODEL_DIR = os.path.join(os.getcwd(), "pretrained_models")


def main():
    parser = argparse.ArgumentParser(description="TripoSR 3D Reconstruction")
    parser.add_argument("image", type=str, help="Input image file")
    parser.add_argument("--output", "-o", default="output.obj", help="Output OBJ/GLB file path (default: output.obj)")
    parser.add_argument("--resolution", "-r", default=256, type=int, help="Marching cubes resolution (default: 256)")
    parser.add_argument("--fg-ratio", default=0.85, type=float, help="Foreground ratio (default: 0.85)")
    parser.add_argument("--device", default="cuda:0", type=str, help="Device (default: cuda:0)")
    args = parser.parse_args()

    if not torch.cuda.is_available():
        args.device = "cpu"
        logger.info("CUDA not available, using CPU")

    if not os.path.isdir(MODEL_DIR):
        logger.error(f"Model directory not found: {MODEL_DIR}")
        sys.exit(1)

    logger.info("Loading model...")
    t0 = time.time()
    model = TSR.from_pretrained(
        MODEL_DIR,
        config_name="config.yaml",
        weight_name="model.ckpt",
    )
    model.renderer.set_chunk_size(8192)
    model.to(args.device)
    logger.info(f"Model loaded ({time.time() - t0:.1f}s)")

    logger.info("Processing image...")
    rembg_session = rembg.new_session()
    image = Image.open(args.image).convert("RGB")
    image = remove_background(image, rembg_session)
    image = resize_foreground(image, args.fg_ratio)
    img_arr = np.array(image).astype(np.float32) / 255.0
    if img_arr.shape[2] == 4:
        img_arr = img_arr[:, :, :3] * img_arr[:, :, 3:4] + (1 - img_arr[:, :, 3:4]) * 0.5
    image = Image.fromarray((img_arr * 255.0).astype(np.uint8))

    logger.info("Running inference...")
    t0 = time.time()
    with torch.no_grad():
        scene_codes = model([image], device=args.device)
    logger.info(f"Inference: {time.time() - t0:.1f}s")

    logger.info("Extracting mesh...")
    t0 = time.time()
    meshes = model.extract_mesh(scene_codes, has_vertex_color=True, resolution=args.resolution)
    logger.info(f"Mesh extraction: {time.time() - t0:.1f}s")
    logger.info(f"Mesh: {len(meshes[0].vertices)} vertices, {len(meshes[0].faces)} faces")

    out_path = Path(args.output)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    meshes[0].export(str(out_path))
    logger.info(f"Saved: {out_path} ({out_path.stat().st_size / 1024:.0f} KB)")
    print(f"\n==> Output: {out_path.absolute()}")
    # Wait so console window stays open when double-clicked
    if len(sys.argv) <= 2:
        input("\nPress Enter to close...")


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("=" * 60)
        print("  TripoSR - 3D Reconstruction from a Single Image")
        print("=" * 60)
        print()
        print("  Usage: TripoSR.exe <image_path> [--output OUT] [--resolution N]")
        print()
        print("  You can also drag and drop an image onto TripoSR.exe")
        print()
        image_path = input("  Enter image path: ").strip().strip('"')
        if not image_path:
            print("  No image specified. Exiting.")
            input("\n  Press Enter to close...")
            sys.exit(1)
        sys.argv.append(image_path)
    try:
        main()
    except Exception as e:
        logger.error(f"Error: {e}")
        import traceback
        traceback.print_exc()
        input("\nPress Enter to close...")
        sys.exit(1)
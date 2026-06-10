"""Test TripoSR pipeline - minimal test"""
import sys, os
sys.path.insert(0, os.path.dirname(__file__))

# Use HF mirror since huggingface.co is blocked
os.environ["HF_ENDPOINT"] = "https://hf-mirror.com"

import torch
from PIL import Image
import numpy as np
import logging

logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(levelname)s - %(message)s")

print("=" * 60)
print("TripoSR Test")
print("=" * 60)

device = "cuda:0" if torch.cuda.is_available() else "cpu"
print(f"Using device: {device}")
print(f"PyTorch: {torch.__version__}")

# Create a test image (simple shape on gray background)
print("\n--- Creating test image ---")
img = np.ones((256, 256, 3), dtype=np.uint8) * 128  # gray background
for y in range(256):
    for x in range(256):
        cx, cy = 128, 128
        if (x - cx) ** 2 + (y - cy) ** 2 < 80 ** 2:
            img[y, x] = [200, 100, 50]
test_img = Image.fromarray(img)
print("Test image created")

# Load model
print("\n--- Loading model ---")
from tsr.system import TSR

model = TSR.from_pretrained(
    "F:\\上位机软件\\picture-3d\\TripoSR\\pretrained_models",
    config_name="config.yaml",
    weight_name="model.ckpt",
)
print("Model loaded")

model.to(device)
print(f"Model on {device}")

# Run inference
print("\n--- Running inference ---")
with torch.no_grad():
    scene_codes = model([test_img], device=device)
print(f"Scene codes: {len(scene_codes)}, shape: {scene_codes[0].shape}")

# Extract mesh
print("\n--- Extracting mesh ---")
meshes = model.extract_mesh(scene_codes, has_vertex_color=True, resolution=128)
print(f"Mesh: {len(meshes)} meshes")
print(f"  Vertices: {meshes[0].vertices.shape}")
print(f"  Faces: {meshes[0].faces.shape}")

# Export to obj
out_path = "F:\\上位机软件\\picture-3d\\TripoSR\\output_test\\test_mesh.obj"
os.makedirs(os.path.dirname(out_path), exist_ok=True)
meshes[0].export(out_path)
print(f"\n--- Exported to: {out_path} ---")

print("\n" + "=" * 60)
print("ALL TESTS PASSED!")
print("=" * 60)
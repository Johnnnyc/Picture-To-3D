"""CPU模式全流程测试 - 定位闪退点"""
import sys, os, time, traceback

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, BASE_DIR)
os.environ["HF_ENDPOINT"] = "https://hf-mirror.com"

LOG_FILE = os.path.join(BASE_DIR, "test_cpu_log.txt")

def log(msg):
    line = f"[{time.strftime('%H:%M:%S')}] {msg}"
    print(line, flush=True)
    with open(LOG_FILE, "a", encoding="utf-8") as f:
        f.write(line + "\n")

log("=== CPU 模式测试开始 ===")

MODEL_DIR = os.path.join(BASE_DIR, "pretrained_models")
TEST_IMAGE = os.path.join(BASE_DIR, "examples", "chair.png")

log(f"模型目录: {MODEL_DIR}")
log(f"测试图片: {TEST_IMAGE}")

# Step 1: import torch
log("Step 1: importing torch...")
try:
    import torch
    log(f"  torch imported OK, CUDA available: {torch.cuda.is_available()}")
except Exception as e:
    log(f"  FAIL: {e}")
    sys.exit(1)

# Step 2: import numpy, PIL
log("Step 2: importing numpy, PIL...")
try:
    import numpy as np
    from PIL import Image
    log("  numpy, PIL OK")
except Exception as e:
    log(f"  FAIL: {e}")
    sys.exit(1)

# Step 3: import rembg
log("Step 3: importing rembg...")
try:
    import rembg
    log("  rembg imported OK")
except Exception as e:
    log(f"  FAIL: {e}")
    sys.exit(1)

# Step 4: create rembg session (CPU only)
log("Step 4: creating rembg session (CPU)...")
try:
    rembg_session = rembg.new_session(providers=["CPUExecutionProvider"])
    log("  rembg session created OK")
except Exception as e:
    log(f"  FAIL: {e}")
    traceback.print_exc()
    sys.exit(1)

# Step 5: remove background
log("Step 5: removing background...")
try:
    from tsr.utils import remove_background, resize_foreground
    image = Image.open(TEST_IMAGE).convert("RGB")
    image = remove_background(image, rembg_session)
    image = resize_foreground(image, 0.85)
    img_arr = np.array(image).astype(np.float32) / 255.0
    if img_arr.shape[2] == 4:
        img_arr = img_arr[:, :, :3] * img_arr[:, :, 3:4] + (1 - img_arr[:, :, 3:4]) * 0.5
    image_pil = Image.fromarray((img_arr * 255.0).astype(np.uint8))
    log("  background removed OK")
except Exception as e:
    log(f"  FAIL: {e}")
    traceback.print_exc()
    sys.exit(1)

# Step 6: load model
log("Step 6: loading TripoSR model...")
try:
    from tsr.system import TSR
    model = TSR.from_pretrained(
        MODEL_DIR,
        config_name="config.yaml",
        weight_name="model.ckpt",
    )
    model.renderer.set_chunk_size(8192)
    model.to("cpu")
    log("  model loaded OK")
except Exception as e:
    log(f"  FAIL: {e}")
    traceback.print_exc()
    sys.exit(1)

# Step 7: inference
log("Step 7: running inference (CPU)...")
try:
    with torch.no_grad():
        scene_codes = model([image_pil], device="cpu")
    log("  inference OK")
except Exception as e:
    log(f"  FAIL: {e}")
    traceback.print_exc()
    sys.exit(1)

# Step 8: extract mesh (resolution 128)
log("Step 8: extracting mesh (res=128)...")
try:
    meshes = model.extract_mesh(scene_codes, has_vertex_color=True, resolution=128)
    log(f"  mesh OK: {len(meshes[0].vertices)} vertices, {len(meshes[0].faces)} faces")
except Exception as e:
    log(f"  FAIL: {e}")
    traceback.print_exc()
    sys.exit(1)

log("=== 全部通过! CPU模式正常运行 ===")
print("\n✓ 测试成功！问题出在 GUI 层面，不是模型本身。")
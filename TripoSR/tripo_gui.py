#!/usr/bin/env python3
"""
TripoSR - 图片转3D模型 桌面应用
PySide6 + OpenGL 3D预览
"""
import sys, os

if hasattr(sys, '_MEIPASS'):
    BASE_DIR = sys._MEIPASS
else:
    BASE_DIR = os.path.dirname(os.path.abspath(__file__))
STATIC_DIR = os.path.join(BASE_DIR, "static")
sys.path.insert(0, BASE_DIR)
os.environ["HF_ENDPOINT"] = "https://hf-mirror.com"
# os.environ["CUDA_VISIBLE_DEVICES"] = ""  # 测试：暂时不屏蔽 CUDA，看 OpenGL 是否恢复

import logging
import json
import time
from pathlib import Path

import numpy as np
import torch
from PIL import Image
import trimesh

from PySide6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QPushButton, QLabel, QSlider, QProgressBar, QFileDialog,
    QFrame, QSplitter, QMessageBox, QSizePolicy
)
from PySide6.QtCore import (
    Qt, QObject, QThread, Signal, QTimer, QPoint, QRect, QSize, Property
)
from PySide6.QtGui import (
    QPixmap, QFont, QColor, QPainter, QPen, QBrush, QSurfaceFormat,
    QDragEnterEvent, QDropEvent, QFontDatabase, QIcon, QImage
)
from PySide6.QtWebEngineWidgets import QWebEngineView

from PySide6.QtCore import QUrl

# Import TripoSR
from tsr.system import TSR
from tsr.utils import remove_background, resize_foreground

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("TripoSR-GUI")


def get_gpu_memory_gb():
    try:
        import subprocess
        result = subprocess.run(
            ["nvidia-smi", "--query-gpu=memory.total", "--format=csv,noheader,nounits"],
            capture_output=True, text=True, timeout=5
        )
        if result.returncode == 0:
            return float(result.stdout.strip()) / 1024.0
    except Exception:
        pass
    if torch.cuda.is_available():
        try:
            return torch.cuda.get_device_properties(0).total_mem / (1024**3)
        except Exception:
            pass
    return 0.0

# ===================== 主题常量 =====================
BG_DARK = "#0a0f1e"
BG_PANEL = "#111827"
BG_CARD = "#1a2236"
ACCENT = "#00e5ff"
ACCENT2 = "#7c4dff"
TEXT_PRIMARY = "#e0e6f0"
TEXT_SECONDARY = "#8899aa"
BORDER = "#1e2d45"
SUCCESS = "#00e676"
WARNING = "#ffab40"
FONT_FAMILY = "Microsoft YaHei"

STYLE_SHEET = f"""
QMainWindow {{
    background-color: {BG_DARK};
}}
QWidget {{
    font-family: "{FONT_FAMILY}";
    color: {TEXT_PRIMARY};
    font-size: 13px;
}}
QLabel {{
    color: {TEXT_PRIMARY};
    background: transparent;
}}
QPushButton {{
    background-color: {BG_CARD};
    color: {TEXT_PRIMARY};
    border: 1px solid {BORDER};
    border-radius: 8px;
    padding: 10px 20px;
    font-size: 14px;
    font-weight: bold;
}}
QPushButton:hover {{
    background-color: #243050;
    border-color: {ACCENT};
}}
QPushButton:pressed {{
    background-color: #1a2840;
}}
QPushButton#btnGenerate {{
    background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 {ACCENT}, stop:1 {ACCENT2});
    color: #000;
    border: none;
    font-size: 16px;
    padding: 14px 30px;
}}
QPushButton#btnGenerate:hover {{
    background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #33f0ff, stop:1 #a070ff);
}}
QPushButton#btnGenerate:disabled {{
    background: #333;
    color: #666;
}}
QSlider::groove:horizontal {{
    background: {BORDER};
    height: 6px;
    border-radius: 3px;
}}
QSlider::handle:horizontal {{
    background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 {ACCENT}, stop:1 {ACCENT2});
    width: 18px;
    margin: -6px 0;
    border-radius: 9px;
}}
QSlider::sub-page:horizontal {{
    background: {ACCENT};
    border-radius: 3px;
}}
QProgressBar {{
    background-color: {BG_CARD};
    border: 1px solid {BORDER};
    border-radius: 6px;
    text-align: center;
    color: {TEXT_PRIMARY};
    font-size: 12px;
    height: 22px;
}}
QProgressBar::chunk {{
    background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 {ACCENT}, stop:1 {ACCENT2});
    border-radius: 5px;
}}
QFrame#imageFrame {{
    background-color: {BG_CARD};
    border: 2px dashed {BORDER};
    border-radius: 12px;
}}
QFrame#imageFrame:hover {{
    border-color: {ACCENT};
}}
QFrame#viewerFrame {{
    background-color: {BG_PANEL};
    border: 1px solid {BORDER};
    border-radius: 12px;
}}
QSplitter::handle {{
    background-color: {BORDER};
    width: 2px;
}}
"""


# ===================== 3D 模型查看器（Three.js） =====================
class MeshViewer(QWidget):

    def __init__(self, parent=None):
        super().__init__(parent)
        self.mesh = None
        self.vertices = None
        self.faces = None
        self.colors = None
        self.wireframe = False
        self._html_ready = False

        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        self.web_view = QWebEngineView()
        layout.addWidget(self.web_view)
        self.web_view.loadFinished.connect(self._on_load_finished)

        placeholder = (
            '<html><body style="margin:0;background:#0f1826;color:#4a6a8a;'
            'display:flex;align-items:center;justify-content:center;'
            'height:100vh;font-family:sans-serif;font-size:14px">'
            '<div style="text-align:center">等待生成 3D 模型...</div></body></html>'
        )
        self.web_view.setHtml(placeholder)

    def load_mesh(self, mesh: trimesh.Trimesh):
        self.mesh = mesh
        vertices = np.array(mesh.vertices, dtype=np.float32)
        faces = np.array(mesh.faces, dtype=np.uint32).flatten()

        # Normalize vertices
        center = vertices.mean(axis=0)
        scale = np.max(np.abs(vertices - center)) or 1.0
        vertices = (vertices - center) / scale

        # Compute normals
        v0 = vertices[faces[::3]]
        v1 = vertices[faces[1::3]]
        v2 = vertices[faces[2::3]]
        normals_face = np.cross(v1 - v0, v2 - v1)
        normals_face = normals_face / (np.linalg.norm(normals_face, axis=1, keepdims=True) + 1e-10)
        normals = np.zeros_like(vertices)
        for i in range(0, len(faces), 3):
            for j in range(3):
                normals[faces[i + j]] += normals_face[i // 3]
        normals = normals / (np.linalg.norm(normals, axis=1, keepdims=True) + 1e-10)

        # Colors
        if hasattr(mesh.visual, 'vertex_colors') and mesh.visual.vertex_colors is not None:
            colors = np.array(mesh.visual.vertex_colors[:, :3], dtype=np.float32) / 255.0
        else:
            colors = np.full_like(vertices, [0.6, 0.7, 0.9])

        self.vertices = vertices
        self.normals = normals
        self.colors = colors
        self.faces = faces

        html = self._build_html()
        html_path = os.path.join(STATIC_DIR, "viewer.html")
        with open(html_path, "w", encoding="utf-8") as f:
            f.write(html)
        self._html_ready = False
        self.web_view.load(QUrl.fromLocalFile(html_path))

    def _build_html(self):
        verts_js = self._to_js_array(self.vertices)
        norms_js = self._to_js_array(self.normals)
        colors_js = self._to_js_array(self.colors)
        faces_js = self._to_js_array(self.faces)

        return f'''<!DOCTYPE html>
<html><head><meta charset="utf-8">
<style>body{{margin:0;overflow:hidden;background:#0f1826}}</style>
</head><body>
<script src="./three.min.js"></script>
<script src="./OrbitControls.js"></script>
<script>
const THREE = window.THREE;

const scene = new THREE.Scene();
scene.background = new THREE.Color(0x0f1826);

const camera = new THREE.PerspectiveCamera(45, 1, 0.01, 100);
camera.position.set(0, 0, 3.5);
camera.up.set(0, 1, 0);

const renderer = new THREE.WebGLRenderer({{antialias: true}});
renderer.setPixelRatio(window.devicePixelRatio);
renderer.setSize(window.innerWidth, window.innerHeight);
document.body.appendChild(renderer.domElement);

const controls = new OrbitControls(camera, renderer.domElement);
controls.target.set(0, 0, 0);
controls.enableDamping = true;
controls.dampingFactor = 0.08;

scene.add(new THREE.AmbientLight(0x404040));
const light = new THREE.DirectionalLight(0xffffff, 1.2);
light.position.set(4, 3, 6);
scene.add(light);

const v = new Float32Array({verts_js});
const n = new Float32Array({norms_js});
const c = new Float32Array({colors_js});
const idx = new Uint32Array({faces_js});

const geo = new THREE.BufferGeometry();
geo.setAttribute("position", new THREE.BufferAttribute(v, 3));
geo.setAttribute("normal", new THREE.BufferAttribute(n, 3));
geo.setAttribute("color", new THREE.BufferAttribute(c, 3));
geo.setIndex(new THREE.BufferAttribute(idx, 1));

const mat = new THREE.MeshPhongMaterial({{
    vertexColors: true,
    specular: 0x333333,
    shininess: 40,
    side: THREE.FrontSide
}});
mat.wireframe = {str(self.wireframe).lower()};

const m = new THREE.Mesh(geo, mat);
scene.add(m);

function animate() {{
    requestAnimationFrame(animate);
    controls.update();
    renderer.render(scene, camera);
}}
animate();

window.addEventListener("resize", () => {{
    camera.aspect = window.innerWidth / window.innerHeight;
    camera.updateProjectionMatrix();
    renderer.setSize(window.innerWidth, window.innerHeight);
}});

window.resetView = () => {{
    camera.position.set(0, 0, 3.5);
    controls.target.set(0, 0, 0);
    controls.update();
}};
window.toggleWireframe = () => {{
    mat.wireframe = !mat.wireframe;
}};
</script></body></html>'''

    def _to_js_array(self, arr):
        arr = np.asarray(arr, dtype=np.float32).reshape(-1).tolist()
        chunk_size = 10000
        if len(arr) <= chunk_size:
            return json.dumps(arr)
        parts = []
        for i in range(0, len(arr), chunk_size):
            parts.append(json.dumps(arr[i:i+chunk_size]))
        return "[" + ",\n".join(p[1:-1] for p in parts) + "]"

    def reset_view(self):
        if self._html_ready:
            self.web_view.page().runJavaScript("resetView()")

    def toggle_wireframe(self):
        self.wireframe = not self.wireframe
        if self._html_ready:
            self.web_view.page().runJavaScript("toggleWireframe()")

    def _on_load_finished(self, ok):
        self._html_ready = ok


# ===================== 推理线程 =====================
class InferenceThread(QThread):
    progress = Signal(str, int)
    finished = Signal(object)
    error = Signal(str)

    def __init__(self, image_path, model_dir, resolution, device):
        super().__init__()
        self.image_path = image_path
        self.model_dir = model_dir
        self.resolution = resolution
        self.device = device

    def run(self):
        _log_path = os.path.join(BASE_DIR, "gui_trace.log")
        def _trace(msg):
            line = f"[{time.strftime('%H:%M:%S')}] {msg}"
            try:
                with open(_log_path, "a", encoding="utf-8") as f:
                    f.write(line + "\n")
            except:
                pass
        try:
            _trace("run() started")
            self.progress.emit("正在加载模型...", 10)
            _trace("loading model...")
            model = TSR.from_pretrained(
                self.model_dir,
                config_name="config.yaml",
                weight_name="model.ckpt",
            )
            model.renderer.set_chunk_size(8192)
            _trace(f"model.to({self.device})...")
            model.to(self.device)
            _trace("model loaded OK")

            self.progress.emit("正在处理图片...", 30)
            _trace("importing rembg...")
            import rembg
            if self.device == "cpu":
                _trace("creating rembg session (CPU)...")
                rembg_session = rembg.new_session(providers=["CPUExecutionProvider"])
            else:
                _trace("creating rembg session (GPU)...")
                rembg_session = rembg.new_session()
            _trace("rembg session OK, opening image...")
            image = Image.open(self.image_path).convert("RGB")
            image = remove_background(image, rembg_session)
            image = resize_foreground(image, 0.85)
            img_arr = np.array(image).astype(np.float32) / 255.0
            if img_arr.shape[2] == 4:
                img_arr = img_arr[:, :, :3] * img_arr[:, :, 3:4] + (1 - img_arr[:, :, 3:4]) * 0.5
            image = Image.fromarray((img_arr * 255.0).astype(np.uint8))
            _trace("image processed OK")

            self.progress.emit("正在推理生成...", 50)
            _trace("running inference...")
            with torch.no_grad():
                scene_codes = model([image], device=self.device)
            _trace("inference OK")

            self.progress.emit("正在提取模型网格...", 80)
            _trace(f"extracting mesh res={self.resolution}...")
            meshes = model.extract_mesh(scene_codes, has_vertex_color=True, resolution=self.resolution)
            _trace(f"mesh OK: {len(meshes[0].vertices)}v {len(meshes[0].faces)}f")

            _trace("emitting finished...")
            self.progress.emit("完成！", 100)
            self.finished.emit(meshes[0])
            _trace("run() done!")

        except Exception as e:
            import traceback
            tb = traceback.format_exc()
            _trace(f"EXCEPTION: {e}\n{tb}")
            self.error.emit(f"{str(e)}\n{tb}")


# ===================== 可拖放图片框 =====================
class DropImageFrame(QFrame):
    clicked = Signal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("imageFrame")
        self.setAcceptDrops(True)
        self.setMinimumSize(280, 280)
        self.setMaximumHeight(320)
        self.image_path = None
        self.pixmap = None
        self._empty_text = "拖放图片到此处\n或点击选择图片"
        self.setCursor(Qt.CursorShape.PointingHandCursor)

    def set_image(self, path):
        self.image_path = path
        self.pixmap = QPixmap(path)
        self.update()

    def has_image(self):
        return self.image_path is not None

    def mousePressEvent(self, event):
        if event.button() == Qt.LeftButton:
            self.clicked.emit()

    def dragEnterEvent(self, event: QDragEnterEvent):
        if event.mimeData().hasUrls():
            for url in event.mimeData().urls():
                p = url.toLocalFile().lower()
                if p.endswith(('.png', '.jpg', '.jpeg', '.bmp', '.webp', '.tiff')):
                    event.acceptProposedAction()
                    return

    def dropEvent(self, event: QDropEvent):
        for url in event.mimeData().urls():
            path = url.toLocalFile()
            if os.path.isfile(path):
                self.image_path = path
                self.pixmap = QPixmap(path)
                self.update()
                self.clicked.emit()
                break

    def paintEvent(self, event):
        super().paintEvent(event)
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        r = self.rect().adjusted(4, 4, -4, -4)

        if self.pixmap and not self.pixmap.isNull():
            pm = self.pixmap.scaled(r.size(), Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation)
            x = r.center().x() - pm.width() // 2
            y = r.center().y() - pm.height() // 2
            painter.setPen(QPen(QColor(BORDER), 2))
            painter.setBrush(Qt.BrushStyle.NoBrush)
            painter.drawRoundedRect(x - 2, y - 2, pm.width() + 4, pm.height() + 4, 8, 8)
            painter.drawPixmap(x, y, pm)
        else:
            painter.setPen(QColor(TEXT_SECONDARY))
            font = QFont(FONT_FAMILY, 13)
            painter.setFont(font)
            painter.drawText(r, Qt.AlignmentFlag.AlignCenter, self._empty_text)

        painter.end()


# ===================== 主窗口 =====================
class TripoSRWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("TripoSR - 图片转3D模型")
        self.setMinimumSize(1200, 750)
        self.resize(1400, 850)

        # Model
        self.model = None
        self.current_mesh = None
        self.inference_thread = None

        # Model dir
        self.model_dir = self._find_model_dir()

        self._setup_ui()
        self._apply_style()

    def _find_model_dir(self):
        exe_dir = os.path.dirname(sys.argv[0])
        candidates = [
            os.path.join(BASE_DIR, "pretrained_models"),
            os.path.join(exe_dir, "pretrained_models"),
            os.path.join(exe_dir, "..", "pretrained_models"),
            os.path.join(os.getcwd(), "pretrained_models"),
            os.path.join(os.getcwd(), "..", "pretrained_models"),
        ]
        for d in candidates:
            d = os.path.normpath(d)
            if os.path.isdir(d) and os.path.exists(os.path.join(d, "model.ckpt")):
                return d
        return None

    def _setup_ui(self):
        central = QWidget()
        self.setCentralWidget(central)
        main_layout = QHBoxLayout(central)
        main_layout.setContentsMargins(12, 12, 12, 12)
        main_layout.setSpacing(0)

        splitter = QSplitter(Qt.Orientation.Horizontal)
        splitter.setHandleWidth(2)

        # ===== 左侧面板 =====
        left_panel = QWidget()
        left_panel.setFixedWidth(360)
        left_panel.setStyleSheet(f"background-color: {BG_PANEL}; border-radius: 12px;")
        left_layout = QVBoxLayout(left_panel)
        left_layout.setContentsMargins(20, 20, 20, 20)
        left_layout.setSpacing(14)

        # 标题
        title = QLabel("⚡ TripoSR")
        title.setStyleSheet(f"font-size: 26px; font-weight: bold; color: {ACCENT}; padding: 0;")
        left_layout.addWidget(title)

        subtitle = QLabel("单张图片 → 3D模型")
        subtitle.setStyleSheet(f"font-size: 13px; color: {TEXT_SECONDARY}; padding: 0;")
        left_layout.addWidget(subtitle)

        line = QFrame()
        line.setFrameShape(QFrame.Shape.HLine)
        line.setStyleSheet(f"background-color: {BORDER}; max-height: 1px;")
        left_layout.addWidget(line)

        # 图片区域
        self.image_frame = DropImageFrame()
        self.image_frame.clicked.connect(self._select_image)
        left_layout.addWidget(self.image_frame)

        # 选择图片按钮
        self.btn_select = QPushButton("📁 选择图片")
        self.btn_select.clicked.connect(self._select_image)
        left_layout.addWidget(self.btn_select)

        # 分辨率
        res_label = QLabel("模型精度")
        res_label.setStyleSheet(f"font-size: 13px; color: {TEXT_SECONDARY};")
        left_layout.addWidget(res_label)

        res_row = QHBoxLayout()
        self.res_slider = QSlider(Qt.Orientation.Horizontal)
        self.res_slider.setRange(64, 384)
        self.res_slider.setValue(256)
        self.res_slider.setTickInterval(32)
        res_row.addWidget(self.res_slider)

        self.res_value = QLabel("256")
        self.res_value.setFixedWidth(40)
        self.res_value.setStyleSheet(f"color: {ACCENT}; font-weight: bold; font-size: 15px;")
        res_row.addWidget(self.res_value)

        self.res_slider.valueChanged.connect(lambda v: self.res_value.setText(str(v)))
        left_layout.addLayout(res_row)

        # 进度条
        self.progress_bar = QProgressBar()
        self.progress_bar.setValue(0)
        self.progress_bar.setVisible(False)
        left_layout.addWidget(self.progress_bar)

        self.status_label = QLabel("就绪")
        self.status_label.setStyleSheet(f"color: {TEXT_SECONDARY}; font-size: 12px;")
        left_layout.addWidget(self.status_label)

        left_layout.addStretch()

        # 生成按钮
        self.btn_generate = QPushButton("🚀 开始生成")
        self.btn_generate.setObjectName("btnGenerate")
        self.btn_generate.setEnabled(False)
        self.btn_generate.clicked.connect(self._start_generation)
        left_layout.addWidget(self.btn_generate)

        # 保存按钮
        self.btn_save = QPushButton("💾 保存模型")
        self.btn_save.setEnabled(False)
        self.btn_save.clicked.connect(self._save_mesh)
        left_layout.addWidget(self.btn_save)

        # ===== 右侧面板 =====
        right_panel = QWidget()
        right_panel.setStyleSheet(f"background-color: {BG_PANEL}; border-radius: 12px;")
        right_layout = QVBoxLayout(right_panel)
        right_layout.setContentsMargins(0, 0, 0, 0)

        # 工具栏
        toolbar = QHBoxLayout()
        toolbar.setContentsMargins(16, 10, 16, 6)

        viewer_title = QLabel("🔮 3D 预览")
        viewer_title.setStyleSheet(f"font-size: 15px; font-weight: bold; color: {TEXT_PRIMARY};")
        toolbar.addWidget(viewer_title)
        toolbar.addStretch()

        self.btn_wireframe = QPushButton("线框")
        self.btn_wireframe.setFixedWidth(70)
        self.btn_wireframe.clicked.connect(self._toggle_wireframe)
        toolbar.addWidget(self.btn_wireframe)

        self.btn_reset_view = QPushButton("重置视角")
        self.btn_reset_view.setFixedWidth(90)
        self.btn_reset_view.clicked.connect(self._reset_view)
        toolbar.addWidget(self.btn_reset_view)

        self.btn_load_3d = QPushButton("📁 加载3D文件")
        self.btn_load_3d.setFixedWidth(120)
        self.btn_load_3d.clicked.connect(self._load_3d_file)
        toolbar.addWidget(self.btn_load_3d)

        right_layout.addLayout(toolbar)

        # OpenGL 查看器
        viewer_frame = QFrame()
        viewer_frame.setObjectName("viewerFrame")
        viewer_layout = QVBoxLayout(viewer_frame)
        viewer_layout.setContentsMargins(8, 8, 8, 8)

        self.viewer = MeshViewer()
        viewer_layout.addWidget(self.viewer)

        # 底部提示
        hint = QLabel("🖱 左键旋转 | 右键平移 | 滚轮缩放")
        hint.setStyleSheet(f"color: {TEXT_SECONDARY}; font-size: 11px; padding: 4px 12px;")
        hint.setAlignment(Qt.AlignmentFlag.AlignCenter)
        viewer_layout.addWidget(hint)

        right_layout.addWidget(viewer_frame)

        splitter.addWidget(left_panel)
        splitter.addWidget(right_panel)
        splitter.setSizes([360, 1040])
        main_layout.addWidget(splitter)

    def _apply_style(self):
        self.setStyleSheet(STYLE_SHEET)

    def _select_image(self):
        path, _ = QFileDialog.getOpenFileName(
            self, "选择图片", "",
            "图片文件 (*.png *.jpg *.jpeg *.bmp *.webp *.tiff);;所有文件 (*)"
        )
        if path:
            self.image_frame.set_image(path)
            self.btn_generate.setEnabled(True)
            self.status_label.setText(f"已选择: {os.path.basename(path)}")

    def _start_generation(self):
        if not self.image_frame.has_image():
            return
        if self.model_dir is None:
            QMessageBox.critical(self, "错误", "未找到模型文件！\n请将 pretrained_models 文件夹放在程序同级目录。")
            return

        self.btn_generate.setEnabled(False)
        self.btn_select.setEnabled(False)
        self.btn_save.setEnabled(False)
        self.progress_bar.setVisible(True)
        self.progress_bar.setValue(0)

        resolution = self.res_slider.value()

        gpu_gb = get_gpu_memory_gb()
        if gpu_gb > 0 and gpu_gb < 5.0:
            reply = QMessageBox.question(
                self, "显存不足",
                f"检测到 GPU 显存仅 {gpu_gb:.1f}GB（建议 >= 6GB）。\n\n"
                "「是」= 使用 CPU 模式（较慢但稳定）\n"
                "「否」= 强制 GPU 模式（可能闪退）",
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
                QMessageBox.StandardButton.Yes
            )
            if reply == QMessageBox.StandardButton.Yes:
                device = "cpu"
                self.status_label.setText("⚠️ 显存不足，已切换 CPU 模式")
            else:
                device = "cuda:0" if torch.cuda.is_available() else "cpu"
                self.status_label.setText("⚠️ 已强制 GPU 模式，注意稳定性")
        elif torch.cuda.is_available():
            device = "cuda:0"
        else:
            device = "cpu"

        self.inference_thread = InferenceThread(
            self.image_frame.image_path, self.model_dir, resolution, device
        )
        self.inference_thread.progress.connect(self._on_progress)
        self.inference_thread.finished.connect(self._on_finished)
        self.inference_thread.error.connect(self._on_error)
        self.inference_thread.start()

    def _on_progress(self, msg, pct):
        self.status_label.setText(msg)
        self.progress_bar.setValue(pct)

    def _on_finished(self, mesh):
        self.current_mesh = mesh
        self.viewer.load_mesh(mesh)
        v = len(mesh.vertices)
        f = len(mesh.faces)
        self.status_label.setText(f"✅ 生成完成！顶点: {v:,}  面数: {f:,}")
        self.progress_bar.setValue(100)
        self.btn_generate.setEnabled(True)
        self.btn_select.setEnabled(True)
        self.btn_save.setEnabled(True)

    def _on_error(self, err_msg):
        self.status_label.setText("❌ 生成失败")
        self.progress_bar.setValue(0)
        self.progress_bar.setVisible(False)
        self.btn_generate.setEnabled(True)
        self.btn_select.setEnabled(True)
        QMessageBox.critical(self, "生成失败", err_msg[:500])

    def _save_mesh(self):
        if self.current_mesh is None:
            return
        path, _ = QFileDialog.getSaveFileName(
            self, "保存模型", "model.obj",
            "OBJ 文件 (*.obj);;GLB 文件 (*.glb);;所有文件 (*)"
        )
        if path:
            self.current_mesh.export(path)
            sz = os.path.getsize(path) / 1024
            self.status_label.setText(f"💾 已保存: {os.path.basename(path)} ({sz:.0f} KB)")

    def _toggle_wireframe(self):
        self.viewer.toggle_wireframe()
        self.btn_wireframe.setText("实体" if self.viewer.wireframe else "线框")

    def _reset_view(self):
        self.viewer.reset_view()

    def _load_3d_file(self):
        path, _ = QFileDialog.getOpenFileName(
            self, "加载 3D 文件", "",
            "3D 文件 (*.obj *.stl *.gltf *.glb *.ply *.off *.3ds *.dae);;所有文件 (*)"
        )
        if not path:
            return
        try:
            mesh = trimesh.load(path, force='mesh')
            if isinstance(mesh, trimesh.Scene):
                combined = trimesh.Trimesh()
                for g in mesh.geometry.values():
                    if isinstance(g, trimesh.Trimesh):
                        combined = trimesh.util.concatenate([combined, g]) if len(combined.vertices) > 0 else g
                mesh = combined
            if not isinstance(mesh, trimesh.Trimesh) or len(mesh.vertices) == 0:
                self.status_label.setText("❌ 无法读取有效网格数据")
                return
            self.viewer.load_mesh(mesh)
            self._reset_view()
            fn = os.path.basename(path)
            v = len(mesh.vertices)
            f = len(mesh.faces)
            self.status_label.setText(f"📁 已加载: {fn}  顶点:{v} 面:{f}")
        except Exception as e:
            self.status_label.setText(f"❌ 加载失败: {str(e)[:60]}")


# ===================== 入口 =====================
def main():
    fmt = QSurfaceFormat()
    fmt.setVersion(3, 3)
    fmt.setProfile(QSurfaceFormat.OpenGLContextProfile.CoreProfile)
    fmt.setSamples(4)
    fmt.setDepthBufferSize(24)
    QSurfaceFormat.setDefaultFormat(fmt)

    app = QApplication(sys.argv)
    app.setStyle("Fusion")

    window = TripoSRWindow()
    window.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
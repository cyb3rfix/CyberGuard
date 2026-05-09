"""Login screen — face recognition entry point."""

from __future__ import annotations

from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QImage, QPixmap
from PySide6.QtWidgets import (
    QFrame,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPushButton,
    QSizePolicy,
    QVBoxLayout,
    QWidget,
)


class LoginScreen(QWidget):
    """Displays a camera preview and awaits a successful face match.

    Signals:
        login_success(name): Emitted when a registered face is recognised.
        show_register:       Emitted when the user clicks "Register".
    """

    login_success = Signal(str)
    show_register = Signal()

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self._setup_ui()

    def _setup_ui(self) -> None:
        root = QVBoxLayout(self)
        root.setAlignment(Qt.AlignmentFlag.AlignCenter)
        root.setSpacing(16)
        root.setContentsMargins(40, 40, 40, 40)

        # Title
        title = QLabel("CyberGuard")
        title.setObjectName("lblTitle")
        title.setAlignment(Qt.AlignmentFlag.AlignCenter)

        subtitle = QLabel("تسجيل الدخول بالوجه  |  Face Login")
        subtitle.setObjectName("lblSubtitle")
        subtitle.setAlignment(Qt.AlignmentFlag.AlignCenter)

        # Camera preview
        self._camera_label = QLabel()
        self._camera_label.setObjectName("cameraPreview")
        self._camera_label.setFixedSize(480, 360)
        self._camera_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._camera_label.setText("📷  جارٍ تشغيل الكاميرا…")
        self._camera_label.setScaledContents(False)

        # Status label
        self._status_label = QLabel("انظر إلى الكاميرا للتعرّف عليك")
        self._status_label.setObjectName("lblStatus")
        self._status_label.setAlignment(Qt.AlignmentFlag.AlignCenter)

        # ── Skip section (no-camera fallback) ──────────────────────────
        sep = QFrame()
        sep.setFrameShape(QFrame.Shape.HLine)
        sep.setStyleSheet("color: #1e2d45;")

        skip_label = QLabel("أو أدخل اسمك للدخول مباشرة  |  Or enter your name to skip")
        skip_label.setObjectName("lblStatus")
        skip_label.setAlignment(Qt.AlignmentFlag.AlignCenter)

        self._name_input = QLineEdit()
        self._name_input.setPlaceholderText("اسمك  /  Your name")
        self._name_input.setFixedWidth(280)
        self._name_input.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._name_input.returnPressed.connect(self._on_skip_login)

        self._btn_skip = QPushButton("دخول مباشر  ▶")
        self._btn_skip.setFixedWidth(160)
        self._btn_skip.clicked.connect(self._on_skip_login)

        skip_row = QHBoxLayout()
        skip_row.setAlignment(Qt.AlignmentFlag.AlignCenter)
        skip_row.setSpacing(10)
        skip_row.addWidget(self._name_input)
        skip_row.addWidget(self._btn_skip)

        # ── Bottom button row ───────────────────────────────────────────
        btn_row = QHBoxLayout()
        btn_row.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._btn_register = QPushButton("تسجيل وجه جديد  |  Register New Face")
        self._btn_register.setObjectName("btnSecondary")
        self._btn_register.setFixedWidth(280)
        self._btn_register.clicked.connect(self.show_register)
        btn_row.addWidget(self._btn_register)

        root.addWidget(title)
        root.addWidget(subtitle)
        root.addSpacing(10)
        root.addWidget(self._camera_label, alignment=Qt.AlignmentFlag.AlignCenter)
        root.addWidget(self._status_label)
        root.addSpacing(6)
        root.addWidget(sep)
        root.addWidget(skip_label)
        root.addLayout(skip_row)
        root.addSpacing(4)
        root.addLayout(btn_row)

    # ------------------------------------------------------------------ #
    # Public API (called by the face-recognition worker)
    # ------------------------------------------------------------------ #

    def update_frame(self, bgr_frame) -> None:
        """Push a new camera frame (numpy BGR array) into the preview."""
        try:
            import numpy as np

            rgb = bgr_frame[:, :, ::-1].copy()
            h, w, ch = rgb.shape
            img = QImage(rgb.data, w, h, ch * w, QImage.Format.Format_RGB888)
            pix = QPixmap.fromImage(img).scaled(
                self._camera_label.size(),
                Qt.AspectRatioMode.KeepAspectRatio,
                Qt.TransformationMode.SmoothTransformation,
            )
            self._camera_label.setPixmap(pix)
        except Exception:
            pass

    def set_status(self, text: str, ok: bool | None = None) -> None:
        """Update the status label. ok=True → green, ok=False → red."""
        self._status_label.setText(text)
        if ok is True:
            self._status_label.setObjectName("lblStatusOk")
        elif ok is False:
            self._status_label.setObjectName("lblStatusErr")
        else:
            self._status_label.setObjectName("lblStatus")
        self._status_label.style().unpolish(self._status_label)
        self._status_label.style().polish(self._status_label)

    def on_face_recognised(self, name: str) -> None:
        """Called by the worker when a face is matched."""
        self.set_status(f"مرحباً، {name}! 👋", ok=True)
        self.login_success.emit(name)

    def _on_skip_login(self) -> None:
        name = self._name_input.text().strip() or "مستخدم"
        self.set_status(f"مرحباً، {name}! 👋", ok=True)
        self.login_success.emit(name)

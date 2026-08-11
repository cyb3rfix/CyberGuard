"""Register screen — capture 5 face photos and save a new user."""

from __future__ import annotations

from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QImage, QPixmap
from PySide6.QtWidgets import (
    QFrame,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QProgressBar,
    QPushButton,
    QScrollArea,
    QVBoxLayout,
    QWidget,
)

from ui.widgets.on_screen_keyboard import OnScreenKeyboard

_CAPTURE_TOTAL = 5


class RegisterScreen(QWidget):
    """Guides the user through capturing 5 face photos.

    Signals:
        registration_complete(name): Emitted after all 5 captures succeed.
        back_to_login:               Emitted when the Back button is pressed.
        capture_requested:           Emitted when the Capture button is clicked.
    """

    registration_complete = Signal(str)
    back_to_login = Signal()
    capture_requested = Signal()

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self._capture_count = 0
        self._setup_ui()

    def _setup_ui(self) -> None:
        # Outer layout: scrollable content on top, on-screen keyboard docked
        # at the bottom (so keyboard never covers the name input on 800×480).
        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.setSpacing(0)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.Shape.NoFrame)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        outer.addWidget(scroll, stretch=1)

        content = QWidget()
        scroll.setWidget(content)

        root = QVBoxLayout(content)
        root.setAlignment(Qt.AlignmentFlag.AlignCenter)
        root.setSpacing(14)
        root.setContentsMargins(40, 30, 40, 30)

        # Title
        title = QLabel("تسجيل وجه جديد  |  Register New Face")
        title.setObjectName("lblTitle")
        title.setAlignment(Qt.AlignmentFlag.AlignCenter)

        # Camera preview
        self._camera_label = QLabel()
        self._camera_label.setObjectName("cameraPreview")
        self._camera_label.setFixedSize(480, 340)
        self._camera_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._camera_label.setText("📷  جارٍ تشغيل الكاميرا…")

        # Name input
        self._name_input = QLineEdit()
        self._name_input.setPlaceholderText("أدخل اسمك  /  Enter your name")
        self._name_input.setFixedWidth(360)
        self._name_input.setAlignment(Qt.AlignmentFlag.AlignCenter)

        # Progress bar
        self._progress = QProgressBar()
        self._progress.setRange(0, _CAPTURE_TOTAL)
        self._progress.setValue(0)
        self._progress.setFixedWidth(360)
        self._progress.setFormat(f"0 / {_CAPTURE_TOTAL}  صور")

        # Status label
        self._status_label = QLabel("أدخل اسمك ثم اضغط 'التقاط'")
        self._status_label.setObjectName("lblStatus")
        self._status_label.setAlignment(Qt.AlignmentFlag.AlignCenter)

        # Buttons
        btn_row = QHBoxLayout()
        btn_row.setAlignment(Qt.AlignmentFlag.AlignCenter)
        btn_row.setSpacing(16)

        self._btn_back = QPushButton("↩ رجوع")
        self._btn_back.setObjectName("btnSecondary")
        self._btn_back.setFixedWidth(120)
        self._btn_back.clicked.connect(self._on_back)

        self._btn_capture = QPushButton(f"التقاط  (0 / {_CAPTURE_TOTAL})")
        self._btn_capture.setFixedWidth(200)
        self._btn_capture.clicked.connect(self._on_capture_clicked)

        btn_row.addWidget(self._btn_back)
        btn_row.addWidget(self._btn_capture)

        root.addWidget(title)
        root.addWidget(self._camera_label, alignment=Qt.AlignmentFlag.AlignCenter)
        root.addWidget(self._name_input, alignment=Qt.AlignmentFlag.AlignCenter)
        root.addWidget(self._progress, alignment=Qt.AlignmentFlag.AlignCenter)
        root.addWidget(self._status_label)
        root.addLayout(btn_row)

        # ── On-screen keyboard ─────────────────────────────────────────
        self._osk = OnScreenKeyboard(self)
        self._osk.attach(self._name_input)
        outer.addWidget(self._osk)

    # ------------------------------------------------------------------ #
    # Internal slots
    # ------------------------------------------------------------------ #

    def _on_back(self) -> None:
        self.reset()
        self.back_to_login.emit()

    def _on_capture_clicked(self) -> None:
        if not self._name_input.text().strip():
            self.set_status("⚠  أدخل اسمك أولاً", ok=False)
            return
        self.capture_requested.emit()

    # ------------------------------------------------------------------ #
    # Public API (called by the face-registration worker)
    # ------------------------------------------------------------------ #

    def update_frame(self, bgr_frame) -> None:
        """Push a new camera frame (numpy BGR array) into the preview."""
        try:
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

    def on_capture_success(self) -> None:
        """Called by the worker after each successful capture."""
        self._capture_count += 1
        self._progress.setValue(self._capture_count)
        self._progress.setFormat(f"{self._capture_count} / {_CAPTURE_TOTAL}  صور")
        self._btn_capture.setText(f"التقاط  ({self._capture_count} / {_CAPTURE_TOTAL})")

        if self._capture_count >= _CAPTURE_TOTAL:
            name = self._name_input.text().strip()
            self.set_status(f"✅  تم تسجيل وجه {name} بنجاح!", ok=True)
            self._btn_capture.setEnabled(False)
            self.registration_complete.emit(name)
        else:
            remaining = _CAPTURE_TOTAL - self._capture_count
            self.set_status(f"✓  صورة {self._capture_count}/{_CAPTURE_TOTAL} — {remaining} متبقية")

    def on_capture_failed(self, reason: str = "") -> None:
        """Called when no face was detected during capture."""
        self.set_status(f"⚠  لم يُكشف وجه. {reason}", ok=False)

    def set_status(self, text: str, ok: bool | None = None) -> None:
        self._status_label.setText(text)
        name = "lblStatusOk" if ok is True else ("lblStatusErr" if ok is False else "lblStatus")
        self._status_label.setObjectName(name)
        self._status_label.style().unpolish(self._status_label)
        self._status_label.style().polish(self._status_label)

    @property
    def user_name(self) -> str:
        return self._name_input.text().strip()

    def reset(self) -> None:
        """Reset capture counter and UI for a new registration."""
        self._capture_count = 0
        self._progress.setValue(0)
        self._progress.setFormat(f"0 / {_CAPTURE_TOTAL}  صور")
        self._btn_capture.setText(f"التقاط  (0 / {_CAPTURE_TOTAL})")
        self._btn_capture.setEnabled(True)
        self._name_input.clear()
        self._status_label.setText("أدخل اسمك ثم اضغط 'التقاط'")
        self._status_label.setObjectName("lblStatus")
        self._camera_label.clear()
        self._camera_label.setText("📷  جارٍ تشغيل الكاميرا…")

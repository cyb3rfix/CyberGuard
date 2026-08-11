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
    QScrollArea,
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
        # Sized for the 800×480 RPi target. All elements share FORM_WIDTH
        # so the camera and form inputs align on the same vertical axis;
        # the outer QScrollArea guarantees no widget can be pushed on top
        # of the camera if the window is ever smaller than the content.
        FORM_WIDTH = 360
        CAMERA_HEIGHT = 220
        SKIP_BTN_WIDTH = 130
        NAME_INPUT_WIDTH = FORM_WIDTH - SKIP_BTN_WIDTH - 8  # gap = 8

        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.setSpacing(0)

        scroll = QScrollArea()
        scroll.setObjectName("loginScroll")
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.Shape.NoFrame)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        outer.addWidget(scroll, stretch=1)
        self._scroll_area = scroll

        content = QWidget()
        scroll.setWidget(content)

        root = QVBoxLayout(content)
        root.setAlignment(Qt.AlignmentFlag.AlignHCenter | Qt.AlignmentFlag.AlignTop)
        root.setSpacing(6)
        root.setContentsMargins(20, 10, 20, 10)

        # Title
        title = QLabel("CyberGuard")
        title.setObjectName("lblTitle")
        title.setAlignment(Qt.AlignmentFlag.AlignCenter)

        subtitle = QLabel("تسجيل الدخول بالوجه  |  Face Login")
        subtitle.setObjectName("lblSubtitle")
        subtitle.setAlignment(Qt.AlignmentFlag.AlignCenter)

        # ── Card container groups face-login preview with the form ──────
        card = QFrame()
        card.setObjectName("loginCard")
        card.setSizePolicy(QSizePolicy.Policy.Fixed, QSizePolicy.Policy.Fixed)
        card_layout = QVBoxLayout(card)
        card_layout.setContentsMargins(14, 14, 14, 14)
        card_layout.setSpacing(8)
        card_layout.setAlignment(Qt.AlignmentFlag.AlignHCenter)

        # Camera preview — its own dedicated region at the top of the card.
        # Fixed size so the pixmap never overflows into the form area below.
        self._camera_label = QLabel()
        self._camera_label.setObjectName("cameraPreview")
        self._camera_label.setFixedSize(FORM_WIDTH, CAMERA_HEIGHT)
        self._camera_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._camera_label.setText("📷  جارٍ تشغيل الكاميرا…")
        self._camera_label.setScaledContents(False)

        # Status label — placed BELOW the camera in its own row, not overlaid.
        self._status_label = QLabel("انظر إلى الكاميرا للتعرّف عليك")
        self._status_label.setObjectName("lblStatus")
        self._status_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._status_label.setFixedWidth(FORM_WIDTH)
        self._status_label.setWordWrap(True)

        # Divider between face-login and skip section — softer than HLine
        divider = QLabel("──────  أو  /  OR  ──────")
        divider.setObjectName("lblDivider")
        divider.setAlignment(Qt.AlignmentFlag.AlignCenter)
        divider.setFixedWidth(FORM_WIDTH)

        # ── Skip section (no-camera fallback) ──────────────────────────
        self._name_input = QLineEdit()
        self._name_input.setPlaceholderText("اسمك  /  Your name")
        self._name_input.setFixedWidth(NAME_INPUT_WIDTH)
        self._name_input.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._name_input.returnPressed.connect(self._on_skip_login)

        self._btn_skip = QPushButton("دخول  ▶")
        self._btn_skip.setFixedWidth(SKIP_BTN_WIDTH)
        self._btn_skip.clicked.connect(self._on_skip_login)

        skip_row_widget = QWidget()
        skip_row_widget.setFixedWidth(FORM_WIDTH)
        skip_row = QHBoxLayout(skip_row_widget)
        skip_row.setContentsMargins(0, 0, 0, 0)
        skip_row.setSpacing(8)
        skip_row.addWidget(self._name_input)
        skip_row.addWidget(self._btn_skip)

        # Register button — full form width for consistency
        self._btn_register = QPushButton("تسجيل وجه جديد  |  Register New Face")
        self._btn_register.setObjectName("btnSecondary")
        self._btn_register.setFixedWidth(FORM_WIDTH)
        self._btn_register.clicked.connect(self.show_register)

        card_layout.addWidget(self._camera_label, alignment=Qt.AlignmentFlag.AlignHCenter)
        card_layout.addWidget(self._status_label, alignment=Qt.AlignmentFlag.AlignHCenter)
        card_layout.addWidget(divider, alignment=Qt.AlignmentFlag.AlignHCenter)
        card_layout.addWidget(skip_row_widget, alignment=Qt.AlignmentFlag.AlignHCenter)
        card_layout.addWidget(self._btn_register, alignment=Qt.AlignmentFlag.AlignHCenter)

        # Lock the card's width so it never shrinks the form under the camera.
        card.setFixedWidth(FORM_WIDTH + 28)  # + card margins (14 × 2)

        root.addWidget(title, alignment=Qt.AlignmentFlag.AlignHCenter)
        root.addWidget(subtitle, alignment=Qt.AlignmentFlag.AlignHCenter)
        root.addSpacing(2)
        root.addWidget(card, alignment=Qt.AlignmentFlag.AlignHCenter)

        # ── On-screen keyboard ─────────────────────────────────────────
        # Docked at the bottom of the screen (outside the ScrollArea so
        # it's not affected by content scrolling). Auto-shows when the
        # name input gets focus; the ScrollArea scrolls to keep the
        # input visible above the keyboard.
        from ui.widgets.on_screen_keyboard import OnScreenKeyboard
        self._osk = OnScreenKeyboard(self)
        self._osk.attach(self._name_input)
        outer.addWidget(self._osk)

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

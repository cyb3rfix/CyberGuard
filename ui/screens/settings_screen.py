"""Settings screen — LLM mode and language preferences."""

from __future__ import annotations

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (
    QGroupBox,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QRadioButton,
    QVBoxLayout,
    QWidget,
    QSizePolicy,
)


class SettingsScreen(QWidget):
    """Settings screen for toggling LLM mode and UI language.

    Signals:
        settings_saved(mode, language): Emitted with new values after Save.
        back_to_chat:                   Emitted when Back button pressed.
    """

    settings_saved = Signal(str, str)   # (mode, language)
    back_to_chat = Signal()
    logout_requested = Signal()
    show_kb = Signal()

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self._setup_ui()

    def _setup_ui(self) -> None:
        root = QVBoxLayout(self)
        root.setAlignment(Qt.AlignmentFlag.AlignTop | Qt.AlignmentFlag.AlignHCenter)
        root.setSpacing(8)
        root.setContentsMargins(24, 14, 24, 14)

        # Title
        title = QLabel("الإعدادات  |  Settings")
        title.setObjectName("lblTitle")
        title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        root.addWidget(title)

        # ── LLM Mode group ───────────────────────────────────────────────
        mode_group = QGroupBox("وضع النموذج  /  LLM Mode")
        mode_layout = QHBoxLayout(mode_group)
        mode_layout.setSpacing(16)
        mode_layout.setContentsMargins(12, 6, 12, 6)

        self._radio_online = QRadioButton("☁  سحابي (Groq)")
        self._radio_offline = QRadioButton("💻  محلي (Offline)")
        self._radio_online.setChecked(True)

        self._lbl_offline_status = QLabel("⚠️  نموذج محلي غير مثبت")
        self._lbl_offline_status.setObjectName("lblOfflineWarn")
        self._lbl_offline_status.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._lbl_offline_status.setWordWrap(True)

        mode_layout.addStretch()
        mode_layout.addWidget(self._radio_online)
        mode_layout.addWidget(self._radio_offline)
        mode_layout.addStretch()

        mode_vbox = QVBoxLayout()
        mode_vbox.setSpacing(4)
        mode_vbox.addWidget(mode_group)
        mode_vbox.addWidget(self._lbl_offline_status)
        root.addLayout(mode_vbox)

        # ── Language group ───────────────────────────────────────────────
        lang_group = QGroupBox("لغة الواجهة  /  Interface Language")
        lang_layout = QHBoxLayout(lang_group)
        lang_layout.setSpacing(16)
        lang_layout.setContentsMargins(12, 6, 12, 6)

        self._radio_ar = QRadioButton("🇸🇦  العربية")
        self._radio_en = QRadioButton("🇺🇸  English")
        self._radio_ar.setChecked(True)

        lang_layout.addStretch()
        lang_layout.addWidget(self._radio_ar)
        lang_layout.addWidget(self._radio_en)
        lang_layout.addStretch()
        root.addWidget(lang_group)

        # ── Info label ───────────────────────────────────────────────────
        info = QLabel("سحابي: يتطلب Groq API + إنترنت  |  محلي: يعمل بدون إنترنت")
        info.setObjectName("lblSubtitle")
        info.setAlignment(Qt.AlignmentFlag.AlignCenter)
        info.setWordWrap(True)
        root.addWidget(info)

        # ── Buttons — row 1: back + save ─────────────────────────────────
        btn_row = QHBoxLayout()
        btn_row.setAlignment(Qt.AlignmentFlag.AlignCenter)
        btn_row.setSpacing(12)

        self._btn_back = QPushButton("↩  رجوع")
        self._btn_back.setObjectName("btnSecondary")
        self._btn_back.setFixedWidth(120)
        self._btn_back.setFixedHeight(34)
        self._btn_back.clicked.connect(self.back_to_chat)

        self._btn_save = QPushButton("💾  حفظ")
        self._btn_save.setFixedWidth(120)
        self._btn_save.setFixedHeight(34)
        self._btn_save.clicked.connect(self._on_save)

        btn_row.addWidget(self._btn_back)
        btn_row.addWidget(self._btn_save)
        root.addLayout(btn_row)

        # ── Buttons — row 2: KB + logout ─────────────────────────────────
        btn_row2 = QHBoxLayout()
        btn_row2.setAlignment(Qt.AlignmentFlag.AlignCenter)
        btn_row2.setSpacing(12)

        self._btn_kb = QPushButton("📚  قاعدة المعرفة")
        self._btn_kb.setObjectName("btnSecondary")
        self._btn_kb.setFixedWidth(170)
        self._btn_kb.setFixedHeight(34)
        self._btn_kb.clicked.connect(self.show_kb)

        self._btn_logout = QPushButton("🚪  تسجيل الخروج")
        self._btn_logout.setObjectName("btnLogout")
        self._btn_logout.setFixedWidth(150)
        self._btn_logout.setFixedHeight(34)
        self._btn_logout.clicked.connect(self.logout_requested)

        btn_row2.addWidget(self._btn_kb)
        btn_row2.addWidget(self._btn_logout)
        root.addLayout(btn_row2)

        # ── Status label ─────────────────────────────────────────────────
        self._status = QLabel("")
        self._status.setObjectName("lblStatus")
        self._status.setAlignment(Qt.AlignmentFlag.AlignCenter)
        root.addWidget(self._status)

    # ------------------------------------------------------------------ #
    # Internal slots
    # ------------------------------------------------------------------ #

    def _on_save(self) -> None:
        mode = "online" if self._radio_online.isChecked() else "offline"
        lang = "ar" if self._radio_ar.isChecked() else "en"
        self._status.setText("✅  تم الحفظ!")
        self._status.setObjectName("lblStatusOk")
        self._status.style().unpolish(self._status)
        self._status.style().polish(self._status)
        self.settings_saved.emit(mode, lang)

    # ------------------------------------------------------------------ #
    # Public API
    # ------------------------------------------------------------------ #

    def load_settings(self, mode: str, language: str | None) -> None:
        """Populate radio buttons with current saved values."""
        self._radio_online.setChecked(mode == "online")
        self._radio_offline.setChecked(mode == "offline")
        self._radio_ar.setChecked(language == "ar")
        self._radio_en.setChecked(language == "en")
        self._status.setText("")

    @property
    def selected_mode(self) -> str:
        return "online" if self._radio_online.isChecked() else "offline"

    @property
    def selected_language(self) -> str:
        return "ar" if self._radio_ar.isChecked() else "en"

    def set_offline_available(self, available: bool) -> None:
        """Show or hide the offline-model warning label."""
        if available:
            self._lbl_offline_status.setText("✅  النموذج المحلي جاهز")
            self._lbl_offline_status.setObjectName("lblStatusOk")
        else:
            self._lbl_offline_status.setText(
                "⚠️  النموذج المحلي غير مثبت — "
                "لتفعيل الوضع المحلي حمّل ملف GGUF إلى data/models/llm/"
            )
            self._lbl_offline_status.setObjectName("lblOfflineWarn")
        self._lbl_offline_status.style().unpolish(self._lbl_offline_status)
        self._lbl_offline_status.style().polish(self._lbl_offline_status)

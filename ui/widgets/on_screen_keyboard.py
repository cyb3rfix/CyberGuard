"""On-screen touchscreen keyboard for CyberGuard (800x480 kiosk).

Reusable QWidget that attaches to any number of QLineEdit / QTextEdit
targets. Shows automatically on FocusIn, hides on FocusOut (debounced to
survive brief focus flicker). All keys are QPushButton with NoFocus so
tapping them never steals focus from the target input.
"""

from __future__ import annotations

from PySide6.QtCore import QEvent, QTimer, Qt
from PySide6.QtWidgets import (
    QHBoxLayout,
    QPushButton,
    QSizePolicy,
    QVBoxLayout,
    QWidget,
)


class OnScreenKeyboard(QWidget):
    """Compact bilingual (EN/AR) on-screen keyboard sized for 800px width."""

    _LAYOUTS = {
        "en": [
            list("1234567890"),
            list("qwertyuiop"),
            list("asdfghjkl"),
            list("zxcvbnm,.?"),
        ],
        "ar": [
            list("١٢٣٤٥٦٧٨٩٠"),
            list("ضصثقفغعهخح"),
            list("شسيبلاتنم"),
            list("ئءؤركطزذدج"),
        ],
    }

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setObjectName("oskPanel")
        self.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.setSizePolicy(QSizePolicy.Policy.Preferred, QSizePolicy.Policy.Fixed)

        self._targets: list[QWidget] = []
        self._current_target: QWidget | None = None
        self._layout_name = "en"
        self._shift = False

        # Debounce hide by ~120 ms — protects against brief FocusOut
        # flicker on Wayland when the compositor re-routes touch events.
        self._hide_timer = QTimer(self)
        self._hide_timer.setSingleShot(True)
        self._hide_timer.setInterval(120)
        self._hide_timer.timeout.connect(self._do_hide)

        self._letter_rows: list[QHBoxLayout] = []
        self._build_ui()
        self.hide()

    # ------------------------------------------------------------------ #
    # Public API
    # ------------------------------------------------------------------ #

    def attach(self, target: QWidget) -> None:
        """Register a text input — keyboard auto-shows when it gets focus."""
        if target in self._targets:
            return
        self._targets.append(target)
        target.installEventFilter(self)

    def detach(self, target: QWidget) -> None:
        if target in self._targets:
            target.removeEventFilter(self)
            self._targets.remove(target)
            if self._current_target is target:
                self._do_hide()

    # ------------------------------------------------------------------ #
    # UI construction
    # ------------------------------------------------------------------ #

    def _build_ui(self) -> None:
        root = QVBoxLayout(self)
        root.setContentsMargins(8, 6, 8, 8)
        root.setSpacing(4)

        # 4 letter rows — populated from _LAYOUTS[current]
        for _ in range(4):
            row = QHBoxLayout()
            row.setSpacing(3)
            row.setAlignment(Qt.AlignmentFlag.AlignCenter)
            self._letter_rows.append(row)
            root.addLayout(row)

        # Control row: lang | shift | backspace | space | enter | close
        ctrl = QHBoxLayout()
        ctrl.setSpacing(4)
        ctrl.setAlignment(Qt.AlignmentFlag.AlignCenter)

        self._btn_lang = self._ctrl_button("EN", 60)
        self._btn_lang.setToolTip("Switch layout / تبديل اللغة")
        self._btn_lang.clicked.connect(self._toggle_layout)

        self._btn_shift = self._ctrl_button("⇧", 60)
        self._btn_shift.setCheckable(True)
        self._btn_shift.toggled.connect(self._on_shift)

        self._btn_backspace = self._ctrl_button("⌫", 76)
        self._btn_backspace.clicked.connect(self._on_backspace)

        self._btn_space = self._ctrl_button("مسافة  /  Space", 300)
        self._btn_space.clicked.connect(lambda: self._insert(" "))

        self._btn_enter = self._ctrl_button("⏎", 76)
        self._btn_enter.clicked.connect(self._on_enter)

        self._btn_close = self._ctrl_button("✕", 46)
        self._btn_close.setObjectName("oskClose")
        self._btn_close.clicked.connect(self._do_hide)

        for b in (self._btn_lang, self._btn_shift, self._btn_backspace,
                  self._btn_space, self._btn_enter, self._btn_close):
            ctrl.addWidget(b)
        root.addLayout(ctrl)

        self._populate_letters()

    def _make_key(self, ch: str) -> QPushButton:
        btn = QPushButton(ch)
        btn.setObjectName("oskKey")
        btn.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        btn.setFixedSize(58, 36)
        btn.setAutoDefault(False)
        btn.clicked.connect(lambda _=False, c=ch: self._insert(c))
        return btn

    def _ctrl_button(self, text: str, width: int) -> QPushButton:
        btn = QPushButton(text)
        btn.setObjectName("oskCtrl")
        btn.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        btn.setFixedSize(width, 36)
        btn.setAutoDefault(False)
        return btn

    def _populate_letters(self) -> None:
        rows = self._LAYOUTS[self._layout_name]
        for i, row_layout in enumerate(self._letter_rows):
            # Clear existing keys
            while row_layout.count():
                item = row_layout.takeAt(0)
                w = item.widget()
                if w is not None:
                    w.deleteLater()
            for ch in rows[i]:
                display = ch.upper() if (self._shift and self._layout_name == "en" and ch.isalpha()) else ch
                row_layout.addWidget(self._make_key(display))

    # ------------------------------------------------------------------ #
    # Key handlers
    # ------------------------------------------------------------------ #

    def _insert(self, text: str) -> None:
        target = self._current_target
        if target is None:
            return
        # QLineEdit / QTextEdit both expose .insert(str)
        if hasattr(target, "insert"):
            target.insert(text)
        # Shift is one-shot — release after first letter
        if self._shift and text.isalpha():
            self._btn_shift.setChecked(False)

    def _on_backspace(self) -> None:
        target = self._current_target
        if target is None:
            return
        if hasattr(target, "backspace"):
            target.backspace()
        elif hasattr(target, "textCursor"):
            target.textCursor().deletePreviousChar()

    def _on_enter(self) -> None:
        target = self._current_target
        if target is None:
            return
        # QLineEdit exposes returnPressed as a Signal we can emit
        signal = getattr(target, "returnPressed", None)
        if signal is not None:
            signal.emit()

    def _on_shift(self, checked: bool) -> None:
        self._shift = checked
        self._populate_letters()

    def _toggle_layout(self) -> None:
        self._layout_name = "ar" if self._layout_name == "en" else "en"
        self._btn_lang.setText("AR" if self._layout_name == "ar" else "EN")
        self._populate_letters()

    # ------------------------------------------------------------------ #
    # Focus tracking
    # ------------------------------------------------------------------ #

    def eventFilter(self, obj: QWidget, event: QEvent) -> bool:  # noqa: N802
        if obj in self._targets:
            et = event.type()
            if et == QEvent.Type.FocusIn:
                self._current_target = obj
                self._hide_timer.stop()
                if not self.isVisible():
                    self.show()
                self.raise_()
            elif et == QEvent.Type.FocusOut:
                # Debounced hide — if focus returns quickly (e.g. re-tap on
                # the same input), the timer is cancelled and no flicker.
                self._hide_timer.start()
        return super().eventFilter(obj, event)

    def _do_hide(self) -> None:
        self.hide()
        self._current_target = None

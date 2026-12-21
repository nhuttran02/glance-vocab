import random
import os
from PySide6.QtGui import QIcon

from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
    QFileDialog, QSystemTrayIcon, QMenu, QApplication, QStyle,
    QStackedWidget,
)
from PySide6.QtCore import Qt, QTimer, QLocale
from PySide6.QtGui import QAction, QShortcut, QKeySequence

try:
    from PySide6.QtTextToSpeech import QTextToSpeech
    _TTS_AVAILABLE = True
except ImportError:
    _TTS_AVAILABLE = False

from database import VocabDatabase


# ---------------------------------------------------------------------------
# Theme definitions
# ---------------------------------------------------------------------------

_DARK = {
    "bg":                  "rgba(25, 28, 36, 215)",
    "border":              "rgba(255, 255, 255, 45)",
    "btn_bg":              "rgba(255, 255, 255, 25)",
    "btn_hover":           "rgba(255, 255, 255, 50)",
    "btn_text":            "#E2E8F0",
    "word_color":          "#38BDF8",
    "phonetic_color":      "#94A3B8",
    "text_color":          "#F8FAFC",
    "sub_color":           "#CBD5E1",
    "counter_color":       "#64748B",
    "close_color":         "#94A3B8",
    "close_hover_text":    "#F87171",
    "close_hover_bg":      "rgba(248, 113, 113, 30)",
    "pin_active_bg":       "rgba(56, 189, 248, 80)",
    "pin_active_text":     "#38BDF8",
    "theme_icon":          "☀️",   # shown while in dark mode (click → switch to light)
}

_LIGHT = {
    "bg":                  "rgba(248, 250, 252, 225)",
    "border":              "rgba(15, 23, 42, 40)",
    "btn_bg":              "rgba(15, 23, 42, 20)",
    "btn_hover":           "rgba(15, 23, 42, 40)",
    "btn_text":            "#1E293B",
    "word_color":          "#0284C7",
    "phonetic_color":      "#64748B",
    "text_color":          "#0F172A",
    "sub_color":           "#334155",
    "counter_color":       "#94A3B8",
    "close_color":         "#64748B",
    "close_hover_text":    "#DC2626",
    "close_hover_bg":      "rgba(220, 38, 38, 20)",
    "pin_active_bg":       "rgba(2, 132, 199, 40)",
    "pin_active_text":     "#0284C7",
    "theme_icon":          "🌙",   # shown while in light mode (click → switch to dark)
}


def _build_qss(t: dict) -> str:
    return f"""
        QWidget#MainContainer {{
            background-color: {t['bg']};
            border-radius: 18px;
            border: 1px solid {t['border']};
        }}
        QLabel {{
            color: {t['text_color']};
            background: transparent;
        }}
        QPushButton {{
            background-color: {t['btn_bg']};
            color: {t['btn_text']};
            border: none;
            border-radius: 8px;
            padding: 5px 10px;
            font-size: 12px;
        }}
        QPushButton:hover {{
            background-color: {t['btn_hover']};
        }}
        QPushButton#CloseBtn {{
            background-color: transparent;
            color: {t['close_color']};
            font-weight: bold;
            font-size: 14px;
            padding: 2px 8px;
        }}
        QPushButton#CloseBtn:hover {{
            color: {t['close_hover_text']};
            background-color: {t['close_hover_bg']};
        }}
        QPushButton#AnswerBtn {{
            padding: 7px 12px;
            font-size: 12px;
            text-align: left;
        }}
    """


# ---------------------------------------------------------------------------
# Widget geometry constants
# ---------------------------------------------------------------------------

_W           = 340
_FLASHCARD_H = 265
_QUIZ_H      = 330

_PAGE_FLASHCARD = 0
_PAGE_QUIZ      = 1
_PAGE_DONE      = 2


# ---------------------------------------------------------------------------
# Main widget
# ---------------------------------------------------------------------------

class FloatingVocabWidget(QWidget):
    def __init__(self):
        super().__init__()
        self.db            = VocabDatabase()
        self.show_mastered = False
        self.words         = self.db.get_words(include_mastered=False)
        self.current_index = 0
        self.is_dark       = True
        self._quiz_correct = ""

        self._setup_tts()
        self._setup_window()
        self._build_ui()
        self._setup_tray()
        self._apply_theme()
        self._update_display()

    # ------------------------------------------------------------------
    # Initialization
    # ------------------------------------------------------------------

    def _setup_tts(self):
        self.tts = None
        if _TTS_AVAILABLE:
            self.tts = QTextToSpeech(self)
            # Prefer an English locale; fall back to whatever the engine offers
            for loc in self.tts.availableLocales():
                if loc.language() == QLocale.Language.English:
                    self.tts.setLocale(loc)
                    break

    def _setup_window(self):
        # Remove the OS default window frame and enable translucent background
        self.setWindowFlags(Qt.FramelessWindowHint | Qt.Tool)
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.resize(_W, _FLASHCARD_H)

    def _build_ui(self):
        self.container = QWidget(self)
        self.container.setObjectName("MainContainer")
        self.container.setGeometry(0, 0, _W, _FLASHCARD_H)

        root = QVBoxLayout(self.container)
        root.setContentsMargins(18, 14, 18, 14)
        root.setSpacing(6)
        root.addLayout(self._build_top_bar())

        self.stack = QStackedWidget()
        self.stack.addWidget(self._build_flashcard_page())  # _PAGE_FLASHCARD
        self.stack.addWidget(self._build_quiz_page())       # _PAGE_QUIZ
        self.stack.addWidget(self._build_done_page())       # _PAGE_DONE
        root.addWidget(self.stack)

        QShortcut(QKeySequence("Ctrl+Q"), self).activated.connect(QApplication.quit)
        QShortcut(QKeySequence("S"),      self).activated.connect(self._speak_current)

    # ------------------------------------------------------------------
    # UI page builders
    # ------------------------------------------------------------------

    def _build_top_bar(self) -> QHBoxLayout:
        bar = QHBoxLayout()
        bar.setSpacing(5)

        self.btn_import = QPushButton("📂 CSV")
        self.btn_import.setToolTip("Import vocabulary from a CSV file")
        self.btn_import.clicked.connect(self.import_csv_file)

        self.btn_pin = QPushButton("📌 Pin")
        self.btn_pin.setCheckable(True)
        self.btn_pin.setToolTip("Keep widget always on top")
        self.btn_pin.clicked.connect(self.toggle_pin)

        self.btn_theme = QPushButton("☀️")
        self.btn_theme.setFixedWidth(32)
        self.btn_theme.setToolTip("Toggle light / dark theme")
        self.btn_theme.clicked.connect(self.toggle_theme)

        self.btn_quiz = QPushButton("🧠 Quiz")
        self.btn_quiz.setCheckable(True)
        self.btn_quiz.setToolTip("Switch to 4-choice quiz mode")
        self.btn_quiz.clicked.connect(self.toggle_quiz)

        self.btn_close = QPushButton("✕")
        self.btn_close.setObjectName("CloseBtn")
        self.btn_close.setFixedWidth(28)
        self.btn_close.setToolTip("Minimize to system tray")
        self.btn_close.clicked.connect(self.hide)

        for w in (self.btn_import, self.btn_pin, self.btn_theme, self.btn_quiz):
            bar.addWidget(w)
        bar.addStretch()
        bar.addWidget(self.btn_close)
        return bar

    def _build_flashcard_page(self) -> QWidget:
        page   = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(0, 4, 0, 0)
        layout.setSpacing(4)

        # Word + TTS button on the same row
        word_row = QHBoxLayout()
        self.lbl_word = QLabel("No vocabulary loaded")
        self.lbl_word.setStyleSheet("font-size: 22px; font-weight: bold;")

        self.btn_tts = QPushButton("🔊")
        self.btn_tts.setFixedSize(30, 30)
        self.btn_tts.setToolTip("Pronounce word  [S]")
        self.btn_tts.setVisible(_TTS_AVAILABLE)
        self.btn_tts.clicked.connect(self._speak_current)

        word_row.addWidget(self.lbl_word)
        word_row.addStretch()
        word_row.addWidget(self.btn_tts)
        layout.addLayout(word_row)

        self.lbl_phonetic = QLabel("")
        self.lbl_phonetic.setStyleSheet("font-size: 13px; font-style: italic;")
        layout.addWidget(self.lbl_phonetic)

        self.lbl_meaning = QLabel("Click '📂 CSV' to load your vocabulary list.")
        self.lbl_meaning.setWordWrap(True)
        self.lbl_meaning.setStyleSheet("font-size: 14px; margin-top: 2px;")
        layout.addWidget(self.lbl_meaning)

        self.lbl_example = QLabel("")
        self.lbl_example.setWordWrap(True)
        self.lbl_example.setStyleSheet("font-size: 12px;")
        layout.addWidget(self.lbl_example)

        layout.addStretch()

        # Bottom nav: counter | ✓ Mastered | ◀ Prev | Next ▶
        nav = QHBoxLayout()
        self.lbl_counter = QLabel("0 / 0")
        self.lbl_counter.setStyleSheet("font-size: 11px;")

        self.btn_mastered = QPushButton("✓ Mastered")
        self.btn_mastered.setToolTip("Mark this word as learned and move on")
        self.btn_mastered.clicked.connect(self.mark_mastered)

        self.btn_prev = QPushButton("◀ Prev")
        self.btn_prev.clicked.connect(self.prev_word)

        self.btn_next = QPushButton("Next ▶")
        self.btn_next.clicked.connect(self.next_word)

        nav.addWidget(self.lbl_counter)
        nav.addStretch()
        nav.addWidget(self.btn_mastered)
        nav.addWidget(self.btn_prev)
        nav.addWidget(self.btn_next)
        layout.addLayout(nav)

        return page

    def _build_quiz_page(self) -> QWidget:
        page   = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(0, 4, 0, 0)
        layout.setSpacing(6)

        # Word + TTS
        quiz_row = QHBoxLayout()
        self.lbl_quiz_word = QLabel("")
        self.lbl_quiz_word.setStyleSheet("font-size: 20px; font-weight: bold;")

        self.btn_quiz_tts = QPushButton("🔊")
        self.btn_quiz_tts.setFixedSize(30, 30)
        self.btn_quiz_tts.setVisible(_TTS_AVAILABLE)
        self.btn_quiz_tts.clicked.connect(self._speak_quiz)

        quiz_row.addWidget(self.lbl_quiz_word)
        quiz_row.addStretch()
        quiz_row.addWidget(self.btn_quiz_tts)
        layout.addLayout(quiz_row)

        self.lbl_quiz_phonetic = QLabel("")
        self.lbl_quiz_phonetic.setStyleSheet("font-size: 12px; font-style: italic;")
        layout.addWidget(self.lbl_quiz_phonetic)

        # 4 answer buttons
        self.quiz_btns: list[QPushButton] = []
        for _ in range(4):
            btn = QPushButton("")
            btn.setObjectName("AnswerBtn")
            btn.clicked.connect(lambda _, b=btn: self._on_quiz_answer(b))
            layout.addWidget(btn)
            self.quiz_btns.append(btn)

        self.lbl_quiz_counter = QLabel("")
        self.lbl_quiz_counter.setAlignment(Qt.AlignCenter)
        self.lbl_quiz_counter.setStyleSheet("font-size: 10px;")
        layout.addWidget(self.lbl_quiz_counter)

        return page

    def _build_done_page(self) -> QWidget:
        page   = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(0, 10, 0, 0)
        layout.setAlignment(Qt.AlignCenter)
        layout.setSpacing(6)

        self.lbl_done_title = QLabel("🎉 All words mastered!")
        self.lbl_done_title.setAlignment(Qt.AlignCenter)

        self.lbl_done_sub = QLabel("Great work. Reset to review again.")
        self.lbl_done_sub.setAlignment(Qt.AlignCenter)

        btn_reset = QPushButton("↺  Reset Progress")
        btn_reset.clicked.connect(self.reset_progress)

        layout.addWidget(self.lbl_done_title)
        layout.addWidget(self.lbl_done_sub)
        layout.addSpacing(8)
        layout.addWidget(btn_reset, alignment=Qt.AlignCenter)

        return page

    # ------------------------------------------------------------------
    # System Tray
    # ------------------------------------------------------------------

    def _setup_tray(self):
        """Set up the system tray icon so the widget can be restored after being hidden."""
        self.tray_icon = QSystemTrayIcon(self)
        base_dir = os.path.dirname(os.path.abspath(__file__))
        icon_path = os.path.join(base_dir, "assets", "icon.png")
        if os.path.exists(icon_path):
            self.tray_icon.setIcon(QIcon(icon_path))
        else:
            self.tray_icon.setIcon(self.style().standardIcon(QStyle.SP_FileDialogContentsView))
        self.tray_icon.setToolTip("Glance Vocab")

        tray_menu = QMenu()

        show_action = QAction("Show Vocab Widget", self)
        show_action.triggered.connect(self.show)

        self.action_show_mastered = QAction("Show Mastered Words", self)
        self.action_show_mastered.setCheckable(True)
        self.action_show_mastered.triggered.connect(self._on_toggle_show_mastered)

        quit_action = QAction("Quit", self)
        quit_action.triggered.connect(QApplication.quit)

        tray_menu.addAction(show_action)
        tray_menu.addSeparator()
        tray_menu.addAction(self.action_show_mastered)
        tray_menu.addSeparator()
        tray_menu.addAction(quit_action)

        self.tray_icon.setContextMenu(tray_menu)
        self.tray_icon.activated.connect(self._on_tray_activated)
        self.tray_icon.show()

    def _on_tray_activated(self, reason):
        if reason == QSystemTrayIcon.Trigger:
            self.setVisible(not self.isVisible())

    def _on_toggle_show_mastered(self, checked: bool):
        self.show_mastered = checked
        self._reload_words()

    # ------------------------------------------------------------------
    # Theme
    # ------------------------------------------------------------------

    def _apply_theme(self):
        t = _DARK if self.is_dark else _LIGHT
        self.container.setStyleSheet(_build_qss(t))
        self.btn_theme.setText(t["theme_icon"])

        # Labels with inline font-size need explicit color to stay correct across themes
        self.lbl_word.setStyleSheet(
            f"font-size: 22px; font-weight: bold; color: {t['word_color']};"
        )
        self.lbl_quiz_word.setStyleSheet(
            f"font-size: 20px; font-weight: bold; color: {t['word_color']};"
        )
        self.lbl_phonetic.setStyleSheet(
            f"font-size: 13px; font-style: italic; color: {t['phonetic_color']};"
        )
        self.lbl_quiz_phonetic.setStyleSheet(
            f"font-size: 12px; font-style: italic; color: {t['phonetic_color']};"
        )
        self.lbl_meaning.setStyleSheet(
            f"font-size: 14px; margin-top: 2px; color: {t['text_color']};"
        )
        self.lbl_example.setStyleSheet(f"font-size: 12px; color: {t['sub_color']};")
        self.lbl_counter.setStyleSheet(f"font-size: 11px; color: {t['counter_color']};")
        self.lbl_quiz_counter.setStyleSheet(f"font-size: 10px; color: {t['counter_color']};")
        self.lbl_done_title.setStyleSheet(
            f"font-size: 16px; font-weight: bold; color: {t['text_color']};"
        )
        self.lbl_done_sub.setStyleSheet(f"font-size: 12px; color: {t['sub_color']};")

        # Keep pin highlight in sync with theme
        if self.btn_pin.isChecked():
            self.btn_pin.setStyleSheet(
                f"background-color: {t['pin_active_bg']}; color: {t['pin_active_text']};"
            )
        else:
            self.btn_pin.setStyleSheet("")

    def toggle_theme(self):
        self.is_dark = not self.is_dark
        self._apply_theme()

    # ------------------------------------------------------------------
    # Page / geometry switching
    # ------------------------------------------------------------------

    def _set_page(self, page: int):
        height = _QUIZ_H if page == _PAGE_QUIZ else _FLASHCARD_H
        self.resize(_W, height)
        self.container.setGeometry(0, 0, _W, height)
        self.stack.setCurrentIndex(page)

    # ------------------------------------------------------------------
    # Pin
    # ------------------------------------------------------------------

    def toggle_pin(self):
        """Toggle the always-on-top window flag."""
        t     = _DARK if self.is_dark else _LIGHT
        flags = self.windowFlags()
        if self.btn_pin.isChecked():
            self.setWindowFlags(flags | Qt.WindowStaysOnTopHint)
            self.btn_pin.setStyleSheet(
                f"background-color: {t['pin_active_bg']}; color: {t['pin_active_text']};"
            )
        else:
            self.setWindowFlags(flags & ~Qt.WindowStaysOnTopHint)
            self.btn_pin.setStyleSheet("")
        self.show()

    # ------------------------------------------------------------------
    # CSV import
    # ------------------------------------------------------------------

    def import_csv_file(self):
        path, _ = QFileDialog.getOpenFileName(
            self, "Select Vocabulary CSV File", "", "CSV Files (*.csv);;All Files (*)"
        )
        if path:
            self.db.import_csv(path)
            self._reload_words()

    # ------------------------------------------------------------------
    # Word list helpers
    # ------------------------------------------------------------------

    def _reload_words(self):
        self.words         = self.db.get_words(include_mastered=self.show_mastered)
        self.current_index = 0
        self._update_display()

    def _update_display(self):
        if not self.words:
            if self.db.get_all_words():
                # Every word has been mastered
                self._set_page(_PAGE_DONE)
            else:
                # DB is empty
                self.lbl_word.setText("No vocabulary loaded")
                self.lbl_phonetic.setText("")
                self.lbl_meaning.setText("Click '📂 CSV' to load your vocabulary list.")
                self.lbl_example.setText("")
                self.lbl_counter.setText("0 / 0")
                self._set_page(_PAGE_FLASHCARD)
            return

        # Has words — leave quiz mode untouched; only switch away from done page
        if self.stack.currentIndex() == _PAGE_DONE:
            self._set_page(_PAGE_FLASHCARD)

        item = self.words[self.current_index]
        self.lbl_word.setText(item["word"])
        self.lbl_phonetic.setText(item.get("phonetic") or "")
        self.lbl_meaning.setText(item["meaning"])
        self.lbl_example.setText(f"Ex: {item['example']}" if item.get("example") else "")
        self.lbl_counter.setText(f"{self.current_index + 1} / {len(self.words)}")

    def next_word(self):
        if self.words:
            self.current_index = (self.current_index + 1) % len(self.words)
            self._update_display()

    def prev_word(self):
        if self.words:
            self.current_index = (self.current_index - 1) % len(self.words)
            self._update_display()

    # ------------------------------------------------------------------
    # Mastered
    # ------------------------------------------------------------------

    def mark_mastered(self):
        if not self.words:
            return
        self.db.set_mastered(self.words[self.current_index]["id"], True)
        self.words = self.db.get_words(include_mastered=self.show_mastered)
        self.current_index = min(self.current_index, max(0, len(self.words) - 1))
        self._update_display()

    def reset_progress(self):
        self.db.reset_all_mastered()
        self._reload_words()

    # ------------------------------------------------------------------
    # TTS
    # ------------------------------------------------------------------

    def _speak_current(self):
        if self.tts and self.words:
            self.tts.say(self.words[self.current_index]["word"])

    def _speak_quiz(self):
        if self.tts:
            self.tts.say(self.lbl_quiz_word.text())

    # ------------------------------------------------------------------
    # Quiz
    # ------------------------------------------------------------------

    def toggle_quiz(self):
        if self.btn_quiz.isChecked():
            if len(self.db.get_all_words()) < 4:
                self.btn_quiz.setChecked(False)
                self.lbl_quiz_counter.setText("Need at least 4 words in the database to quiz.")
                return
            self._set_page(_PAGE_QUIZ)
            self._load_quiz_question()
        else:
            self._set_page(_PAGE_FLASHCARD)
            self._update_display()

    def _load_quiz_question(self):
        if not self.words:
            self.lbl_quiz_word.setText("No words to quiz!")
            self.lbl_quiz_counter.setText("")
            for btn in self.quiz_btns:
                btn.setText("")
                btn.setEnabled(False)
            return

        item = self.words[self.current_index]
        self.lbl_quiz_word.setText(item["word"])
        self.lbl_quiz_phonetic.setText(item.get("phonetic") or "")
        self._quiz_correct = item["meaning"]

        distractors = self.db.get_random_distractors(item["id"], limit=3)
        choices     = [self._quiz_correct] + distractors
        random.shuffle(choices)

        for btn, text in zip(self.quiz_btns, choices):
            btn.setText(text)
            btn.setEnabled(True)
            btn.setStyleSheet("")   # clear any previous feedback color

        # Hide unused buttons when fewer than 3 distractors exist
        for btn in self.quiz_btns[len(choices):]:
            btn.setText("")
            btn.setEnabled(False)

        self.lbl_quiz_counter.setText(f"{self.current_index + 1} / {len(self.words)}")

    def _on_quiz_answer(self, btn: QPushButton):
        if btn.text() == self._quiz_correct:
            btn.setStyleSheet("background-color: rgba(34, 197, 94, 160); color: #fff; border-radius: 8px;")
            self.current_index = (self.current_index + 1) % len(self.words)
            QTimer.singleShot(800, self._load_quiz_question)
        else:
            # Mark wrong answer red and disable it; user must find the right one
            btn.setStyleSheet("background-color: rgba(239, 68, 68, 160); color: #fff; border-radius: 8px;")
            btn.setEnabled(False)

    # ------------------------------------------------------------------
    # Drag + close
    # ------------------------------------------------------------------

    # Allow dragging the frameless window by holding the left mouse button anywhere on it
    def mousePressEvent(self, event):
        if event.button() == Qt.LeftButton:
            # startSystemMove() gives smooth drag on Windows, X11, and Wayland
            if self.windowHandle():
                self.windowHandle().startSystemMove()

    def closeEvent(self, event):
        # Intercept the close event: hide to system tray instead of quitting
        event.ignore()
        self.hide()

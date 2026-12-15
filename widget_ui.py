from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
    QFileDialog, QSystemTrayIcon, QMenu, QApplication, QStyle
)
from PySide6.QtCore import Qt, QPoint
from PySide6.QtGui import QAction, QShortcut, QKeySequence
from database import VocabDatabase

class FloatingVocabWidget(QWidget):
    def __init__(self):
        super().__init__()
        self.db = VocabDatabase()
        self.words = self.db.get_all_words()
        self.current_index = 0
        self.drag_pos = QPoint()

        self._setup_window()
        self._setup_ui()
        self._setup_tray()
        self._update_display()

    def _setup_window(self):
        # Remove the OS default window frame and enable translucent background
        self.setWindowFlags(Qt.FramelessWindowHint | Qt.Tool)
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.resize(340, 210)

    def _setup_ui(self):
        # Main container styled as a dark frosted-glass panel with rounded corners
        self.container = QWidget(self)
        self.container.setObjectName("MainContainer")
        self.container.setGeometry(0, 0, 340, 210)
        self.container.setStyleSheet("""
            QWidget#MainContainer {
                background-color: rgba(25, 28, 36, 215); /* Opacity ~84% */
                border-radius: 18px;
                border: 1px solid rgba(255, 255, 255, 45);
            }
            QLabel {
                color: #F1F5F9;
                background: transparent;
            }
            QPushButton {
                background-color: rgba(255, 255, 255, 25);
                color: #E2E8F0;
                border: none;
                border-radius: 8px;
                padding: 5px 10px;
                font-size: 12px;
            }
            QPushButton:hover {
                background-color: rgba(255, 255, 255, 50);
            }
            QPushButton#CloseBtn {
                background-color: transparent;
                color: #94A3B8;
                font-weight: bold;
                font-size: 14px;
                padding: 2px 8px;
            }
            QPushButton#CloseBtn:hover {
                color: #F87171;
                background-color: rgba(248, 113, 113, 30);
            }
        """)

        layout = QVBoxLayout(self.container)
        layout.setContentsMargins(18, 14, 18, 14)
        layout.setSpacing(6)

        # Top bar: Import CSV button + Pin (always-on-top) button + Close (hide to tray) button
        top_bar = QHBoxLayout()
        self.btn_import = QPushButton("📂 Import CSV")
        self.btn_import.clicked.connect(self.import_csv_file)

        self.btn_pin = QPushButton("📌 Pin")
        self.btn_pin.setCheckable(True)
        self.btn_pin.clicked.connect(self.toggle_pin)

        self.btn_close = QPushButton("✕")
        self.btn_close.setObjectName("CloseBtn")
        self.btn_close.setToolTip("Minimize to system tray")
        self.btn_close.clicked.connect(self.hide)

        top_bar.addWidget(self.btn_import)
        top_bar.addWidget(self.btn_pin)
        top_bar.addStretch()
        top_bar.addWidget(self.btn_close)
        layout.addLayout(top_bar)

        # Vocabulary content
        self.lbl_word = QLabel("No vocabulary loaded")
        self.lbl_word.setStyleSheet("font-size: 22px; font-weight: bold; color: #38BDF8;")

        self.lbl_phonetic = QLabel("")
        self.lbl_phonetic.setStyleSheet("font-size: 13px; color: #94A3B8; font-style: italic;")

        self.lbl_meaning = QLabel("Click 'Import CSV' to load your vocabulary list.")
        self.lbl_meaning.setWordWrap(True)
        self.lbl_meaning.setStyleSheet("font-size: 14px; color: #F8FAFC; margin-top: 4px;")

        self.lbl_example = QLabel("")
        self.lbl_example.setWordWrap(True)
        self.lbl_example.setStyleSheet("font-size: 12px; color: #CBD5E1;")

        layout.addWidget(self.lbl_word)
        layout.addWidget(self.lbl_phonetic)
        layout.addWidget(self.lbl_meaning)
        layout.addWidget(self.lbl_example)
        layout.addStretch()

        # Bottom navigation bar: Previous / Next
        nav_bar = QHBoxLayout()
        self.lbl_counter = QLabel("0 / 0")
        self.lbl_counter.setStyleSheet("font-size: 11px; color: #64748B;")

        self.btn_prev = QPushButton("◀ Prev")
        self.btn_prev.clicked.connect(self.prev_word)

        self.btn_next = QPushButton("Next ▶")
        self.btn_next.clicked.connect(self.next_word)

        nav_bar.addWidget(self.lbl_counter)
        nav_bar.addStretch()
        nav_bar.addWidget(self.btn_prev)
        nav_bar.addWidget(self.btn_next)
        layout.addLayout(nav_bar)

        quit_shortcut = QShortcut(QKeySequence("Ctrl+Q"), self)
        quit_shortcut.activated.connect(QApplication.quit)

    def _setup_tray(self):
        """Set up the system tray icon so the widget can be restored after being hidden."""
        self.tray_icon = QSystemTrayIcon(self)
        icon = self.style().standardIcon(QStyle.SP_FileDialogContentsView)
        self.tray_icon.setIcon(icon)
        self.tray_icon.setToolTip("Glance Vocab")

        tray_menu = QMenu()
        show_action = QAction("Show Vocab Widget", self)
        show_action.triggered.connect(self.show)

        quit_action = QAction("Quit", self)
        quit_action.triggered.connect(QApplication.quit)

        tray_menu.addAction(show_action)
        tray_menu.addSeparator()
        tray_menu.addAction(quit_action)

        self.tray_icon.setContextMenu(tray_menu)
        self.tray_icon.activated.connect(self._on_tray_activated)
        self.tray_icon.show()

    def _on_tray_activated(self, reason):
        if reason == QSystemTrayIcon.Trigger:
            self.setVisible(not self.isVisible())

    def toggle_pin(self):
        """Toggle the always-on-top window flag."""
        is_pinned = self.btn_pin.isChecked()
        flags = self.windowFlags()
        if is_pinned:
            self.setWindowFlags(flags | Qt.WindowStaysOnTopHint)
            self.btn_pin.setStyleSheet("background-color: rgba(56, 189, 248, 80); color: #38BDF8;")
        else:
            self.setWindowFlags(flags & ~Qt.WindowStaysOnTopHint)
            self.btn_pin.setStyleSheet("")
        self.show()

    def import_csv_file(self):
        file_path, _ = QFileDialog.getOpenFileName(
            self, "Select Vocabulary CSV File", "", "CSV Files (*.csv);;All Files (*)"
        )
        if file_path:
            self.db.import_csv(file_path)
            self.words = self.db.get_all_words()
            self.current_index = 0
            self._update_display()

    def _update_display(self):
        if not self.words:
            return
        item = self.words[self.current_index]
        self.lbl_word.setText(item["word"])
        self.lbl_phonetic.setText(item["phonetic"])
        self.lbl_meaning.setText(item["meaning"])
        self.lbl_example.setText(f"Ex: {item['example']}" if item["example"] else "")
        self.lbl_counter.setText(f"{self.current_index + 1} / {len(self.words)}")

    def next_word(self):
        if self.words:
            self.current_index = (self.current_index + 1) % len(self.words)
            self._update_display()

    def prev_word(self):
        if self.words:
            self.current_index = (self.current_index - 1) % len(self.words)
            self._update_display()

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
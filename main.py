import sys
import os
import signal
from PySide6.QtWidgets import QApplication
from PySide6.QtGui import QIcon
from PySide6.QtCore import QTimer
from widget_ui import FloatingVocabWidget

if __name__ == "__main__":
    app = QApplication(sys.argv)
    base_dir = os.path.dirname(os.path.abspath(__file__))
    icon_path = os.path.join(base_dir, "assets", "icon.png")
    if os.path.exists(icon_path):
        app.setWindowIcon(QIcon(icon_path))
    app.setDesktopFileName("glance-vocab")
    app.setQuitOnLastWindowClosed(False)

    widget = FloatingVocabWidget()
    widget.show()

    signal.signal(signal.SIGINT, lambda *args: app.quit())
    timer = QTimer()
    timer.start(200)
    timer.timeout.connect(lambda: None)

    sys.exit(app.exec())
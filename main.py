import sys
from PySide6.QtWidgets import QApplication
from widget_ui import FloatingVocabWidget

if __name__ == "__main__":
    app = QApplication(sys.argv)
    app.setQuitOnLastWindowClosed(False)

    widget = FloatingVocabWidget()
    widget.show()

    sys.exit(app.exec())
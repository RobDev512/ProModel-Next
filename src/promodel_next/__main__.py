import sys

from PySide6.QtWidgets import QApplication

from . import APP_NAME, APP_VERSION
from .ui.main_window import MainWindow


def main():
    # ==================== APLICACIÓN ====================

    app = QApplication(sys.argv)
    app.setApplicationName(APP_NAME)
    app.setApplicationVersion(APP_VERSION)
    app.setStyle("Fusion")

    # ==================== VENTANA PRINCIPAL ====================

    window = MainWindow()
    saved = window.settings.value("window_geometry")
    if saved and window.restoreGeometry(saved):
        window.show()
    else:
        window.showMaximized()

    return app.exec()


if __name__ == "__main__":
    sys.exit(main())
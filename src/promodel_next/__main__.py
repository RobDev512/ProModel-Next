import argparse
import sys

from PySide6.QtCore import QLibraryInfo, QSettings, QTimer, QTranslator
from PySide6.QtWidgets import QApplication

from . import APP_NAME, APP_VERSION
from .ui.main_window import MainWindow


def use_spanish(app):
    """Traduce los botones y menús estándar de Qt (Guardar, Descartar, Copiar)."""
    translator = QTranslator(app)
    if translator.load("qtbase_es", QLibraryInfo.path(QLibraryInfo.LibraryPath.TranslationsPath)):
        app.installTranslator(translator)
    return translator


def arguments(argv):
    parser = argparse.ArgumentParser(prog="promodel_next", description="Constructor y simulador de modelos.")
    parser.add_argument("modelo", nargs="?", help="archivo .pmnext que se abre al iniciar")
    parser.add_argument("--otra-ventana", action="store_true", help=argparse.SUPPRESS)
    parser.add_argument("--comprobar", nargs="+", metavar=("INFORME", "MODELO"), help=argparse.SUPPRESS)
    parser.add_argument("--actualizar", action="store_true", help=argparse.SUPPRESS)
    parser.add_argument("--avisar", action="store_true", help=argparse.SUPPRESS)
    parser.add_argument("--avisos", choices=("activar", "quitar"), help=argparse.SUPPRESS)
    return parser.parse_known_args(argv)[0]


def cascade(window, step=36):
    """Desplaza la ventana nueva para que no tape por completo a la anterior."""
    area, frame = window.screen().availableGeometry(), window.frameGeometry()
    x = frame.x() + step if frame.right() + step <= area.right() else area.x()
    y = frame.y() + step if frame.bottom() + step <= area.bottom() else area.y()
    window.move(x, y)


def main():
    options = arguments(sys.argv[1:])

    # ==================== APLICACIÓN ====================

    app = QApplication(sys.argv)
    app.setApplicationName(APP_NAME)
    app.setApplicationVersion(APP_VERSION)
    app.setStyle("Fusion")
    use_spanish(app)

    if options.comprobar:
        from .comprobacion import escribir
        return escribir(options.comprobar[0], options.comprobar[1:])

    # Lo usan el instalador y la revisión diaria. No abren ventanas.
    if options.avisos or options.avisar:
        from . import avisos
        settings = QSettings("ProModelNext", "ProModelNext")
        if options.avisos:
            return 0 if avisos.cambiar(options.avisos == "activar", settings) else 1
        return avisos.avisar(app, settings)

    # ==================== VENTANA PRINCIPAL ====================

    window = MainWindow()
    saved = window.settings.value("window_geometry")
    if saved and window.restoreGeometry(saved):
        window.show()
    else:
        window.showMaximized()
    if options.otra_ventana and not window.isMaximized():
        cascade(window)
    if options.modelo:
        window.open_native_path(options.modelo)
    elif not options.otra_ventana:
        QTimer.singleShot(0, window, window.offer_recovery)
    if options.actualizar:
        QTimer.singleShot(0, window, window.check_updates)
    elif not options.otra_ventana:
        # Después de mostrar la ventana, para no retrasar el arranque.
        QTimer.singleShot(1500, window, window.look_for_updates)

    return app.exec()


if __name__ == "__main__":
    sys.exit(main())

"""Prepara las pruebas: sin ventanas en pantalla, repartidas entre núcleos y con cierre limpio.

Rápido: python -m pytest tests -q -n auto
Con ventanas reales de Windows: $env:QT_QPA_PLATFORM="windows" antes de ejecutar.
"""
import gc
import os
import sys
from pathlib import Path

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtCore import QEvent, QSettings
from PySide6.QtGui import QFont, QFontDatabase, QPixmapCache
from PySide6.QtWidgets import QApplication


FUENTES = ("segoeui.ttf", "segoeuib.ttf", "segoeuii.ttf", "seguisb.ttf", "seguisym.ttf", "consola.ttf", "consolab.ttf")


@pytest.fixture(scope="session", autouse=True)
def windows_fonts():
    """La pantalla virtual de Qt no encuentra las fuentes de Windows y dibuja cuadros: se cargan a mano."""
    if sys.platform != "win32" or os.environ["QT_QPA_PLATFORM"] != "offscreen":
        yield
        return
    app = QApplication.instance() or QApplication([])
    carpeta = Path(os.environ.get("SystemRoot", r"C:\Windows"))/"Fonts"
    cargadas = [QFontDatabase.addApplicationFont(str(carpeta/f)) for f in FUENTES if (carpeta/f).is_file()]
    if any(i >= 0 for i in cargadas):
        app.setFont(QFont("Segoe UI", 9))
    yield app


@pytest.fixture(scope="session", autouse=True)
def app_style(windows_fonts):
    """El mismo estilo que fija __main__: con ventanas reales Qt usaría el de Windows 11, con filas más altas."""
    app = QApplication.instance() or QApplication([])
    app.setStyle("Fusion")
    yield


@pytest.hookimpl(optionalhook=True)
def pytest_xdist_auto_num_workers(config):
    """Con -n auto usa como máximo ocho procesos: más ya no ayudan y ocupan memoria."""
    return min(8, os.cpu_count() or 1)


@pytest.fixture(scope="session", autouse=True)
def isolated_settings(tmp_path_factory):
    """Las pruebas no tocan el tema, los recientes ni la ventana guardados por la persona."""
    from src.promodel_next.ui import main_window
    path = str(tmp_path_factory.mktemp("ajustes")/"ajustes.ini")
    original = main_window.QSettings
    main_window.QSettings = lambda *_: QSettings(path, QSettings.Format.IniFormat)
    from src.promodel_next.io import recuperacion
    copies, folder = recuperacion.carpeta, tmp_path_factory.mktemp("copias")
    recuperacion.carpeta = lambda: folder
    yield
    recuperacion.carpeta = copies
    main_window.QSettings = original


@pytest.fixture
def window():
    """La app con el ejemplo PrensaFIFO abierto."""
    from src.promodel_next.io.project_file import load_project
    from src.promodel_next.ui.main_window import MainWindow
    app = QApplication.instance() or QApplication([])
    w = MainWindow()
    w.set_project(load_project(Path(__file__).resolve().parents[1]/"src/promodel_next/ayuda/ejemplos/PrensaFIFO.pmnext"))
    yield w
    w.deleteLater()
    app.sendPostedEvents(None, QEvent.Type.DeferredDelete)
    app.processEvents()


@pytest.fixture(scope="session", autouse=True)
def qt_lifetime():
    yield
    app = QApplication.instance()
    if app is None:
        return
    app.sendPostedEvents(None, QEvent.DeferredDelete)
    for window in app.topLevelWidgets():
        if type(window).__module__.startswith("src.promodel_next") and window.parent() is None:
            window.deleteLater()
    app.sendPostedEvents(None, QEvent.DeferredDelete)
    gc.collect()
    app.sendPostedEvents(None, QEvent.DeferredDelete)
    QPixmapCache.clear()

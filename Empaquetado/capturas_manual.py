"""Vuelve a crear las capturas del manual, en tema claro y oscuro, y docs/Manual de ProModel Next.pdf.

    python Empaquetado/capturas_manual.py

Trabaja en una pantalla virtual: no abre ventanas ni usa los ajustes de la persona.
"""
import os
import sys
import tempfile
from pathlib import Path

os.environ["QT_QPA_PLATFORM"] = "offscreen"
os.environ["QT_SCALE_FACTOR"] = "1"
RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ))

from PySide6.QtCore import QSettings
from PySide6.QtGui import QFont, QFontDatabase
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication

from src.promodel_next.io import recuperacion
from src.promodel_next.io.manual import CARPETA, ejemplo
from src.promodel_next.io.project_file import load_project
from src.promodel_next.ui import main_window
from src.promodel_next.ui.pages.cycles import CyclesDialog
from src.promodel_next.ui.pages.logic_catalogs import DistributionDialog

ANCHO, ALTO = 1200, 800


def preparar():
    app = QApplication([])
    app.setStyle("Fusion")
    fuentes = Path(os.environ.get("SystemRoot", r"C:\Windows"))/"Fonts"
    for nombre in ("segoeui.ttf", "segoeuib.ttf", "seguisb.ttf", "seguisym.ttf", "consola.ttf"):
        if (fuentes/nombre).is_file():
            QFontDatabase.addApplicationFont(str(fuentes/nombre))
    app.setFont(QFont("Segoe UI", 9))
    temporal = Path(tempfile.mkdtemp())
    main_window.QSettings = lambda *_: QSettings(str(temporal/"ajustes.ini"), QSettings.Format.IniFormat)
    recuperacion.carpeta = lambda: temporal
    return app


def esperar(ms=250):
    QTest.qWait(ms)


def capturar(app, tema):
    w = main_window.MainWindow()
    if w.theme_mode != tema:
        w.toggle_theme()
    w.show()
    w.setMinimumSize(0, 0)
    w.resize(ANCHO, ALTO)

    def guardar(nombre, ventana=None):
        esperar()
        imagen = (ventana or w).grab().toImage()
        destino = CARPETA/"img"/f"{nombre}{'' if tema == 'light' else '-oscuro'}.png"
        destino.parent.mkdir(exist_ok=True)
        if not imagen.convertToFormat(imagen.Format.Format_RGB888).save(str(destino), "PNG", 0):
            raise OSError(f"No se pudo escribir {destino}")

    def abrir(nombre, seccion):
        w.set_project(load_project(ejemplo(nombre)), ejemplo(nombre))
        w.navigation.setCurrentRow(seccion)
        esperar()

    abrir("HoraPico", 5)
    dialogo = CyclesDialog(w, w.project)
    dialogo.show()
    guardar("ciclos", dialogo)
    dialogo.close()
    abrir("TallerDeMuebles", 10)
    dialogo = DistributionDialog(w, w.project, "Demanda")
    dialogo.show()
    guardar("distribucion", dialogo)
    dialogo.close()
    abrir("ClasificacionPorPeso", 6)
    guardar("procesos")
    abrir("RedDeCaminos", 8)
    guardar("redes")
    abrir("Montacargas", 2)
    w.workspace_page.view.fit_model()
    # Con una locación elegida se ven los puntos de tamaño.
    next(n for n in w.workspace_page.nodes.values() if n.kind == "location").setSelected(True)
    guardar("lienzo")
    abrir("Embotelladora", 2)
    w.workspace_page.view.fit_model()
    guardar("transportadores")
    abrir("HoraPico", 11)
    w.run_action.trigger()
    guardar("resultados")
    w.results.switch(4)
    guardar("series")
    abrir("Montacargas", 11)
    w.run_action.trigger()
    w.results.switch(2)
    w.results.replay.pause()
    w.results.replay.scrub(35000)
    guardar("animacion")
    abrir("Escenarios", 11)
    w.simulation.count.setValue(10)
    w.navigation.setCurrentRow(13)
    w.scenarios.run.click()
    guardar("escenarios")
    w.dirty = False
    w.close()
    esperar(600)


if __name__ == "__main__":
    app = preparar()
    for tema in ("light", "dark"):
        capturar(app, tema)
    print("Capturas guardadas en", CARPETA/"img")
    from src.promodel_next.ui.manual import write_pdf
    destino = RAIZ/"docs"/"Manual de ProModel Next.pdf"
    print("PDF de", write_pdf(destino), "páginas en", destino)

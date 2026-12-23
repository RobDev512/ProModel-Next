from pathlib import Path
from PySide6.QtWidgets import QApplication, QProgressBar
from PySide6.QtCore import QTimer, QEvent
import pytest

from src.promodel_next.ui.main_window import MainWindow
from src.promodel_next.io.project_file import load_project
from src.promodel_next.motor.simulador import Cancelada, simular
from src.promodel_next.ui.pages.simulation import Progress


@pytest.fixture
def window():
    app = QApplication.instance() or QApplication([])
    w = MainWindow()
    w.set_project(load_project(Path(__file__).resolve().parents[1]/"examples/PrensaFIFO.pmnext"))
    yield w
    w.deleteLater()
    app.sendPostedEvents(None, QEvent.Type.DeferredDelete)
    app.processEvents()


def test_f5(window):
    w = window
    w.run_action.trigger()
    assert w.stack.currentWidget() is w.results
    assert "Salidas 94" in w.results.summary.text()
    assert "13.03" in w.results.summary.text()
    assert w.results.dashboard.tables[1].item(0, 1).text() == "98"
    bar = w.results.dashboard.tables[0].cellWidget(1, 3)
    assert isinstance(bar, QProgressBar) and bar.value() == 7767
    assert not w.dirty


def test_replicas(window):
    w = window
    w.simulation.unit.setCurrentIndex(1)
    w.simulation.duration.setValue(8)
    w.simulation.count.setValue(3)
    w.simulation.start.click()
    table = w.results.dashboard.tables[2]
    assert table.rowCount() == 3
    assert table.item(0, 2).text() == "94"
    assert table.item(2, 0).text() == "44"
    w.run_simulation()
    assert len(w.results.dashboard.tables) == 4  # Con varias réplicas se agregan los intervalos.
    assert w.results.dashboard.tables[3].horizontalHeaderItem(2).text() == "Intervalo"


def test_calentamiento(window):
    window.simulation.warm.setValue(480)
    window.run_simulation()
    assert "menor" in window.simulation.message.text()
    assert window.run_action.isEnabled()


def test_incompleto(window):
    window.project.procesos.clear()
    window.run_simulation()
    assert window.stack.currentWidget() is window.simulation
    assert "ruta incompleta" in window.simulation.message.text()


def test_cambio(window):
    window.run_simulation()
    window.project.locaciones[1]["capacidad"] = "2"
    window.on_catalog_changed()
    assert window.results.source is None
    window.set_project(None)
    assert not window.run_action.isEnabled()


def test_interrupcion(window):
    with pytest.raises(Cancelada):
        simular(window.project, 480, cancelar=lambda: True)


def test_cancelar_dialogo(window, monkeypatch):
    window.simulation.duration.setValue(900000)
    original = Progress.exec

    def stop_when_visible(dialog):
        QTimer.singleShot(10, dialog.reject)
        return original(dialog)

    monkeypatch.setattr(Progress, "exec", stop_when_visible)
    window.run_simulation()
    assert "cancelada" in window.simulation.message.text()
    assert window.results.source is None


def test_sin_salidas(window):
    window.project.arribos[0]["primera_vez"] = "200"
    window.simulation.duration.setValue(5)
    window.run_simulation()
    assert "—" in window.results.summary.text()


def test_transformacion(window):
    window.project.entidades.append(dict(nombre="Producto"))
    window.project.procesos[1]["salida"] = "Producto"
    r = simular(window.project, 480)
    assert r["entidades"]["Producto"]["salidas"] == 94
    assert r["entidades"]["Pieza"]["generadas"] == 98

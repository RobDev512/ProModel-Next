from pathlib import Path
import pytest
from src.promodel_next.io.project_file import load_project
from src.promodel_next.motor.simulador import simular
from src.promodel_next.ui.pages.playback import Trace
from src.promodel_next.ui.pages.simulation import Replicas
from PySide6.QtWidgets import QApplication
from PySide6.QtCore import QEvent


@pytest.fixture
def model():
    return load_project(Path(__file__).resolve().parents[1]/"src/promodel_next/ayuda/ejemplos/PrensaFIFO.pmnext")


def test_traza(model):
    trace = Trace()
    result = simular(model, 480, registrar=trace)
    assert result == simular(model, 480)
    assert len(trace.moves) == 287
    assert sum(m[3] == "EXIT" for m in trace.moves) == result["salidas"] == 94
    assert [m[0] for m in trace.moves] == sorted(m[0] for m in trace.moves)


def test_limite_visual(model):
    trace = Trace(10)
    r = simular(model, 480, registrar=trace)
    assert len(trace.moves) == 10 and trace.truncated and r["salidas"] == 94


def test_replicas(model):
    job = Replicas(model, 480, 0, 42, 3)
    job.run()
    assert sum(r["salidas"] for r in job.rows) == 299
    assert len(job.trace.moves) == 287


def test_sin_registro(model):
    job = Replicas(model, 480, 0, 42, 1)
    job.trace = None
    job.run()
    assert job.rows[0]["salidas"] == 94


def test_lotes(model):
    model.arribos[0].update(cantidad="3", ocurrencias="1")
    trace = Trace()
    simular(model, 480, registrar=trace)
    assert [m[1] for m in trace.moves if m[3]=="EXIT"] == [0,1,2]


def test_visor(model):
    from src.promodel_next.ui.main_window import MainWindow
    app = QApplication.instance() or QApplication([])
    w = MainWindow()
    model.graficos[model.locaciones[0]["id"]] = {"items":[["Punto de entidad",2000,5000,""],
        ["Medidor",6000,5000,""],["Estado",3000,5000,""],["Contador",4500,5000,""]]}
    w.set_project(model)
    w.run_simulation()
    r = w.results
    r.switch(1)
    for plot in (r.report.occupancy,r.report.utilization,r.report.chart):
        assert plot.items
        assert not plot.grab().isNull()
    assert [v[1] for v in r.report.chart.items[:2]] == [94,94]
    r.switch(2)
    replay = r.replay
    replay.step()
    assert replay.stage.index == 1
    replay.tick()
    assert not replay.stage.grab().isNull()
    replay.scrub(replay.slider.maximum())
    assert replay.stage.exits == 94
    assert len(replay.stage.contents["Fila"]) == 3
    assert len(replay.stage.contents["Prensa"]) == 1
    replay.play()
    assert replay.timer.isActive() and replay.stage.index == 0
    r.switch(0)
    assert not replay.timer.isActive()
    w.simulation.record.setChecked(False)
    w.run_simulation()
    assert not r.buttons[2].isEnabled()
    w.deleteLater()
    app.sendPostedEvents(None, QEvent.Type.DeferredDelete)

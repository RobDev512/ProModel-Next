import csv
from pathlib import Path
import pytest
from PySide6.QtWidgets import QMessageBox, QLineEdit, QStyleOptionViewItem
from PySide6.QtCore import Qt, QTimer
from test_motor03 import window
from src.promodel_next.motor.simulador import simular
from src.promodel_next.io.project_file import load_project
from src.promodel_next.ui.pages.simulation import Progress


def model():
    return load_project(Path(__file__).resolve().parents[1]/"examples/Reproceso.pmnext")


def test_reproceso():
    r = simular(model(),120)
    assert list(r["rutas"].values()) == [14,10,4]
    assert r["generadas"] == r["salidas"] == 10
    assert r["minutos_traslado"] == pytest.approx({"Fila":14,"Prensa":2})
    assert r == simular(model(),120)


def test_sin_avance():
    p=model()
    for r in p.procesos:
        r.update(operacion="", movimiento="")
    with pytest.raises(ValueError,match="avance"):
        simular(p,120)


@pytest.mark.parametrize("value",["U(3,2)","TRI(1,8,5)","U(2,2)","TRI(3,4)"])
def test_invalida(value):
    p=model()
    p.arribos[0]["frecuencia"]=value
    with pytest.raises(ValueError):
        simular(p,120)


def test_distancia():
    p=model()
    p.entidades[0]["velocidad"]="0"
    with pytest.raises(ValueError,match="velocidad"):
        simular(p,120)


@pytest.mark.parametrize("key,field,value",[("arribos","frecuencia","U(3,7)min"),("procesos","movimiento","MOVE DIST 200")])
def test_celda(window,key,field,value):
    page=window.table_pages[key]
    index=page.table.model().index(0,page.fields.index(field))
    delegate=page.table.itemDelegate()
    editor=delegate.createEditor(page.table.viewport(),QStyleOptionViewItem(),index)
    assert isinstance(editor,QLineEdit)
    page.lock_row(index.data(Qt.UserRole))
    editor.setText(value)
    delegate.setModelData(editor,page.table.model(),index)
    assert getattr(window.project,key)[0][field]==value
    assert window.dirty


def test_error_visible(window):
    p=model()
    p.procesos[2]["regla"]="PROB 25%"
    window.set_project(p)
    window.run_simulation()
    box=window.simulation.findChild(QMessageBox)
    assert box and "100%" in box.text()
    box.accept()


def test_csv(window,tmp_path):
    window.run_simulation()
    report=window.results.report
    assert window.results.views.currentWidget() is report
    assert report.table.rowCount()==1
    assert len(list(report.detail()))==7
    path=tmp_path/"test.csv"
    report.export(path)
    assert list(csv.reader(path.read_text(encoding="utf-8-sig").splitlines()))[1][:3]==["1","Pieza","94"]
    assert not report.chart.grab().isNull()


def test_iconos(window):
    window.run_simulation()
    replay=window.results.replay
    replay.play()
    assert replay.toggle.text()=="" and replay.toggle.toolTip()=="Pausa"
    replay.pause()
    assert replay.toggle.toolTip()=="Reproducir" and not replay.toggle.icon().isNull()


@pytest.mark.parametrize("skip",[True,False])
def test_vivo(window,monkeypatch,skip):
    p=model()
    window.set_project(p)
    sim=window.simulation
    sim.live.setChecked(True)
    sim.initial.setChecked(True)
    sim.duration.setValue(120)
    seen=[]
    def run(dialog):
        assert dialog.live and not dialog.running
        dialog.speed.choose(10)
        for _ in range(500):  # Incluye la transición de cierre.
            dialog.advance()
            seen.append(dialog.now)
            if skip and dialog.now>=6:
                dialog.finish_fast()
            if dialog.done_running:
                break
        assert dialog.done_running and dialog.job.rows[0]==simular(p,120)
        return 1
    monkeypatch.setattr(Progress,"exec",run)
    window.run_simulation()
    assert max(seen)>=6
    assert "5.03" in window.results.summary.text()

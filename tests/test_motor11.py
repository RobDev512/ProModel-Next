from pathlib import Path
import pytest
from PySide6.QtWidgets import QApplication,QLineEdit
from PySide6.QtCore import Qt
from PySide6.QtTest import QTest
from test_motor03 import window
from src.promodel_next.motor.simulador import simular
from src.promodel_next.motor.recursos import Grupo
from src.promodel_next.io.project_file import load_project
from src.promodel_next.ui.pages.playback import Trace
from src.promodel_next.ui.pages.resources import update_resource
from src.promodel_next.ui.theme import get_theme


@pytest.fixture
def team():
    return load_project(Path(__file__).resolve().parent/"fixtures/Cuadrilla.pmnext")


def test_cross_location(team):
    t = Trace()
    r = simular(team,20,registrar=t)
    g = r["recursos"]["Operario"]
    assert g["capturas"] == g["liberaciones"] == 4
    assert g["utilizacion"] == .5 and g["espera_media"] == 2.5
    assert r["tiempo_medio"] == 7.5
    assert t.estado("Operario",.5)==(2,1)
    assert t.estado("Operario",5)==(2,0)
    assert t.estado("Operario",10)==(0,0)
    assert t.estado("Operario",1)==(2,1)


def test_fifo():
    g = Grupo(3,0)
    assert g.solicitar(0,"a",2)
    assert not g.solicitar(1,"b",2)
    assert not g.solicitar(2,"c",1)
    assert list(g.liberar(3,2))==[("b",2),("c",1)]
    assert g.ocupadas==3


@pytest.mark.parametrize("op",["GET 3 Operario","GET 0 Operario","FREE Operario",
    "GET Operario; FREE 2 Operario","GET 2 Operario; GET Operario","USE 3 Operario FOR 5 min"])
def test_invalid(team,op):
    team.procesos[0]["operacion"]=op
    with pytest.raises(ValueError):
        simular(team,20)


def test_exit(team):
    team.procesos[1]["operacion"]="WAIT 1 min"
    with pytest.raises(ValueError,match="EXIT"):
        simular(team,20)


def test_partial_free(team):
    team.arribos[0]["cantidad"]="1"
    team.procesos[1]["operacion"]="free Operario; wait 2 min; FREE 1 Operario"
    g=simular(team,10)["recursos"]["Operario"]
    assert g["utilizacion"]==.2 and g["liberaciones"]==2


def test_use(team):
    team.procesos[0]["operacion"]=""
    team.procesos[1]["operacion"]="USE 2 Operario FOR 4 min"
    assert simular(team,20)["recursos"]["Operario"]["utilizacion"]==.4


def test_rename(team):
    update_resource(team,"Operario","Tecnico",2)
    assert team.procesos[1]["operacion"].endswith("FREE 2 Tecnico")
    assert simular(team,20)["salidas"]==2
    with pytest.raises(ValueError):
        update_resource(team,"Tecnico",None,0)


def test_wait_cycle(team):
    team.procesos[0]["operacion"]="GET Operario; WAIT 1 min; GET Operario"
    with pytest.raises(ValueError,match="Bloqueo"):
        simular(team,20)


@pytest.mark.parametrize("col",[0,1])
def test_editor(window,team,col):
    window.setStyleSheet(get_theme())
    window.set_project(team)
    window.navigation.setCurrentRow(7)
    window.showNormal()
    QApplication.processEvents()
    table=window.resources.table
    table.editItem(table.item(0,col))
    QApplication.processEvents()
    field=table.viewport().findChild(QLineEdit)
    assert field and field.height() >= field.fontMetrics().height()+6
    assert field.text()==table.item(0,col).text()
    QTest.keyClick(field,Qt.Key_Escape)
    window.hide()


def test_graphics(window,team):
    window.set_project(team)
    assert "Operario" in window.workspace_page.resources.bars
    window.run_simulation()
    r=window.results.replay
    bar=r.resources.bars["Operario"]
    r.scrub(25000)
    assert bar.value()==2 and "Cola 1" in bar.format()
    r.scrub(100000)
    assert bar.value()==0
    r.scrub(75000)
    assert bar.value()==2 and "Cola 0" in bar.format()

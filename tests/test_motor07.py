from pathlib import Path

import pytest
from test_motor03 import window
from src.promodel_next.io.project_file import load_project
from src.promodel_next.motor.simulador import simular
from src.promodel_next.ui.pages.playback import Trace


def model(rule="ALT"):
    return load_project(Path(__file__).resolve().parents[1]/"examples"/f"Prensas{rule}.pmnext")


def test_reparto_y_bloqueo():
    p = model()
    r = simular(p, 20)
    assert list(r["rutas"].values()) == [5,5,5,5]
    assert r["tiempo_medio"] == 12
    assert r["utilizacion"] == {"Prensa": .75, "PrensaB": .75}
    assert r["salidas"] == 10


@pytest.mark.parametrize("t", [.5,1,3.99,4,5,9,19,20])
def test_balance(t):
    r = simular(model(), t)
    assert r["generadas"] == sum(r["ocupacion_final"].values()) + r["salidas"] + r["externas"] + r["en_transito"]
    if t < 1:
        assert r["en_transito"] == 2 and r["ocupacion_final"]["Fila"] == 8
        assert r["externas"] == 0


def test_probabilidad():
    p = model("PROB")
    r = simular(p, 120)
    assert r == simular(p, 120, 42)
    assert r != simular(p, 120, 43)
    assert list(r["rutas"].values()) == [12,8,12,8]
    assert r["tiempo_medio"] == 22.8
    p.procesos[2]["operacion"] = "wait 6 min"
    assert simular(p, 120)["rutas"] == r["rutas"]


@pytest.mark.parametrize("campo,valor", [("regla","PROB 25%"),("regla","ALT"),
    ("destino","Prensa"),("movimiento","MOVE FOR -1"),("operacion","wait 3min")])
def test_invalida(campo, valor):
    p = model("PROB")
    p.procesos[1][campo] = valor
    with pytest.raises(ValueError):
        simular(p,120)


def test_rama_incompleta():
    p = model()
    p.procesos.pop()
    with pytest.raises(ValueError, match="ruta incompleta"):
        simular(p, 40)


def test_exit_con_viaje():
    p = model()
    p.arribos[0]["cantidad"] = "1"
    p.procesos[2]["movimiento"] = "MOVE FOR 120 seg"
    assert simular(p,5)["en_transito"] == 1
    assert simular(p,6)["tiempo_medio"] == 6


def test_viaje_aleatorio():
    p = model()
    p.procesos[0]["movimiento"] = "MOVE FOR e(2)min"
    trace = Trace()
    assert simular(p,100,registrar=trace) == simular(p,100)
    assert len(trace.departures) == 10


def test_visor_rutas(window):
    window.set_project(model())
    window.run_simulation()
    r = window.results
    assert r.dashboard.tables[3].item(0,1).text() == "5"
    for mode in (0,1,3,0):
        r.switch(mode)
        assert r.views.currentWidget() is (r.dashboard if mode==3 else r.report)
        assert r.report.kpi.isHidden()==(mode!=0)
        assert len(r.dashboard.tables)==4
    assert r.report.chart.items[1][1]==10


    r.switch(2)
    stage = r.replay.stage
    stage.seek(12)
    assert len(stage.travel) == 2
    stage.fraction = .5
    assert stage.clock() == .5
    assert not stage.grab().isNull()
    r.replay.jump(len(stage.trace.moves))
    assert stage.exits == 10 and not stage.travel
    r.replay.jump(0)
    assert not stage.travel and not stage.exits

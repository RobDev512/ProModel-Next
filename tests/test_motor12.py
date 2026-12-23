from pathlib import Path
from random import Random
import pytest
from test_motor03 import window
from src.promodel_next.io.project_file import load_project
from src.promodel_next.motor.simulador import _tiempo, muestra_tiempo, simular
from src.promodel_next.ui.widgets.time_editor import TimeEditor, split_time

@pytest.mark.parametrize("expr,mean", [
    ("N(5,1)",5), ("GAMMA(2,2)",4), ("WEIBULL(2,5)",4.431),
    ("LOGN(4,0.35)",4.253)])
def test_laws(expr,mean):
    a,b = Random(29),Random(29)
    p,q = _tiempo(expr+" min",1),_tiempo(expr+" seg",1)
    values = [muestra_tiempo(p,a) for _ in range(5000)]
    assert min(values)>0
    assert sum(values)/len(values)==pytest.approx(mean,rel=.04)
    assert [60*muestra_tiempo(q,b) for _ in values]==pytest.approx(values)
    with pytest.raises(ValueError):
        _tiempo(expr,1,constante=True)

@pytest.mark.parametrize("expr",["N(0,1)","N(3,0)","GAMMA(2)","GAMMA(2,-1)","WEIBULL(0,1)","LOGN(1,0)","LOGN(1,2,3)"])
def test_bad_laws(expr):
    with pytest.raises(ValueError):
        _tiempo(expr,1)

def test_example():
    m = load_project(Path(__file__).resolve().parents[1]/"examples/TallerDistribuciones.pmnext")
    a = simular(m,480,42)
    assert a["generadas"]==95 and a["salidas"]==92
    assert a["tiempo_medio"]==simular(m,480,42)["tiempo_medio"]
    assert a["tiempo_medio"]!=simular(m,480,43)["tiempo_medio"]

def test_dialog(window):
    d = TimeEditor(window,"GAMMA(2,2.5) min","min",True)
    assert d.expression.text()=="GAMMA(2, 2.5) min"
    for i in range(8):
        d.family.setCurrentIndex(i)
        assert len(d.hist.values)==512 and d.apply.isEnabled()
    d.fields[0][1].clear()
    assert not d.apply.isEnabled()
    d.deleteLater()

def test_protect_operation():
    assert split_time("GET A; WAIT 5 min; FREE A","operacion")==("GET A; WAIT ","5 min","; FREE A")
    assert split_time("USE A FOR 2 min","operacion")[0]=="USE A FOR "
    with pytest.raises(ValueError):
        split_time("WAIT 2; WAIT 3","operacion")
    with pytest.raises(ValueError):
        split_time("MOVE DIST 4","movimiento")

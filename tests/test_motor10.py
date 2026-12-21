from pathlib import Path
import pytest
from test_motor03 import window
from src.promodel_next.io.project_file import load_project, save_project
from src.promodel_next.motor.simulador import simular
from src.promodel_next.ui.pages.resources import update_resource
from src.promodel_next.ui.widgets.flow_editor import ProcessDialog


@pytest.fixture
def model():
    return load_project(Path(__file__).resolve().parents[1]/"examples/OperarioCompartido.pmnext")


@pytest.mark.parametrize("units,avg,wait,usage",[(1,7.5,2.5,.5),(2,5,0,.25)])
def test_units(model,units,avg,wait,usage):
    model.recursos["Operario"]=units
    r=simular(model,20)
    g=r["recursos"]["Operario"]
    assert r["salidas"]==g["capturas"]==g["liberaciones"]==2
    assert g["disponibles"]==units and r["tiempo_medio"]==avg
    assert g["espera_media"]==wait and g["utilizacion"]==usage


def test_incomplete(model):
    g=simular(model,4)["recursos"]["Operario"]
    assert g["en_cola"]==g["ocupadas"]==g["capturas"]==1
    assert g["utilizacion"]==1 and g["liberaciones"]==0


def test_warm(model):
    g=simular(model,20,calentamiento=3)["recursos"]["Operario"]
    assert g["medidas"]==1 and g["espera_media"]==2
    assert g["utilizacion"]==pytest.approx(7/17)


def test_blocked(model):
    model.locaciones[1]["capacidad"]="1"
    model.procesos[0]["operacion"]="USE Operario FOR 1 min"
    model.procesos[1]["operacion"]="WAIT 10 min"
    r=simular(model,3)
    assert r["ocupacion_final"]=={"Fila":1,"Prensa":1}
    assert r["recursos"]["Operario"]["liberaciones"]==2


def test_shared(model):
    model.procesos[0]["operacion"]="USE operario FOR 2 min"
    r=simular(model,20)
    assert r["recursos"]["Operario"]["capturas"]==4
    assert r["tiempo_medio"]==11.5


def test_unknown(model):
    model.recursos.clear()
    with pytest.raises(ValueError,match="inexistente"):
        simular(model,20)


@pytest.mark.parametrize("bad",[0,-1,True,10000,"1"])
def test_invalid(model,bad):
    model.recursos["Operario"]=bad
    with pytest.raises(ValueError):
        model.to_dict()


def test_edit(model,tmp_path):
    with pytest.raises(ValueError):
        update_resource(model,"Operario",None,0)
    update_resource(model,"Operario","Tecnico",2)
    assert model.procesos[1]["operacion"]=="USE Tecnico FOR 5 min"
    save_project(model,tmp_path/"test.pmnext")
    assert load_project(tmp_path/"test.pmnext")==model


def test_ui(window,model,tmp_path):
    window.set_project(model)
    page=window.resources
    page.name.setText("Ayudante")
    page.add()
    assert window.dirty and model.recursos["Ayudante"]==1
    page.table.item(0,1).setText("2")
    assert model.recursos["Operario"]==2
    d=ProcessDialog(window,model,1)
    d.recurso.setCurrentIndex(0)
    assert d.operacion.text()=="WAIT 5 min"
    d.recurso.setCurrentText("Operario")
    assert d.operacion.text()=="USE Operario FOR 5 min"
    d.reject()
    window.simulation.count.setValue(2)
    window.run_simulation()
    assert window.results.dashboard.tables[-1].rowCount()==4
    report=window.results.report
    report.export(tmp_path/"res.csv",True)
    assert "Operario" in (tmp_path/"res.csv").read_text(encoding="utf-8-sig")
    page.table.item(0,1).setText("3")
    assert window.results.source is None

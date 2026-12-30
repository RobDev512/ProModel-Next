import pytest
from PySide6.QtWidgets import QPushButton,QDialog,QLineEdit
from PySide6.QtGui import QImage
from src.promodel_next.ui.pages import decor
from src.promodel_next.io.project_file import load_project,save_project
from src.promodel_next.ui.pages.simulation import Progress
from src.promodel_next.models.decoration import validate


def sample(kind="Texto"):
    return dict(x=3,y=-50,w=200,h=80,text="Inspección",kind=kind,color="#76abff",size=19,png="")


@pytest.mark.parametrize("kind",decor.KINDS)
def test_portable(window,tmp_path,kind):
    p = window.project
    d = sample(kind)
    if kind=="Variable":
        p.variables["Inspección"] = dict(tipo="Entera",inicial=0)
    if kind=="Imagen":
        path = tmp_path/"logo.png"
        image = QImage(1200,600,QImage.Format_ARGB32)
        image.fill(0xff124575)
        assert image.save(str(path))
        d["png"] = decor.encode(path)
        path.unlink()
        assert decor.picture(d["png"]).width()==1024
    p.decoraciones.append(d)
    path = tmp_path/"prueba.pmnext"
    save_project(p,path)
    loaded = load_project(path)
    assert loaded.decoraciones == [d]
    window.set_project(loaded)
    page = window.workspace_page
    layer = next(x for x in page.scene.items() if isinstance(x,decor.LayerItem))
    assert not page.view.grab().isNull()
    page.display.setCurrentText("Esquemático")
    assert not layer.isVisible()
    page.display.setCurrentText("Gráfico")
    assert layer.isVisible()


def test_edit(window,monkeypatch):
    page = window.workspace_page
    def accept(dialog):
        dialog.findChild(QLineEdit).setText("Taller")
        next(b for b in dialog.findChildren(QPushButton) if b.text()=="Guardar").click()
        return dialog.result()
    monkeypatch.setattr(QDialog,"exec",accept)
    page.decor_button.click()
    p = window.project
    assert p.decoraciones[0]["text"]=="Taller" and window.dirty
    page.undo()
    assert not p.decoraciones
    page.redo()
    assert len(p.decoraciones)==1
    monkeypatch.setattr(QDialog,"exec",lambda dlg:2)
    decor.edit(page,0)
    assert not p.decoraciones


@pytest.mark.parametrize("bad",[dict(w=0),dict(kind="Imagen",png="bad"),dict(size=True),dict(x=999999)])
def test_invalid(bad):
    with pytest.raises(ValueError):
        validate([sample()|bad])


def test_indicators(window,monkeypatch):
    p = window.project
    p.decoraciones = [sample()]
    p.graficos[p.locaciones[1]["id"]] = {"items":[["Contador",2000,5000,""],["Estado",5000,5000,""],["Medidor",8000,5000,""]]}
    window.set_project(p)
    window.simulation.live.setChecked(True)
    window.simulation.count.setValue(2)
    def execute(dialog):
        assert dialog.stage.decorations == p.decoraciones
        dialog.finish_fast()
        while not dialog.done_running:
            dialog.advance()
        return 1
    monkeypatch.setattr(Progress,"exec",execute)
    window.run_simulation()
    stage = window.results.replay.stage
    assert stage.decorations == p.decoraciones
    stage.at_time(0)
    a = stage.grab().toImage()
    stage.at_time(480)
    assert len(stage.contents["Prensa"]) == 1
    assert stage.grab().toImage()!=a
    assert stage.exits == 94
    replay = window.results.replay
    assert replay.replica.count()==2
    replay.replica.setCurrentIndex(1)
    assert stage.index==0 and not stage.contents["Prensa"]
    stage.at_time(480)
    assert stage.exits > 0
    before = stage.clock(), stage.exits
    for mode in ["Gráfico","Esquemático","Híbrido"]:
        replay.display.setCurrentText(mode)
        assert not stage.grab().isNull()
    assert before == (stage.clock(),stage.exits)


def test_move(window):
    from PySide6.QtTest import QTest
    from PySide6.QtCore import Qt,QPoint
    p = window.project
    page = window.workspace_page
    p.decoraciones = [sample()]
    page.set_project(p)
    page.graph_exit()
    layer = next(i for i in page.scene.items() if isinstance(i,decor.LayerItem))
    page.view.centerOn(layer)
    start = page.view.mapFromScene(layer.sceneBoundingRect().center())
    end = start+QPoint(35,15)
    viewport = page.view.viewport()
    QTest.mousePress(viewport,Qt.LeftButton,pos=start)
    QTest.mouseMove(viewport,end)
    QTest.mouseRelease(viewport,Qt.LeftButton,pos=end)
    assert p.decoraciones[0]["x"]!=3
    page.undo()
    assert p.decoraciones[0]["x"]==3

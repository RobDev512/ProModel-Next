from pathlib import Path
import pytest
from PySide6.QtCore import Qt
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication, QDialog, QToolButton, QPushButton, QListWidget
from src.promodel_next.ui.pages import decor
from src.promodel_next.ui.pages.simulation import Replicas, Stage
from src.promodel_next.io.project_file import load_project
from src.promodel_next.models.builder import editar
from src.promodel_next.ui import removal


def show(w,page):
    w.show()
    w.navigation.setCurrentRow(w.stack.indexOf(page))
    w.activateWindow()
    QApplication.processEvents()


def test_shared_keys(window):
    p = window.project
    page = window.table_pages["locaciones"]
    show(window,page)
    editar(p,"locaciones",None,"Zona 3")
    window.on_catalog_changed()
    window.resources.apply(None,"Equipo",2)
    table = page.table
    table.setFocus()
    QTest.keyClick(table,Qt.Key_Z,Qt.ControlModifier)
    assert not p.recursos and len(p.locaciones)==3
    QTest.keyClick(table,Qt.Key_Z,Qt.ControlModifier)
    assert len(p.locaciones)==2 and table.rowCount()==2
    QTest.keyClick(table,Qt.Key_Z,Qt.ControlModifier|Qt.ShiftModifier)
    assert len(p.locaciones)==3 and table.rowCount()==3
    window.workspace_page.redo()
    assert p.recursos=={"Equipo":2}
    window.workspace_page.undo()
    window.resources.apply(None,"Otro",3)
    assert not window.workspace_page.redo_stack


@pytest.mark.parametrize("name",["arribos","procesos"])
def test_table_delete(window,monkeypatch,name):
    page = window.table_pages[name]
    show(window,page)
    table = page.table
    table.setCurrentCell(0,0)
    table.setFocus()
    count = table.rowCount()
    monkeypatch.setattr(removal,"confirm",lambda *_:False)
    QTest.keyClick(table,Qt.Key_Delete)
    assert table.rowCount()==count
    monkeypatch.setattr(removal,"confirm",lambda *_:True)
    QTest.keyClick(table,Qt.Key_Delete)
    assert table.rowCount()==count-1
    window.workspace_page.undo()
    assert table.rowCount()==count


def test_delete_layer(window,monkeypatch):
    window.set_project(load_project(Path("src/promodel_next/ayuda/ejemplos/ZonaProduccion.pmnext")))
    w = window.workspace_page
    show(window,w)
    w.graph_exit()
    w.view.setFocus()
    n = len(window.project.decoraciones)
    layer = next(i for i in w.scene.items() if isinstance(i,decor.LayerItem))
    layer.setSelected(True)
    QTest.keyClick(w.view,Qt.Key_Delete)
    assert len(window.project.decoraciones)==n-1
    w.undo()
    assert len(window.project.decoraciones)==n
    w.nodes["arrival",0].setSelected(True)
    monkeypatch.setattr(removal,"confirm",lambda *_:False)
    w.delete_selection()
    assert window.project.arribos
    monkeypatch.setattr(removal,"confirm",lambda *_:True)
    w.delete_selection()
    assert not window.project.arribos


def test_palette(window,monkeypatch):
    def choose(dlg):
        tiles = dlg.findChildren(QToolButton)
        assert len(tiles)==9 and all(not b.icon().isNull() for b in tiles)
        if dlg.findChild(QListWidget,"decorations"):
            assert dlg.findChild(QListWidget,"decorations").count()==1
            return 0
        next(b for b in tiles if b.text()=="Flecha").click()
        assert len(dlg.findChildren(decor.Stepper))==5
        next(b for b in dlg.findChildren(QPushButton) if b.text()=="Guardar").click()
        return dlg.result()
    monkeypatch.setattr(QDialog,"exec",choose)
    page = window.workspace_page
    decor.manage(page)
    assert window.project.decoraciones[0]["kind"]=="Flecha"
    decor.manage(page)


def test_transition(window):
    p = load_project(Path("src/promodel_next/ayuda/ejemplos/ZonaProduccion.pmnext"))
    window.set_project(p)
    job = Replicas(p,480,0,42,1)
    job.coords = {k:(v.x(),v.y()) for k,v in window.workspace_page.nodes.items()}
    job.run()
    stage = Stage()
    stage.load(job)
    for i in range(1,len(stage.trace.moves)+1):
        stage.seek(i)
        if "Prensa" in stage.transitions:
            break
    t = stage.transitions["Prensa"][0]
    assert stage.indicator("Prensa",t)[0]==0
    assert stage.indicator("Prensa",t+.08)[0]==pytest.approx(.5)
    assert stage.indicator("Prensa",t+.17)[0]==1
    assert not stage.grab().isNull()
    stage.snap_indicators()
    assert not stage.pulse.isActive()
    stage.seek(len(stage.trace.moves))
    assert stage.exits==94
    stage.rewind()
    assert not stage.transitions and not stage.contents["Prensa"]


def test_exit_route(window,monkeypatch):
    w = window.workspace_page
    old = window.project.to_dict()
    w.nodes["exit",0].setSelected(True)
    monkeypatch.setattr(removal,"confirm",lambda *_:False)
    w.delete_selection()
    assert window.project.to_dict()==old
    monkeypatch.setattr(removal,"confirm",lambda *_:True)
    w.delete_selection()
    assert all(r["destino"]!="EXIT" for r in window.project.procesos)
    w.undo()
    assert window.project.to_dict()==old


def test_rename_resource(window):
    window.set_project(load_project(Path("tests/fixtures/Cuadrilla.pmnext")))
    old = window.project.to_dict()
    window.resources.apply("Operario","Tecnico",3)
    changed = window.project.to_dict()
    assert "Tecnico" in window.project.recursos
    window.workspace_page.undo()
    assert window.project.to_dict()==old
    window.workspace_page.redo()
    assert window.project.to_dict()==changed

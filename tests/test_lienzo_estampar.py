import pytest
from PySide6.QtCore import Qt, QPoint, QPointF, QEvent, QMimeData
from PySide6.QtGui import QColor, QWheelEvent, QDragEnterEvent, QDragLeaveEvent
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication, QColorDialog
from src.promodel_next.ui.pages.workspace_page import WorkspacePage
from src.promodel_next.ui.widgets.catalog_editor import CatalogEditor
from src.promodel_next.models.project import Project
from src.promodel_next.models.builder import editar
from src.promodel_next.models.graphics import figure_to_item


@pytest.fixture
def canvas():
    app = QApplication.instance() or QApplication([])
    w = WorkspacePage()
    p = Project()
    editar(p, "locaciones", None, "Fila")
    editar(p, "entidades", None, "Pieza")
    w.resize(980, 800)
    w.set_project(p)
    w.catalog_changed.connect(lambda: w.set_project(w.project))
    w.show()
    w.activateWindow()
    app.processEvents()
    yield w
    w.close()
    w.deleteLater()
    app.processEvents()


def click(w, x=190):
    n = w.nodes["location", 0]
    pos = w.view.mapFromScene(n.mapToScene(QPointF(x,45)))
    QTest.mouseClick(w.view.viewport(), Qt.LeftButton, pos=pos)


def test_erase(canvas):
    w = canvas
    w.graph_buttons["Punto de entidad"].click()
    click(w,170)
    click(w,210)
    w.graph_buttons["Borrar componente"].click()
    click(w,80)
    click(w,170)
    assert w.graph_active and len(w.nodes["location",0].spec["items"]) == 1
    click(w,210)
    assert not w.graph_active and not w.nodes["location",0].spec["items"]


def test_stamp_paint_escape(canvas, monkeypatch):
    w = canvas
    grid = w.quick_figures
    QTest.mouseClick(grid.viewport(), Qt.LeftButton, pos=grid.visualItemRect(grid.item(0)).center())
    key = grid.item(0).data(Qt.UserRole)
    click(w)
    def entity():
        cards = w.entity_cards
        QTest.mouseClick(cards.viewport(), Qt.LeftButton, pos=cards.visualItemRect(cards.item(0)).center())
    entity()
    assert list(w.project.figuras.values()) == [key,key]
    monkeypatch.setattr(QColorDialog, "getColor", lambda *args: QColor("#ff0022"))
    w.graph_buttons["Color"].click()
    click(w)
    entity()
    assert len(w.project.graficos) == 2
    w.graph_buttons["Original"].click()
    click(w)
    entity()
    assert not w.project.graficos
    QTest.keyClick(w.view.viewport(), Qt.Key_Escape)
    assert not w.graph_active


def test_direct_location(canvas, monkeypatch):
    w = canvas
    w.choose_graph_tool("box")
    pt = QPoint(60,60)
    pos = w.view.mapToScene(pt)
    monkeypatch.setattr(CatalogEditor, "exec", lambda dialog: 0)
    QTest.mouseClick(w.view.viewport(), Qt.LeftButton, pos=pt)
    assert len(w.project.locaciones) == 1
    def submit(dialog):
        assert dialog.figure == "box"
        dialog.nombre.setText("Otra")
        dialog.aplicar(False)
        return dialog.result()
    monkeypatch.setattr(CatalogEditor, "exec", submit)
    QTest.mouseClick(w.view.viewport(), Qt.LeftButton, pos=pt)
    assert w.project.figuras[w.project.locaciones[-1]["id"]] == "box"
    assert w.nodes["location",1].pos() == pos - QPointF(122,47)


def test_wheel_and_leave(canvas):
    view = canvas.view
    def scroll(x,y,mod=Qt.NoModifier):
        event = QWheelEvent(QPointF(50,50),QPointF(50,50),QPoint(),QPoint(x,y),Qt.NoButton,mod,Qt.NoScrollPhase,False)
        QApplication.sendEvent(view.viewport(),event)
    zoom = view.transform().m11()
    before = view.mapToScene(QPoint())
    scroll(0,-120)
    scroll(-120,0)
    QTest.qWait(180)
    after = view.mapToScene(QPoint())
    assert after.x()!=before.x() and after.y()!=before.y()
    assert view.transform().m11()==zoom
    scroll(0,-120,Qt.ControlModifier)
    QTest.qWait(100)
    assert view.transform().m11()<zoom
    data = QMimeData()
    data.setData("application/x-pmnext-component", b"Estado")
    QApplication.sendEvent(view.viewport(),QDragEnterEvent(QPointF(1,1),Qt.CopyAction,data,Qt.LeftButton,Qt.NoModifier))
    assert canvas.custom_drag
    QApplication.sendEvent(view.viewport(),QDragLeaveEvent())
    assert not canvas.custom_drag


def test_empty_entity_strip(canvas, monkeypatch):
    w = canvas
    w.set_project(Project())
    QApplication.processEvents()
    assert w.entity_cards.isVisible()
    w.choose_graph_tool("gear")
    def submit(dialog):
        assert dialog.tabla == "entidades" and dialog.figure == "gear"
        dialog.nombre.setText("Engrane")
        dialog.aplicar(False)
        return dialog.result()
    monkeypatch.setattr(CatalogEditor, "exec", submit)
    strip = w.entity_cards.viewport()
    QTest.mouseClick(strip, Qt.LeftButton, pos=strip.rect().center())
    assert not w.project.locaciones and not w.project.posiciones_graficas
    assert w.project.figuras[w.project.entidades[0]["id"]] == "gear"


@pytest.mark.parametrize("area", ["locaciones", "entidades"])
def test_empty_drop(canvas, monkeypatch, area):
    from PySide6.QtGui import QDropEvent
    from src.promodel_next.ui.widgets.gallery import MIME
    w = canvas
    calls = []
    monkeypatch.setattr(w, "open_catalog", lambda table, **kw: calls.append((table, kw)))
    class Drop(QDropEvent):
        def source(self):
            return w.quick_figures
    data = QMimeData()
    data.setData(MIME, b"box")
    location = area == "locaciones"
    target = (w.view if location else w.entity_cards).viewport()
    point = QPoint(60,60) if location else target.rect().center()
    event = Drop(QPointF(point),Qt.CopyAction,data,Qt.LeftButton,Qt.NoModifier)
    assert w.eventFilter(target,event) and event.isAccepted()
    QApplication.processEvents()
    assert calls == [(area, dict(figure="box",position=w.view.mapToScene(point) if location else None))]


def test_original_region(canvas):
    w = canvas
    uid = w.project.locaciones[0]["id"]
    w.project.figuras[uid] = "box"
    # Mismas posiciones que en VB15, expresadas con coordenadas del esquema 7.
    a, b = figure_to_item(50,48), figure_to_item(20,20)
    w.project.graficos[uid] = dict(color="#335577",items=[
        ["Punto de entidad",*a,""],["Región",*a,""],["Región",*b,""]])
    w.set_project(w.project)
    w.choose_graph_tool("Original")
    click(w,213)
    spec = w.project.graficos[uid]
    assert spec["items"] == [["Punto de entidad",*a,""],["Región",*b,""]]
    assert spec["color"] == "#335577"
    click(w,196)
    assert "color" not in w.project.graficos[uid]
    assert len(w.project.graficos[uid]["items"]) == 2

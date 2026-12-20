from PySide6.QtCore import Qt, QPoint, QPointF
from PySide6.QtGui import QWheelEvent
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication
from src.promodel_next.ui.pages.workspace_page import WorkspacePage
from src.promodel_next.models.project import Project


def test_motion_and_overlay():
    app = QApplication.instance() or QApplication([])
    w = WorkspacePage()
    w.resize(1250,800)
    w.set_project(Project())
    w.show()
    app.processEvents()
    v = w.view
    top = w.new_location.pos()
    QTest.qWait(80)
    before = v.mapToScene(QPoint())
    for delta in (QPoint(20,-12), QPoint(7,-5)):
        event = QWheelEvent(QPointF(200,150), QPointF(),delta,QPoint(), Qt.NoButton, Qt.NoModifier,Qt.ScrollUpdate,False)
        QApplication.sendEvent(v.viewport(),event)
    # Both axes must move before another event-loop iteration.
    assert (v.mapToScene(QPoint())-before).toPoint() == QPoint(-27,17)
    start = v.transform().m11()
    anchor = QPoint(240, 185)
    fixed = v.mapToScene(anchor)
    v.zoom_by(1.2,anchor)
    v.zoom_by(1.2,anchor)
    QTest.qWait(65)
    assert start < v.transform().m11() < start*1.44
    QTest.qWait(420)
    assert abs(v.transform().m11()-start*1.44)<0.0001
    assert (v.mapFromScene(fixed)-anchor).manhattanLength()<=2
    assert w.new_location.isVisible() and w.new_location.pos()==top
    w.close()


def test_new_location_button(monkeypatch):
    app = QApplication.instance() or QApplication([])
    w = WorkspacePage()
    w.set_project(Project())
    seen = []
    monkeypatch.setattr(w,"open_catalog",lambda table,figure: seen.append((table,figure)))
    w.new_location.click()
    w.choose_graph_tool("box")
    w.new_location.click()
    assert seen == [("locaciones",None),("locaciones","box")]
    w.close()

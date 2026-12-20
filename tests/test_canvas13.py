from PySide6.QtCore import Qt, QPoint
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication
from src.promodel_next.ui.pages.workspace_page import WorkspacePage
from src.promodel_next.models.project import Project
from src.promodel_next.models.builder import editar


def setup_page():
    app = QApplication.instance() or QApplication([])
    w = WorkspacePage()
    p = Project()
    editar(p, "locaciones", None, "Prensa")
    w.resize(1080, 800)
    w.set_project(p)
    w.show()
    app.processEvents()
    return app, w


def test_toggle_figure():
    app, w = setup_page()
    grid = w.quick_figures
    point = grid.visualItemRect(grid.item(0)).center()
    for active in (True, False, True):
        QTest.mouseClick(grid.viewport(), Qt.LeftButton, pos=point)
        assert bool(grid.selectedItems()) == active
        assert w.graph_active == active
    QTest.mouseDClick(grid.viewport(), Qt.LeftButton, pos=point)
    QTest.mouseRelease(grid.viewport(), Qt.LeftButton, pos=point)
    assert not w.graph_active
    w.close()


def test_pan_over_node():
    app, w = setup_page()
    hand = w.graph_buttons["Mover lienzo"]
    hand.click()
    assert hand.isChecked() and not w.view.isInteractive()
    n = w.nodes["location", 0]
    start = n.pos()
    pt = w.view.mapFromScene(n.sceneBoundingRect().center())
    origin = w.view.mapToScene(QPoint())
    target = w.view.viewport()
    QTest.mousePress(target, Qt.LeftButton, pos=pt)
    QTest.mouseMove(target, pt + QPoint(64, 38))
    QTest.mouseRelease(target, Qt.LeftButton, pos=pt + QPoint(64,38))
    assert n.pos() == start and origin != w.view.mapToScene(QPoint())
    QTest.keyClick(target, Qt.Key_Escape)
    assert w.view.isInteractive() and not hand.isChecked()
    assert w.gallery_button.width() == w.quick_figures.width() > w.gallery_button.height()
    w.close()


def test_restorable_window():
    from src.promodel_next.ui.main_window import MainWindow
    app = QApplication.instance() or QApplication([])
    w = MainWindow()
    w.showMaximized()
    app.processEvents()
    assert not w.window_header.title_bar.maximize_button.isHidden()
    w.showNormal()
    app.processEvents()
    assert not w.isMaximized()
    w.resize(100,100)
    assert w.width() >= w.minimumWidth() and w.height() >= w.minimumHeight()
    w.hide()
    w.deleteLater()

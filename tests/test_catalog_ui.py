import pytest
from PySide6.QtCore import Qt, QTimer
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication, QPushButton
from src.promodel_next.ui.pages.workspace_page import WorkspacePage
from src.promodel_next.ui.widgets.catalog_editor import CatalogEditor
from src.promodel_next.models.builder import editar
from src.promodel_next.models.project import Project


@pytest.fixture
def page():
    app = QApplication.instance() or QApplication([])
    p = Project()
    editar(p, "locaciones", None, "Fila")
    editar(p, "locaciones", None, "Prensa")
    editar(p, "entidades", None, "Pieza")
    w = WorkspacePage()
    w.resize(940, 640)
    w.set_project(p)
    w.show()
    app.processEvents()
    yield w
    w.close()


def test_ignorar_seleccion(page):
    page.nodes["location", 1].setSelected(True)
    result = []

    def check():
        dialog = QApplication.activeModalWidget()
        result.append((dialog.indice, dialog.nombre.text()))
        dialog.reject()

    QTimer.singleShot(0, check)
    page.catalog.findChildren(QPushButton)[0].click()
    assert result == [(None, "")]


@pytest.mark.parametrize("tipo", ["entidad", "locacion"])
def test_doble_clic(page, tipo):
    seen = []

    def check():
        dialog = QApplication.activeModalWidget()
        seen.append(dialog.nombre.text())
        dialog.reject()

    if tipo == "entidad":
        view = page.entity_cards
        pos = view.visualItemRect(view.item(0)).center()
    else:
        view = page.view
        pos = view.mapFromScene(page.nodes["location", 1].sceneBoundingRect().center())
    QTest.mouseClick(view.viewport(), Qt.LeftButton, pos=pos)
    QTimer.singleShot(0, check)
    QTest.mouseDClick(view.viewport(), Qt.LeftButton, pos=pos)
    assert seen == ["Pieza" if tipo == "entidad" else "Prensa"]


@pytest.mark.parametrize("accion", ["esc", "x", "cancelar"])
def test_descartar(page, accion):
    d = CatalogEditor(page, "entidades", 0)
    d.show()
    d.nombre.setText("Otra")
    QTimer.singleShot(0, lambda: QApplication.activeModalWidget().defaultButton().click())
    if accion == "esc":
        QTest.keyClick(d, Qt.Key_Escape)
    elif accion == "x":
        d.close()
    else:
        d.cancelar.click()
    assert d.isVisible() and d.nombre.text() == "Otra"
    QTimer.singleShot(0, lambda: next(b for b in QApplication.activeModalWidget().buttons()
                                     if b.text() == "Descartar cambios").click())
    d.reject()
    assert not d.isVisible() and page.project.entidades[0]["nombre"] == "Pieza"


def test_campos(page):
    d = CatalogEditor(page, "locaciones", 0)
    d.inputs["unidades"].setText("3")
    d.inputs["reglas"].setText("FIFO")
    d.guardar.click()
    assert page.project.locaciones[0]["reglas"] == "FIFO"
    assert page.project.locaciones[0]["unidades"] == "3"


def test_tabla_ordenada(page):
    from src.promodel_next.ui.main_window import MainWindow
    w = MainWindow()
    w.set_project(page.project)
    t = w.table_pages["locaciones"].table
    t.sortItems(0, Qt.DescendingOrder)
    seen = []
    w.workspace_page.open_catalog = lambda tabla, i: seen.append((tabla, i))
    t.itemDoubleClicked.emit(t.item(0, 1))
    assert seen == [("locaciones", 1)]
    w.deleteLater()

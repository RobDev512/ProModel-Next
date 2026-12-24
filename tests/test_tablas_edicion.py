import pytest
from PySide6.QtCore import Qt, QTimer, QPoint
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
    QTest.mouseDClick(page.view.viewport(), Qt.LeftButton, pos=page.view.viewport().rect().topLeft() + QPoint(20, 20))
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


@pytest.fixture
def window(page):
    from src.promodel_next.ui.main_window import MainWindow
    w = MainWindow()
    w.set_project(page.project)
    w.stack.setCurrentWidget(w.table_pages["locaciones"])
    w.show()
    QApplication.processEvents()
    yield w
    w.hide()
    w.deleteLater()


def insertar(w, tabla, fila, col, valor, tecla=Qt.Key_Return):
    from PySide6.QtWidgets import QLineEdit
    page = w.table_pages[tabla]
    w.stack.setCurrentWidget(page)
    QApplication.processEvents()
    t = page.table
    pos = t.visualItemRect(t.item(fila, col)).center()
    QTest.mouseClick(t.viewport(), Qt.LeftButton, pos=pos)
    editor = QApplication.focusWidget()
    assert isinstance(editor, QLineEdit)
    assert QApplication.activeModalWidget() is None
    editor.selectAll()
    QTest.keyClicks(editor, valor)
    if tecla:
        QTest.keyClick(editor, tecla)
        QApplication.processEvents()


def test_tabla_ordenada(window):
    t = window.table_pages["locaciones"].table
    t.sortItems(0, Qt.DescendingOrder)
    insertar(window, "locaciones", 0, 0, "Almacen")
    assert window.project.locaciones[1]["nombre"] == "Almacen"
    assert t.item(1, 0).text() == "Almacen"
    assert window.workspace_page.nodes["location", 1].name == "Almacen"
    assert window.dirty


@pytest.mark.parametrize("col,text", [(0,"Prensa"), (1,"0"), (2,"-1")])
def test_invalido(window, col, text):
    page = window.table_pages["locaciones"]
    page.table.sortItems(0, Qt.AscendingOrder)
    old = page.table.item(0,col).text()
    insertar(window, "locaciones", 0, col, text)
    assert page.table.item(0,col).text() == old
    assert "anterior" in page.note.text()
    assert page.warning.isVisible()
    page.warning.accept()
    assert not window.dirty


def test_cancelar_celda(window):
    insertar(window, "entidades", 0, 0, "Otra", Qt.Key_Escape)
    assert not window.dirty and window.project.entidades[0]["nombre"] == "Pieza"


def test_tab_celda(window):
    insertar(window, "entidades", 0, 1, "150", Qt.Key_Tab)
    assert window.project.entidades[0]["velocidad"] == "150"
    assert window.table_pages["entidades"].table.currentColumn() == 2


def test_guardar_edicion_activa(window, tmp_path):
    from src.promodel_next.io.project_file import load_project
    window.project_path = tmp_path / "modelo.pmnext"
    insertar(window, "entidades", 0, 0, "Caja", None)
    assert window.save_current_project()
    assert load_project(window.project_path).entidades[0]["nombre"] == "Caja"

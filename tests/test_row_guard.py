import pytest
from PySide6.QtCore import Qt
from PySide6.QtWidgets import QApplication, QLineEdit, QMessageBox
from PySide6.QtTest import QTest
from src.promodel_next.ui.pages.project_pages import TablePage
from src.promodel_next.models.project import Project
from src.promodel_next.models.builder import editar


@pytest.fixture(params=["locaciones", "entidades"])
def catalog(request):
    app = QApplication.instance() or QApplication([])
    p = Project()
    page = TablePage(request.param)
    for name in ("A", "B"):
        editar(p, page.key, None, name)
    page.set_project(p)
    page.resize(1050, 500)
    page.show()
    app.processEvents()
    yield page
    page.close()


def click(page, row, col):
    t = page.table
    QTest.mouseClick(t.viewport(), Qt.LeftButton, pos=t.visualItemRect(t.item(row, col)).center())
    QApplication.processEvents()


def type_value(text):
    e = QApplication.focusWidget()
    assert isinstance(e, QLineEdit)
    e.selectAll()
    QTest.keyClicks(e, text)
    return e


def test_bloqueo(catalog):
    click(catalog, 0, 1)
    e = type_value("23")
    click(catalog, 1, 1)
    assert catalog.table.currentRow() == 0
    assert catalog.locked is not None
    assert QApplication.focusWidget() is e
    QTest.keyClick(QApplication.focusWidget(), Qt.Key_Return)
    QApplication.processEvents()
    click(catalog, 1, 1)
    assert catalog.table.currentRow() == 1
    assert catalog.table.item(0, 1).text() == "23"


def test_tab_circular(catalog):
    click(catalog, 0, catalog.fields.index("costos"))
    QTest.keyClick(type_value("34"), Qt.Key_Tab)
    QApplication.processEvents()
    assert catalog.table.currentColumn() == 0
    assert catalog.table.currentRow() == 0
    click(catalog, 1, 1)
    assert catalog.table.currentRow() == 0
    QTest.keyClick(QApplication.focusWidget(), Qt.Key_Escape)
    QApplication.processEvents()
    assert catalog.locked is None


def test_aviso(catalog):
    click(catalog, 0, 0)
    old = catalog.table.item(0, 0).text()
    QTest.keyClick(type_value("EXIT"), Qt.Key_Return)
    QApplication.processEvents()
    box = QApplication.activeModalWidget()
    assert isinstance(box, QMessageBox)
    assert "Nombre" in box.text() and old in box.text()
    assert "EXIT" in box.informativeText()
    box.accept()
    assert catalog.table.item(0, 0).text() == old


def test_escape_tras_clic_accidental(catalog):
    old = catalog.table.item(0, 1).text()
    click(catalog, 0, 1)
    e = type_value("25")
    click(catalog, 1, 1)
    QTest.keyClick(e, Qt.Key_Escape)
    QApplication.processEvents()
    assert catalog.table.item(0, 1).text() == old
    assert catalog.locked is None


def test_misma_fila(catalog):
    click(catalog, 0, 1)
    type_value("22")
    click(catalog, 0, 2)
    assert catalog.table.item(0, 1).text() == "22"
    assert catalog.table.currentColumn() == 2
    assert isinstance(QApplication.focusWidget(), QLineEdit)
    assert catalog.locked is not None

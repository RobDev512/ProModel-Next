import pytest
from PySide6.QtCore import Qt
from PySide6.QtWidgets import QApplication, QMessageBox
from PySide6.QtTest import QTest

from src.promodel_next.models.builder import editar
from src.promodel_next.models.project import Project
from src.promodel_next.ui.pages.project_pages import TablePage


@pytest.mark.parametrize("tabla,campo,valor", [
    ("entidades", "velocidad", "-5"),
    ("entidades", "velocidad", "0.00"),
    ("entidades", "velocidad", "NaN"),
    ("entidades", "costos", "-50"),
    ("locaciones", "costos", "-1"),
    ("locaciones", "costos", "1,2.3"),
])
def test_rechazo_sin_cambios(tabla, campo, valor):
    p = Project()
    with pytest.raises(ValueError):
        editar(p, tabla, None, "A", **{campo: valor})
    assert getattr(p, tabla) == []
    editar(p, tabla, None, "A", **{campo: "25"})
    with pytest.raises(ValueError):
        editar(p, tabla, 0, "B", **{campo: valor})
    assert getattr(p, tabla)[0][campo] == "25"
    assert getattr(p, tabla)[0]["nombre"] == "A"


def test_opcionales_y_decimales():
    p = Project()
    editar(p, "entidades", None, "Engrane", velocidad="0,5", costos="0")
    assert p.entidades[0]["velocidad"] == "0.5"
    assert p.entidades[0]["costos"] == "0"
    editar(p, "entidades", 0, "Engrane", velocidad="", costos=" ")
    assert p.entidades[0]["velocidad"] == p.entidades[0]["costos"] == ""


def test_corregir_anteriores():
    p = Project()
    editar(p, "entidades", None, "Engrane")
    p.entidades[0].update(velocidad="-5", costos="-50")
    editar(p, "entidades", 0, "Engrane", velocidad="150", costos="-50")
    editar(p, "entidades", 0, "Engrane", velocidad="150", costos="25")
    assert p.entidades[0]["velocidad"] == "150"
    assert p.entidades[0]["costos"] == "25"


@pytest.mark.parametrize("col,valor", [(1, "-5"), (3, "-50")])
def test_avisos_engrane(col, valor):
    app = QApplication.instance() or QApplication([])
    p = Project()
    editar(p, "entidades", None, "Engrane", velocidad="150", costos="25")
    page = TablePage("entidades")
    page.set_project(p)
    page.resize(1000, 500)
    page.show()
    app.processEvents()
    table = page.table
    cell = table.item(0, col)
    old = cell.text()
    QTest.mouseClick(table.viewport(), Qt.LeftButton, pos=table.visualItemRect(cell).center())
    editor = app.focusWidget()
    editor.selectAll()
    QTest.keyClicks(editor, valor)
    QTest.keyClick(editor, Qt.Key_Return)
    app.processEvents()
    box = app.activeModalWidget()
    assert isinstance(box, QMessageBox) and "Engrane" in box.text()
    assert cell.text() == old
    box.accept()
    page.close()

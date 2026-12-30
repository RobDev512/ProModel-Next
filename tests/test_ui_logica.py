"""Variables y lógica: pestañas, fichas y editor. Resultados y animación de lo que cambia de piezas."""
import csv

import pytest
from PySide6.QtCore import Qt
from PySide6.QtWidgets import QApplication, QDialog

from src.promodel_next.io import manual
from src.promodel_next.io.excel import guardar as guardar_excel
from src.promodel_next.io.project_file import load_project
from src.promodel_next.models.simbolos import guardar
from src.promodel_next.motor.simulador import simular
from src.promodel_next.ui.pages import logic_catalogs as L
from src.promodel_next.ui.widgets.flow_editor import NO_EXIT, ProcessDialog
from src.promodel_next.ui.widgets.logic_editor import MORE, LogicEditor


def abrir(window, nombre):
    window.set_project(load_project(manual.ejemplo(nombre)))
    window.dirty = False
    return window.project


@pytest.fixture
def taller(window):
    return abrir(window, "TallerDeMuebles")


def test_tabs_show_every_catalog(window, taller):
    page = window.symbols
    assert [t.table.rowCount() for t in page.tabs.values()] == [2, 2, 1, 1]
    for i, button in enumerate(page.buttons):
        button.click()
        assert page.views.currentIndex() == i and [b.isChecked() for b in page.buttons].count(True) == 1
    table = page.tabs["arreglos"].table
    assert [table.item(0, j).text() for j in range(4)] == ["Duracion", "Real", "3", "8, 12, 20"]
    assert "Proceso de Mueble en Taller" in table.item(0, 4).text()
    window.set_project(None)
    assert not any(t.table.rowCount() for t in page.tabs.values())


def accept_with(monkeypatch, cls, fill):
    """Abre la ficha sin mostrarla, la llena y pulsa el botón de guardar."""
    def run(dialog):
        fill(dialog)
        button = dialog.accept_button if isinstance(dialog, LogicEditor) else dialog.ok
        assert button.isEnabled(), dialog.status.text()
        button.click()
        return dialog.result()
    monkeypatch.setattr(cls, "exec", run)


def test_create_edit_and_remove_array(window, taller, monkeypatch):
    tab = window.symbols.tabs["arreglos"]

    def fill(d):
        d.name.setText("Tabla")
        d.size_.setText("2 x 3")
        d.values.setPlainText("1\t2\t3\n4\t5\t6.5")
    accept_with(monkeypatch, L.ArrayDialog, fill)
    tab.add_button.click()
    assert taller.arreglos["Tabla"] == dict(tipo="Real", dimensiones=[2, 3], inicial=[1, 2, 3, 4, 5, 6.5]) and window.dirty
    assert tab.current() == "Tabla"
    accept_with(monkeypatch, L.ArrayDialog, lambda d: d.name.setText("Matriz"))
    tab.edit_button.click()
    assert list(taller.arreglos) == ["Duracion", "Hechos", "Matriz"]
    from src.promodel_next.ui import removal
    monkeypatch.setattr(removal, "confirm", lambda *_: True)
    tab.table.selectRow(2)
    tab.remove_button.click()
    assert "Matriz" not in taller.arreglos
    warned = []
    monkeypatch.setattr(L.QMessageBox, "warning", lambda *a: warned.append(a[2]))
    tab.table.selectRow(0)
    tab.remove_button.click()
    assert "Duracion" in taller.arreglos and "se usa en" in warned[0]


@pytest.mark.parametrize("size, values, problem", [("a", "0", "Tamaño"), ("3", "1, 2", "los 3 en orden"), ("3", "x", "Valores"), ("2, 2, 2, 2", "0", "tres dimensiones")])
def test_array_problems_block_saving(window, taller, size, values, problem):
    d = L.ArrayDialog(window, taller)
    d.name.setText("Nuevo")
    d.size_.setText(size)
    d.values.setPlainText(values)
    assert problem in d.status.text() and not d.ok.isEnabled()
    d.deleteLater()


def test_subroutine_dialog(window, taller, monkeypatch):
    d = L.SubroutineDialog(window, taller)
    d.name.setText("Lijar")
    d.params.setText("Veces, Entera Grano")
    d.editor.setPlainText("WAIT Veces * Grano min; Trabajar(1, 1)")
    assert "Lijar(…, …)" in d.status.text() and d.accept_button.isEnabled()
    d.editor.setPlainText("WAIT Otro min")
    assert "«Otro» no existe" in d.status.text() and not d.accept_button.isEnabled()
    d.editor.setPlainText("Lijar(1, 2)")
    assert "se llama a sí misma" in d.status.text()
    d.name.setText("Trabajar")
    assert "ya existe" in d.status.text()
    d.name.setText("Lijar")
    d.editor.setPlainText("INC Hechos[Grano]")
    d.accept_button.click()
    assert d.result() == QDialog.Accepted and taller.subrutinas["Lijar"]["parametros"] == [["Veces", "Real"], ["Grano", "Entera"]]
    edit = L.SubroutineDialog(window, taller, "Trabajar")
    edit.name.setText("Armar")
    assert edit.accept_button.isEnabled(), edit.status.text()
    edit.accept_button.click()
    assert taller.procesos[0]["operacion"].startswith("Armar(") and simular(taller, 100)["salidas"]


def test_macro_dialog(window, taller):
    d = L.MacroDialog(window, taller, "Precio_base")
    d.text.setPlainText("Precio_base * 2")
    assert "sí misma" in d.status.text() and not d.ok.isEnabled()
    d.text.setPlainText("200")
    d.ok.click()
    assert taller.macros == {"Precio_base": "200"}


def test_distribution_dialog(window, taller):
    d = L.DistributionDialog(window, taller)
    d.name.setText("Reparacion")
    assert "Media 1.5" in d.status.text()
    d.kind.setCurrentText("Continua")
    assert d.table.rowCount() == 3 and "Media" in d.status.text()
    d.show()
    QApplication.clipboard().setText("0%\t10\n40%\t20\n60\t40")
    d.paste()
    QApplication.processEvents()
    assert "Media 24" in d.status.text() and d.preview.data is not None
    d.table.item(2, 0).setText("50")
    assert "sumar 100" in d.status.text() and d.preview.data is None
    d.drop_row()
    d.add_row()
    assert not d.ok.isEnabled()
    d.paste()
    d.ok.click()
    assert taller.distribuciones["Reparacion"]["puntos"] == [[0, 10], [40, 20], [60, 40]]


# Editor de operaciones ----------------------------------------------------

def test_every_template_is_valid_when_completed(window):
    p = abrir(window, "Ensamble")
    guardar(p, "variables", None, "Listas", dict(tipo="Real", inicial=0))
    editor = LogicEditor(window, p, "")
    for section, items in MORE:
        for title, code, focus in items:
            editor.editor.setPlainText("")
            editor.insert_template(code, focus)
            assert editor.editor.textCursor().selectedText() == focus, title
            text = code.replace("entidad", "Auto").replace("locación", "Linea").replace("condición", "Listas > 0")
            editor.editor.setPlainText(text.replace("\n    \n", "\n    INC Listas\n"))
            assert editor.status.text() == "Sintaxis correcta.", (title, editor.status.text())
    names = [editor.names.itemText(i) for i in range(editor.names.count())]
    assert "Rueda" in names and "Listas" in names
    arrival = LogicEditor(window, p, "", arrival=True)
    titles = [a.text() for a in arrival.more.menu().actions()]
    assert titles == ["Repetir mientras", "Repetir hasta", "Variable local"]


def test_macros_inside_subroutines_are_known(window, taller):
    editor = LogicEditor(window, taller, taller.procesos[0]["operacion"])
    assert editor.status.text() == "Sintaxis correcta."


# Rutas sin salida ---------------------------------------------------------

def test_process_without_exit(window):
    p = abrir(window, "Ensamble")
    i = next(i for i, f in enumerate(p.procesos) if not f["destino"])
    d = ProcessDialog(window, p, i)
    assert d.destino.currentText() == NO_EXIT
    d.operacion.setText("JOIN 2 Rueda; RENAME AS Auto")
    d.guardar.click()
    assert p.procesos[i]["destino"] == "" and p.procesos[i]["operacion"].startswith("JOIN 2") and simular(p, 480)["salidas"] == 37
    window.set_project(p)
    window.navigation.setCurrentRow(2)
    lines = [c for c in window.workspace_page.connections if not c.arrival_id]
    assert len(lines) == 2  # Una fila sin salida no dibuja flecha.
    d = ProcessDialog(window, p, None, "Linea")
    d.destino.setCurrentText("EXIT")
    d.guardar.click()
    assert p.procesos[-1]["destino"] == "EXIT"


# Resultados y animación ---------------------------------------------------

@pytest.mark.parametrize("nombre", ["EmpaqueEnCajas", "Ensamble", "CamionDeReparto", "TallerDeMuebles"])
def test_animation_matches_the_run(window, nombre, tmp_path):
    p = abrir(window, nombre)
    window.simulation.open_results.setChecked(True)
    assert window.simulation.execute(p, window.results), window.simulation.message.text()
    r, stage = window.results.job.rows[0], window.results.replay.stage
    stage.resize(700, 400)
    for t in (0, 50, 133.3, 300, 479.9):
        stage.at_time(t)
        stage.grab()
    stage.at_time(480)
    # Lo que se ve al final es lo que contó el motor.
    assert {l: len(stage.contents[l]) for l in r["ocupacion_final"]} == r["ocupacion_final"]
    assert stage.exits == r["salidas"] and len(stage.travel) == r["en_transito"]
    entities = next(t for t in window.results.dashboard.tables if t.horizontalHeaderItem(0).text() == "Entidad")
    turned = bool(r["creadas"] or r["unidas"])
    assert (entities.columnCount() == 8) is turned
    window.results.report.export(tmp_path/"d.csv", True)
    text = (tmp_path/"d.csv").read_text(encoding="utf-8-sig")
    assert ("Creadas en el modelo" in text) is turned and ("Hechos,[1],23" in text) is (nombre == "TallerDeMuebles")
    assert list(csv.reader(text.splitlines()))
    guardar_excel(tmp_path/"r.xlsx", window.results.report.book(window.results.job))
    guardar(p, "arreglos", None, "Extra", dict(tipo="Real", dimensiones=[1], inicial=[0]))
    window.results.check(p)
    assert window.results.source is None

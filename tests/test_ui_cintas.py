"""Transportadores y costos en la interfaz: fichas, lienzo, animación y resultados."""
import csv

import pytest
from PySide6.QtCore import Qt
from PySide6.QtWidgets import QApplication

from test_motor_cintas import banda, linea
from src.promodel_next.io import manual
from src.promodel_next.io.excel import guardar as guardar_excel
from src.promodel_next.io.project_file import load_project
from src.promodel_next.models.cintas import espacios, por_nombre
from src.promodel_next.motor.simulador import simular
from src.promodel_next.ui.pages.belt import Belt, Track, belt_rect
from src.promodel_next.ui.pages.playback import Trace
from src.promodel_next.ui.widgets import belt_dialog
from src.promodel_next.ui.widgets.belt_dialog import BeltDialog, MeasuresDialog
from src.promodel_next.ui.widgets.catalog_editor import CatalogEditor


@pytest.fixture
def planta(window):
    window.set_project(load_project(manual.ejemplo("Embotelladora")))
    window.dirty = False
    return window.project


def test_belt_dialog(window, planta):
    d = BeltDialog(window, planta, "Banda_1", por_nombre(planta)["Banda_1"])
    assert "Botella mide 2: tarda 1.867 min en recorrerla y caben 15" in d.status.text()
    d.length.setText("1")
    assert "más larga que la banda" in d.status.text() and d.ok.isEnabled()
    for text in ("", "0", "-3", "x"):
        d.length.setText(text)
        assert not d.ok.isEnabled() and "Largo" in d.status.text()
    d.length.setText("12,5")
    d.accumulate.setChecked(False)
    d.side.setCurrentIndex(1)
    assert d.value() == dict(largo=12.5, velocidad=15, acumula=False, orientacion="ancho")
    d.on.setChecked(False)
    assert d.value() is None and d.ok.isEnabled() and not d.length.isEnabled()


def test_buttons_of_the_tables(window, planta, monkeypatch):
    page = window.table_pages["locaciones"]
    page.table.setCurrentCell(2, 0)

    def fill(d):
        d.speed.setText("9")
        return 1
    monkeypatch.setattr(BeltDialog, "exec", fill)
    page.extra_button.click()
    assert por_nombre(planta)["Llenadora"]["velocidad"] == 9 and window.dirty
    monkeypatch.setattr(BeltDialog, "exec", lambda d: d.on.setChecked(False) or 1)
    page.table.setCurrentCell(2, 0)
    page.extra_button.click()
    assert "Llenadora" not in por_nombre(planta)
    page = window.table_pages["entidades"]
    page.table.setCurrentCell(0, 0)
    monkeypatch.setattr(MeasuresDialog, "exec", lambda d: d.fields[0].setText("3") or 1)
    page.extra_button.click()
    assert list(planta.medidas.values()) == [[3, 1]]
    monkeypatch.setattr(MeasuresDialog, "exec", lambda d: [f.setText("1") for f in d.fields] and 1)
    page.table.setCurrentCell(0, 0)
    page.extra_button.click()
    assert planta.medidas == {}


def test_form_of_a_location(window, planta, monkeypatch):
    window.project = planta
    d = CatalogEditor(window.workspace_page, "locaciones", 2)
    assert d.extra.text() == "No"
    monkeypatch.setattr(belt_dialog.BeltDialog, "exec", lambda self: 1)
    d.extra.click()
    assert d.extra.text() == "20 pies a 20 por min"
    d.guardar.click()
    assert por_nombre(planta)["Llenadora"]["largo"] == 20
    d = CatalogEditor(window.workspace_page, "locaciones", None)
    d.nombre.setText("Otra")
    d.extra.click()
    d.guardar.click()
    assert "Otra" in por_nombre(planta)
    planta.validar_estructura()


def test_canvas_shows_the_belt(window, planta):
    page = window.workspace_page
    page.set_project(planta)
    texts = {n.name: n.belt for n in page.nodes.values()}
    assert texts["Banda_1"] == "30 pies a 15 por min" and "sin acumular" in texts["Banda_2"] and texts["Llenadora"] == ""
    window.navigation.setCurrentRow(2)
    for mode in ("Híbrido", "Esquemático", "Gráfico"):
        page.display.setCurrentText(mode)
        window.grab()


@pytest.mark.parametrize("acumula", [True, False])
def test_drawn_positions_match_the_engine(acumula):
    """La posición dibujada nunca se encima, y la primera está al final cuando el motor la sacó de la banda."""
    p = linea(30, "1", "WAIT 1.7", acumula=acumula, largo=12, velocidad=2)
    trace = Trace()
    simular(p, 80, registrar=trace)
    belt = Belt(por_nombre(p)["Banda"], espacios(p, por_nombre(p)["Banda"]))
    track, contents, moves, i = trace.belts["Banda"], {}, trace.moves, 0
    for k in range(1, 800):
        t = k/10
        while i < len(moves) and moves[i][0] <= t:
            when, uid, src, dst, entity = moves[i]
            if src == "Banda":
                before = dict((u, f) for u, _, f, _ in belt.positions(contents, track, when))
                assert before[uid] == pytest.approx(12, abs=1e-6)
                belt.leave(when, uid, entity)
                contents.pop(uid)
            if dst == "Banda":
                belt.entered.setdefault(uid, when)
                contents[uid] = entity
            i += 1
        fronts = [(f, s) for _, _, f, s in belt.positions(contents, track, t)]
        assert all(a[0]-a[1] >= b[0]-1e-6 for a, b in zip(fronts, fronts[1:])) and all(1 <= f <= 12 for f, _ in fronts)


def test_track_discounts_stops():
    track = Track()
    track.switch(5, False)
    track.switch(8, True)
    assert [track.running(t) for t in (4, 5, 7, 8, 10)] == [4, 5, 5, 5, 7]
    assert not track.is_on(6) and track.is_on(9)
    assert belt_rect((244, 94)).right() < 244


# Costos -------------------------------------------------------------------

def test_costs_in_tables(window, planta):
    resources = window.resources
    resources.set_project(planta)
    assert [resources.table.item(0, j).text() for j in (3, 4)] == ["90", ""]
    resources.table.item(0, 4).setText("2.5")
    assert planta.costos_recursos["Inspector"] == dict(hora=90, uso=2.5)
    warned = []
    from src.promodel_next.ui.pages import resources as module
    original, module.QMessageBox.warning = module.QMessageBox.warning, lambda *a: warned.append(a[2])
    try:
        resources.table.item(0, 3).setText("caro")
    finally:
        module.QMessageBox.warning = original
    assert warned and resources.table.item(0, 3).text() == "90" and planta.costos_recursos["Inspector"]["hora"] == 90
    headers = [window.table_pages[k].table.horizontalHeaderItem(window.table_pages[k].fields.index("costos")).text() for k in ("entidades", "locaciones")]
    assert headers == ["Costo inicial", "Costo por hora"]


def test_results_show_costs_and_belts(window, planta, tmp_path):
    assert window.simulation.execute(planta, window.results), window.simulation.message.text()
    results, r = window.results, window.results.job.rows[0]
    mean = r["entidades"]["Botella"]["costo"]/r["entidades"]["Botella"]["medidas"]
    assert results.report.table.item(0, 5).text() == f"{mean:,.2f}" and 8 < mean < 10
    titles = [[t.horizontalHeaderItem(j).text() for j in range(t.columnCount())] for t in results.dashboard.tables]
    assert ["Réplica", "Recurso", "Costo de uso", "Costo sin usar", "Costo total"] in titles
    assert ["Réplica", "Transportador", "Largo ocupado", "Con la primera pieza detenida"] in titles
    results.report.export(tmp_path/"d.csv", True)
    text = (tmp_path/"d.csv").read_text(encoding="utf-8-sig")
    assert "Costo de operación" in text and "Largo ocupado" in text and list(csv.reader(text.splitlines()))
    book = results.report.book(results.job)
    assert {"Transportadores", "Costos de recursos", "Costos de locaciones"} <= {name for name, _ in book}
    guardar_excel(tmp_path/"r.xlsx", book)
    stage = results.replay.stage
    stage.resize(900, 500)
    for t in (0, 40, 200, 333.3, 480):
        stage.at_time(t)
        stage.grab()
    assert {n: len(stage.contents[n]) for n in r["ocupacion_final"]} == r["ocupacion_final"]
    planta.costos_recursos.clear()
    results.check(planta)
    assert results.source is None


def test_models_without_costs_say_so(window):
    p = linea()
    window.set_project(p)
    assert window.simulation.execute(p, window.results)
    cell = window.results.report.table.item(0, 5)
    assert cell.text() == "—" and "Escribe costos" in cell.toolTip()


def test_pieces_leave_by_the_end_of_the_belt(window, planta):
    """Al salir, la pieza no regresa por encima de la banda."""
    assert window.simulation.execute(planta, window.results)
    stage = window.results.replay.stage
    rect = stage.cards["Banda_1"][0]
    start, end = (rect.topLeft()+p for p in stage.belts["Banda_1"].ends((rect.width(), rect.height())))
    out = stage.route("Banda_1", "Llenadora", None)
    assert out.pointAtPercent(0) == end and out.pointAtPercent(.02).y() > end.y()
    path = stage.route("Entrada", "Banda_1", None)
    assert path.pointAtPercent(1) == start


def test_single_record_needs_no_selection(window, planta, monkeypatch):
    opened = []
    monkeypatch.setattr(MeasuresDialog, "exec", lambda d: opened.append(d.windowTitle()) and 0)
    page = window.table_pages["entidades"]
    page.table.setCurrentCell(-1, -1)
    page.extra_button.click()
    assert opened == ["Medidas · Botella"]
    page = window.table_pages["locaciones"]
    page.table.setCurrentCell(-1, -1)
    page.extra_button.click()
    assert page.note.text().startswith("Primero elige")
    page.table.setCurrentCell(1, 0)
    monkeypatch.setattr(BeltDialog, "exec", lambda d: 0)
    page.extra_button.click()
    assert page.note.text() == page.hint

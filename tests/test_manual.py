"""Manual: contenido correcto, capítulos, búsqueda, ejemplos y PDF."""
import re

import pytest
from PySide6.QtCore import Qt, QUrl
from PySide6.QtGui import QKeySequence
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QFileDialog, QMessageBox

from src.promodel_next.io import manual
from src.promodel_next.io.project_file import load_project
from src.promodel_next.models.project import Project
from src.promodel_next.motor.simulador import _tiempo, _unidad, programa, revisar_textos, simular
from src.promodel_next.motor.expresiones import Simbolos
from src.promodel_next.ui.manual import SECCIONES, ManualWindow, imagen, write_pdf

TEXTO = manual.leer()
CAPITULOS = manual.capitulos(TEXTO)
EJEMPLOS = sorted(set(re.findall(r"\(ejemplo:(\w+)\)", TEXTO)))


@pytest.fixture
def help_window(window):
    window.show_manual()
    yield window.manual_window
    window.manual_window.close()


def test_every_section_has_a_chapter(window):
    ids = [c[0] for c in CAPITULOS]
    assert len(ids) == len(set(ids)) == len(re.findall("^## ", TEXTO, re.M))
    assert len(SECCIONES) == window.navigation.count() and set(SECCIONES) <= set(ids)


def test_images_exist_in_both_themes():
    names = re.findall(r"\]\((img/[^)]+)\)", TEXTO)
    assert len(names) == 10
    for name in names:
        assert not imagen(name, False).isNull() and not imagen(name, True).isNull()
        assert imagen(name, False) != imagen(name, True)


def test_examples_table_is_true():
    rows = re.findall(r"^\| \[(\w+)\]\(ejemplo:\w+\) \| [^|]+ \| (\d+) \| (\d+) \| ([\d.]+) min \|", TEXTO, re.M)
    assert sorted(r[0] for r in rows) == EJEMPLOS
    for name, made, out, mean in rows:
        result = simular(load_project(manual.ejemplo(name)), 480, 42)
        assert (result["generadas"], result["salidas"], f"{result['tiempo_medio']:.2f}") == (int(made), int(out), mean), name


def first_model(capacity):
    empty = dict(estadisticas="", costos="")
    p = Project()
    p.entidades = [dict(nombre="Pieza", velocidad="150", **empty)]
    p.locaciones = [dict(nombre=n, capacidad=c, unidades="1", reglas="", **empty) for n, c in (("Fila", "INF"), ("Prensa", capacity))]
    p.arribos = [dict(entidad="Pieza", locacion="Fila", cantidad="1", primera_vez="0", ocurrencias="INF", frecuencia="E(5) min", logica="")]
    p.procesos = [dict(entidad="Pieza", locacion=a, operacion=op, bloque="1", salida="Pieza", destino=b, regla="FIRST 1", movimiento="")
                  for a, op, b in (("Fila", "", "Prensa"), ("Prensa", "WAIT E(4) min", "EXIT"))]
    p.asignar_ids()
    return p


def test_first_model_gives_what_the_manual_says():
    chapter = next(c[2] for c in CAPITULOS if c[0] == "primer-modelo")
    result = simular(first_model("1"), 480, 42)
    assert f"**{result['generadas']} generadas**, **{result['salidas']} salidas**" in chapter
    assert f"**{result['tiempo_medio']:.2f} min**" in chapter
    # «La espera casi desaparece» con dos lugares: el tiempo queda cerca de los 4 minutos de servicio.
    assert simular(first_model("2"), 480, 42)["tiempo_medio"] < 5.5


def test_written_times_and_instructions_are_valid():
    chapter = next(c[2] for c in CAPITULOS if c[0] == "tiempos")
    times = re.findall(r"^\| `([^`]+)` \|", chapter, re.M)
    assert len(times) == 8
    for text in times:
        assert _tiempo(text, 1)
    p = first_model("1")
    p.recursos = {"Operario": 2}
    p.variables = {n: dict(tipo="Entera", inicial=0) for n in ("Total", "Pesadas", "Ligeras", "Listas")}
    p.atributos = {"Peso": dict(tipo="Real", inicial=0)}
    chapters = {c[0]: c[2] for c in CAPITULOS}
    table = chapters["procesos"].split("### Operación")[1].split("###")[0]
    code = re.search(r"```\n(.+?)\n```", chapters["variables"], re.S)[1]
    names = {"operario": "Operario"}
    lines = [*re.findall(r"^\| `([^`]+)` \|", table, re.M), code, "WAIT Peso * 0.8 min", "Total = Total + 1", "DEC Total, 2",
             "WAIT CLOCK(h) + CONTENTS(Fila)"]
    assert len(lines) == 14
    for line in lines:
        assert programa(line, 1, names, p.recursos, Simbolos(p)), line


def test_grouping_and_logic_chapters_are_valid():
    """Todo lo que esos capítulos dicen que se escribe, se puede escribir."""
    from src.promodel_next.models.simbolos import guardar
    chapters = {c[0]: c[2] for c in CAPITULOS}
    p = load_project(manual.ejemplo("TallerDeMuebles"))
    plain = dict(velocidad="", estadisticas="", costos="")
    p.entidades += [dict(nombre=n, id="", **plain) for n in ("Caja", "Mesa", "Tabla", "Nota", "Lista", "Rueda", "Pieza")]
    p.locaciones += [dict(p.locaciones[0], nombre=n) for n in ("Anden", "Almacen")]
    for n in ("Piezas", "Listas", "Peso", "Total"):
        p.variables[n] = dict(tipo="Real", inicial=0)
    del p.subrutinas["Trabajar"]
    guardar(p, "arreglos", None, "Tiempo", dict(tipo="Real", dimensiones=[3], inicial=[1]))
    guardar(p, "macros", None, "Ciclo", "N(5, 1) min")
    guardar(p, "subrutinas", None, "Preparar", dict(parametros=[["a", "Real"], ["b", "Real"]], texto="WAIT a * b min"))
    written = re.findall(r"^\| (?:[^`|]+\| )?`([A-Z][^`]+)` \|", chapters["grupos"]+chapters["logica"], re.M)
    written += [t for t in re.findall(r"`([A-Z][^`]+)`", chapters["grupos"]) if " " in t and "→" not in t]
    assert len(written) == 27
    for text in written:
        problem = revisar_textos(p, operacion=text)
        assert problem is None, (text, problem)


def test_shortcuts_exist(window):
    chapter = next(c[2] for c in CAPITULOS if c[0] == "atajos")
    keys = [k for row in re.findall(r"^\| ([^|]+) \|", chapter, re.M)[1:] for k in row.strip().split(" o ")]
    actions = {s.toString() for a in window.findChildren(type(window.run_action)) for s in a.shortcuts()}
    others = {"Ctrl+Z", "Ctrl+Y", "Ctrl+Shift+Z", "F2", "F4", "Ctrl+Enter", "Alt+Left", "Alt+Right"}
    assert not [k for k in keys if k != "---" and k not in others and QKeySequence(k).toString() not in actions]


def test_f1_opens_the_chapter_of_the_section(window):
    for row, chapter in ((5, "arribos"), (13, "escenarios"), (0, "inicio")):
        window.navigation.setCurrentRow(row)
        window.manual_action.trigger()
        page = window.manual_window
        assert page.isVisible() and page.index.currentItem().data(Qt.ItemDataRole.UserRole) == chapter
        # Se ve el principio de ese capítulo y de ningún otro.
        title = next(c[1] for c in CAPITULOS if c[0] == chapter)
        assert page.page.verticalScrollBar().value() == 0 and title in page.page.toPlainText()
        assert sum(f"\n{c[1]}\n" in f"\n{page.page.toPlainText()}\n" for c in CAPITULOS) == 1
    window.manual_window.close()


def test_search_ignores_accents(help_window):
    w = help_window
    w.search.setText("calentamiento")
    shown = [w.index.item(i).data(Qt.ItemDataRole.UserRole) for i in range(w.index.count()) if not w.index.item(i).isHidden()]
    assert "simulacion" in shown and "lienzo" not in shown
    w.search.setText("ANIMACION")
    assert manual.sin_acentos(w.page.textCursor().selectedText()) == "animacion"
    first = w.actual, w.page.textCursor().selectionStart()
    w.activateWindow()
    w.search.setFocus()
    assert w.find() and (w.actual, w.page.textCursor().selectionStart()) > first
    assert w.find(back=True) and (w.actual, w.page.textCursor().selectionStart()) == first
    w.search.setText("zzzz")
    assert "Sin coincidencias" in w.found.text() and all(w.index.item(i).isHidden() for i in range(w.index.count()))
    w.search.clear()
    assert not any(w.index.item(i).isHidden() for i in range(w.index.count()))


def test_accents_keep_positions():
    assert manual.sin_acentos("Ñandú ƒx ﬁn İ") and len(manual.sin_acentos("Ñandú ƒx ﬁn İ")) == len("Ñandú ƒx ﬁn İ")


def test_every_match_is_reached_across_pages(help_window):
    w = help_window
    w.search.setText("capacidad")
    places = w.places()
    assert len({page for page, _ in places}) > 3
    seen = []
    for _ in places:
        seen.append((w.actual, w.page.textCursor().selectionStart()))
        assert manual.sin_acentos(w.page.textCursor().selectedText()) == "capacidad"
        assert w.index.currentRow() == w.actual
        w.find()
    assert seen == places and (w.actual, w.page.textCursor().selectionStart()) == places[0]
    w.find(back=True)
    assert (w.actual, w.page.textCursor().selectionStart()) == places[-1]


def test_arrows_turn_the_pages(help_window):
    w = help_window
    names = [c[1] for c in CAPITULOS]
    w.show_page(0)
    assert w.previous.isHidden() and not w.next.isHidden()
    for number in range(1, len(names)):
        assert w.next.text().strip() == names[number]
        w.next.click()
        assert w.actual == number and w.index.currentRow() == number and w.page.verticalScrollBar().value() == 0
        assert not w.previous.isHidden() and w.previous.text().strip() == names[number-1]
        assert w.count.text() == f"Página {number+1} de {len(names)}"
    assert w.next.isHidden()
    w.show_page(len(names))
    assert w.actual == len(names)-1
    w.previous.click()
    assert w.actual == len(names)-2 and not w.next.isHidden()


def test_theme_keeps_the_place(window, help_window):
    help_window.show_page([c[0] for c in CAPITULOS].index("lienzo"))
    bar = help_window.page.verticalScrollBar()
    assert bar.maximum() > 100
    bar.setValue(100)
    before = help_window.page.document().defaultStyleSheet()
    window.toggle_theme()
    assert bar.value() == 100 and help_window.page.document().defaultStyleSheet() != before
    window.toggle_theme()


def test_example_opens_as_a_copy(window, help_window, monkeypatch):
    original = manual.ejemplo("HoraPico").read_bytes()
    help_window.follow(QUrl("ejemplo:HoraPico"))
    assert window.project.nombre == "Cafetería · Hora pico" and window.project_path is None and not window.dirty
    assert window.status_label.text() == "Modelo sin guardar en un archivo"
    window.run_action.trigger()
    assert "Salidas 134" in window.results.summary.text()
    # Con cambios sin guardar pregunta antes, y Cancelar conserva el modelo.
    window.mark_layout_dirty()
    monkeypatch.setattr(QMessageBox, "warning", lambda *_: QMessageBox.StandardButton.Cancel)
    help_window.follow(QUrl("ejemplo:PrensaFIFO"))
    assert window.project.nombre == "Cafetería · Hora pico"
    window.dirty = False
    assert manual.ejemplo("HoraPico").read_bytes() == original


@pytest.mark.parametrize("name", ["../CLAUDE", "a/b", "", "C:\\x"])
def test_example_names_cannot_leave_the_folder(name):
    with pytest.raises(ValueError):
        manual.ejemplo(name)


def test_pdf(help_window, tmp_path, monkeypatch):
    path = tmp_path/"Manual"
    monkeypatch.setattr(QFileDialog, "getSaveFileName", lambda *_: (str(path), ""))
    help_window.export()
    data = (tmp_path/"Manual.pdf").read_bytes()
    assert data.startswith(b"%PDF") and len(data) > 100_000 and "Manual guardado" in help_window.found.text()
    pages = int(re.search(r"(\d+) páginas", help_window.found.text())[1])
    assert 12 <= pages <= 30


def test_saved_pdf_matches_the_text():
    """docs/ guarda el manual en PDF. Si falla, ejecuta python Empaquetado/capturas_manual.py."""
    from pathlib import Path
    from src.promodel_next import APP_VERSION
    data = (Path(__file__).resolve().parents[1]/"docs/Manual de ProModel Next.pdf").read_bytes()
    creator = f"{APP_VERSION} {manual.huella()}"
    assert data.startswith(b"%PDF") and (creator.encode() in data or creator.encode("utf-16-be") in data)


def test_pdf_reports_a_blocked_file(help_window, tmp_path, monkeypatch):
    warned = []
    monkeypatch.setattr(QMessageBox, "warning", lambda *a: warned.append(a[2]))
    monkeypatch.setattr(QFileDialog, "getSaveFileName", lambda *_: (str(tmp_path/"no"/"existe.pdf"), ""))
    help_window.export()
    assert warned and "Revisa la carpeta" in warned[0]


def test_manual_has_the_app_icon(window, help_window):
    size = 32
    assert help_window.windowIcon().pixmap(size).toImage() == window.windowIcon().pixmap(size).toImage()


def test_manual_closes_with_the_app(window):
    window.show_manual()
    window.dirty = False
    window.close()
    assert not window.manual_window.isVisible()

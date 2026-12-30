"""Revisión de lo importado de ProModel: conversiones, avisos y permiso para simular."""
import math
import random
import statistics
from pathlib import Path

import pytest
from PySide6.QtCore import QStandardPaths
from PySide6.QtWidgets import QApplication, QFileDialog

from src.promodel_next.io.importers import figuras
from src.promodel_next.io.importers.promodel import importar_promodel
from src.promodel_next.io.importers.revision import SIN_FIGURA, SIN_LEER, replicas, requiere_unidad, revisar, traducir
from src.promodel_next.io.project_file import load_project, save_project
from src.promodel_next.motor.simulador import _tiempo, simular
from src.promodel_next.ui.pages import import_review
from src.promodel_next.ui.widgets.gallery import FIGURES

CARPETA = Path(__file__).resolve().parent/"muestras"
# E08 usa FREE OWNEDRESOURCE, que esta app no tiene: se revisa en test_importar_completo.py.
MUESTRAS = sorted(r for r in (*CARPETA.glob("*.mod"), *CARPETA.glob("*.TXT")) if not r.name.startswith("E08"))


def importado(**cambios):
    """Modelo como el que entrega el importador de .mod."""
    from test_manual import first_model
    p = first_model("1")
    p.importacion_parcial, p.origen, p.unidades_tiempo = True, "promodel-mod", ""
    for l in p.locaciones:
        l["reglas"] = "Más Tiempo, ,"
    p.arribos[0]["frecuencia"] = "e(5) min"
    p.procesos[1]["operacion"] = "wait t(4,8,10) min"
    for clave, valor in cambios.items():
        setattr(p, clave, valor)
    return p


@pytest.mark.parametrize("texto, esperado", [
    ("WAIT u(5,2) min", "WAIT U(3, 7) min"),
    ("t(4,8,10) min", "TRI(4, 8, 10) min"),
    ("t(4,8,10,2) min", "TRI(4, 8, 10) min"),
    ("ER(6,3) hr", "GAMMA(3, 2) hr"),
    ("G(2,3)", "GAMMA(2, 3)"),
    ("USE Op FOR W(2,3) min", "USE Op FOR WEIBULL(2, 3) min"),
    ("WAIT (e(2)+e(2)) min", "WAIT (E(2)+E(2)) min"),
    ("IF Peso(3) THEN", "IF Peso(3) THEN"),
    ("U(a,2)", "U(a - 2, a + 2)"),
    ("ER(Media+1,2) min", "GAMMA(2, (Media+1) / 2) min"),
    ("", ""),
])
def test_translation(texto, esperado):
    assert traducir(texto) == esperado


def test_lognormal_keeps_mean_and_deviation():
    # En ProModel L(media, desviación); aquí LOGN(mediana, sigma).
    texto = traducir("L(4,2)")
    mediana, sigma = map(float, texto[5:-1].split(","))
    rng = random.Random(7)
    datos = [rng.lognormvariate(math.log(mediana), sigma) for _ in range(200_000)]
    assert statistics.fmean(datos) == pytest.approx(4, rel=.01) and statistics.pstdev(datos) == pytest.approx(2, rel=.02)
    assert _tiempo(texto+" min", 1)


@pytest.mark.parametrize("texto", ["P(3)", "B(1,2,0,1)", "L(a,2)", "L(0,1)", "N(1)", "E(3"])
def test_translation_explains_what_it_cannot_do(texto):
    with pytest.raises(ValueError):
        traducir(texto)


def test_review_works_on_a_copy_and_asks_for_the_unit():
    p = importado()
    p.procesos[1]["operacion"] = "wait t(4,8,10)"
    antes = p.a_dict() if hasattr(p, "a_dict") else repr(vars(p))
    r = revisar(p)
    assert not r.lista and "unidad de tiempo" in r.problema
    r = revisar(p, "Minutos")
    assert r.lista and not r.proyecto.importacion_parcial and p.importacion_parcial
    assert (p.a_dict() if hasattr(p, "a_dict") else repr(vars(p))) == antes
    assert any("TRI(4, 8, 10)" in c for c in r.cambios) and any("Más tiempo" in c for c in r.cambios)
    assert simular(r.proyecto, 480, 42)["salidas"] > 0


@pytest.mark.parametrize("operacion, necesita", [
    ("wait e(3) min", False), ("WAIT (e(2)+e(2))min", False), ("USE Op FOR 2 hr", False), ("GET Op\nWAIT 3 min\nFREE Op", False),
    ("", False), ("WAIT 3", True), ("WAIT Peso", True), ("USE Op FOR 2", True), ("WAIT CLOCK(h)", True), ("WAIT 3 min\nWAIT 2", True),
    ("WAIT Alarm", True)])
def test_unit_is_only_asked_when_it_matters(operacion, necesita):
    p = importado()
    p.procesos[1]["operacion"] = operacion
    assert requiere_unidad(p) is necesita


def test_model_with_explicit_units_needs_no_answers():
    r = revisar(importado())
    assert r.lista and r.proyecto.unidades_tiempo == "Minutos"


def test_units_rules_and_single_arrival():
    p = importado()
    p.locaciones[1].update(capacidad="2", unidades="3", reglas="Mínimo Peso, LIFO, Aleatorio")
    p.arribos[0].update(ocurrencias="1", frecuencia="")
    r = revisar(p, "Minutos")
    assert r.lista and r.proyecto.locaciones[1]["capacidad"] == "6" and r.proyecto.locaciones[1]["unidades"] == "1"
    assert sum("Prensa" in a for a in r.avisos) == 3
    assert r.proyecto.arribos[0]["frecuencia"] == "1 min"


def test_problem_names_the_row():
    p = importado()
    p.procesos[1]["operacion"] = "WAIT P(3) min"
    r = revisar(p, "Minutos")
    assert not r.lista and "Prensa" in r.problema and "Poisson" in r.problema


def test_unread_sections_are_told():
    p = importado(descripcion=f"Texto. {SIN_LEER}Recursos, Variables (global).")
    assert any("Recursos, Variables (global)" in a for a in revisar(p, "Minutos").avisos)


@pytest.mark.skipif(not MUESTRAS, reason="Las muestras de ProModel son privadas.")
@pytest.mark.parametrize("ruta", MUESTRAS, ids=lambda r: r.name)
def test_real_files_can_run(ruta):
    # Sin contestar nada: los dos formatos dicen la unidad de tiempo del modelo.
    p = importar_promodel(ruta)
    assert p.unidades_tiempo == "Minutos" and p.unidades_distancia == "Pies"
    r = revisar(p)
    assert r.lista, r.problema
    x = simular(r.proyecto, 1440 if p.turnos else 480, 42)  # Un turno puede empezar horas después.
    assert 0 < x["salidas"] <= x["generadas"]


def muestra(nombre):
    ruta = next(iter(CARPETA.glob(f"{nombre}*.mod")), None)
    if ruta is None:
        pytest.skip("Las muestras de ProModel son privadas.")
    return importar_promodel(ruta)


def test_duration_without_unit_is_in_hours():
    p = importado(duracion="2160")
    r = revisar(p)
    assert r.proyecto.unidad_duracion == "Horas" and any("2160 horas" in c for c in r.cambios)
    assert revisar(p, duracion="Días").proyecto.unidad_duracion == "Días"
    assert revisar(importado(duracion="2400", unidad_duracion="min")).proyecto.unidad_duracion == "min"


def test_known_figures_exist():
    assert len(figuras.PARECIDAS) == 36 and set(figuras.PARECIDAS.values()) <= set(FIGURES)


def test_layout_never_overlaps():
    puntos = [(145, 101), (373, 107), (662, 123), (934, 102), (957, 379), (678, 374), (393, 363)]
    lugares = [figuras._escalar(puntos)(*p) for p in puntos]
    for i, a in enumerate(lugares):
        assert not any(figuras._chocan(a, b) for b in lugares[:i])
    # Conserva quién está a la izquierda y quién arriba.
    assert sorted(range(7), key=lambda i: lugares[i][0]) == sorted(range(7), key=lambda i: puntos[i][0])
    assert figuras._escalar([(5, 5), (5, 5)]) is None and figuras._escalar([(5, 5)])(5, 5) == [0.0, 0.0]
    libre = figuras._lugar(lugares[0], lugares)
    assert not any(figuras._chocan(libre, b) for b in lugares)


def test_figures_of_other_libraries_are_told():
    r = revisar(importado(descripcion=f"Texto. {SIN_FIGURA}OTRA.GLB (3)."))
    assert any("3 figuras" in a and "OTRA.GLB" in a for a in r.avisos)


def test_figures_positions_and_replicas_of_a_real_file():
    p = muestra("Actividad3")
    assert [p.figuras[l["id"]] for l in p.locaciones] == ["box", "cnc", "load", "lathe", "box", "agv", "station"]
    assert p.figuras[p.entidades[0]["id"]] == "gear" and replicas(p.descripcion) == 3
    assert len(p.posiciones_graficas) == 9
    p.validar_estructura()


def test_operation_time_leaves_out_waits_and_moves():
    from test_manual import first_model
    p = first_model("1")
    p.procesos[1].update(operacion="WAIT 3 min\nWAIT 1 min", movimiento="MOVE FOR 2 min")
    pieza = simular(p, 480, 42)["entidades"]["Pieza"]
    assert pieza["operacion"] == pytest.approx(4*pieza["medidas"]) and pieza["tiempo"] > 6*pieza["medidas"]-1e-6


@pytest.mark.parametrize("ancho", [820, 1200, 1900])
def test_every_title_fits(window, ancho):
    window.set_project(revisar(importado()).proyecto)
    window.show()
    window.resize(ancho, 850)
    window.run_action.trigger()
    header = window.results.report.table.horizontalHeader()
    QApplication.processEvents()
    assert all(header.sectionSize(j) >= header.sectionSizeHint(j) for j in range(header.count()))
    assert header.length() >= window.results.report.table.viewport().width()-2
    # En una ventana muy angosta los títulos siguen completos y la tabla se desliza.
    assert ancho < 1200 or not window.results.report.table.horizontalScrollBar().maximum()
    window.dirty = False


def test_long_times_are_shown_in_days(window):
    p = revisar(importado()).proyecto
    p.arribos[0]["frecuencia"] = "E(3) min"
    window.set_project(p)
    window.simulation.duration.setValue(20000)
    window.run_action.trigger()
    table = window.results.report.table
    assert "(días)" in table.horizontalHeaderItem(3).text() and "(min)" in table.horizontalHeaderItem(4).text()
    media = window.results.job.rows[0]["tiempo_medio"]
    assert table.item(0, 3).text() == f"{media/1440:,.2f}" and table.item(0, 3).toolTip() == f"{media:,.2f} min"
    window.dirty = False


def test_result_matches_promodel():
    """ProModel 2016 dio 31,755.67 salidas en promedio con este archivo, 2160 horas y tres réplicas."""
    p = revisar(muestra("Actividad3")).proyecto
    assert (p.duracion, p.unidad_duracion) == ("2160", "Horas")
    x = simular(p, 2160*60, 42, series=False)
    assert x["salidas"] == pytest.approx(31755.67, rel=.01)
    # En ProModel, 0.02 días: 10 + 7.33 + 3 + 6 minutos de operaciones.
    pieza = x["entidades"]["Pieza"]
    assert pieza["operacion"]/pieza["medidas"] == pytest.approx(26.33, rel=.01)
    # Horno: 73 % en operación, con servicio medio de 3 minutos.
    assert x["traslados"]["Horno"]*3/(2160*60) == pytest.approx(.73, abs=.01)


# ==================== VENTANA ====================

def answer(monkeypatch, accept, unit="Minutos"):
    seen = []

    def run(dialog):
        seen.append((dialog.allow.isEnabled(), dialog.state.text()))
        if dialog.unit is not None and unit:
            dialog.unit.setCurrentText(unit)
        seen.append((dialog.allow.isEnabled(), dialog.details.toPlainText()))
        return accept

    monkeypatch.setattr(import_review.ImportReview, "exec", run)
    return seen


def test_accepting_allows_to_run(window, monkeypatch, tmp_path):
    p = importado()
    p.procesos[1]["operacion"] = "wait t(4,8,10)"
    window.set_project(p)
    assert not window.run_action.isEnabled() and window.review_action.isVisible()
    assert not window.simulation.review.isHidden() and not window.overview.review.isHidden()
    seen = answer(monkeypatch, True)
    window.review_action.trigger()
    assert not seen[0][0] and "unidad de tiempo" in seen[0][1] and seen[1][0] and "TRI(4, 8, 10)" in seen[1][1]
    assert window.dirty and window.run_action.isEnabled() and not window.review_action.isVisible()
    assert window.simulation.review.isHidden() and window.overview.review.isHidden()
    window.run_action.trigger()
    assert "Salidas" in window.results.summary.text()
    path = tmp_path/"revisado.pmnext"
    save_project(window.project, path)
    assert not load_project(path).importacion_parcial
    window.dirty = False


@pytest.mark.parametrize("unidad, minutos", [("Horas", 1), ("Días", 24)])
def test_simulation_takes_duration_and_replicas(window, unidad, minutos):
    p = importado(duracion="21", unidad_duracion=unidad, descripcion="Texto. Réplicas en ProModel: 3.", importacion_parcial=False)
    p.unidades_tiempo = "Minutos"
    window.simulation.reset(p)
    s = window.simulation
    assert s.duration.value() == 21*minutos and s.unit.currentIndex() == 1 and s.count.value() == 3
    s.reset(first := importado(importacion_parcial=False))
    assert s.count.value() == 1 and first.duracion is None


def test_summary_shows_the_mean_of_the_replicas(window):
    window.set_project(revisar(importado()).proyecto)
    window.run_action.trigger()
    assert "Salidas" in window.results.summary.text() and "Promedio" not in window.results.summary.text()
    window.simulation.count.setValue(3)
    window.run_action.trigger()
    rows = window.results.job.rows
    media = sum(r["salidas"] for r in rows)/3
    report = window.results.report
    assert f"Promedio de 3 réplicas    ·    Generadas" in window.results.summary.text()
    assert f"Salidas {media:,.2f}    ·" in window.results.summary.text()
    assert [report.table.horizontalHeaderItem(i).text().replace("\n", " ") for i in range(report.table.columnCount())] == [
        "Réplica", "Nombre", "Total salidas", "Tiempo en sistema promedio (min)", "Tiempo en operación promedio (min)", "Costo promedio"]
    fila = [report.table.item(0, i) for i in range(6)]
    assert [c.text() for c in fila[:3]] == ["Promedio", "Pieza", f"{media:,.2f}"] and fila[5].text() == "—"
    assert [c.font().bold() for c in fila] == [False, False, True, False, False, False]
    tiempo = sum(r["tiempo_medio"] for r in rows)/3
    assert fila[3].text() == f"{tiempo:,.2f}"
    assert report.book(window.results.job)[0][1][-1] == ("Salidas, promedio por réplica", pytest.approx(media))
    window.dirty = False


def test_later_changes_nothing(window, monkeypatch):
    window.set_project(importado())
    answer(monkeypatch, False)
    window.overview.review.click()
    assert window.project.importacion_parcial and not window.run_action.isEnabled() and not window.dirty
    assert window.project.procesos[1]["operacion"] == "wait t(4,8,10) min"


@pytest.mark.skipif(not MUESTRAS, reason="Las muestras de ProModel son privadas.")
def test_import_opens_the_review(window, monkeypatch):
    window.dirty = False
    monkeypatch.setattr(QFileDialog, "getOpenFileName", lambda *_: (str(MUESTRAS[0]), ""))
    seen = answer(monkeypatch, True)
    window.import_project()
    assert len(seen) == 2 and window.run_action.isEnabled()
    window.dirty = False


def test_dialogs_start_in_the_last_folder(window, tmp_path, monkeypatch):
    """Con la app instalada, Windows proponía la carpeta del programa."""
    from src.promodel_next.ui import carpetas
    seen = []
    monkeypatch.setattr(QFileDialog, "getOpenFileName", lambda *a: (seen.append(a[2]), ("", ""))[1])
    monkeypatch.setattr(QFileDialog, "getSaveFileName", lambda *a: (seen.append(a[2]), ("", ""))[1])
    monkeypatch.setattr(carpetas, "ultima", None)
    window.import_project()
    assert Path(seen[-1]) == Path(QStandardPaths.writableLocation(QStandardPaths.StandardLocation.DocumentsLocation))
    window.remember_folder(tmp_path/"Modelo.mod")
    window.import_project()
    assert Path(seen[-1]) == tmp_path.resolve() and window.settings.value("folder") == str(tmp_path.resolve())
    window.project_path = None
    window.save_project_as()
    assert Path(seen[-1]) == tmp_path.resolve()/"Modelo.pmnext"
    monkeypatch.setattr(carpetas, "ultima", str(tmp_path/"ya no existe"))
    window.open_project()
    assert Path(seen[-1]).name != "ya no existe"


def test_unreadable_costs_are_cleared_with_a_notice():
    p = importado()
    p.entidades[0]["costos"], p.locaciones[0]["costos"], p.locaciones[1]["costos"] = " 2.5 ", "ver nota", "80"
    r = revisar(p, "Minutos")
    assert r.lista and (r.proyecto.entidades[0]["costos"], r.proyecto.locaciones[0]["costos"], r.proyecto.locaciones[1]["costos"]) == (" 2.5 ", "", "80")
    assert [a for a in r.avisos if "costo" in a] == [f"{p.locaciones[0]['nombre']}: el costo «ver nota» no se pudo leer y queda vacío."]
    assert p.locaciones[0]["costos"] == "ver nota" and simular(r.proyecto, 60)["costos"]

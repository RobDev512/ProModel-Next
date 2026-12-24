"""Motor 19: escenarios e intervalos de confianza."""
import csv
from copy import deepcopy
from pathlib import Path
from random import Random

import pytest
from PySide6.QtWidgets import QApplication, QMessageBox

from src.promodel_next.io.project_file import load_project
from src.promodel_next.models import escenarios as E
from src.promodel_next.models.builder import editar, eliminar_arribo, eliminar_proceso
from src.promodel_next.models.project import Project
from src.promodel_next.models.simbolos import actualizar
from src.promodel_next.motor import estadistica as S
from src.promodel_next.motor.simulador import simular
from src.promodel_next.ui.pages.resources import update_resource
from src.promodel_next.ui.pages.scenarios import Experiment
from src.promodel_next.ui.pages.simulation import Progress
from test_motor03 import window

PATH = Path(__file__).resolve().parents[1]/"examples/Escenarios.pmnext"


@pytest.fixture
def example():
    return load_project(PATH)


@pytest.fixture
def notices(monkeypatch):
    seen = []
    monkeypatch.setattr(QMessageBox, "warning", lambda *a: seen.append(a[2]))
    monkeypatch.setattr(QMessageBox, "question", lambda *a: QMessageBox.Yes)
    return seen


# Estadística ------------------------------------------------------------

@pytest.mark.parametrize("nivel,grados,t", [(95, 1, 12.7062), (95, 4, 2.7764), (95, 9, 2.2622), (95, 29, 2.0452), (95, 1000, 1.9623),
                                            (99, 1, 63.6567), (99, 9, 3.2498), (90, 9, 1.8331), (90, 120, 1.6577)])
def test_student_table(nivel, grados, t):
    assert S.cuantil_t(nivel, grados) == pytest.approx(t, abs=6e-5)


def test_interval_by_hand():
    d = S.intervalo([10, 12, 14, 16, 18])
    assert d["media"] == 14 and d["desviacion"] == pytest.approx(3.162278)
    assert d["mitad"] == pytest.approx(3.92643, abs=1e-4)
    solo = S.intervalo([7])
    assert solo["mitad"] is None and S.replicas_para(solo) is None


def test_interval_covers_the_true_mean():
    """Con 95 %, cerca de 95 de cada 100 intervalos contienen la media verdadera."""
    azar, dentro, t = Random(19), 0, S.cuantil_t(95, 9)
    for _ in range(4000):
        d = S.intervalo([azar.gauss(50, 8) for _ in range(10)])
        assert d["mitad"] == pytest.approx(t*d["desviacion"]/10**.5)
        dentro += abs(d["media"]-50) <= d["mitad"]
    assert dentro/4000 == pytest.approx(.95, abs=.012)


def test_suggested_replicas_reach_the_precision():
    d = S.intervalo([90, 110, 100, 120, 80])
    n = S.replicas_para(d)
    mitad = lambda k: S.cuantil_t(95, k-1)*d["desviacion"]/k**.5
    assert mitad(n) <= 5 < mitad(n-1)


def test_paired_difference():
    base = [100, 200, 300, 400]
    d = S.comparar(base, [x+5+e for x, e in zip(base, (.1, -.1, .2, -.2))])
    assert d["cambio"] == 1 and d["media"] == pytest.approx(5)
    assert S.comparar(base, base)["cambio"] == 0
    assert S.comparar(base, [x-3+e for x, e in zip(base, (.1, -.1, .2, -.2))])["cambio"] == -1
    assert S.comparar([1], [2])["cambio"] is None


# Modelo -----------------------------------------------------------------

def test_apply_equals_manual_edit(example):
    manual = deepcopy(example)
    manual.recursos["Montacargas"] = 1
    assert simular(E.aplicar(example, "Un montacargas"), 480) == simular(manual, 480)
    assert simular(E.aplicar(example, E.BASE), 480)["salidas"] == 68
    assert example.recursos["Montacargas"] == 2


def test_every_field_can_change(example):
    actualizar(example, "variables", None, "Lote", "Entera", 3)
    changes = {"unidades": "4", "capacidad": "inf", "frecuencia": "e(9) min", "cantidad": "2", "operacion": "WAIT Lote min", "inicial": "7"}
    seen = set()
    for x in E.disponibles(example):
        E.cambiar(copy := deepcopy(example), x, changes[x[2]])
        assert E.valor_base(copy, x) == {"capacidad": "INF"}.get(x[2], changes[x[2]])
        assert E.etiqueta(example, x).startswith(E.CAMPOS[x[0], x[2]])
        seen.add(x[2])
        with pytest.raises(ValueError):
            E.cambiar(deepcopy(example), x, "nada bueno ((")
    assert seen | {"unidades", "frecuencia"} == set(changes)


def test_references_follow_edits(example):
    actualizar(example, "variables", None, "Lote", "Entera", 3)
    update_resource(example, None, "Operario", 1)
    corte = next(f["id"] for f in example.procesos if f["locacion"] == "Corte")
    example.escenarios["parametros"] += [["variables", "Lote", "inicial"], ["procesos", corte, "operacion"]]
    for values in example.escenarios["casos"].values():
        values += ["5", "USE Operario FOR Lote min"]
    example.validar_estructura()
    update_resource(example, "Montacargas", "Carro", 2)
    update_resource(example, "Operario", "Tecnico", 1)
    actualizar(example, "variables", "Lote", "Tanda", "Entera", 3)
    assert example.escenarios["parametros"][0] == ["recursos", "Carro", "unidades"]
    assert example.escenarios["casos"]["Un montacargas"] == ["1", "", "5", "USE Tecnico FOR Tanda min"]
    simular(E.aplicar(example, "Un montacargas"), 100)
    actualizar(example, "variables", "Tanda", None)
    eliminar_proceso(example, next(i for i, f in enumerate(example.procesos) if f["id"] == corte))
    eliminar_arribo(example, 0)
    assert example.escenarios == {"parametros": [["recursos", "Carro", "unidades"]],
                                  "casos": {"Un montacargas": ["1"], "Tres montacargas": ["3"], "Más demanda": [""]}}
    example.validar_estructura()


def test_schema(example):
    data = example.to_dict()
    assert data["version_esquema"] == 19 and Project.from_dict(data) == example
    data["version_esquema"] = 15
    with pytest.raises(ValueError, match="Escenarios en versión anterior"):
        Project.from_dict(data)
    del data["proyecto"]["escenarios"], data["proyecto"]["ciclos"]
    assert Project.from_dict(data).escenarios == E.vacios()
    bad = deepcopy(example)
    bad.escenarios["casos"]["Un montacargas"].append("1")
    with pytest.raises(ValueError):
        bad.validar_estructura()


def test_experiment_uses_common_seeds(example):
    job = Experiment(example, 480, 0, 42, 3)
    for _ in job.steps():
        pass
    assert not job.error and len(job.rows) == 12
    groups = job.groups()
    assert list(groups) == [E.BASE, "Un montacargas", "Tres montacargas", "Más demanda"]
    for name, rows in groups.items():
        assert rows == [simular(E.aplicar(example, name), 480, 42+i, series=False) for i in range(3)]
    # Mismas llegadas en los escenarios que no cambian el arribo.
    assert [r["generadas"] for r in groups["Un montacargas"]] == [r["generadas"] for r in groups[E.BASE]]


def test_invalid_scenario_names_the_cell(example):
    example.escenarios["casos"]["Un montacargas"][1] = "e(0)min"
    with pytest.raises(ValueError, match="Un montacargas, Frecuencia de arribo · Pieza en Recepcion"):
        Experiment(example, 480, 0, 42, 2)


# Ventana ----------------------------------------------------------------

def test_define(window, example, notices):
    window.set_project(example)
    tab = window.scenarios.define
    headers = [tab.table.horizontalHeaderItem(i).text() for i in range(tab.table.columnCount())]
    assert headers == ["Dato", E.BASE, "Un montacargas", "Tres montacargas", "Más demanda"]
    assert [tab.table.item(0, j).text() for j in range(5)] == ["Unidades · Montacargas", "2", "1", "3", ""]
    window.run_simulation()
    tab.picker.setCurrentIndex(next(i for i, x in enumerate(tab.options) if x[2] == "capacidad" and "Corte" in tab.picker.itemText(i)))
    tab.add_parameter.click()
    tab.name.setText("Corte doble")
    tab.add_case.click()
    tab.table.item(2, 5).setText("4")
    assert example.escenarios["casos"]["Corte doble"] == ["", "", "4"]
    # Los escenarios no invalidan la última corrida del modelo.
    assert window.results.source is not None and window.dirty
    tab.table.item(2, 5).setText("mucho")
    assert "entero positivo o INF" in notices.pop() and tab.table.item(2, 5).text() == "4"
    tab.table.setCurrentCell(0, 5)
    tab.name.setText("Corte grande")
    tab.rename_case.click()
    assert "Corte grande" in example.escenarios["casos"]
    tab.table.setCurrentCell(0, 2)
    tab.name.setText("un MONTACARGAS")
    tab.copy_case.click()
    assert "Ya existe" in notices.pop()
    tab.name.setText("Copia")
    tab.copy_case.click()
    assert example.escenarios["casos"]["Copia"] == ["1", "", ""]
    tab.table.setCurrentCell(0, 6)
    tab.remove_case.click()
    assert "Copia" not in example.escenarios["casos"]
    tab.table.setCurrentCell(2, 0)
    tab.remove_parameter.click()
    assert len(example.escenarios["parametros"]) == 2
    window.workspace_page.undo()
    assert len(example.escenarios["parametros"]) == 3
    example.validar_estructura()


def test_run_compare_and_export(window, example, tmp_path):
    window.set_project(example)
    page = window.scenarios
    page.replicas.setValue(8)
    page.run.click()
    assert page.views.currentWidget() is page.compare
    tab = page.compare
    tab.indicator.setCurrentText("Tiempo medio (min)")
    assert [tab.table.item(i, 0).text() for i in range(4)] == [E.BASE, "Un montacargas", "Tres montacargas", "Más demanda"]
    assert [tab.table.item(i, 7).text() for i in range(3)] == ["Referencia", "Sube", "Baja"]
    assert len(tab.chart.items) == 4 and not tab.chart.grab().isNull()
    path = tmp_path/"comparacion.csv"
    tab.export(path)
    rows = list(csv.reader(path.open(encoding="utf-8-sig")))
    assert len(rows) == 1+4*len(tab.keys)
    assert {r[1] for r in rows[1:]} == set(page.compare.job.names)
    example.escenarios["casos"]["Un montacargas"][0] = "2"
    page.define.changed.emit()
    assert tab.job is None and "cambiaron" in tab.caption.text()


def test_single_replica_and_cancel(window, example, monkeypatch):
    window.set_project(example)
    page = window.scenarios
    page.replicas.setValue(1)
    page.run.click()
    assert "al menos 10" in page.compare.note.text() and page.compare.table.item(1, 2).text() == "—"
    page.compare.clear("")
    monkeypatch.setattr(Progress, "exec", lambda dialog: dialog.reject())
    page.run.click()
    assert page.compare.job is None and page.run.isEnabled()


def test_intervals_in_results(window, example):
    window.set_project(example)
    window.simulation.count.setValue(5)
    window.simulation.level.setCurrentIndex(2)
    window.run_simulation()
    rows = list(window.results.report.detail())
    header = next(i for i, r in enumerate(rows) if r[0] == "Confianza 99 %")
    runs = [simular(example, 480, 42+i)["salidas"] for i in range(5)]
    d = S.intervalo(runs, 99)
    assert rows[header+1][:3] == ("Salidas", f"{d['media']:.2f}", f"{d['mitad']:.2f}")
    table = window.results.dashboard.tables[3]
    assert table.item(0, 0).text() == "Salidas" and " a " in table.item(0, 2).text()


def test_window_height(window):
    window.showNormal()
    QApplication.processEvents()
    tall = [s for s in QApplication.screens() if s.availableGeometry().height() >= 800]
    if not tall:
        pytest.skip("Ninguna pantalla tiene 800 puntos de alto libres.")
    # La pantalla principal puede ser más baja, como la de una laptop con escala de 150 %.
    window.move(tall[0].availableGeometry().topLeft())
    window.sync_monitor(tall[0])
    QApplication.processEvents()
    assert window.minimumHeight() >= 800
    window.resize(1400, 300)
    QApplication.processEvents()
    assert window.height() >= 800
    # Con ese alto caben todas las secciones sin desplazar el menú.
    menu = window.navigation
    row = menu.visualItemRect(menu.item(0)).height()
    assert menu.verticalScrollBar().maximum() == 0, (
        f"ventana {window.height()}, menú {menu.viewport().height()}, fila {row}")


def test_same_style_as_app():
    source = (Path(__file__).resolve().parents[1]/"src/promodel_next/__main__.py").read_text(encoding="utf-8")
    assert 'app.setStyle("Fusion")' in source
    app = QApplication.instance()
    sheet = app.styleSheet()
    app.setStyleSheet("")  # Con una hoja de estilos puesta, Qt no dice cuál es el estilo base.
    try:
        assert app.style().name() == "fusion"
    finally:
        app.setStyleSheet(sheet)

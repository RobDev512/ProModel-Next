"""Motor 13: detección y diagnóstico de interbloqueos."""
import csv
from copy import deepcopy
from pathlib import Path
import random

import pytest
from PySide6.QtWidgets import QApplication

from src.promodel_next.io.project_file import load_project
from src.promodel_next.motor.interbloqueos import describir
from src.promodel_next.motor.simulador import simular
from src.promodel_next.ui.widgets.time_editor import FAMILIES, TimeEditor

ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture
def jam():
    return load_project(ROOT/"src/promodel_next/ayuda/ejemplos/Interbloqueo.pmnext")


@pytest.fixture
def team():
    return load_project(ROOT/"tests/fixtures/Cuadrilla.pmnext")


def test_locations(jam):
    """Con llegadas sin fin la agenda nunca se vacía. Antes no había aviso."""
    report = simular(jam, 480)["interbloqueos"]
    assert len(report["casos"]) == 1
    case = report["casos"][0]
    assert {p["locacion"]: p["espera"]["lugar"] for p in case["piezas"]} == {"Torno": ["Fresa"], "Fresa": ["Torno"]}
    assert case["minuto"] == max(p["desde"] for p in case["piezas"])
    text = describir(case)
    assert "retiene lugar en Torno y espera lugar en Fresa" in text


def test_fix_removes_it(jam):
    jam.procesos[3]["destino"] = "Fila"
    result = simular(jam, 5000)
    assert result["interbloqueos"] == {"casos": [], "detenidas": 0}
    assert result["salidas"] > 900


def test_resources(team):
    """Dos piezas toman dos recursos en orden contrario."""
    team.recursos = {"Operario": 1, "Grua": 1}
    team.arribos[0].update(cantidad="1", ocurrencias="INF", frecuencia="2 min")
    team.procesos[0].update(operacion="GET Operario; WAIT 3 min; GET Grua; WAIT 1 min; FREE Grua; FREE Operario",
                            movimiento="")
    team.procesos[1]["operacion"] = "GET Grua; WAIT 5 min; GET Operario; FREE Operario; FREE Grua"
    case = simular(team, 200)["interbloqueos"]["casos"][0]
    assert sorted((tuple(p["retiene"].items()), p["espera"]["recurso"]) for p in case["piezas"]) == [
        ((("Grua", 1),), "Operario"), ((("Operario", 1),), "Grua")]


def test_error_explains(team):
    team.procesos[0]["operacion"] = "GET Operario; WAIT 1 min; GET Operario"
    with pytest.raises(ValueError, match=r"Bloqueo.*Desde el minuto 1\.00: Pieza 1 retiene .*1 Operario y espera 1 Operario"):
        simular(team, 20)


def test_saturation_is_not_a_deadlock():
    project = load_project(ROOT/"src/promodel_next/ayuda/ejemplos/PrensaFIFO.pmnext")
    project.arribos[0]["frecuencia"] = "E(1) min"
    result = simular(project, 2000)
    assert result["ocupacion_final"]["Fila"] > 500
    assert result["interbloqueos"]["casos"] == []


def test_random_models_match_the_simulation(team):
    """El núcleo no vuelve a moverse y todo atasco final queda diagnosticado."""
    found = 0
    for seed in range(400):
        rng = random.Random(seed)
        project = deepcopy(team)
        names = ["Fila", "A", "B", "C"][:rng.randint(3, 4)]
        base, route = project.locaciones[0], project.procesos[0]
        project.locaciones = [dict(base, nombre=n, id=f"{i:032x}", capacidad="INF" if not i and rng.random() < .5
                                   else str(rng.randint(1, 3))) for i, n in enumerate(names)]
        project.recursos = {"Op": rng.randint(1, 3), "Mont": 1}
        project.procesos = []
        for i, name in enumerate(names):
            op = rng.choice(["WAIT U(1,4) min", "USE Op FOR U(1,4) min",
                             "GET Op; WAIT 1 min; GET Mont; WAIT 1 min; FREE Mont; FREE Op",
                             "GET Mont; WAIT 1 min; GET Op; WAIT 1 min; FREE Op; FREE Mont"])
            target = rng.choice([n for n in names if n != name])
            for j, (goal, rule) in enumerate(((target, "PROB 40%"), ("EXIT", "PROB 60%"))):
                project.procesos.append(dict(route, locacion=name, destino=goal, regla=rule, movimiento="",
                                             operacion="" if j else op, id=f"{100+10*i+j:032x}"))
        project.arribos = [dict(project.arribos[0], cantidad="1", ocurrencias="60", frecuencia="U(1,4) min")]
        moves = []
        try:
            result = simular(project, 3000, seed, registrar=lambda t, uid, *_: moves.append((t, uid)))
        except ValueError as error:
            assert "Desde el minuto" in str(error)
            found += 1
            continue
        report = result["interbloqueos"]
        inside = result["generadas"]-result["salidas"]
        assert bool(report["casos"]) == bool(inside), seed
        found += bool(inside)
        for case in report["casos"]:
            core = {p["pieza"]-1 for p in case["piezas"]}
            assert not any(t > case["minuto"] and uid in core for t, uid in moves), seed
    assert found > 40


def test_results_view(window, jam, tmp_path):
    results = window.results
    window.run_simulation()
    assert results.alert.isHidden()
    window.set_project(jam)
    window.simulation.count.setValue(2)
    window.run_simulation()
    assert not results.alert.isHidden()
    assert "2 de 2 réplicas" in results.alert.text() and "Desde el minuto" in results.alert.text()
    table = results.dashboard.tables[-1]
    assert table.columnCount() == 8 and table.rowCount() == 4
    results.report.export(tmp_path/"detalle.csv", True)
    with open(tmp_path/"detalle.csv", encoding="utf-8-sig", newline="") as file:
        rows = list(csv.reader(file))
    assert sum("lugar en Torno" in row for row in rows) == 4
    jam.nombre = "Otro"
    results.check(jam)
    assert results.alert.isHidden()


def test_editor_resizes_once(window):
    """Windows avisaba por consola al recibir varias alturas contradictorias."""
    editor = TimeEditor(window, "E(4) min", "min", True)
    editor.show()
    QApplication.processEvents()
    for i in range(len(FAMILIES)):
        heights = []
        original = type(editor).resizeEvent
        editor.resizeEvent = lambda event: (heights.append(event.size().height()), original(editor, event))
        editor.family.setCurrentIndex(i)
        QApplication.processEvents()
        assert len(heights) <= 1
        assert editor.height() == editor.layout().totalHeightForWidth(editor.width())
    editor.deleteLater()

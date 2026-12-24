"""Motor 16: redes de caminos y MOVE ON."""
from itertools import permutations
import random

from PySide6.QtCore import QPoint, QPointF, Qt
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication, QMessageBox
import pytest

from test_motor_variables import ROOT
from src.promodel_next.io.project_file import load_project, save_project
from src.promodel_next.models import redes
from src.promodel_next.models.builder import editar, editar_arribo, editar_proceso, eliminar
from src.promodel_next.models.project import Project
from src.promodel_next.models.simbolos import actualizar
from src.promodel_next.motor.simulador import revisar_textos, simular, validar
from src.promodel_next.ui.pages.road import NetworkPath


@pytest.fixture
def example():
    return load_project(ROOT/"src/promodel_next/ayuda/ejemplos/RedDeCaminos.pmnext")


@pytest.fixture
def line():
    """A -> B -> EXIT con una red de un tramo de 100 unidades y una pieza cada 10 minutos."""
    p = Project()
    editar(p, "entidades", None, "Pieza", velocidad="50")
    for name in "AB":
        editar(p, "locaciones", None, name, "INF")
    editar_arribo(p, None, "Pieza", "A", ocurrencias="3", frecuencia="10 min")
    editar_proceso(p, None, "Pieza", "A", "B", "WAIT 1 min", movimiento="MOVE ON Red_1")
    editar_proceso(p, None, "Pieza", "B", "EXIT", "WAIT 1 min")
    redes.crear(p, "Red_1")
    red = p.redes["Red_1"]
    a, b = (redes.agregar_nodo(red, x, 0, l["id"]) for x, l in zip((0, 2400), p.locaciones))
    redes.unir(red, a, b)
    return p


def test_travel_time_and_statistics(line):
    assert line.redes["Red_1"]["tramos"][0]["distancia"] == 100
    r = simular(line, 100)
    assert r["tiempo_medio"] == pytest.approx(4)  # 1 + 100/50 + 1
    segment, = r["redes"]["Red_1"]
    assert segment["tramo"] == "N1 ↔ N2" and segment["recorridos"] == 3
    assert segment["ocupacion"] == pytest.approx(3*2/100)
    line.redes["Red_1"]["tramos"][0]["factor"] = .5
    assert simular(line, 100)["tiempo_medio"] == pytest.approx(6)
    # El calentamiento y el horizonte recortan: sale en 1, 11 y 21, y viaja 4 min.
    r = simular(line, 23, calentamiento=12)
    assert r["redes"]["Red_1"][0]["recorridos"] == 1
    assert r["redes"]["Red_1"][0]["ocupacion"] == pytest.approx((3+2)/11)


def test_same_as_move_for(example):
    """MOVE ON equivale a escribir a mano la duración del recorrido, con los mismos números aleatorios."""
    twin = load_project(ROOT/"src/promodel_next/ayuda/ejemplos/RedDeCaminos.pmnext")
    for row in twin.procesos:
        found = redes.recorrido(twin, row)
        if found:
            row["movimiento"] = f"MOVE FOR {sum(s[3] for s in found[1]):.12f} min"
    a, b = simular(example, 3000, 7), simular(twin, 3000, 7)
    assert a["salidas"] == b["salidas"] > 400 and a["tiempo_medio"] == pytest.approx(b["tiempo_medio"], rel=1e-9)


def test_shortest_path_matches_brute_force():
    rng = random.Random(5)
    reached = 0
    for _ in range(300):
        red = redes.nueva()
        names = [redes.agregar_nodo(red, rng.randint(0, 500), rng.randint(0, 500)) for _ in range(6)]
        for _ in range(rng.randint(4, 10)):
            a, b = rng.sample(names, 2)
            if redes.unir(red, a, b):
                red["tramos"][-1].update(doble=rng.random() < .5, factor=rng.choice((.5, 1, 2)))
        cost = {}
        for t in red["tramos"]:
            c = t["distancia"]/t["factor"]
            cost[t["desde"], t["hasta"]] = c
            if t["doble"]:
                cost[t["hasta"], t["desde"]] = c
        start, end = names[0], names[-1]
        options = [sum(cost[p] for p in zip(walk, walk[1:])) for n in range(5) for middle in permutations(names[1:-1], n)
                   for walk in [(start, *middle, end)] if all(p in cost for p in zip(walk, walk[1:]))]
        path = redes.camino(red, start, end)
        if not options:
            assert path is None
            continue
        reached += 1
        assert path[0][1] == start and path[-1][2] == end
        assert all(x[2] == y[1] for x, y in zip(path, path[1:]))
        assert sum(cost[a, b] for _, a, b in path) == pytest.approx(min(options))
    assert 100 < reached < 300


def test_one_way(line):
    t = line.redes["Red_1"]["tramos"][0]
    t["doble"] = False
    validar(line)
    t["desde"], t["hasta"] = t["hasta"], t["desde"]
    with pytest.raises(ValueError, match="no tiene un camino de N1 a N2"):
        validar(line)


def test_messages(line):
    def fails(text):
        with pytest.raises(ValueError, match=text):
            validar(line)
    row = line.procesos[0]
    row["movimiento"] = "move on red_1"
    validar(line)
    row["movimiento"] = "MOVE ON Otra"
    fails("no existe la red «Otra»")
    assert "No existe la red «Otra»" in revisar_textos(line, movimiento="MOVE ON Otra")
    assert revisar_textos(line, movimiento="MOVE ON Red_1") is None
    row["movimiento"] = "MOVE ON Red_1"
    line.entidades[0]["velocidad"] = ""
    fails("necesita una velocidad")
    line.entidades[0]["velocidad"] = "50"
    access = line.redes["Red_1"]["accesos"].pop(line.locaciones[1]["id"])
    fails("B no está conectada")
    line.redes["Red_1"]["accesos"][line.locaciones[1]["id"]] = access
    line.procesos[1]["movimiento"] = "MOVE ON Red_1"
    fails("EXIT no tiene acceso")


def test_names_and_references(line):
    line.recursos = {"Operario": 1}
    actualizar(line, "variables", None, "Total", "Real", 0)
    for name in ("Operario", "total", "wait", "dos palabras"):
        with pytest.raises(ValueError):
            redes.crear(line, name)
    with pytest.raises(ValueError, match="red de caminos"):
        actualizar(line, "variables", None, "Red_1", "Real", 0)
    redes.crear(line, "Pasillo", "Red_1")
    assert line.procesos[0]["movimiento"] == "MOVE ON Pasillo" and list(line.redes) == ["Pasillo"]
    with pytest.raises(ValueError, match="se usa en"):
        redes.eliminar(line, "Pasillo")
    editar(line, "locaciones", 0, "Entrada", "INF")
    assert simular(line, 100)["salidas"] == 3
    line.procesos.clear()
    line.arribos.clear()
    eliminar(line, "locaciones", 0)
    line.validar_estructura()
    assert list(line.redes["Pasillo"]["accesos"].values()) == ["N2"]
    redes.eliminar(line, "Pasillo")
    assert line.redes == {}


def test_schema(line, tmp_path):
    again = load_project(save_project(line, tmp_path/"m.pmnext"))
    assert again.redes == line.redes
    data = line.to_dict()
    data["version_esquema"] = 12
    with pytest.raises(ValueError, match="versión anterior"):
        Project.from_dict(data)
    del data["proyecto"]["redes"]
    data["proyecto"]["procesos"][0]["movimiento"] = ""
    assert Project.from_dict(data).redes == {}
    for change in (dict(escala=0), dict(nodos={"N1": [0]}), dict(accesos={"x": "N1"}), dict(otro=1)):
        data = line.to_dict()
        data["proyecto"]["redes"]["Red_1"].update(change)
        with pytest.raises(ValueError):
            Project.from_dict(data)
    for change in (dict(distancia=-1), dict(factor=float("nan")), dict(hasta="N1"), dict(hasta="N9"), dict(doble=1)):
        data = line.to_dict()
        data["proyecto"]["redes"]["Red_1"]["tramos"][0].update(change)
        with pytest.raises(ValueError):
            Project.from_dict(data)


def test_split_and_measure():
    red = redes.nueva()
    a, b = redes.agregar_nodo(red, 0, 0), redes.agregar_nodo(red, 240, 0)
    assert redes.unir(red, a, b) and not redes.unir(red, b, a) and not redes.unir(red, a, a)
    red["escala"] = 2.5
    redes.remedir(red)
    assert red["tramos"][0]["distancia"] == 25
    red["tramos"][0].update(distancia=100, auto=False, doble=False)
    c = redes.partir(red, 0, 60, 8)
    assert red["nodos"][c] == [60, 0]
    assert [(t["desde"], t["hasta"], t["distancia"], t["doble"]) for t in red["tramos"]] == [(a, c, 25, False), (c, b, 75, False)]
    redes.quitar_nodo(red, c)
    assert red["tramos"] == []


def test_animation_follows_segments():
    path = NetworkPath(QPointF(0, 0), [QPointF(0, 10), QPointF(90, 10), QPointF(90, 100)], [1, 3], QPointF(90, 110))
    assert (path.at(0).x(), path.at(0).y()) == (0, 0)
    corner = path.at(.25)  # un cuarto del tiempo en el primer tramo
    assert (corner.x(), corner.y()) == pytest.approx((90, 10))
    assert path.at(.625).x() == pytest.approx(90) and 50 < path.at(.625).y() < 70
    assert (path.at(1).x(), path.at(1).y()) == pytest.approx((90, 110))
    still = NetworkPath(QPointF(1, 1), [QPointF(5, 5)], [], QPointF(9, 9))
    assert (still.at(1).x(), still.at(1).y()) == pytest.approx((9, 9))


@pytest.fixture
def page(window, line):
    line.redes = {}
    line.procesos[0]["movimiento"] = ""
    window.set_project(line)
    window.resize(1300, 800)
    window.navigation.setCurrentRow(8)
    window.show()
    QApplication.processEvents()
    return window.networks


def click(page, scene, button=Qt.LeftButton):
    plan = page.plan
    QTest.mouseClick(plan, button, Qt.NoModifier, (QPointF(*scene)*plan.scale+plan.origin).toPoint())


def test_draw_from_scratch(window, page, line):
    assert not page.modes["Dibujar"].isEnabled()
    page.add_button.click()
    assert list(line.redes) == ["Red_1"] and window.dirty
    rects = [r for _, _, r in page.plan.places]
    click(page, (rects[0].center().x(), rects[0].bottom()-6))
    click(page, (rects[0].center().x(), rects[0].bottom()+96))
    click(page, (rects[1].center().x(), rects[0].bottom()+96))
    click(page, (rects[1].center().x(), rects[1].bottom()-6))
    red = page.red
    assert len(red["nodos"]) == 4 and len(red["tramos"]) == 3 and len(red["accesos"]) == 2
    assert page.plan.active == "N4" and not page.plan.toolTip() and "Clic derecho" in page.status.text()
    click(page, (0, 0), Qt.RightButton)
    assert page.plan.active is None and len(red["nodos"]) == 4
    assert page.apply_button.text() == "Usar en rutas (1)"
    page.apply_button.click()
    assert line.procesos[0]["movimiento"] == "MOVE ON Red_1" and not page.apply_button.isEnabled()
    assert "1 ruta(s)" in page.status.text()
    validar(line)
    assert len(window.workspace_page.road_layers) == 1
    window.workspace_page.undo()
    assert line.procesos[0]["movimiento"] == "" and page.apply_button.isEnabled()
    window.workspace_page.undo()
    assert len(page.red["tramos"]) == 2 and page.segments.rowCount() == 2


def test_edit_tables(page, line, monkeypatch):
    warnings = []
    monkeypatch.setattr(QMessageBox, "warning", lambda *a, **k: warnings.append(a[2]))
    page.add_button.click()
    for x in (0, 240, 480):
        click(page, (x, 480))
    page.scale.setText("3")
    page.rescale()
    assert [t["distancia"] for t in page.red["tramos"]] == [30, 30]
    page.segments.item(0, 1).setText("42,5")
    assert page.red["tramos"][0]["distancia"] == 42.5 and not page.red["tramos"][0]["auto"]
    page.segments.item(0, 1).setText("nada")
    assert "mayor que cero" in warnings.pop() and page.segments.item(0, 1).text() == "42.5"
    assert not page.red["tramos"][0]["auto"]
    page.segments.item(0, 1).setText("")
    assert page.red["tramos"][0]["distancia"] == 30 and page.red["tramos"][0]["auto"]
    page.segments.item(1, 2).setText("50")
    assert page.red["tramos"][1]["factor"] == .5
    seen = []
    for _ in range(3):
        page.click_segment(0, 3)
        t = page.red["tramos"][0]
        seen.append((t["desde"], t["hasta"], t["doble"]))
    assert seen == [("N1", "N2", False), ("N2", "N1", False), ("N2", "N1", True)]
    page.accesses.cellWidget(0, 1).setCurrentIndex(2)
    assert page.red["accesos"] == {line.locaciones[0]["id"]: "N2"}
    page.name.setText("Pasillo norte")
    page.rename()
    assert warnings and page.current == "Red_1" and page.name.text() == "Red_1"
    page.name.setText("Pasillo")
    page.rename()
    assert list(line.redes) == ["Pasillo"] and page.picker.currentText() == "Pasillo"
    page.remove_button.click()
    assert line.redes == {} and not page.segments.isEnabled()


def test_move_split_and_delete(page, line):
    page.add_button.click()
    for x in (0, 240):
        click(page, (x, 480))
    page.modes["Mover"].click()
    plan = page.plan
    at = lambda x, y: (QPointF(x, y)*plan.scale+plan.origin).toPoint()
    QTest.mousePress(plan, Qt.LeftButton, Qt.NoModifier, at(240, 480))
    QTest.mouseMove(plan, at(480, 480))
    QTest.mouseRelease(plan, Qt.LeftButton, Qt.NoModifier, at(480, 480))
    assert page.red["nodos"]["N2"] == [480, 480] and page.red["tramos"][0]["distancia"] == 20
    page.modes["Dibujar"].click()
    click(page, (240, 482))
    assert len(page.red["tramos"]) == 2 and page.red["nodos"]["N3"][1] == 480
    page.modes["Borrar"].click()
    click(page, (120, 480))
    assert len(page.red["tramos"]) == 1 and len(page.red["nodos"]) == 3
    click(page, (480, 480))
    assert set(page.red["nodos"]) == {"N1", "N3"} and page.red["tramos"] == []
    page.plan.node = "N1"
    QTest.keyClick(plan, Qt.Key_Delete)
    assert set(page.red["nodos"]) == {"N3"}


def test_example_runs_and_shows(window, example):
    r = simular(example, 480)
    assert (r["generadas"], r["salidas"]) == (80, 68) and r["tiempo_medio"] == pytest.approx(39.617430)
    assert r["redes"]["Pasillo"][1]["recorridos"] == 71
    window.set_project(example)
    window.run_simulation()
    stage = window.results.replay.stage
    assert set(stage.roads) == {("Pieza", "Recepcion", "Corte"), ("Pieza", "Corte", "Ensamble"), ("Pieza", "Ensamble", "Embarque")}
    kinds = set()
    for t in range(0, 480, 3):
        stage.at_time(t/2)
        kinds |= {type(v[2]).__name__ for v in stage.travel.values()}
    assert "NetworkPath" in kinds
    assert not stage.grab().isNull()
    rows = list(window.results.report.detail())
    assert ("Réplica", "Red", "Tramo", "Distancia", "Recorridos", "Piezas en promedio") in rows

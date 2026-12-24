"""Motor 17: recursos móviles y MOVE WITH."""
import random

from PySide6.QtWidgets import QApplication, QMessageBox
import pytest

from test_motor_variables import ROOT
from src.promodel_next.io.project_file import load_project, save_project
from src.promodel_next.models import moviles, redes
from src.promodel_next.models.builder import editar, editar_arribo, editar_proceso
from src.promodel_next.models.project import Project
from src.promodel_next.motor.simulador import revisar_textos, simular, validar
from src.promodel_next.ui.pages.playback import Trace
from src.promodel_next.ui.pages.resources import update_resource

LEG = 240  # diez cuadros


@pytest.fixture
def example():
    return load_project(ROOT/"src/promodel_next/ayuda/ejemplos/Montacargas.pmnext")


@pytest.fixture
def line():
    """A y B separadas por cuatro tramos de 10; el montacargas G descansa en B."""
    p = Project()
    editar(p, "entidades", None, "Pieza", velocidad="50")
    for name in "AB":
        editar(p, "locaciones", None, name, "INF")
    editar_arribo(p, None, "Pieza", "A", ocurrencias="1", frecuencia="1 min")
    editar_proceso(p, None, "Pieza", "A", "B", movimiento="MOVE WITH G THEN FREE")
    editar_proceso(p, None, "Pieza", "B", "EXIT")
    redes.crear(p, "Red_1")
    red = p.redes["Red_1"]
    nodes = [redes.agregar_nodo(red, i*LEG, 0) for i in range(5)]
    for a, b in zip(nodes, nodes[1:]):
        redes.unir(red, a, b)
    red["accesos"] = {p.locaciones[0]["id"]: "N1", p.locaciones[1]["id"]: "N5"}
    p.recursos = {"G": 1}
    p.moviles = {"G": dict(moviles.nuevo("Red_1", "N5"), cargado=10., vacio=20., recoger=.5, dejar=.25)}
    return p


def test_single_trip(line):
    r = simular(line, 100)
    assert r["tiempo_medio"] == pytest.approx(40/20 + .5 + 40/10 + .25)
    m = r["moviles"]["G"]
    assert m["viajes"] == 1 and m["distancia"] == 80
    assert (m["vacio"], m["cargado"], m["regreso"]) == pytest.approx((.02, .04, 0))
    assert r["recursos"]["G"]["utilizacion"] == pytest.approx(.0675)
    line.moviles["G"]["base"] = "N1"
    r = simular(line, 100)
    assert r["tiempo_medio"] == pytest.approx(4.75) and r["moviles"]["G"]["regreso"] == pytest.approx(.02)


@pytest.mark.parametrize("returns", [True, False])
@pytest.mark.parametrize("base", ["N1", "N3", "N5"])
def test_matches_independent_calculation(line, returns, base):
    """Una unidad y muchas piezas, incluido el regreso interrumpido a la mitad de un tramo."""
    rng = random.Random(base+str(returns))
    line.moviles["G"].update(regresa=returns, base=base)
    line.arribos.clear()
    arrivals = sorted(round(rng.uniform(0, 400), 3) for _ in range(60))
    for t in arrivals:
        editar_arribo(line, None, "Pieza", "A", primera_vez=str(t), ocurrencias="1", frecuencia="1 min")
    home = int(base[1])-1
    free, node, total, interrupted, empties = 0., home, 0., 0, 0.
    for t in arrivals:
        start = max(t, free)
        place, ready = node, start
        if returns and node != home and start > free:
            way = 1 if home > node else -1
            for k in range(1, abs(home-node)+1):
                end = free+k*.5
                place = node+way*k
                ready = max(start, end)
                if start <= end:
                    interrupted += end > start
                    break
        pickup = ready+place*.5
        empties += place*.5
        node, free = 4, pickup+.5+4+.25
        total += free-t
    r = simular(line, 2000)
    assert r["salidas"] == 60 and r["tiempo_medio"] == pytest.approx(total/60)
    assert r["moviles"]["G"]["vacio"]*2000 == pytest.approx(empties)
    assert r["moviles"]["G"]["viajes"] == 60
    if returns and base != "N5":
        assert interrupted > 1


def test_nearest_unit_goes(line):
    """Con dos unidades va la más cercana; la otra no se mueve."""
    line.recursos["G"] = 2
    line.moviles["G"].update(regresa=False, base="N1")
    line.arribos.clear()
    for t in ("0", "50"):
        editar_arribo(line, None, "Pieza", "A", primera_vez=t, ocurrencias="1", frecuencia="1 min")
    r = simular(line, 100)
    assert r["moviles"]["G"]["vacio"] == 0 and r["tiempo_medio"] == pytest.approx(4.75)


def test_use_waits_for_arrival(line):
    """USE con un recurso móvil: primero llega a la locación y después trabaja."""
    line.procesos[0].update(operacion="USE G FOR 3 min", movimiento="MOVE FOR 1 min")
    assert simular(line, 100)["tiempo_medio"] == pytest.approx(2+3+1)


def test_keep_until_free(line):
    """Sin THEN FREE la pieza conserva el recurso; el siguiente traslado ya lo tiene a la mano."""
    editar(line, "locaciones", None, "C", "INF")
    line.redes["Red_1"]["accesos"][line.locaciones[2]["id"]] = "N3"
    line.procesos[0]["movimiento"] = "MOVE WITH G"
    line.procesos[1].update(destino="C", operacion="WAIT 2 min", movimiento="MOVE WITH G THEN FREE")
    editar_proceso(line, None, "Pieza", "C", "EXIT")
    r = simular(line, 100)
    assert r["tiempo_medio"] == pytest.approx(2+.5+4+.25 + 2 + .5+2+.25)
    assert r["recursos"]["G"]["capturas"] == r["recursos"]["G"]["liberaciones"] == 1
    line.procesos[1]["movimiento"] = "MOVE FOR 1 min"
    with pytest.raises(ValueError, match="faltan instrucciones FREE"):
        simular(line, 100)
    line.procesos[2]["operacion"] = "FREE G"
    assert simular(line, 100)["salidas"] == 1


def test_fixed_resource_with_time(line):
    line.recursos["Operario"] = 1
    line.arribos[0]["cantidad"] = "2"
    line.procesos[0]["movimiento"] = "MOVE WITH Operario FOR 3 min THEN FREE"
    assert simular(line, 100)["tiempo_medio"] == pytest.approx((3+6)/2)
    line.procesos[1]["movimiento"] = "MOVE WITH Operario FOR 1 min THEN FREE"
    assert simular(line, 100)["salidas"] == 2


def test_waiting_piece_keeps_its_place(line):
    """El lugar de destino se aparta al pedir el recurso y nunca se rebasa la capacidad."""
    line.locaciones[1]["capacidad"] = "1"
    line.arribos[0].update(ocurrencias="6")
    line.procesos[1]["operacion"] = "WAIT 9 min"

    class Watch:
        inside = most = 0

        def partida(self, t, uid, src, dst, entity, end):
            pass

        def __call__(self, t, uid, src, dst, entity):
            self.inside += (dst == "B")-(src == "B")
            self.most = max(self.most, self.inside)
    watch = Watch()
    r = simular(line, 500, registrar=watch)
    assert r["salidas"] == 6 and watch.most == 1


def test_deadlock_through_reserved_place(line):
    """Q conserva el montacargas y espera lugar en B; P apartó B y espera el montacargas."""
    p = line
    editar(p, "entidades", None, "Q", velocidad="50")
    editar(p, "locaciones", None, "D", "INF")
    p.redes["Red_1"]["accesos"][p.locaciones[2]["id"]] = "N3"
    p.locaciones[1]["capacidad"] = "1"
    p.arribos.clear()
    editar_arribo(p, None, "Q", "D", primera_vez="0", ocurrencias="1", frecuencia="1 min")
    editar_arribo(p, None, "Pieza", "A", primera_vez="3", ocurrencias="1", frecuencia="1 min")
    editar_proceso(p, None, "Q", "D", "B", "GET G; WAIT 5 min", movimiento="MOVE WITH G THEN FREE")
    editar_proceso(p, None, "Q", "B", "EXIT")
    with pytest.raises(ValueError, match="lugar apartado en B"):
        simular(p, 100)


def test_messages(line):
    def fails(text, **changes):
        row = dict(line.procesos[0])
        line.procesos[0].update(changes)
        with pytest.raises(ValueError, match=text):
            validar(line)
        line.procesos[0].update(row)
    validar(line)
    fails("Quita FOR", movimiento="MOVE WITH G FOR 2 min THEN FREE")
    fails("Recurso inexistente", movimiento="MOVE WITH X THEN FREE")
    fails("Escribe MOVE WITH", movimiento="MOVE WITH")
    fails("EXIT no tiene acceso", destino="EXIT")
    line.recursos["Operario"] = 1
    fails("es un recurso fijo", movimiento="MOVE WITH Operario THEN FREE")
    for text, message in (("MOVE WITH G THEN FREE", None), ("move with g", None), ("MOVE WITH G FOR 1", "Quita FOR"),
                          ("MOVE WITH Operario", "recurso fijo"), ("MOVE WITH Operario FOR 2 min", None),
                          ("MOVE WITH", "Escribe MOVE WITH"), ("MOVE WITH Nadie", "inexistente")):
        found = revisar_textos(line, movimiento=text)
        assert found is None if message is None else message in found
    line.moviles["G"]["base"] = ""
    fails("elige su nodo base")
    line.moviles["G"]["base"] = "N5"
    line.redes["Red_1"]["tramos"][0]["doble"] = False
    fails("no tiene un camino de N5 a N1")
    line.redes["Red_1"]["tramos"][0]["doble"] = True
    del line.redes["Red_1"]["accesos"][line.locaciones[0]["id"]]
    fails("no puede llegar a A")


def test_references(line):
    update_resource(line, "G", "Grua", 2)
    assert line.procesos[0]["movimiento"] == "MOVE WITH Grua THEN FREE" and list(line.moviles) == ["Grua"]
    with pytest.raises(ValueError, match="asignado"):
        update_resource(line, "Grua", None, 0)
    redes.crear(line, "Pasillo", "Red_1")
    assert line.moviles["Grua"]["red"] == "Pasillo"
    with pytest.raises(ValueError, match="Grua se mueve por"):
        redes.eliminar(line, "Pasillo")
    redes.quitar_nodo(line.redes["Pasillo"], "N5")
    moviles.limpiar_bases(line)
    assert line.moviles["Grua"]["base"] == ""
    line.validar_estructura()
    line.procesos[0]["movimiento"] = ""
    update_resource(line, "Grua", None, 0)
    assert line.moviles == {} == line.recursos


def test_schema(line, tmp_path):
    assert load_project(save_project(line, tmp_path/"m.pmnext")).moviles == line.moviles
    data = line.to_dict()
    data["version_esquema"] = 13
    with pytest.raises(ValueError, match="versión anterior"):
        Project.from_dict(data)
    del data["proyecto"]["moviles"]
    assert Project.from_dict(data).moviles == {}
    for change in (dict(base="N9"), dict(red="X"), dict(cargado=0), dict(dejar=-1), dict(regresa=1), dict(figura="../x"), dict(x=1)):
        data = line.to_dict()
        data["proyecto"]["moviles"]["G"].update(change)
        with pytest.raises(ValueError):
            Project.from_dict(data)


def test_animation_positions(line):
    line.arribos[0].update(ocurrencias="2", frecuencia="8 min")
    line.moviles["G"]["base"] = "N3"
    trace = Trace()
    simular(line, 100, registrar=trace)
    where = lambda t: trace.ubicacion(("G", 0), t)
    assert where(0) == (2*LEG, 0, None)
    assert where(.5)[0] == pytest.approx(LEG)
    assert where(1.2)[0] == 0 and where(1.2)[2] is None            # recoge
    x, _, piece = where(1.5+2)
    assert x == pytest.approx(2*LEG) and piece == 0                 # a la mitad del viaje con carga
    assert where(5.6)[0] == 4*LEG
    assert where(5.75+.5)[0] == pytest.approx(3*LEG) and where(5.75+.5)[2] is None  # regresa
    assert where(7.9)[0] == 2*LEG
    for times, *_ in trace.units.values():
        assert list(times) == sorted(times)
    assert trace.departures.count == 2


def test_interrupted_return_is_trimmed(line):
    line.moviles["G"].update(base="N1", vacio=5.)
    line.arribos.clear()
    for t in ("0", "7"):
        editar_arribo(line, None, "Pieza", "A", primera_vez=t, ocurrencias="1", frecuencia="1 min")
    trace = Trace()
    simular(line, 100, registrar=trace)
    times, xs, _, _ = trace.units["G", 0]
    assert list(times) == sorted(times)
    # Libre en 4.75; a los 7 min va en el segundo tramo de regreso y sigue hacia A sin saltos.
    assert trace.ubicacion(("G", 0), 7)[0] == pytest.approx(4*LEG-2.25/2*LEG)
    jumps = [abs(b-a) for a, b, s, t in zip(xs, xs[1:], times, times[1:]) if s == t]
    assert not jumps or max(jumps) < 1e-6


def test_panel(window, line, monkeypatch):
    warnings = []
    monkeypatch.setattr(QMessageBox, "warning", lambda *a, **k: warnings.append(a[2]))
    line.moviles.clear()
    line.procesos[0]["movimiento"] = ""
    window.set_project(line)
    page, panel = window.resources, window.resources.panel
    assert panel.name == "G" and not panel.enable.isChecked() and page.table.item(0, 2).text() == "Fijo"
    panel.enable.click()
    assert line.moviles["G"]["base"] == "N1" and window.dirty
    assert page.table.item(0, 2).text() == "Red_1 · base N1"
    panel.base.setCurrentIndex(5)
    assert line.moviles["G"]["base"] == "N5"
    panel.fields["cargado"].setText("12,5")
    panel.edit("cargado")
    assert line.moviles["G"]["cargado"] == 12.5
    panel.fields["cargado"].setText("0")
    panel.edit("cargado")
    assert "mayor que cero" in warnings.pop() and line.moviles["G"]["cargado"] == 12.5
    panel.home.click()
    assert line.moviles["G"]["regresa"] is False
    assert panel.use.text() == "Usar en rutas (1)"
    panel.use.click()
    assert line.procesos[0]["movimiento"] == "MOVE WITH G THEN FREE" and not panel.use.isEnabled()
    validar(line)
    panel.enable.click()
    assert "transporta piezas" in warnings.pop() and "G" in line.moviles and panel.enable.isChecked()
    window.workspace_page.undo()
    assert line.procesos[0]["movimiento"] == "" and panel.use.isEnabled()
    panel.enable.click()
    assert line.moviles == {}
    page.name.setText("Operario")
    page.add()
    assert panel.name == "Operario" and page.table.currentRow() == 1


def test_base_removed_from_plan(window, line):
    window.set_project(line)
    page = window.networks
    page.plan.node = "N5"
    page.plan.remove()
    assert line.moviles["G"]["base"] == "" and "sin elegir" in window.resources.table.item(0, 2).text()
    assert "Elige su nodo base" in window.resources.panel.status.text()


def test_example(window, example):
    r = simular(example, 480)
    assert r["generadas"] == 80 and r["salidas"] > 60 and not r["interbloqueos"]["casos"]
    window.set_project(example)
    window.run_simulation()
    stage = window.results.replay.stage
    carried = 0
    for t in range(0, 480, 7):
        stage.at_time(t)
        for key in stage.trace.units:
            piece = stage.trace.ubicacion(key, t)[2]
            if piece is not None:
                carried += 1
                assert piece in stage.travel
        assert not stage.grab().isNull()
    assert carried > 10
    rows = list(window.results.report.detail())
    assert any(row[:2] == ("Réplica", "Recurso móvil") for row in rows)


def test_figure_drawn_at_screen_size(window):
    from PySide6.QtCore import QRectF
    from PySide6.QtGui import QIcon, QPainter, QPixmap
    from src.promodel_next.ui.pages.playback import Stage
    asked = []

    class Icon(QIcon):
        def pixmap(self, size, ratio):
            asked.append(size.width())
            return QPixmap(size)

    canvas = QPixmap(200, 200)
    q = QPainter(canvas)
    for scale in (0.5, 1, 2, 0.001):
        q.resetTransform()
        q.scale(scale, scale)
        Stage.stamp(q, Icon(), QRectF(0, 0, 48, 48))
    q.end()
    assert asked == [24, 48, 96, 1]

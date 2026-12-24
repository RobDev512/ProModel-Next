"""Motor 18: turnos, descansos y fallas."""
import math
from copy import deepcopy
from random import Random

import pytest

from src.promodel_next.models import turnos as T
from src.promodel_next.models.builder import editar, editar_arribo, editar_proceso, eliminar
from src.promodel_next.models.project import Project
from src.promodel_next.motor.simulador import simular, validar
from src.promodel_next.ui.pages.resources import update_resource

DIURNO = dict(dias=[0, 1, 2, 3, 4], inicio=480, fin=960, descansos=[[600, 615], [780, 810]])


def taller(servicio="10", frecuencia="5", ocurrencias="INF", operacion=None, recursos=None, primera="0"):
    """Fila sin límite y una prensa de una pieza."""
    p = Project(nombre="Prueba")
    editar(p, "entidades", None, "Pieza")
    editar(p, "locaciones", None, "Fila", "INF")
    editar(p, "locaciones", None, "Prensa", "1")
    p.recursos.update(recursos or {})
    editar_arribo(p, None, "Pieza", "Fila", "1", primera, ocurrencias, frecuencia)
    editar_proceso(p, None, "Pieza", "Fila", "Prensa")
    editar_proceso(p, None, "Pieza", "Prensa", "EXIT", operacion or f"WAIT {servicio}")
    return p


def poner(p, nombre, turno="", *fallas):
    clase = "recursos" if nombre in p.recursos else "locaciones"
    clave = nombre if clase == "recursos" else next(l["id"] for l in p.locaciones if l["nombre"] == nombre)
    T.guardar_ficha(p, clase, clave, dict(turno=turno, fallas=[
        dict(nombre=n, base=b, cada=c, dura=d) for n, b, c, d in fallas]))


class Diario:
    """Registrador mínimo: salidas y paros."""
    def __init__(self):
        self.salidas, self.entradas, self.paros = [], [], []

    def __call__(self, t, uid, src, dst, entidad):
        if dst == "EXIT":
            self.salidas.append((uid, t))
        if dst == "Prensa":
            self.entradas.append((uid, t))

    def paro(self, t, clase, nombre, estado):
        self.paros.append((t, clase, nombre, estado))


# Calendario -----------------------------------------------------------

def test_calendar_against_minutes():
    """Compara minuto a minuto con una lectura directa del horario."""
    azar = Random(5)
    for _ in range(60):
        inicio, largo = azar.randrange(1440), azar.randrange(30, 1441)
        cortes = sorted(azar.sample(range(largo+1), 4)) if largo > 60 else []
        t = dict(dias=sorted(azar.sample(range(7), azar.randint(1, 7))), inicio=inicio, fin=(inicio+largo) % 1440,
                 descansos=[[(inicio+a) % 1440, (inicio+b) % 1440] for a, b in zip(cortes[::2], cortes[1::2])])
        try:
            T.validar_turno("Turno", t)
        except ValueError:
            continue
        semana = [False]*T.SEMANA
        for dia in t["dias"]:
            for m in range(largo):
                if not any(a <= m < b for a, b in zip(cortes[::2], cortes[1::2])):
                    semana[(dia*1440+inicio+m) % T.SEMANA] = True
        origen = [azar.randrange(7), azar.randrange(1440)]
        c = T.Calendario(t, origen)
        base = origen[0]*1440+origen[1]
        estados = [semana[(base+m) % T.SEMANA] for m in range(T.SEMANA*2+1)]
        assert [c.activo(m) for m in range(0, T.SEMANA, 7)] == estados[:T.SEMANA:7]
        cambios, m = [], 0
        while (m := c.siguiente(m)) <= T.SEMANA*2:
            cambios.append(m)
        assert cambios == [m for m in range(1, T.SEMANA*2+1) if estados[m] != estados[m-1]]


def test_always_open_has_no_changes():
    c = T.Calendario(dict(dias=list(range(7)), inicio=300, fin=300, descansos=[]), [3, 77])
    assert c.siempre and c.activo(0) and c.siguiente(0) == math.inf


@pytest.mark.parametrize("texto,valor", [("8", 480), ("08:30", 510), ("23:59", 1439), ("24:00", 0), ("7.15", 435)])
def test_hours(texto, valor):
    assert T.leer_hora(texto) == valor


@pytest.mark.parametrize("texto", ["", "25:00", "8:60", "24:01", "ocho", "-3"])
def test_bad_hours(texto):
    with pytest.raises(ValueError):
        T.leer_hora(texto)


def test_breaks_text():
    pares = T.leer_descansos("10:00-10:15, 13:00 - 13:30")
    assert pares == DIURNO["descansos"] and T.leer_descansos(T.escribir_descansos(pares)) == pares
    assert T.leer_descansos("") == []
    with pytest.raises(ValueError, match="Descanso inválido"):
        T.leer_descansos("10:00")
    assert T.escribir_dias([0, 1, 2, 3, 4]) == "Lun–Vie" and T.escribir_dias([0, 2]) == "Lun, Mié"


@pytest.mark.parametrize("cambio", [dict(dias=[]), dict(dias=[1, 0]), dict(dias=[7]), dict(inicio=1440), dict(inicio=True),
                                    dict(descansos=[[470, 490]]), dict(descansos=[[780, 810], [600, 615]]),
                                    dict(descansos=[[600, 615], [610, 620]]), dict(descansos=[[600, 600]]),
                                    dict(descansos=[[480, 960]])])
def test_invalid_shift(cambio):
    with pytest.raises(ValueError):
        T.validar_turno("Turno", {**DIURNO, **cambio})


# Locaciones -----------------------------------------------------------

def esperado(p, llegadas, servicio, detenida):
    """Salidas de un servidor FIFO avanzando el reloj minuto a minuto en pasos de 1/4."""
    paso, reloj, fila, actual, salidas = .25, 0., [], None, []
    pendientes = list(enumerate(llegadas))
    while len(salidas) < len(llegadas) and reloj < 40000:
        while pendientes and pendientes[0][1] <= reloj:
            fila.append(pendientes.pop(0))
        if actual and actual[1] <= 1e-9:
            salidas.append((actual[0], reloj))
            actual = None
        if not actual and fila and not detenida(reloj):
            actual = [fila.pop(0)[0], servicio]
        if actual and not detenida(reloj):
            actual[1] -= paso
        reloj += paso
    return salidas


def test_location_shift_against_stepping():
    """Turno al azar: pausa la operación y sigue con lo que faltaba."""
    azar = Random(18)
    for caso in range(25):
        inicio = azar.randrange(0, 1440, 15)
        largo = azar.randrange(120, 900, 15)
        a, b = sorted(azar.sample(range(15, largo, 15), 2))
        turno = dict(dias=sorted(azar.sample(range(7), azar.randint(2, 7))), inicio=inicio, fin=(inicio+largo) % 1440,
                     descansos=[[(inicio+a) % 1440, (inicio+b) % 1440]])
        servicio, cada, n = azar.randrange(1, 160)/4, azar.randrange(4, 200)/4, 25
        p = taller(f"{servicio}", f"{cada}", str(n))
        p.turnos["Uno"] = turno
        p.disponibilidad["inicio"] = [azar.randrange(7), azar.randrange(0, 1440, 5)]
        poner(p, "Prensa", "Uno")
        diario = Diario()
        simular(p, 40000, registrar=diario)
        c = T.Calendario(turno, p.disponibilidad["inicio"])
        previstas = esperado(p, [i*cada for i in range(n)], servicio, lambda t: not c.activo(t))
        assert dict(diario.salidas) == pytest.approx(dict(previstas)), caso
        assert [uid for uid, _ in diario.salidas] == [uid for uid, _ in previstas], caso


def test_clock_failure_by_hand():
    """Falla cada 25 min y tarda 5. Servicio de 10 con una pieza al inicio de cada tramo."""
    p = taller("10", "10", "6")
    poner(p, "Prensa", "", ("Atasco", "reloj", "25", "5"))
    diario = Diario()
    r = simular(p, 100, registrar=diario)
    # 0-10, 10-20, 20-35 (pausa 25-30), 35-45, 45-55 y 55-70 (pausa 55-60).
    assert diario.salidas == [(0, 10), (1, 20), (2, 35), (3, 45), (4, 55), (5, 70)]
    fila = r["paros"][0]
    assert fila["fallas"] == 3 and fila["falla"] == pytest.approx(.15) and fila["turno"] == 0
    assert fila["uso"] == pytest.approx(60/85)
    assert [x for x in diario.paros if x[3] == 2] == [(25, "L", "Prensa", 2), (55, "L", "Prensa", 2), (85, "L", "Prensa", 2)]


def test_usage_failure_counts_only_work():
    """Piezas cada 20 con servicio de 5: 12 min de operación se cumplen en la tercera pieza."""
    p = taller("5", "20", "6")
    poner(p, "Prensa", "", ("Desgaste", "uso", "12", "30"))
    diario = Diario()
    simular(p, 300, registrar=diario)
    # Trabaja 0-5, 20-25, 40-42; se repara 42-72 y termina a los 75. Luego 75-80 y 80-84, repara hasta 114.
    assert diario.salidas == [(0, 5), (1, 25), (2, 75), (3, 80), (4, 115), (5, 120)]


def test_failure_during_shift_break():
    """Al traslaparse, la locación vuelve cuando terminan los dos motivos."""
    p = taller("10", "500", "1")
    p.turnos["Uno"] = dict(dias=[0], inicio=480, fin=960, descansos=[[485, 500]])
    poner(p, "Prensa", "Uno", ("Falla", "reloj", "15", "12"))
    diario = Diario()
    r = simular(p, 40, registrar=diario)
    # Trabaja 0-5; descanso 5-20 y falla 15-27; termina a los 32.
    assert diario.salidas == [(0, 32)]
    assert r["paros"][0]["turno"] == pytest.approx(10/40) and r["paros"][0]["falla"] == pytest.approx(12/40)


def test_alternative_route_avoids_stopped_location():
    p = taller("4", "10", "5")
    editar(p, "locaciones", None, "Prensa2", "1")
    editar_proceso(p, None, "Pieza", "Fila", "Prensa2", regla="ALT")
    editar_proceso(p, None, "Pieza", "Prensa2", "EXIT", "WAIT 4")
    p.turnos["Uno"] = dict(dias=[0], inicio=500, fin=960, descansos=[])
    poner(p, "Prensa", "Uno")
    r = simular(p, 100)
    # Abre a las 8:20: las piezas de los minutos 0 y 10 van a la otra prensa.
    assert list(r["rutas"].values())[0] == 3 and list(r["rutas"].values())[2] == 2


def test_warmup_and_horizon_are_clipped():
    p = taller("10", "10")
    p.turnos["Uno"] = dict(dias=[0], inicio=480, fin=600, descansos=[])
    poner(p, "Prensa", "Uno")
    fila = simular(p, 200, calentamiento=100)["paros"][0]
    assert fila["turno"] == pytest.approx(.8) and fila["disponible"] == pytest.approx(.2) and fila["uso"] == pytest.approx(1)


def test_random_failures_match_theory():
    """Disponibilidad de largo plazo: MTBF / (MTBF + MTTR)."""
    p = taller("1", "e(5)")
    poner(p, "Prensa", "", ("Falla", "reloj", "e(90)", "e(10)"))
    fila = simular(p, 200000)["paros"][0]
    assert fila["disponible"] == pytest.approx(.9, abs=.01)


# Recursos -------------------------------------------------------------

def test_resource_finishes_then_leaves():
    """El operario acaba el servicio que cruza el descanso y regresa a su hora."""
    p = taller(operacion="USE Operario FOR 10", frecuencia="10", ocurrencias="5", recursos={"Operario": 1})
    p.turnos["Uno"] = dict(dias=[0], inicio=480, fin=960, descansos=[[495, 530]])
    poner(p, "Operario", "Uno")
    diario = Diario()
    r = simular(p, 100, registrar=diario)
    assert diario.salidas == [(0, 10), (1, 20), (2, 60), (3, 70), (4, 80)]
    fila = r["paros"][0]
    assert fila["turno"] == pytest.approx(.3) and fila["uso"] == pytest.approx(50/70)


def test_unit_failures_are_independent():
    """Tres unidades: cada una falla sola y las demás siguen atendiendo."""
    p = taller(operacion="USE Operario FOR 1", frecuencia="e(3)", recursos={"Operario": 3})
    poner(p, "Operario", "", ("Falla", "reloj", "e(80)", "e(20)"))
    diario = Diario()
    r = simular(p, 100000, registrar=diario)
    fila = r["paros"][0]
    assert fila["disponible"] == pytest.approx(.8, abs=.015)
    assert {x[3] for x in diario.paros} == {0, 1, 2, 3}


def test_repair_waits_for_busy_unit():
    """Falla a los 5 con la unidad ocupada hasta 20: repara de 20 a 28."""
    p = taller(operacion="USE Operario FOR 20", frecuencia="20", ocurrencias="2", recursos={"Operario": 1})
    poner(p, "Operario", "", ("Falla", "reloj", "5", "8"))
    diario = Diario()
    simular(p, 100, registrar=diario)
    assert diario.salidas == [(0, 20), (1, 48)]


def test_resource_never_exceeds_service(monkeypatch):
    """Con turno y fallas a la vez, nunca se asignan más unidades de las que hay en servicio."""
    from src.promodel_next.motor.recursos import Grupo
    original, vistos = Grupo.tomar, []

    def tomar(self, reloj, solicitud, cantidad):
        original(self, reloj, solicitud, cantidad)
        vistos.append(self.ocupadas <= self.unidades-self.fuera)
    monkeypatch.setattr(Grupo, "tomar", tomar)
    p = taller(operacion="USE 2 Operario FOR U(2,9)", frecuencia="e(6)", recursos={"Operario": 4})
    p.locaciones[1]["capacidad"] = "5"
    p.turnos["Uno"] = DIURNO
    poner(p, "Operario", "Uno", ("Falla", "reloj", "e(60)", "e(15)"), ("Batería", "reloj", "e(200)", "30"))
    r = simular(p, 20000)
    assert len(vistos) > 500 and all(vistos)
    fila = r["paros"][0]
    assert sum(fila[k] for k in ("disponible", "turno", "falla")) == pytest.approx(1)


def test_same_seed_same_result_and_untouched_streams():
    """Una falla que no ocurre dentro del horizonte no cambia ningún otro sorteo."""
    p = taller("e(4)", "e(5)")
    antes = simular(p, 2000)
    poner(p, "Prensa", "", ("Falla", "reloj", "99999", "5"))
    despues = simular(p, 2000)
    for k in ("salidas", "tiempo_medio", "ocupacion_media"):
        assert antes[k] == pytest.approx(despues[k])
    assert simular(p, 2000) == despues


def test_mobile_resource_with_shift():
    from pathlib import Path
    from src.promodel_next.io.project_file import load_project
    p = load_project(Path(__file__).resolve().parents[1]/"src/promodel_next/ayuda/ejemplos/Montacargas.pmnext")
    p.turnos["Uno"] = DIURNO
    poner(p, "Montacargas", "Uno", ("Batería", "reloj", "e(120)", "15"))
    r = simular(p, 480)
    assert 0 < r["salidas"] < 68 and r["paros"][0]["fallas"] > 0


# Modelo ---------------------------------------------------------------

def test_schema_roundtrip_and_migration():
    p = taller(recursos={"Operario": 1})
    p.turnos["Uno"] = deepcopy(DIURNO)
    poner(p, "Prensa", "Uno", ("Falla", "uso", "e(4)hr", "U(10,20)"))
    poner(p, "Operario", "Uno")
    data = p.to_dict()
    assert data["version_esquema"] == 19 and Project.from_dict(data) == p
    previo = taller().to_dict()
    previo["version_esquema"] = 14
    for campo in ("turnos", "disponibilidad", "escenarios", "ciclos"):
        del previo["proyecto"][campo]
    q = Project.from_dict(previo)
    assert q.turnos == {} and q.disponibilidad == T.vacia()
    data["version_esquema"] = 14
    with pytest.raises(ValueError, match="versión anterior"):
        Project.from_dict(data)


def test_edits_keep_references():
    p = taller(recursos={"Operario": 1})
    T.guardar_turno(p, None, "Uno", deepcopy(DIURNO))
    poner(p, "Fila", "Uno")
    poner(p, "Operario", "Uno")
    T.guardar_turno(p, "Uno", "Matutino", deepcopy(DIURNO))
    assert T.citas(p, "Matutino") == ["Fila", "Operario"]
    with pytest.raises(ValueError, match="asignado"):
        T.eliminar_turno(p, "Matutino")
    with pytest.raises(ValueError, match="Ya existe"):
        T.guardar_turno(p, None, "matutino", deepcopy(DIURNO))
    update_resource(p, "Operario", "Operador", 2)
    assert p.disponibilidad["recursos"].keys() == {"Operador"}
    update_resource(p, "Operador", None, 0)
    assert p.disponibilidad["recursos"] == {}
    editar(p, "locaciones", None, "Extra")
    poner(p, "Extra", "Matutino")
    eliminar(p, "locaciones", 2)
    poner(p, "Fila")
    T.eliminar_turno(p, "Matutino")
    assert p.disponibilidad == T.vacia()
    p.validar_estructura()


@pytest.mark.parametrize("falla,texto", [(("Falla", "reloj", "e(0)", "5"), "Falla de Prensa"), (("Falla", "reloj", "5", "nada"), "Falla de Prensa"),
                                         (("Falla", "reloj", "0", "5"), "Falla de Prensa")])
def test_bad_failure_times(falla, texto):
    p = taller()
    poner(p, "Prensa", "", falla)
    with pytest.raises(ValueError, match=texto):
        validar(p)


def test_resource_only_by_clock():
    p = taller(recursos={"Operario": 1})
    poner(p, "Operario", "", ("Falla", "uso", "5", "5"))
    with pytest.raises(ValueError, match="tiempo transcurrido"):
        p.validar_estructura()


# Ventana --------------------------------------------------------------

@pytest.fixture
def example():
    from pathlib import Path
    from src.promodel_next.io.project_file import load_project
    return load_project(Path(__file__).resolve().parents[1]/"src/promodel_next/ayuda/ejemplos/TurnosYFallas.pmnext")


@pytest.fixture
def notices(monkeypatch):
    from PySide6.QtWidgets import QMessageBox
    seen = []
    monkeypatch.setattr(QMessageBox, "warning", lambda *a: seen.append(a[2]))
    monkeypatch.setattr(QMessageBox, "question", lambda *a: QMessageBox.Yes)
    return seen


def write(page, key, text):
    field = page.fields[key]
    field.setText(text)
    field.editingFinished.emit()


def test_shift_editor(window, example, notices):
    window.set_project(example)
    tab = window.shifts.shifts
    assert tab.table.item(0, 4).text() == "Prensa, Inspector" and "36.25 horas" in tab.hours.text()
    tab.new_name.setText("Nocturno")
    tab.add_button.click()
    assert tab.current == "Nocturno" and window.dirty
    write(tab, "inicio", "22")
    write(tab, "fin", "6:00")
    write(tab, "descansos", "2:00-2:30")
    tab.days[5].click()
    assert example.turnos["Nocturno"] == dict(dias=[0, 1, 2, 3, 4, 5], inicio=1320, fin=360, descansos=[[120, 150]])
    assert "+1 día" in tab.table.item(1, 2).text() and "45 horas" in tab.hours.text()
    write(tab, "descansos", "12:00-13:00")
    assert "dentro del turno" in notices.pop() and tab.fields["descansos"].text() == "02:00-02:30"
    write(tab, "nombre", "Noche")
    assert "Noche" in example.turnos and "Nocturno" not in example.turnos
    tab.remove_button.click()
    assert list(example.turnos) == ["Matutino"]
    tab.remove_button.click()
    assert "asignado a Prensa, Inspector" in notices.pop() and "Matutino" in example.turnos


def test_assignment_and_failures(window, example, notices):
    window.set_project(example)
    tab = window.shifts.assign
    names = [tab.table.item(i, 0).text() for i in range(tab.table.rowCount())]
    assert names == ["Recepcion", "Prensa", "Espera", "Inspeccion", "Inspector"]
    tab.table.cellWidget(3, 2).setCurrentIndex(1)
    uid = example.locaciones[3]["id"]
    assert example.disponibilidad["locaciones"][uid]["turno"] == "Matutino"
    tab.table.cellWidget(3, 2).setCurrentIndex(0)
    assert uid not in example.disponibilidad["locaciones"]
    tab.table.setCurrentCell(1, 0)
    tab.add_button.click()
    fallas = example.disponibilidad["locaciones"][example.locaciones[1]["id"]]["fallas"]
    assert [f["nombre"] for f in fallas] == ["Atasco", "Falla"]
    tab.failures.item(1, 2).setText("N(100, 5) min")
    tab.failures.cellWidget(1, 1).setCurrentIndex(1)
    fallas = example.disponibilidad["locaciones"][example.locaciones[1]["id"]]["fallas"]
    assert fallas[1] == dict(nombre="Falla", base="uso", cada="N(100, 5) min", dura="U(10, 20) min")
    tab.failures.item(1, 4).setText("un rato")
    assert "por ejemplo 45 min" in notices.pop() and tab.failures.item(1, 4).text() == "U(10, 20) min"
    tab.failures.item(1, 0).setText("atasco")
    assert "Ya hay una falla" in notices.pop()
    tab.failures.selectRow(1)
    tab.remove_button.click()
    assert tab.failures.rowCount() == 1
    tab.table.setCurrentCell(4, 0)
    tab.add_button.click()
    assert tab.failures.cellWidget(0, 1) is None and "Cada unidad" in tab.note.text()
    window.workspace_page.undo()
    assert example.disponibilidad["recursos"]["Inspector"]["fallas"] == []


def test_start_time(window, example, notices):
    window.set_project(example)
    page = window.shifts
    page.day.setCurrentIndex(5)
    page.time.setText("7:30")
    page.time.editingFinished.emit()
    assert example.disponibilidad["inicio"] == [5, 450] and T.fecha(example, 1000) == "Dom 00:10"
    page.time.setText("77")
    page.time.editingFinished.emit()
    assert "Hora inválida" in notices.pop() and page.time.text() == "07:30"
    # En sábado nadie trabaja.
    window.run_simulation()
    assert "Salidas 0" in window.results.summary.text()


def test_results_and_animation(window, example):
    window.set_project(example)
    window.run_simulation()
    r = window.results
    assert "Generadas 80" in r.summary.text() and "Salidas 70" in r.summary.text()
    rows = list(r.report.detail())
    header = next(i for i, x in enumerate(rows) if x[:2] == ("Réplica", "Turnos y fallas"))
    assert rows[header+1][1:3] == ("Prensa", "Locación") and rows[header+2][1:3] == ("Inspector", "Recurso")
    stage = r.replay.stage
    trace = stage.trace
    assert trace.detenido("L", "Prensa", 119) == 0 and trace.detenido("L", "Prensa", 125) == 1
    assert trace.detenido("R", "Inspector", 125) == 2 and trace.detenido("L", "Espera", 125) == 0
    stage.at_time(125)
    r.replay.refresh()
    assert "(Lun 10:05)" in r.replay.info.text()
    assert "2 fuera" in r.replay.resources.bars["Inspector"].format()
    failing = next(t for t, v in zip(*trace.stops["L", "Prensa"]) if v == 2)
    before = stage.grab().toImage()
    stage.at_time(failing+1)
    assert stage.grab().toImage() != before
    # Sin turnos no aparece la hora.
    window.set_project(taller())
    window.run_simulation()
    assert "(Lun" not in window.results.replay.info.text()


def test_change_marks_results_outdated(window, example):
    window.set_project(example)
    window.run_simulation()
    window.shifts.shifts.days[6].click()
    assert "cambió" in window.results.caption.text()


def test_live_animation(window, example, monkeypatch):
    from src.promodel_next.ui.pages.simulation import Progress
    window.set_project(example)
    window.simulation.live.setChecked(True)

    def run(dialog):
        monkeypatch.setattr(dialog.frames, "seconds", lambda: .1)
        dialog.speed.choose(10)
        for _ in range(400):
            dialog.advance()
            if dialog.done_running:
                break
        assert dialog.job.rows == [simular(example, 480)]
        return 1
    monkeypatch.setattr(Progress, "exec", run)
    window.run_simulation()
    assert "Salidas 70" in window.results.summary.text()

"""Transportadores y costos. Los resultados se calcularon a mano o con una simulación paso a paso."""
import random

import pytest

from test_motor_grupos import cuadra, modelo
from src.promodel_next.models import builder, cintas
from src.promodel_next.models.project import Project
from src.promodel_next.models.turnos import nueva_ficha
from src.promodel_next.motor.simulador import simular, validar


def banda(p, nombre, largo=10, velocidad=1, acumula=True, orientacion="largo"):
    uid = next(l["id"] for l in p.locaciones if l["nombre"] == nombre)
    p.transportadores[uid] = dict(largo=largo, velocidad=velocidad, acumula=acumula, orientacion=orientacion)
    return p


def medir(p, entidad, largo, ancho=1):
    cintas.guardar_medida(p, next(e["id"] for e in p.entidades if e["nombre"] == entidad), largo, ancho)
    return p


def linea(veces=5, cada="1", servicio="WAIT 0", capacidad="INF", op="", **datos):
    """Llegan a una banda de 10 y pasan a una máquina."""
    return banda(modelo([("Pieza", "Banda", 1, veces, cada)], [("Pieza", "Banda", op, "", "Maquina"), ("Pieza", "Maquina", servicio, "", "EXIT")],
                        {"Banda": capacidad, "Maquina": 1}), "Banda", **datos)


class Marcas:
    """Registra a qué hora sale cada pieza de cada locación."""

    def __init__(self):
        self.salidas = {}

    def __call__(self, t, uid, origen, destino, entidad):
        self.salidas.setdefault(origen, []).append((round(t, 6), uid))


def horas(p, origen, minutos=200):
    m = Marcas()
    r = cuadra(simular(p, minutos, registrar=m))
    return [t for t, _ in m.salidas[origen]], r


def test_travel_time_discounts_the_piece():
    """(10 - 1) / 1 = 9 minutos, y a doble velocidad la mitad."""
    assert horas(linea(), "Banda")[0] == [9, 10, 11, 12, 13]
    assert horas(linea(velocidad=2), "Banda")[0] == [4.5, 5.5, 6.5, 7.5, 8.5]
    assert horas(medir(linea(cada="4"), "Pieza", 4), "Banda")[0] == [6, 10, 14, 18, 22]


def test_pieces_enter_with_their_own_space():
    """Llegan juntas: cada una espera a que la anterior deje libre su largo."""
    p = linea(1)
    p.arribos[0]["cantidad"] = "4"
    assert horas(p, "Banda")[0] == [9, 10, 11, 12]
    assert horas(medir(p, "Pieza", 3), "Banda")[0] == [7, 10, 13, 16]
    p.transportadores[p.locaciones[0]["id"]]["orientacion"] = "ancho"
    assert horas(p, "Banda")[0] == [9, 10, 11, 12]


@pytest.mark.parametrize("acumula, esperado", [(True, [9, 14, 19, 24]), (False, [9, 14, 19, 24])])
def test_blocked_exit(acumula, esperado):
    """La máquina tarda 5: con acumulación se juntan; sin ella se detiene la banda, pero aquí el ritmo es el mismo."""
    assert horas(linea(4, servicio="WAIT 5", acumula=acumula), "Banda")[0] == esperado


def test_non_accumulating_stops_everything():
    """La primera se queda 10 minutos al final. Las de atrás conservan su hueco de 6."""
    op = "MOVE; IF Vistas = 0 THEN BEGIN INC Vistas; WAIT 10 END"

    def crear(acumula):
        p = linea(3, "6", op=op, acumula=acumula)
        p.variables["Vistas"] = dict(tipo="Real", inicial=0)
        return horas(p, "Banda")
    con, r = crear(True)
    assert con == [19, 20, 21]  # Las demás ya estaban pegadas detrás.
    sin, r2 = crear(False)
    assert sin == [19, 25, 28]  # La banda estuvo parada de 9 a 19; la tercera entró mientras tanto.
    assert r2["cintas"]["Banda"]["parada"] == pytest.approx(10/200)


def test_operation_before_and_after_moving():
    """Sin MOVE la operación se hace al entrar y no deja pasar a nadie; después de MOVE, al final."""
    assert horas(linea(3, op="WAIT 2"), "Banda")[0] == [11, 14, 17]  # 2 de operación y 1 para dejar libre el principio.
    assert horas(linea(3, op="MOVE; WAIT 2"), "Banda")[0] == [11, 14, 17]
    assert horas(linea(1, op="WAIT 2; MOVE; WAIT 3"), "Banda")[0] == [14]


def test_length_limits_what_fits():
    """Con la salida cerrada caben 10 / 3 = 3 piezas; las demás esperan fuera."""
    p = medir(linea(20, servicio="WAIT 1000"), "Pieza", 3)
    r = cuadra(simular(p, 100))
    assert r["ocupacion_final"]["Banda"] == 3 and r["externas"] == 20-3-1
    assert r["cintas"]["Banda"]["ocupado"] == pytest.approx(.9, abs=.1) and r["utilizacion"]["Banda"] == r["cintas"]["Banda"]["ocupado"]
    assert simular(linea(20, servicio="WAIT 1000", capacidad=2), 100)["ocupacion_final"]["Banda"] == 2


def test_occupied_length():
    r = horas(linea(1), "Banda", 100)[1]
    assert r["cintas"]["Banda"]["ocupado"] == pytest.approx(9*1/10/100)


def test_transfer_to_a_conveyor_reserves_its_space():
    p = banda(modelo([("Pieza", "A", 6, 1, "1")], [("Pieza", "A", "", "", "Banda", "FIRST 1", "MOVE FOR 3"), ("Pieza", "Banda", "", "", "EXIT")],
                     {"A": 9, "Banda": "INF"}), "Banda", largo=4)
    r = cuadra(simular(p, 100))
    assert r["salidas"] == 6 and r["ocupacion_final"] == {"A": 0, "Banda": 0}


def test_two_conveyors_in_line():
    p = modelo([("Pieza", "B1", 1, 5, "1")], [("Pieza", "B1", "", "", "B2"), ("Pieza", "B2", "", "", "EXIT")], {"B1": "INF", "B2": "INF"})
    banda(banda(p, "B1", 10, 2), "B2", 10, 1)
    salen, r = horas(p, "B2")
    assert salen == [4.5+9+i for i in range(5)] and r["salidas"] == 5


def test_downtime_stops_the_belt():
    """Falla a los 5 minutos que dura 7: la pieza sale 7 minutos después."""
    p = linea(1)
    ficha = dict(nueva_ficha(), fallas=[dict(nombre="Paro", base="reloj", cada="5", dura="7")])
    p.disponibilidad["locaciones"][p.locaciones[0]["id"]] = ficha
    assert simular(p, 15.9)["salidas"] == 0
    assert horas(p, "Banda", 16.5)[0] == [16]


@pytest.mark.parametrize("cambio, texto", [
    (lambda p: p.procesos[0].update(operacion="GROUP 2 AS Pieza"), "no se puede usar sobre un transportador"),
    (lambda p: p.procesos[1].update(operacion="MOVE"), "solo se usa en un transportador"),
    (lambda p: p.procesos[0].update(operacion="MOVE; MOVE"), "un solo MOVE"),
    (lambda p: medir(p, "Pieza", 11), "no cabe en Banda"),
])
def test_messages(cambio, texto):
    p = linea()
    cambio(p)
    with pytest.raises(ValueError, match=texto):
        validar(p)


def paso_a_paso(llegadas, servicios, largo, velocidad, acumula, medidas, dt=.01):
    """La misma banda con pasos pequeños: entra si hay lugar, avanza, y la máquina toma una a la vez."""
    cola, cinta, libre, salen = list(range(len(llegadas))), [], 0.0, []
    for k in range(int(400/dt)):
        t = k*dt
        if cinta and cinta[0][1] >= largo-1e-6 and t >= libre-1e-9:
            i = cinta.pop(0)[0]
            salen.append(t)
            libre = t+servicios[i]
        if cola and llegadas[cola[0]] <= t+1e-9 and (not cinta or cinta[-1][1]-medidas[cinta[-1][0]] >= medidas[cola[0]]-1e-6):
            cinta.append([cola[0], medidas[cola[0]]])
            cola.pop(0)
        if acumula or not cinta or cinta[0][1] < largo-1e-6:
            tope = largo
            for p in cinta:
                p[1] = min(p[1]+velocidad*dt, tope)
                tope = p[1]-medidas[p[0]]
        if len(salen) == len(llegadas):
            break
    return salen


@pytest.mark.parametrize("semilla", range(12))
def test_matches_a_step_by_step_belt(semilla):
    azar = random.Random(semilla)
    acumula, n = bool(semilla % 2), 14
    largo, velocidad = azar.choice([6, 10, 15]), azar.choice([1, 2, 2.5])
    tipos = [azar.randint(0, 1) for _ in range(n)]
    tam = [1, azar.choice([2, 3])]
    huecos = [round(azar.uniform(.2, 3), 1) for _ in range(n)]
    llegadas = [round(sum(huecos[:i+1]), 1) for i in range(n)]
    servicios = [round(azar.uniform(.1, 4), 1) for _ in range(n)]
    p = modelo([(f"P{tipos[i]}", "Banda", 1, 1, "1") for i in range(n)],
               [(f"P{k}", l, op, "", d) for k in (0, 1) for l, op, d in (("Banda", "", "Maquina"), ("Maquina", "WAIT Dura", "EXIT"))],
               {"Banda": "INF", "Maquina": 1}, atributos={"Dura": ("Real", 0)})
    banda(p, "Banda", largo, velocidad, acumula)
    for k in (0, 1):
        if any(t == k for t in tipos):
            medir(p, f"P{k}", tam[k])
    for a, t, s in zip(p.arribos, llegadas, servicios):
        a["primera_vez"], a["logica"] = str(t), f"Dura = {s}"
    salen, _ = horas(p, "Banda", 400)
    assert salen == pytest.approx(paso_a_paso(llegadas, servicios, largo, velocidad, acumula, [tam[k] for k in tipos]), abs=.25)


# Costos -------------------------------------------------------------------

def con_costos(p, **datos):
    for l in p.locaciones:
        l["costos"] = str(datos.get(l["nombre"], ""))
    for e in p.entidades:
        e["costos"] = str(datos.get(e["nombre"], ""))
    for n in p.recursos:
        if n in datos:
            cintas.guardar_costo(p, n, *datos[n])
    return p


def test_costs_of_each_piece():
    """10 de material, 6 min a 120 por hora, y un operario 6 min a 60 por hora más 3 por uso."""
    p = con_costos(modelo([("Pieza", "A", 1, 4, "10")], [("Pieza", "A", "USE Ana FOR 6", "", "EXIT")], {"A": 1}, {"Ana": 1}),
                   Pieza=10, A=120, Ana=(60, 3))
    r = simular(p, 100)
    assert r["entidades"]["Pieza"]["costo"] == pytest.approx(4*(10+12+6+3))
    assert r["costos"]["locaciones"] == {"A": pytest.approx(48)}
    assert r["costos"]["recursos"]["Ana"] == dict(uso=pytest.approx(4*(6+3)), ocioso=pytest.approx(76))
    r = simular(p, 100, calentamiento=15)  # Se miden la tercera y la cuarta, y un minuto de la segunda.
    assert r["entidades"]["Pieza"]["costo"] == pytest.approx(3*31) and r["costos"]["locaciones"]["A"] == pytest.approx(2*(1+12))


def test_resource_kept_between_locations():
    p = con_costos(modelo([("Pieza", "A", 1, 1, "1")], [("Pieza", "A", "GET 2 Ana; WAIT 5", "", "B", "FIRST 1", "MOVE FOR 10"),
                   ("Pieza", "B", "FREE 1 Ana; WAIT 15; FREE Ana", "", "EXIT")], {"A": 1, "B": 1}, {"Ana": 2}), Ana=(60, 1))
    assert simular(p, 60)["entidades"]["Pieza"]["costo"] == pytest.approx(2*1+15+30)


@pytest.mark.parametrize("junta, costo", [("COMBINE 4 AS Caja", 4*10), ("GROUP 4 AS Caja", 4*10), ("SPLIT 4 AS Caja", 4*4*10/4)])
def test_costs_follow_the_pieces(junta, costo):
    p = con_costos(modelo([("Pieza", "A", 1, 4, "1")], [("Pieza", "A", junta, "", ""), ("Caja", "A", "", "", "EXIT")], {"A": 4}), Pieza=10, Caja=500)
    assert simular(p, 50)["entidades"]["Caja"]["costo"] == pytest.approx(costo)


def test_ungroup_divides_and_create_starts_with_its_cost():
    p = con_costos(modelo([("Pieza", "A", 2, 1, "1")], [("Pieza", "A", "GROUP 2 AS Caja", "", ""), ("Caja", "A", "WAIT 6", "", "B"), ("Caja", "B", "UNGROUP", "", ""),
                   ("Pieza", "B", "CREATE 1 AS Nota", "", "EXIT"), ("Nota", "B", "", "", "EXIT")], {"A": 2, "B": 2}), Pieza=10, A=100, Nota=3)
    r = simular(p, 50)
    assert r["entidades"]["Pieza"]["costo"] == pytest.approx(2*10+10) and r["entidades"]["Nota"]["costo"] == 6


def test_without_costs_nothing_is_reported():
    r = simular(linea(), 50)
    assert r["costos"] is None and r["entidades"]["Pieza"]["costo"] == 0


# Archivo ------------------------------------------------------------------

def test_file_and_catalog_changes():
    p = medir(linea(), "Pieza", 2, 3)
    p.recursos["Ana"] = 1
    cintas.guardar_costo(p, "Ana", 80, 0)
    assert Project.from_dict(p.to_dict()) == p
    viejo = linea().to_dict()
    viejo["proyecto"]["transportadores"] = {}
    for clase in ("transportadores", "medidas", "costos_recursos"):
        del viejo["proyecto"][clase]
    viejo["version_esquema"] = 20
    assert Project.from_dict(viejo).transportadores == {}
    from src.promodel_next.ui.pages.resources import update_resource
    update_resource(p, "Ana", "Eva", 1)
    assert p.costos_recursos == {"Eva": dict(hora=80, uso=0)}
    update_resource(p, "Eva", None, 0)
    assert p.costos_recursos == {}
    p.procesos.clear()
    p.arribos.clear()
    builder.eliminar(p, "locaciones", 0)
    builder.eliminar(p, "entidades", 0)
    assert p.transportadores == {} and p.medidas == {}


@pytest.mark.parametrize("cambio", [dict(largo=0), dict(velocidad=-1), dict(largo="10"), dict(acumula=1), dict(orientacion="x")])
def test_invalid_conveyor(cambio):
    p = linea()
    next(iter(p.transportadores.values())).update(cambio)
    with pytest.raises(ValueError):
        p.validar_estructura()


def test_random_models_with_belts_and_costs():
    azar = random.Random(4)
    for _ in range(40):
        p = modelo([("Pieza", "B1", azar.randint(1, 3), "INF", "e(2)"), ("Tapa", "D", 1, "INF", "e(2)")], [
            ("Pieza", "B1", azar.choice(["", "WAIT .3", "MOVE; WAIT e(1)"]), "", "M", "FIRST 1", azar.choice(["", "MOVE FOR 1"])),
            ("Pieza", "M", "USE Op FOR e(2); GROUP 2 AS Caja", "", ""),
            ("Caja", "M", "", "", "B2", "FIRST 1", azar.choice(["", "MOVE FOR 2"])),
            ("Caja", "B2", "MOVE; JOIN 1 Tapa", "", "F"), ("Tapa", "D", "", "", "B2", "JOIN 1"),
            ("Caja", "F", "UNGROUP", "", ""), ("Pieza", "F", "WAIT .5", "", "EXIT")],
            {"B1": azar.choice(["INF", 4]), "M": 3, "B2": "INF", "D": "INF", "F": 2}, {"Op": 2})
        for n in ("B1", "B2"):
            banda(p, n, azar.choice([5, 12]), azar.choice([1, 3]), azar.random() < .5)
        medir(p, "Caja", azar.choice([1, 2.5]))
        con_costos(p, Pieza=5, Tapa=1, M=30, Op=(60, 1))
        r = cuadra(simular(p, 300, azar.randint(1, 999)))
        assert r["salidas"] and all(0 <= c["ocupado"] <= 1+1e-9 for c in r["cintas"].values())

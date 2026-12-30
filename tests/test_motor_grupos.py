"""Juntar, separar, crear y pedir piezas. Los resultados se calcularon a mano."""
import random

import pytest

from src.promodel_next.models import builder
from src.promodel_next.models.project import Project
from src.promodel_next.models.simbolos import actualizar
from src.promodel_next.motor.simulador import revisar_textos, simular, validar


def modelo(arribos, procesos, locaciones, recursos=None, **catalogos):
    """arribos: (entidad, locación, cantidad, ocurrencias, frecuencia); procesos: (entidad, locación, operación, salida, destino, regla, movimiento)."""
    p = Project(nombre="Prueba", unidades_tiempo="Minutos", recursos=recursos or {})
    nombres = []
    for a in arribos:
        nombres.append(a[0])
    for f in procesos:
        nombres += [f[0], f[3]]
    for n in dict.fromkeys(n for n in nombres if n):
        builder.editar(p, "entidades", None, n)
    for n, capacidad in locaciones.items():
        builder.editar(p, "locaciones", None, n, str(capacidad))
    for clase, datos in catalogos.items():
        for n, d in datos.items():
            actualizar(p, clase, None, n, *d)
    for e, l, cantidad, veces, cada in arribos:
        builder.editar_arribo(p, None, e, l, cantidad, "0", str(veces), cada)
    for e, l, op, sale, destino, *resto in procesos:
        regla, movimiento = (*resto, *("FIRST 1", "")[len(resto):])
        builder.editar_proceso(p, None, e, l, destino, op, regla, sale or None, movimiento)
    return p


def cuadra(r):
    """Ninguna pieza se pierde ni aparece sola."""
    vivas = sum(r["ocupacion_final"].values())+r["en_transito"]+r["externas"]
    assert r["externas"] >= 0
    assert r["generadas"]+r["creadas"]-r["unidas"]-r["salidas"] == vivas
    for clave in ("generadas", "salidas", "creadas", "unidas"):
        assert r[clave] == sum(e[clave] for e in r["entidades"].values())
    return r


def test_group_and_ungroup():
    """12 piezas, una por minuto, en cajas de 4. La caja viaja 3 min y la pieza sale con su propio tiempo."""
    p = modelo([("Pieza", "Empaque", 1, 12, "1")], [
        ("Pieza", "Empaque", "GROUP 4 AS Caja", "", ""),
        ("Caja", "Empaque", "WAIT 2", "", "Anden", "FIRST 1", "MOVE FOR 3"),
        ("Caja", "Anden", "UNGROUP", "", ""),
        ("Pieza", "Anden", "WAIT 1", "", "EXIT")], {"Empaque": 10, "Anden": 20})
    r = cuadra(simular(p, 100))
    assert (r["generadas"], r["salidas"]) == (12, 12)
    assert r["entidades"]["Caja"]["creadas"] == r["entidades"]["Caja"]["unidas"] == 3
    assert r["entidades"]["Pieza"]["creadas"] == r["entidades"]["Pieza"]["unidas"] == 12
    # La caja se cierra en 3, 7 y 11: las piezas esperan 3, 2, 1 y 0, más 2 + 3 + 1.
    assert r["tiempo_medio"] == pytest.approx(1.5+6)
    # Contenido de Empaque: 0+1+2+3 min·pieza por caja y 2 de la caja.
    assert r["ocupacion_media"]["Empaque"] == pytest.approx(3*(6+2)/100)
    assert r["ocupacion_media"]["Anden"] == pytest.approx(12*1/100)


def test_group_keeps_identity_and_attributes():
    p = modelo([("Pieza", "Empaque", 1, 4, "1")], [
        ("Pieza", "Empaque", "GROUP 2 AS Caja", "", ""),
        ("Caja", "Empaque", "Peso = 50", "", "Anden"),
        ("Caja", "Anden", "UNGROUP LIFO", "", ""),
        ("Pieza", "Anden", "Suma = Suma * 10 + Peso", "", "EXIT")],
        {"Empaque": 2, "Anden": 5}, variables={"Suma": ("Real", 0), "Llega": ("Real", 0)}, atributos={"Peso": ("Real", 0)})
    p.arribos[0]["logica"] = "INC Llega; Peso = Llega"
    assert cuadra(simular(p, 50))["variables"]["Suma"]["final"] == 2143  # La última de cada caja sale primero.


@pytest.mark.parametrize("op, peso", [("GROUP 3 AS Caja", 0), ("GROUP 3", 1), ("COMBINE 3 AS Caja", 3), ("COMBINE 3", 3)])
def test_attributes_of_what_is_joined(op, peso):
    """Regla de ProModel: el grupo lleva los de la primera, o ninguno con AS; lo combinado, los de la última."""
    p = modelo([("Pieza", "A", 1, 3, "1")], [("Pieza", "A", op+"; Ve = Peso", "", "EXIT"), ("Caja", "A", "Ve = Peso", "", "EXIT")], {"A": 3},
               variables={"Ve": ("Real", 9), "Llega": ("Real", 0)}, atributos={"Peso": ("Real", 0)})
    p.arribos[0]["logica"] = "INC Llega; Peso = Llega"
    assert simular(p, 10)["variables"]["Ve"]["final"] == peso


def test_operation_inside_a_group_counts_for_each_piece():
    p = modelo([("Pieza", "A", 2, 1, "1")], [("Pieza", "A", "WAIT 1; GROUP 2 AS Caja", "", ""), ("Caja", "A", "WAIT 4; UNGROUP", "", ""),
               ("Pieza", "B", "", "", "EXIT")], {"A": 2, "B": 2})
    p.procesos[1]["operacion"] = "WAIT 4"
    p.procesos[1]["destino"] = "B"
    builder.editar_proceso(p, None, "Caja", "B", "", "UNGROUP")
    r = cuadra(simular(p, 20))
    assert r["entidades"]["Pieza"]["operacion"] == 2*5 and r["entidades"]["Pieza"]["tiempo"] == 2*5


def test_order_copies_attributes():
    p = modelo([("Pieza", "A", 1, 1, "1")], [("Pieza", "A", "Peso = 7; ORDER 2 Nota TO B", "", "EXIT"), ("Nota", "B", "Suma = Suma + Peso", "", "EXIT")],
               {"A": 1, "B": 1}, variables={"Suma": ("Real", 0)}, atributos={"Peso": ("Real", 0)})
    assert simular(p, 5)["variables"]["Suma"]["final"] == 14


def test_group_without_name_continues():
    p = modelo([("Pieza", "A", 1, 6, "1")], [("Pieza", "A", "GROUP 3; WAIT 5", "", "B"), ("Pieza", "B", "UNGROUP; WAIT 1", "", "EXIT")],
               {"A": 9, "B": 9})
    r = cuadra(simular(p, 50))
    assert r["salidas"] == 6 and r["tiempo_medio"] == pytest.approx(1+5+1)


def test_nested_groups():
    p = modelo([("Pieza", "A", 8, 1, "1")], [
        ("Pieza", "A", "GROUP 2 AS Caja", "", ""), ("Caja", "A", "GROUP 2 AS Tarima", "", ""), ("Tarima", "A", "WAIT 1", "", "B"),
        ("Tarima", "B", "UNGROUP", "", ""), ("Caja", "B", "WAIT 1; UNGROUP", "", ""), ("Pieza", "B", "", "", "EXIT")], {"A": 8, "B": 8})
    r = cuadra(simular(p, 50))
    assert r["salidas"] == 8 and r["tiempo_medio"] == 2
    assert [r["entidades"][n]["creadas"] for n in ("Pieza", "Caja", "Tarima")] == [8, 4+4, 2]


def test_combine_frees_capacity_and_starts_its_own_time():
    """Con capacidad 3, combinar 3 deja lugar para seguir recibiendo."""
    p = modelo([("Pieza", "Armado", 1, 9, "1")], [
        ("Pieza", "Armado", "COMBINE 3 AS Mesa", "", ""), ("Mesa", "Armado", "WAIT 1", "", "EXIT")], {"Armado": 3})
    r = cuadra(simular(p, 100))
    assert r["entidades"]["Mesa"]["salidas"] == 3 and r["unidas"] == 6 and r["creadas"] == 0
    assert r["entidades"]["Mesa"]["tiempo"]/3 == pytest.approx(1)  # Como en ProModel, no hereda la espera de sus partes.


def test_combine_passes_resources():
    p = modelo([("Pieza", "A", 1, 2, "1")], [("Pieza", "A", "GET Caja; COMBINE 2; WAIT 4; FREE 2 Caja", "", "EXIT")],
               {"A": 2}, {"Caja": 2})
    r = cuadra(simular(p, 20))
    assert r["salidas"] == 1 and r["recursos"]["Caja"]["liberaciones"] == 2
    assert r["recursos"]["Caja"]["utilizacion"] == pytest.approx((1+2*4)/40)


def test_split_and_create():
    p = modelo([("Tronco", "Sierra", 1, 2, "10")], [
        ("Tronco", "Sierra", "WAIT 2; SPLIT 4 AS Tabla", "", ""),
        ("Tabla", "Sierra", "WAIT 1; CREATE 1 AS Aserrin", "", "EXIT"),
        ("Aserrin", "Sierra", "WAIT 3", "", "EXIT")], {"Sierra": 1})
    r = cuadra(simular(p, 60))
    assert r["entidades"]["Tabla"]["salidas"] == 8 and r["entidades"]["Aserrin"]["salidas"] == 8 and r["entidades"]["Tronco"]["salidas"] == 0
    assert r["entidades"]["Tabla"]["tiempo"] == pytest.approx(8*1)  # Cada parte empieza sus tiempos al dividirse.
    assert r["entidades"]["Aserrin"]["tiempo"] == pytest.approx(8*3)  # Empieza al crearse.
    assert r["creadas"] == 2*3+8


def test_split_without_name_continues():
    p = modelo([("Lote", "A", 1, 1, "1")], [("Lote", "A", "SPLIT 5; WAIT 1", "", "EXIT")], {"A": 1})
    r = cuadra(simular(p, 10))
    assert r["salidas"] == 5 and r["ocupacion_media"]["A"] == pytest.approx(.5)


def test_rename():
    p = modelo([("Cruda", "Horno", 1, 3, "5")], [("Cruda", "Horno", "WAIT 2; RENAME AS Cocida", "", ""), ("Cocida", "Horno", "WAIT 1", "", "EXIT")],
               {"Horno": 1})
    r = cuadra(simular(p, 30))
    assert r["entidades"]["Cocida"]["salidas"] == 3 and r["tiempo_medio"] == 3 and r["creadas"] == r["unidas"] == 0


def test_join():
    """Cada chasis pide 4 ruedas, que llegan de 2 en 2 y tardan 1 min en el traslado."""
    p = modelo([("Chasis", "Linea", 1, 3, "10"), ("Rueda", "Almacen", 2, 6, "5")], [
        ("Chasis", "Linea", "JOIN 4 Rueda; WAIT 2", "Auto", "EXIT"),
        ("Rueda", "Almacen", "", "", "Linea", "JOIN 1", "MOVE FOR 1")], {"Linea": 1, "Almacen": "INF"})
    r = cuadra(simular(p, 100))
    assert r["entidades"]["Auto"]["salidas"] == 3 and r["entidades"]["Rueda"]["unidas"] == 12
    # Ruedas en 0, 5, 10, 15, 20, 25. Autos completos en 6, 16 y 26, más 2 min.
    assert r["entidades"]["Auto"]["tiempo"] == pytest.approx(8*3)
    assert r["ocupacion_final"]["Almacen"] == 0


def test_load_and_unload():
    """El camión carga 6, viaja 10 y descarga; las piezas siguen por su cuenta."""
    p = modelo([("Camion", "Patio", 1, 1, "1"), ("Pieza", "Bodega", 1, 8, "1")], [
        ("Camion", "Patio", "LOAD 6; WAIT 1", "", "Cliente", "FIRST 1", "MOVE FOR 10"),
        ("Pieza", "Bodega", "", "", "Patio", "LOAD 1"),
        ("Camion", "Cliente", "UNLOAD 4; WAIT 2; UNLOAD", "", "EXIT"),
        ("Pieza", "Cliente", "WAIT 1", "", "EXIT")], {"Patio": 1, "Bodega": "INF", "Cliente": 1})
    r = cuadra(simular(p, 60))
    assert r["entidades"]["Pieza"]["salidas"] == 6 and r["ocupacion_final"]["Bodega"] == 2
    # Carga completa en 5, sale en 6 y llega en 16. Cuatro salen en 17 y dos en 19.
    assert r["entidades"]["Pieza"]["tiempo"] == pytest.approx(4*17+2*19-15)
    assert r["entidades"]["Camion"]["tiempo"] == 18


def test_a_carrier_may_circulate_forever():
    p = modelo([("Camion", "Patio", 1, 1, "1"), ("Pieza", "Bodega", 1, "INF", "1")], [
        ("Camion", "Patio", "LOAD 2", "", "Cliente", "FIRST 1", "MOVE FOR 3"), ("Pieza", "Bodega", "", "", "Patio", "LOAD"),
        ("Camion", "Cliente", "UNLOAD", "", "Patio", "FIRST 1", "MOVE FOR 2"), ("Pieza", "Cliente", "", "", "EXIT")],
        {"Patio": 1, "Bodega": "INF", "Cliente": 1})
    r = cuadra(simular(p, 100))
    assert r["entidades"]["Pieza"]["salidas"] == 2*20 and r["entidades"]["Camion"]["salidas"] == 0
    p.procesos[2]["movimiento"] = p.procesos[0]["movimiento"] = ""
    with pytest.raises(ValueError, match="sin avance"):
        validar(p)


def test_load_permanent_leaves_with_the_carrier():
    p = modelo([("Camion", "Patio", 1, 1, "1"), ("Pieza", "Bodega", 3, 1, "1")], [
        ("Camion", "Patio", "LOAD 3 PERMANENT", "", "EXIT"), ("Pieza", "Bodega", "", "", "Patio", "LOAD")], {"Patio": 1, "Bodega": 9})
    r = cuadra(simular(p, 10))
    assert r["salidas"] == 1 and r["unidas"] == 3


def test_send_and_order():
    p = modelo([("Pieza", "Almacen", 10, 1, "1"), ("Cliente", "Mostrador", 1, 3, "5")], [
        ("Pieza", "Almacen", "", "", "Mostrador", "SEND 1", "MOVE FOR 2"),
        ("Pieza", "Mostrador", "", "", "EXIT"),
        ("Cliente", "Mostrador", "SEND 2 Pieza TO Mostrador; ORDER 1 Nota TO Archivo; WAIT 1", "", "EXIT"),
        ("Nota", "Archivo", "WAIT 1", "", "EXIT")], {"Almacen": "INF", "Mostrador": 5, "Archivo": 1})
    r = cuadra(simular(p, 40))
    assert r["entidades"]["Pieza"]["salidas"] == 6 and r["ocupacion_final"]["Almacen"] == 4
    assert r["entidades"]["Nota"]["salidas"] == r["entidades"]["Nota"]["creadas"] == 3


def test_send_waits_for_late_pieces():
    """El pedido hecho antes de que haya piezas se cumple cuando llegan."""
    p = modelo([("Aviso", "A", 1, 1, "1"), ("Pieza", "B", 1, 3, "5")], [
        ("Aviso", "A", "SEND 2 Pieza TO C", "", "EXIT"), ("Pieza", "B", "", "", "C", "SEND"), ("Pieza", "C", "", "", "EXIT")],
        {"A": 1, "B": 9, "C": 1})
    r = cuadra(simular(p, 30))
    assert r["entidades"]["Pieza"]["salidas"] == 2 and r["entidades"]["Pieza"]["tiempo"] == 0


def test_expression_quantities():
    p = modelo([("Pieza", "A", 1, 7, "1")], [("Pieza", "A", "GROUP Tamano AS Caja", "", ""),
               ("Caja", "A", "INC Tamano", "", "EXIT")], {"A": 9}, variables={"Tamano": ("Entera", 3)})
    r = cuadra(simular(p, 30))
    assert r["entidades"]["Caja"]["salidas"] == 2  # Una de 3 y otra de 4.
    p.variables["Tamano"]["inicial"] = 0
    with pytest.raises(ValueError, match="GROUP recibió 0"):
        simular(p, 30)


def test_statistics_series_match():
    p = modelo([("Pieza", "A", 1, 12, "1")], [("Pieza", "A", "GROUP 3 AS Caja", "", ""), ("Caja", "A", "WAIT 1", "", "EXIT")], {"A": 9})
    r = simular(p, 24)
    serie = r["series"]["Piezas en el sistema"]
    assert sum(serie)/len(serie) == pytest.approx(r["ocupacion_media"]["A"])


# Errores claros -----------------------------------------------------------

@pytest.mark.parametrize("op, texto", [
    ("GROUP", "necesita un número de piezas"), ("GROUP 0", "mayor que cero"), ("GROUP 2 AS Nada", "No existe la entidad «Nada»"),
    ("SPLIT 2 AS", "falta la entidad"), ("UNGROUP 3", "UNGROUP LIFO"), ("RENAME", "nombre nuevo"), ("JOIN 2", "entidad existente"),
    ("JOIN 2 Nada", "entidad existente"), ("LOAD", "LOAD 6"), ("SEND 1 Pieza", "necesita el destino"), ("SEND 1 Pieza TO Nada", "No existe la locación"),
    ("WAIT UNTIL", "necesita una condición"), ("WAIT UNTIL 3", "no es una condición"),
])
def test_syntax_messages(op, texto):
    p = modelo([("Pieza", "A", 1, 1, "1")], [("Pieza", "A", "", "", "EXIT")], {"A": 1})
    assert texto in revisar_textos(p, operacion=op)


@pytest.mark.parametrize("procesos, texto", [
    ([("Pieza", "A", "GROUP 5 AS Caja", "", ""), ("Caja", "A", "", "", "EXIT")], "GROUP 5 nunca se junta con capacidad 4"),
    ([("Pieza", "A", "GROUP 2 AS Caja", "", ""), ("Caja", "B", "", "", "EXIT")], "ruta incompleta en ('Caja', 'A')"),
    ([("Pieza", "A", "WAIT 1", "", "")], "falta el destino"),
    ([("Pieza", "A", "JOIN 1 Tapa", "", "EXIT"), ("Tapa", "B", "", "", "EXIT")], "ninguna ruta lleva Tapa a A con la regla JOIN"),
    ([("Pieza", "A", "", "", "B", "JOIN 1"), ("Pieza", "B", "", "", "EXIT")], "nadie la pide"),
    ([("Pieza", "A", "RENAME B1", "", ""), ("B1", "A", "RENAME Pieza", "", "")], "sin camino a EXIT"),
    ([("Pieza", "A", "GROUP 2 AS Caja", "", ""), ("Caja", "A", "", "", "B"), ("Caja", "B", "UNGROUP", "", "")], "ruta incompleta en ('Pieza', 'B')"),
])
def test_model_messages(procesos, texto):
    p = modelo([("Pieza", "A", 1, 1, "1")], procesos, {"A": 4, "B": 4})
    with pytest.raises(ValueError) as error:
        validar(p)
    assert texto in str(error.value)


def test_ungrouped_piece_without_route():
    p = modelo([("Pieza", "A", 1, 1, "1")], [("Pieza", "A", "UNGROUP", "", "")], {"A": 1})
    with pytest.raises(ValueError):
        simular(p, 5)


def test_resources_inside_a_group_must_be_freed():
    p = modelo([("Pieza", "A", 1, 2, "1")], [("Pieza", "A", "GET Pinza; GROUP 2 AS Caja", "", ""), ("Caja", "A", "", "", "EXIT")], {"A": 2}, {"Pinza": 2})
    with pytest.raises(ValueError, match="sin liberar Pinza"):
        simular(p, 5)


def test_rename_and_delete_entity_follow_the_logic():
    p = modelo([("Pieza", "A", 1, 4, "1")], [("Pieza", "A", "GROUP 2 AS Caja", "", ""), ("Caja", "A", "", "", "EXIT")], {"A": 2})
    i = next(i for i, e in enumerate(p.entidades) if e["nombre"] == "Caja")
    builder.editar(p, "entidades", i, "Caja grande")
    assert p.procesos[0]["operacion"] == 'GROUP 2 AS "Caja grande"' and simular(p, 20)["salidas"] == 2
    builder.editar(p, "entidades", None, "Sola")
    p.procesos[0]["operacion"] = "GROUP 2 AS Sola"
    with pytest.raises(ValueError, match="se usa en la lógica"):
        builder.eliminar(p, "entidades", len(p.entidades)-1)


def test_random_models_never_lose_pieces():
    """Modelos al azar con todas las instrucciones: la cuenta de piezas siempre cuadra."""
    azar = random.Random(11)
    for _ in range(60):
        n, k, m = azar.randint(1, 5), azar.randint(1, 4), azar.randint(1, 3)
        junta = azar.choice([f"GROUP {n} AS Caja", f"COMBINE {n} AS Caja", f"ACCUM {n}; RENAME Caja", f"SPLIT {n} AS Caja", f"CREATE {k} AS Extra; RENAME AS Caja"])
        p = modelo([("Pieza", "A", azar.randint(1, 3), "INF", "e(3)"), ("Tapa", "D", 1, "INF", "e(2)")], [
            ("Pieza", "A", f"WAIT e({k}); {junta}", "", ""),
            ("Caja", "A", f"WAIT U(1, {k+1})", "", "B", "FIRST 1", azar.choice(["", "MOVE FOR 2", "MOVE FOR e(1)"])),
            ("Caja", "B", f"JOIN {m} Tapa; USE Op FOR e({m})", "", "C"),
            ("Caja", "C", f"UNGROUP; SPLIT {k}; WAIT 1", "", "EXIT"),
            ("Pieza", "C", "WAIT e(1)", "", "EXIT"),
            ("Tapa", "D", "", "", "B", "JOIN 1", azar.choice(["", "MOVE FOR 1"])),
            ("Extra", "A", "WAIT 1", "", "EXIT")],
            {"A": azar.randint(5, 9), "B": azar.randint(1, 3), "C": azar.randint(1, 4), "D": azar.choice([5, "INF"])}, {"Op": 1})
        r = cuadra(simular(p, 400, azar.randint(1, 999)))
        assert r["salidas"]

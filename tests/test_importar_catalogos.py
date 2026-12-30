"""Lo que la 1.1 importa de ProModel: catálogos, ciclos, bloques de ruta, unidades, redes por tiempo y otra escritura."""
import pytest

from src.promodel_next.io.importers.catalogos import calcular, promedio, repartir
from src.promodel_next.io.importers.logica import limpiar, unidades
from src.promodel_next.io.importers.promodel import trasladar
from src.promodel_next.io.importers.revision import revisar
from src.promodel_next.io.importers.tablas import juntar_unidades, partir_regla, repetidos
from src.promodel_next.models.project import CAMPOS_TABLAS, Project
from src.promodel_next.motor.simulador import revisar_textos, simular
from test_importar_completo import PROCESOS, VARIABLES, importar, seccion
from test_motor_grupos import cuadra, modelo


def limpio(texto):
    return limpiar(texto, {}, set())


# ==================== ESCRITURA ====================

@pytest.mark.parametrize("original, esperado", [
    ("INC(Total)", "INC Total"), ("dec (Total, 2)", "dec Total, 2"), ("WAIT 5 sec", "WAIT 5 seg"), ("WAIT N(5, 1) Hours", "WAIT N(5, 1) hr"),
    ("IF CLOCK(day) > 2 THEN WAIT 3 mins", "IF CLOCK(d) > 2 THEN WAIT 3 min"), ("WAIT '1:30:'", "WAIT 90 min"),
    ("USE Op\n  FOR 5 min", "USE Op FOR 5 min"), ("GROUP 4\n AS Caja", "GROUP 4 AS Caja"), ("IF a > 1 AND\n b < 2 THEN INC c", "IF a > 1 AND b < 2 THEN INC c"),
    ("GET 2 Op, 99", "GET 2 Op"), ("USE Op, 10 FOR 3 min", "USE Op FOR 3 min"), ("GET A AND 2 B", "GET A\nGET 2 B"),
    ("IF x = 1 THEN USE A AND B FOR 2 min", "IF x = 1 THEN BEGIN GET A; GET B; WAIT 2 min; FREE A; FREE B END"),
    ("MOVE WITH Op, 100 THEN FREE", "MOVE WITH Op THEN FREE"), ("Day = 3 # nota", "Day = 3"),
])
def test_other_ways_of_writing(original, esperado):
    assert limpio(original) == esperado


def test_units_inside_names_stay():
    assert unidades("Sec_1 = Days + 2") == "Sec_1 = Days + 2" and unidades("x = sec") == "x = sec"


def test_small_accounts():
    assert calcular("2*(3+1)") == 8 and calcular("x+1") is None and calcular("9**9") is None and calcular("1/0") is None
    assert promedio("N(100, 5)") == (100, True) and promedio("T(1, 2, 6)") == (3, True) and promedio("7") == (7, False) and promedio("B(1,2)")[0] is None
    assert repartir([5, 20, 5, 35, 10, 20, 5], 100) == [5, 20, 5, 35, 10, 20, 5] and repartir([1, 1, 1], 10) == [4, 3, 3]
    assert partir_regla("FIRST 10") == ("FIRST", "10") and partir_regla("0.3") == ("0.3", "1") and partir_regla("IF Peso > 4, 2") == ("IF Peso > 4", "2")


# ==================== TABLAS DEL TEXTO ====================

CATALOGOS = [
    *seccion("Macros", "  ID         Texto       ", "  ---------- ------------", "  Tarda      N(3,1) min", "  Cuantas    4"),
    *seccion("Arreglos", "  ID         Dimensiones  Tipo         Importar Archivo Exportar Archivo Deshabilitar       Persistir",
             "  ---------- ------------ ------------ ---------------- ---------------- ------------------ ---------",
             "  Lotes      2,2          Integer                                        Ninguno            No"),
    *seccion("Subrutinas", "  ID         Tipo         Parámetro  Tipo         Lógica            ", "  ---------- ------------ ---------- ------------ ------------------",
             "  Doble      Real         Dato       Real         RETURN Dato * 2", "  Sumar      Ninguna      M          Integer      INC Total, M",
             "                          SD         Real         INC(Hechas, SD)"),
    *seccion("Distribución de Usuario", "  ID         Tipo         Acumulativa  Porcentaje   Valor       ", "  ---------- ------------ ------------ ------------ ------------",
             "  Clase      Discreta     No           70           1", "                                       30           2",
             "  Demora     Continua     Sí           0            3", "                                       100          8"),
    *seccion("Tablas de Funciones", "  ID           Valor Independiente Valor Dependiente", "  ------------ ------------------- -----------------",
             "  Llegan       0                   50", "               2                   40", "               4                   100"),
    *seccion("Tiempos Muertos por Uso Locaciones", "  Loc        Frecuencia   Primera Vez  Prioridad    Lógica            ",
             "  ---------- ------------ ------------ ------------ ------------------", "  Torno      E(200) min   E(200) min   99           WAIT E(5) min"),
]
INICIAL = "  Lógica de Inicialización:          Lotes[1,2] = 25\r\n                                     Total = Cuantas * 2"


def test_catalogs_of_the_text(tmp_path):
    p = importar(tmp_path, INICIAL, VARIABLES, CATALOGOS, procesos=[l.replace("wait U(3,1) min", "WAIT Tarda") for l in PROCESOS])
    assert p.macros == {"Tarda": "N(3,1) min", "Cuantas": "4"}
    assert p.arreglos["Lotes"] == dict(tipo="Entera", dimensiones=[2, 2], inicial=[0, 25, 0, 0]) and p.variables["Total"]["inicial"] == 8
    assert p.subrutinas["Sumar"] == dict(parametros=[["M", "Entera"], ["SD", "Real"]], texto="INC Total, M\nINC Hechas, SD") or \
        [t for _, t in p.subrutinas["Sumar"]["parametros"]] == ["Entera", "Real"]
    assert p.distribuciones == {"Clase": dict(tipo="Discreta", acumulada=False, puntos=[[70, 1], [30, 2]]),
                                "Demora": dict(tipo="Continua", acumulada=True, puntos=[[0, 3], [100, 8]])}
    ficha = next(iter(p.disponibilidad["locaciones"].values()))
    assert [(f["base"], f["cada"], f["dura"]) for f in ficha["fallas"]] == [("uso", "E(200) min", "E(5) min")]
    r = revisar(p)
    assert r.lista, r.problema
    assert not any("no se importó: agrégalo" in a for a in r.avisos)
    cuadra(simular(r.proyecto, 300))


@pytest.mark.parametrize("dato, valor", [(-3, 50), (0, 50), (1, 45), (2, 40), (3, 70), (4, 100), (9, 100)])
def test_function_table_joins_its_points(tmp_path, dato, valor):
    p = revisar(importar(tmp_path, "", VARIABLES, CATALOGOS)).proyecto
    p.procesos[0]["operacion"] = f"Hechas = Llegan({dato})"
    p.arribos = p.arribos[:1]
    p.arribos[0]["ocurrencias"] = "1"
    assert simular(p, 50)["variables"]["Hechas"]["final"] == pytest.approx(valor)


# ==================== DATOS COMO LOS ENTREGA EL .MOD ====================

VACIO = dict.fromkeys(("redes", "interfaces", "recursos", "variables", "atributos", "macros", "arreglos", "distribuciones", "funciones", "subrutinas",
                       "ciclos", "turnos", "paros_locaciones", "paros_recursos", "paros_uso_locaciones", "paros_uso_recursos"), ())


def traer(procesos, arribos=(("P", "A", "1", "0", "5", "10 min"),), entidades=("P", "Q"), locaciones=(("A", "INF"), ("B", "2"), ("C", "2")), hijas=None, **datos):
    """procesos: (entidad, locación, operación, bloque, salida, destino, regla, movimiento)."""
    def tabla(clase, filas):
        return [dict(dict.fromkeys(CAMPOS_TABLAS[clase], ""), **f) for f in filas]
    p = Project(nombre="Prueba", unidades_tiempo="Minutos", importacion_parcial=True, origen="promodel-mod",
                entidades=tabla("entidades", [dict(nombre=n, velocidad="150") for n in entidades]),
                locaciones=tabla("locaciones", [dict(nombre=l[0], capacidad=l[1], unidades="1") for l in locaciones]),
                arribos=tabla("arribos", [dict(zip(("entidad", "locacion", "cantidad", "primera_vez", "ocurrencias", "frecuencia"), a)) for a in arribos]),
                procesos=tabla("procesos", [dict(zip(CAMPOS_TABLAS["procesos"], f)) for f in procesos]))
    t = trasladar(p, dict(VACIO, **datos), None, hijas=hijas)
    t.terminar()
    r = revisar(p)
    assert r.lista, r.problema
    r.notas = t.notas
    return r


SALEN = [("P", "B", "WAIT 1 min", "1", "P", "EXIT", "FIRST 1", ""), ("P", "C", "WAIT 2 min", "1", "P", "EXIT", "FIRST 1", "")]


def test_route_statement_picks_a_block():
    r = traer([("P", "A", "INC n\nIF n < 3 THEN\nROUTE 1\nELSE\nROUTE 2", "1", "P", "B", "FIRST 1", ""), ("P", "A", "", "2", "P", "C", "FIRST 1", ""), *SALEN],
              variables=[("n", "Integer", "0")])
    assert [f["regla"] for f in r.proyecto.procesos[:2]] == ["IF Bloque_ruta = 1", "IF Bloque_ruta = 2"] and any("ROUTE" in n for n in r.notas)
    assert list(simular(r.proyecto, 100)["rutas"].values()) == [2, 3, 2, 3]


def test_block_with_probabilities_and_the_same_place_twice():
    r = traer([("P", "A", "ROUTE 1", "1", "P", "B", "0.25 1", "Tipo = 1"), ("P", "A", "", "1", "P", "B", "0.25", "Tipo = 2"), ("P", "A", "", "1", "P", "C", "0.5", "Tipo = 3"),
               *SALEN], arribos=[("P", "A", "1", "0", "4000", "1 min")], atributos=[("Tipo", "Integer", "Entidad")], locaciones=[("A", "INF"), ("B", "INF"), ("C", "INF")])
    partes = [n/4000 for n in list(simular(r.proyecto, 5000)["rutas"].values())[:3]]
    assert partes == pytest.approx([.25, .25, .5], abs=.03)
    # Sin ROUTE, dos probabilidades al mismo lugar se convierten igual.
    r = traer([("P", "A", "", "1", "P", "B", "0.5 1", "Tipo = 1"), ("P", "A", "", "1", "P", "B", "0.5", "Tipo = 2"), SALEN[0]], atributos=[("Tipo", "Integer", "Entidad")])
    assert simular(r.proyecto, 100)["salidas"] == 5


def test_blocks_without_route_create_entities():
    r = traer([("P", "A", "WAIT 1 min", "1", "P", "B", "FIRST 1", ""), ("P", "A", "", "2", "Q", "C", "FIRST 3", ""), SALEN[0], ("Q", "C", "WAIT 1 min", "1", "Q", "EXIT", "FIRST 1", "")])
    x = cuadra(simular(r.proyecto, 100)) or simular(r.proyecto, 100)
    assert {n: e["salidas"] for n, e in x["entidades"].items()} == {"P": 5, "Q": 15}
    r = traer([("P", "A", "WAIT 1 min", "1", "Q", "C", "FIRST 4", ""), ("Q", "C", "WAIT 1 min", "1", "Q", "EXIT", "FIRST 1", "")])
    assert simular(r.proyecto, 100)["entidades"]["Q"]["salidas"] == 20 and "SPLIT 4 AS Q" in r.proyecto.procesos[0]["operacion"]
    r = traer([("P", "A", "ROUTE 2\nROUTE 1", "1", "P", "B", "FIRST 1", ""), ("P", "A", "", "2*", "Q", "C", "FIRST 2", ""), SALEN[0],
               ("Q", "C", "WAIT 1 min", "1", "Q", "EXIT", "FIRST 1", "")])
    assert {n: e["salidas"] for n, e in simular(r.proyecto, 100)["entidades"].items()} == {"P": 5, "Q": 10}


def test_two_processes_before_and_after_grouping():
    ruta = dict(bloque="1", salida="P", destino="EXIT", regla="FIRST 1", movimiento=[])
    filas = [dict(entidad="P", locacion="A", operacion="GROUP 2 AS Q", rutas=[]), dict(entidad="Q", locacion="A", operacion="WAIT 5 min\nUNGROUP", rutas=[]),
             dict(entidad="P", locacion="A", operacion="WAIT 1 min", rutas=[ruta])]
    notas = []
    assert repetidos(filas, notas.append) and len(filas) == 2 and notas
    r = traer([("P", "A", filas[0]["operacion"], "1", "P", "EXIT", "FIRST 1", ""), ("Q", "A", filas[1]["operacion"], "1", "", "", "", "")],
              arribos=[("P", "A", "1", "0", "4", "1 min")], atributos=[("Paso_proceso", "Integer", "Entidad")])
    x = simular(r.proyecto, 100)
    assert x["salidas"] == 4 and x["tiempo_medio"] == pytest.approx(6.5)


def test_units_of_a_location_are_joined():
    tablas = dict(locaciones=[dict(nombre=n, unidades=u) for n, u in (("Mesa", "2"), ("Mesa.1", "1"), ("Mesa.2", "1"), ("Otra.1", "1"))], arribos=[dict(locacion="Mesa.1")],
                  procesos=[dict(entidad="P", locacion="Mesa", destino="Mesa.2"), dict(entidad="P", locacion="Mesa.1", destino="EXIT")])
    assert juntar_unidades(tablas) == {"Mesa.1": "Mesa", "Mesa.2": "Mesa"}
    assert [l["nombre"] for l in tablas["locaciones"]] == ["Mesa", "Otra.1"] and tablas["arribos"][0]["locacion"] == "Mesa"
    assert [(f["locacion"], f["destino"]) for f in tablas["procesos"]] == [("Mesa", "Mesa")]


@pytest.mark.parametrize("por_cantidad, acumulada, valores", [(False, False, "20 80"), (False, True, "20 100"), (True, False, "2 8")])
def test_arrival_cycles(por_cantidad, acumulada, valores):
    a, b = valores.split()
    cantidad = "1" if por_cantidad else "N(10, 2)"
    r = traer([("P", "A", "", "1", "P", "EXIT", "FIRST 1", "")], arribos=[("P", "A", cantidad+"; Dia", "0", "3", "24 hr")],
              ciclos=[("Dia", por_cantidad, acumulada, [("2", a), ("6", b)])])
    assert list(r.proyecto.ciclos.values()) == [dict(azar=False, tramos=[[120, 2], [240, 8], [1080, 0]])]
    assert simular(r.proyecto, 1440)["generadas"] == 10 and simular(r.proyecto, 1441+360)["generadas"] == 20
    assert any("promedio" in n for n in r.notas) is not por_cantidad


def test_network_measured_in_time():
    redes = [("Red", "Sobrepasar", "Tiempo", "N1", "N2", "Bi", "2", "1")]
    r = traer([("P", "A", "", "1", "P", "B", "FIRST 1", "MOVE ON Red"), ("P", "B", "WAIT 1 min", "1", "P", "EXIT", "FIRST 1", "")], redes=redes,
              interfaces=[("Red", "N1", "A"), ("Red", "N2", "B")])
    assert simular(r.proyecto, 100)["tiempo_medio"] == pytest.approx(3) and any("mide tiempos" in n for n in r.notas)


def test_belts_sizes_and_costs():
    banda = dict(largo="Largo", velocidad="30", acumula=False, orientacion="ancho")
    recurso = dict(nombre="Op", unidades="Cuantos", red="", base="", regresa=False, vacio="150", cargado="150", recoger="0", dejar="0", costo_hora=".5/min", costo_uso="7")
    r = traer([("P", "A", "", "1", "P", "EXIT", "FIRST 1", "")], macros=[("Largo", "50*2"), ("Cuantos", "3")], recursos=[recurso],
              bandas=[("A", banda), ("B", None)], medidas=[("P", ["2.5", "1.5"])])
    p = r.proyecto
    assert list(p.transportadores.values()) == [dict(largo=100, velocidad=30, acumula=False, orientacion="ancho")]
    assert list(p.medidas.values()) == [[2.5, 1.5]] and p.recursos == {"Op": 3} and p.costos_recursos == {"Op": dict(hora=30, uso=7)}


def test_location_attribute_is_an_array():
    r = traer([("P", "A", "Listo = 5", "1", "P", "B", "FIRST 1", ""), ("P", "B", "Listo = Listo + 1", "1", "P", "EXIT", "FIRST 1", "")], atributos=[("Listo", "Integer", "Locación")])
    assert r.proyecto.procesos[1]["operacion"] == "Listo[2] = Listo[2] + 1" and r.proyecto.arreglos["Listo"]["dimensiones"] == [3]


# ==================== MOTOR ====================

def test_quantity_of_an_arrival_can_be_an_expression():
    p = modelo([("P", "A", 1, 200, "1")], [("P", "A", "", "", "EXIT")], {"A": "INF"}, variables={"Lote": ("Entera", 3)})
    p.arribos[0]["cantidad"] = "Lote"
    assert simular(p, 300)["generadas"] == 600
    p.arribos[0]["cantidad"] = "U(1, 4)"
    assert simular(p, 300)["generadas"] == pytest.approx(400, abs=40)
    p.arribos[0]["cantidad"] = "Nada"
    with pytest.raises(ValueError, match="Cantidad del arribo de P en A"):
        simular(p, 10)


def test_questions_to_the_model():
    p = modelo([("P", "A", 1, 3, "1")], [("P", "A", "v1 = CAP(A); v2 = FREECAP(A); v3 = UNITS(Op); GET Op; v4 = FREEUNITS(Op); v5 = RESQTY(Op); WAIT 10; FREE Op; v6 = GETCOST()", "", "EXIT")],
               {"A": 5}, {"Op": 4}, variables={n: ("Real", 0) for n in ("v1", "v2", "v3", "v4", "v5", "v6")})
    p.costos_recursos["Op"] = dict(hora=60, uso=1)
    v = {n: d["final"] for n, d in simular(p, 100)["variables"].items()}
    assert v == dict(v1=5, v2=2, v3=4, v4=1, v5=1, v6=11)
    assert "requiere el nombre de un recurso" in revisar_textos(p, operacion="WAIT FREEUNITS(A)")
    p = modelo([("P", "A", 1, 4, "1"), ("Caja", "B", 1, 1, "1")], [("P", "A", "GROUP 4 AS Caja", "", ""), ("Caja", "A", "x = GROUPQTY(P) + GROUPQTY(); WAIT 1; UNGROUP", "", ""),
                ("Caja", "B", "", "", "EXIT")], {"A": 9, "B": 1}, variables={"x": ("Real", 0)}, atributos={"Paso": ("Entera", 0)})
    p.procesos[0].update(operacion="IF Paso = 0 THEN BEGIN Paso = 1; GROUP 4 AS Caja END", destino="EXIT", regla="FIRST 1")
    r = simular(p, 50)
    assert r["variables"]["x"]["final"] == 8 and r["salidas"] == 5


def test_do_while_repeats_while_true():
    p = modelo([("P", "A", 1, 1, "1")], [("P", "A", "DO BEGIN INC x; WAIT 1 END WHILE x < 4; WAIT 2", "", "EXIT")], {"A": 1}, variables={"x": ("Entera", 0)})
    r = simular(p, 50)
    assert r["variables"]["x"]["final"] == 4 and r["tiempo_medio"] == 6


def test_a_belt_picks_its_route_before_moving():
    """Como en ProModel 2016: la condición se revisa al entrar, aunque otra pieza cambie el contador antes de llegar al final."""
    p = modelo([("P", "Inicio", 1, 6, "1")], [("P", "Inicio", "", "", "Banda"), ("P", "Banda", "INC Van", "", "EXIT", "IF Van < 3"), ("P", "Banda", "", "", "Revision", "IF Van = 3", "Van = 0"),
                ("P", "Revision", "WAIT 1", "", "EXIT")], {"Inicio": "INF", "Banda": "INF", "Revision": 1}, variables={"Van": ("Entera", 0)})
    p.transportadores[p.locaciones[1]["id"]] = dict(largo=5, velocidad=2, acumula=True, orientacion="largo")
    r = simular(p, 100)
    assert r["salidas"] == 6 and r["rutas"]["3 · P · Banda → Revision"] >= 1

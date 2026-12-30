"""Ciclos, WAIT UNTIL, arreglos, subrutinas, macros y distribuciones de usuario."""
from collections import Counter
from random import Random

import pytest

from test_motor_grupos import modelo
from src.promodel_next.models import logica
from src.promodel_next.models.project import Project
from src.promodel_next.models.simbolos import actualizar, guardar, usos
from src.promodel_next.motor.expresiones import tabla_usuario
from src.promodel_next.motor.simulador import revisar_subrutina, revisar_textos, simular
from src.promodel_next.ui.pages.resources import update_resource


@pytest.fixture
def base():
    """Una pieza que ejecuta la operación en A y sale."""
    def crear(op, veces=1, cada="1", capacidad=5, recursos=None, logica="", **variables):
        p = modelo([("Pieza", "A", 1, veces, cada)], [("Pieza", "A", "", "", "EXIT")], {"A": capacidad}, recursos,
                   variables={n: ("Real", v) for n, v in variables.items()}, atributos={"Peso": ("Real", 0)})
        p.procesos[0]["operacion"], p.arribos[0]["logica"] = op, logica
        return p
    return crear


def finales(p, minutos=100, **opciones):
    return {n: v["final"] for n, v in simular(p, minutos, **opciones)["variables"].items()}


# Ciclos -------------------------------------------------------------------

@pytest.mark.parametrize("op, x, minuto", [
    ("WHILE x < 4 DO INC x", 4, 0), ("WHILE x < 4 DO BEGIN INC x; WAIT 2 END", 4, 8), ("WHILE x > 4 DO INC x", 0, 0),
    ("DO INC x UNTIL x >= 1", 1, 0), ("DO BEGIN INC x; WAIT 1 END UNTIL x = 3", 3, 3), ("DO INC x UNTIL x > 2; WAIT 5", 3, 5),
    ("WHILE x < 3 DO BEGIN\n INC x\n IF x = 2 THEN WAIT 7 ELSE WAIT 1\nEND\nINC x, 10", 13, 9),
    ("WHILE x < 2 DO BEGIN INC x; y = 0; WHILE y < 3 DO BEGIN INC y; WAIT 1 END END", 2, 6),
    ("IF x = 0 THEN WHILE x < 5 DO INC x ELSE x = 99", 5, 0), ("INC x; RETURN; INC x", 1, 0),
    ("IF x = 0 THEN BEGIN WAIT 3; RETURN END; WAIT 50", 0, 3),
])
def test_loops(base, op, x, minuto):
    r = simular(base(op, x=0, y=0), 100)
    assert r["variables"]["x"]["final"] == x and r["tiempo_medio"] == minuto


@pytest.mark.parametrize("op", ["WHILE x < 4 DO y = 1", "DO y = 1 UNTIL x = 4"])
def test_endless_loop_stops_with_a_message(base, op):
    with pytest.raises(ValueError, match="sin que pase el tiempo"):
        simular(base(op, x=0, y=0), 100)


@pytest.mark.parametrize("op, texto", [
    ("WHILE x < 4", "Falta DO"), ("WHILE DO INC x", "Falta la condición"), ("DO INC x", "Falta UNTIL"),
    ("UNTIL x = 3", "UNTIL necesita un DO"), ("WHILE x < 4 DO", "Falta la instrucción después de DO"), ("DO INC x UNTIL x", "no es una condición"),
])
def test_loop_messages(base, op, texto):
    assert texto in revisar_textos(base("", x=0), operacion=op)


def test_old_models_keep_names_that_are_now_words(base):
    """Un modelo de la 1.0 puede tener variables llamadas Do, Until o Load."""
    p = base("", x=0)
    p.variables |= {n: dict(tipo="Real", inicial=1) for n in ("Do", "Until", "Load", "Real", "Return", "Group")}
    p.procesos[0]["operacion"] = "Do = Do + Until; INC Load; Real = 7; Return = 3; Group = Do * 2; IF Do > 1 THEN INC Until"
    assert finales(Project.from_dict(p.to_dict())) == dict(x=0, Do=2, Until=2, Load=2, Real=7, Return=3, Group=4)
    with pytest.raises(ValueError, match="palabra del lenguaje"):
        actualizar(base(""), "variables", None, "While")


# WAIT UNTIL ---------------------------------------------------------------

def test_wait_until_follows_changes(base):
    """Las piezas llegan en 0, 1, 2…; cada una espera a que haya tres."""
    p = base("INC x; WAIT UNTIL x >= 3; WAIT 1", veces=5, x=0)
    r = simular(p, 50)
    assert r["salidas"] == 5 and r["tiempo_medio"] == pytest.approx((3+2+1+1+1)/5)


def test_wait_until_uses_each_piece_and_contents(base):
    p = base("WAIT UNTIL CONTENTS(A) >= Peso; WAIT 5", veces=3, x=0, logica="INC k; Peso = 4 - k", k=0)
    # Pesos 3, 2 y 1: la primera espera hasta que llega la tercera.
    r = simular(p, 50)
    assert r["salidas"] == 3 and r["entidades"]["Pieza"]["tiempo"] == 2+3*5


def test_wait_until_that_cannot_happen(base):
    with pytest.raises(ValueError, match="WAIT UNTIL x > 3 no se cumple"):
        simular(base("WAIT UNTIL x > 3", x=0), 100)


# Arreglos -----------------------------------------------------------------

def con_arreglo(p, nombre, dims, inicial=(0,), tipo="Real"):
    guardar(p, "arreglos", None, nombre, dict(tipo=tipo, dimensiones=list(dims), inicial=list(inicial)))
    return p


def test_arrays(base):
    p = con_arreglo(base("INC i; T[i] = T[i] * 2 + i; INC Q[2, i]; x = T[1] + T[2] + Q[2, MIN(i, 2)]; DEC T[3], 4", veces=2, i=0, x=0), "T", [3], [10, 20, 30])
    con_arreglo(p, "Q", [2, 3], tipo="Entera")
    r = simular(p, 20)
    assert r["arreglos"]["T"] == ([3], [21, 42, 22]) and r["arreglos"]["Q"] == ([2, 3], [0, 0, 0, 1, 1, 0])
    assert r["variables"]["x"]["final"] == 21+42+1
    assert simular(p, 20)["arreglos"] == r["arreglos"]  # Cada corrida empieza de los valores iniciales.


@pytest.mark.parametrize("op, texto", [("T[4] = 1", "casillas de 1 a 3 y se pidió la 4"), ("x = T[0]", "se pidió la 0"), ("x = T[1.5]", "se pidió la 1.5")])
def test_array_limits(base, op, texto):
    with pytest.raises(ValueError, match="Minuto 0.00") as error:
        simular(con_arreglo(base(op, x=0), "T", [3]), 20)
    assert texto in str(error.value)


@pytest.mark.parametrize("op, texto", [("x = T", "indica la casilla"), ("T = 3", "indica la casilla"), ("x = T[1, 2]", "1 dimensión"), ("x[2] = 1", "no es un arreglo")])
def test_array_syntax(base, op, texto):
    assert texto in revisar_textos(con_arreglo(base("", x=0), "T", [3]), operacion=op)


# Variables locales y subrutinas -------------------------------------------

def subrutina(p, nombre, parametros, texto):
    guardar(p, "subrutinas", None, nombre, dict(parametros=logica.leer_parametros(parametros), texto=texto))
    return p


def test_locals_belong_to_each_piece(base):
    p = base("REAL t = Peso, v = 1; INT q; WHILE q < 3 DO BEGIN INC q; WAIT t END; x = x + q * t * v", veces=3, x=0, k=0, logica="INC k; Peso = k")
    r = simular(p, 50)
    assert r["variables"]["x"]["final"] == 3*(1+2+3) and r["tiempo_medio"] == pytest.approx(6)


def test_subroutine_as_instruction(base):
    p = subrutina(base("Trabajar(2, 3); Trabajar(1, 1)", veces=2, cada="50", recursos={"Op": 1}, x=0), "Trabajar", "Tiempo, Entera Veces",
                  "WHILE Veces > 0 DO BEGIN USE Op FOR Tiempo min; DEC Veces; INC x END; IF Tiempo = 1 THEN RETURN; WAIT 10")
    r = simular(p, 200)
    assert r["variables"]["x"]["final"] == 8 and r["tiempo_medio"] == 6+10+1 and r["recursos"]["Op"]["capturas"] == 8


def test_subroutine_in_expression(base):
    p = subrutina(base("x = Area(3, 4) + Area(Area(1, 2), 1); WAIT Area(2, 2) min", x=0, veces_=0), "Area", "a, b", "INC veces_; REAL t = a * b; RETURN t")
    r = simular(p, 50)
    assert r["variables"]["x"]["final"] == 14 and r["tiempo_medio"] == 4 and r["variables"]["veces_"]["final"] == 4


def test_subroutine_in_arrivals_and_frequency(base):
    p = subrutina(base("x = x + Peso", veces=3, x=0, logica="Peso = Doble(5)"), "Doble", "q", "RETURN q * 2")
    p.arribos[0]["frecuencia"] = "Doble(3) min"
    r = simular(p, 50)
    assert r["variables"]["x"]["final"] == 30 and r["ocupacion_final"]["A"] == 0


@pytest.mark.parametrize("texto, problema", [
    ("Otra()", "se llama a sí misma"), ("WAIT zz min", "«zz» no existe"), ("GET Nadie", "Recurso inexistente"), ("INT a", "ya existe"), ("WAIT a min", None), ("", None)])
def test_subroutine_check(base, texto, problema):
    p = subrutina(base(""), "Otra", "", "Nueva(1)")
    encontrado = revisar_subrutina(p, "Nueva", dict(parametros=[["a", "Real"]], texto=texto))
    assert encontrado is None if problema is None else problema in encontrado


@pytest.mark.parametrize("op, problema", [("Doble(1, 2)", "lleva 1 parámetro(s) y se escribieron 2"), ("x = Doble(1)", "necesita RETURN")])
def test_subroutine_calls(base, op, problema):
    assert problema in revisar_textos(subrutina(base("", x=0), "Doble", "q", "INC x"), operacion=op)


# Macros -------------------------------------------------------------------

def test_macros(base):
    p = base("Ciclo; x = x + Lote", veces=2, x=0)
    p.macros = dict(Ciclo="WAIT Base_t min; INC x", Lote="(2 + 3) * 2", Base_t="4")
    antes = p.to_dict()
    r = simular(p, 50)
    assert r["variables"]["x"]["final"] == 22 and r["tiempo_medio"] == 4 and p.to_dict() == antes
    assert revisar_textos(p, operacion="Ciclo") is None
    p.macros["Base_t"] = "Ciclo"
    with pytest.raises(ValueError, match="se contiene a sí misma"):
        simular(p, 50)


# Distribuciones de usuario ------------------------------------------------

def test_user_distributions(base):
    p = base("WAIT Turno() min; x = x + Tipo()", veces=3000, cada="1", capacidad="INF", x=0)
    guardar(p, "distribuciones", None, "Tipo", dict(tipo="Discreta", acumulada=False, puntos=[[25, 1], [75, 5]]))
    guardar(p, "distribuciones", None, "Turno", dict(tipo="Continua", acumulada=True, puntos=[[0, 2], [50, 4], [100, 10]]))
    r = simular(p, 4000)
    assert r["variables"]["x"]["final"]/3000 == pytest.approx(4, abs=.1)
    assert r["tiempo_medio"] == pytest.approx(.5*3+.5*7, abs=.12)


def test_user_distribution_frequencies():
    sorteo, azar = tabla_usuario("T", dict(tipo="Discreta", acumulada=True, puntos=[[20, 1], [50, 2], [100, 3]])), Random(5)
    cuenta = Counter(sorteo(azar) for _ in range(50_000))
    assert [cuenta[v]/50_000 for v in (1, 2, 3)] == pytest.approx([.2, .3, .5], abs=.01)
    continua = tabla_usuario("C", dict(tipo="Continua", acumulada=False, puntos=[[0, 0], [10, 1], [90, 2]]))
    valores = [continua(azar) for _ in range(50_000)]
    assert 0 <= min(valores) and max(valores) <= 2 and sum(v < 1 for v in valores)/50_000 == pytest.approx(.1, abs=.01)


# Catálogos ----------------------------------------------------------------

@pytest.mark.parametrize("clase, dato, texto", [
    ("arreglos", dict(tipo="Real", dimensiones=[200, 200], inicial=[0]), "hasta 10,000 casillas"),
    ("arreglos", dict(tipo="Real", dimensiones=[3], inicial=[1, 2]), "los 3 en orden"),
    ("arreglos", dict(tipo="Entera", dimensiones=[1], inicial=[1.5]), "sin decimales"),
    ("subrutinas", dict(parametros=[["x", "Real"]], texto=""), "ya es el nombre de una variable"),
    ("subrutinas", dict(parametros=[["a", "Real"], ["A", "Real"]], texto=""), "repetido"),
    ("distribuciones", dict(tipo="Discreta", acumulada=False, puntos=[[30, 1], [30, 2]]), "sumar 100"),
    ("distribuciones", dict(tipo="Continua", acumulada=True, puntos=[[10, 1], [100, 2]]), "lleva 0 %"),
    ("distribuciones", dict(tipo="Continua", acumulada=False, puntos=[[0, 5], [100, 2]]), "de menor a mayor"),
])
def test_catalog_checks(base, clase, dato, texto):
    with pytest.raises(ValueError, match=texto):
        guardar(base("", x=0), clase, None, "Nuevo", dato)


def test_names_are_unique_across_catalogs(base):
    p = subrutina(base("", x=0, recursos={"Op": 1}), "Sub", "", "INC x")
    for nombre in ("x", "SUB", "Op", "Peso", "wait", "Group"):
        with pytest.raises(ValueError):
            guardar(p, "macros", None, nombre, "1")
    with pytest.raises(ValueError):
        actualizar(p, "variables", None, "sub")


def test_rename_reaches_rules_subroutines_and_macros(base):
    """En la 1.0, cambiar el nombre de un atributo no cambiaba las reglas IF de las rutas."""
    p = subrutina(base("Sub(1); x = Mac", x=0, recursos={"Op": 1}), "Sub", "q", "USE Op FOR q min; Peso = q")
    guardar(p, "macros", None, "Mac", "Peso + 1")
    p.procesos[0]["regla"] = "IF Peso > 0"
    actualizar(p, "atributos", "Peso", "Masa")
    guardar(p, "subrutinas", "Sub", "Preparar", p.subrutinas["Sub"])
    guardar(p, "macros", "Mac", "Total", p.macros["Mac"])
    update_resource(p, "Op", "Ana", 1)
    assert p.procesos[0]["regla"] == "IF Masa > 0" and p.macros == {"Total": "Masa + 1"}
    assert p.subrutinas["Preparar"]["texto"] == "USE Ana FOR q min; Masa = q" and p.procesos[0]["operacion"] == "Preparar(1); x = Total"
    assert finales(p) == {"x": 2} and "Subrutina Preparar" in usos(p, "Masa")
    with pytest.raises(ValueError, match="se usa en"):
        guardar(p, "subrutinas", "Preparar", None, None)


def test_file_round_trip_and_older_files(base):
    p = subrutina(con_arreglo(base("Sub()", x=0), "T", [2], [1, 2]), "Sub", "", "INC T[1]")
    guardar(p, "distribuciones", None, "Dado", dict(tipo="Discreta", acumulada=False, puntos=[[100, 1]]))
    datos = p.to_dict()
    assert Project.from_dict(datos) == p
    viejo = base("").to_dict()
    for clase in logica.CLASES:
        del viejo["proyecto"][clase]
    viejo["version_esquema"] = 19
    assert Project.from_dict(viejo).arreglos == {}
    datos["version_esquema"] = 19
    with pytest.raises(ValueError):
        Project.from_dict(datos)

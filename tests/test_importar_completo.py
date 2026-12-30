"""Recursos, variables, redes, fallas, turnos y reglas de ruta que vienen de ProModel."""
import shutil
import math
import statistics
from pathlib import Path

import pytest

from src.promodel_next.io.importers import tablas
from src.promodel_next.io.importers.logica import azar, limpiar, regla
from src.promodel_next.io.importers.promodel import ImportErrorProModel, importar_promodel
from src.promodel_next.io.importers.revision import requiere_unidad, revisar, traducir
from src.promodel_next.io.importers.texto import analizar
from src.promodel_next.io.project_file import load_project, save_project
from src.promodel_next.models.movimientos import cambiar, separar
from src.promodel_next.models.project import Project
from src.promodel_next.motor.simulador import revisar_textos, simular, validar

CARPETA = Path(__file__).resolve().parent/"muestras"
PARES = [r for r in sorted(CARPETA.glob("*.TXT")) if (CARPETA/(r.stem+".mod")).exists() and not r.stem.startswith("E08")]
BORDE = "*"*80


def seccion(titulo, *lineas):
    return ["", BORDE, "*"+titulo.center(78)+"*", BORDE, "", *lineas]


def texto(*extras, procesos=None, unidad="Minutos"):
    """Exportación pequeña, con la forma que escribe ProModel 2016."""
    return "\r\n".join([
        f"  Unidades de Tiempo:                {unidad}", "  Unidades de Distancia:             Pies", *extras[:1],
        *seccion("Locaciones",
                 "  Nombre     Cap      Unidades Estadist         Reglas             Costos      ",
                 "  ---------- -------- -------- ---------------- ------------------ ------------",
                 "  Fila       INFINITE 1        Series de tiempo Más Tiempo, FIFO,              ",
                 "  Torno      1        1        Series de tiempo Más Tiempo, ,                  ",
                 "  Fresa      1        1        Series de tiempo Más Tiempo, ,                  "),
        *seccion("Entidades",
                 "  Nombre     Velocidad (Ppm) Estadist         Costos      ",
                 "  ---------- ------------ ---------------- ------------",
                 "  Pieza      150          Series de tiempo             ",
                 "  Placa      150          Series de tiempo             "),
        *(linea for extra in extras[1:] for linea in extra),
        *seccion("Procesamiento",
                 "                                       Proceso              Enrutamiento", "",
                 " Entidad  Locación   Operación            Blk  Salida   Destino    Regla          Lógica de Movimiento",
                 " -------- ---------- ------------------   ---- -------- ---------- -------------  ------------",
                 *(procesos or PROCESOS)),
        *seccion("Arribos",
                 "  Entidad  Locación Cant. por Arribo Primera Vez Ocurrencias Frecuencia Lógica",
                 "  -------- -------- ---------------- ----------- ----------- ---------- ------------",
                 "  Pieza    Fila     1                0           inf         E(5) min   ",
                 "  Placa    Fila     1                0           inf         E(9) min   ")]).encode("cp1252")


PROCESOS = [
    " ALL      Fila       INC Total",
    "                                          1    ALL      Torno      TURN 1         MOVE FOR 1 min",
    "                                               ALL      Fresa      TURN           INC Hechas",
    "                                                                                  MOVE FOR 1 min",
    " ALL      Torno      Real azar1 = rand(1)",
    "                     IF azar1 < .5 THEN",
    "                        Begin",
    "                          GRAPHIC 2",
    "                          wait U(3,1) min",
    "                        End",
    "                     Else GRAPHIC 1       1    ALL      EXIT       FIRST 1",
    " ALL      Fresa      wait 2 min           1    ALL      EXIT       0.300000 1",
    "                                               ALL      Fila       0.700000       MOVE FOR 1 min"]
VARIABLES = seccion("Variables (global)",
                    "  ID           Tipo         Valor Inicial Estadist        ",
                    "  ------------ ------------ ------------- ----------------",
                    "  Total        Integer      3             Series de tiempo",
                    "  Hechas       Real         0             Series de tiempo")


def importar(tmp_path, *extras, **datos):
    ruta = tmp_path/"Modelo.TXT"
    ruta.write_bytes(texto(*(extras or ("", VARIABLES)), **datos))
    return importar_promodel(ruta)


# ==================== LÓGICA Y REGLAS ====================

@pytest.mark.parametrize("original, esperado", [
    ("TURN 1", "TURN"), ("TURN", "TURN"), ("0.300000 1", "PROB 30%"), ("0.125000", "PROB 12.5%"), ("IF qty < 5, 1", "IF qty < 5"),
    ("IF qty = 5", "IF qty = 5"), ("ELSE 1", "ELSE"), ("MOST 1", "MOST"), ("RANDOM", "RANDOM"), ("LU 1", "LU")])
def test_routing_rules(original, esperado):
    assert regla(original, True, False) == esperado


def test_routing_rules_with_one_route_or_without_equivalent():
    assert regla("TURN 1", True, True) == "FIRST 1" and regla("FIRST 1", False, False) == "ALT" and regla("", True, True) == ""
    assert [regla(r, True, True) for r in ("JOIN 1", "LOAD 1", "SEND")] == ["JOIN", "LOAD", "SEND"]
    for texto_ in ("FIRST 3", "JOIN 2", "CONTINUE 1", "BECAUSE 1"):
        with pytest.raises(ValueError):
            regla(texto_, True, False)


def test_visual_statements_and_comments_are_removed():
    locales, omitidas = {}, set()
    limpio = limpiar('INC A // cuenta\n# nota\nDISPLAY "// no es comentario"\n/* varias\nlíneas */ WAIT 2 min\nINT n = 3\nReal x',
                     locales, omitidas)
    assert [l.strip() for l in limpio.split("\n")] == ["INC A", "WAIT 2 min", "n = 3", "x = 0"]
    assert locales == {"n": "Entera", "x": "Real"} and omitidas == {"DISPLAY"}
    # Una condición no puede quedarse sin instrucción.
    assert limpiar("IF A > 1 THEN GRAPHIC 2\nELSE\nSOUND 3", {}, set()).split("\n") == ["IF A > 1 THEN BEGIN END", "ELSE", "BEGIN END"]


def test_random_number_is_not_read_as_mean_and_half_range():
    assert traducir("x = rand(1)") == "x = U(0, 1)" and azar("RAND()") == "U(0, 1)"
    assert traducir("x = rand(10) + u(5,2)") == "x = U(0, 10) + U(3, 7)"


# ==================== MOTOR ====================

def ramas(reglas, *, lugares=("A", "B"), atributos=None, variables=None, movimientos=("", ""), servicio="2 min", llegada="1 min"):
    """Una fila que reparte entre dos estaciones."""
    p = Project(unidades_tiempo="Minutos")
    p.entidades = [dict(nombre="Pieza", velocidad="150", estadisticas="", costos="")]
    p.locaciones = [dict(nombre=n, capacidad="INF" if n == "Fila" else "1", unidades="1", estadisticas="", reglas="", costos="")
                    for n in ("Fila", *lugares)]
    p.arribos = [dict(entidad="Pieza", locacion="Fila", cantidad="1", primera_vez="0", ocurrencias="INF", frecuencia=llegada, logica="")]
    p.procesos = [dict(entidad="Pieza", locacion="Fila", operacion="", bloque="1", salida="Pieza", destino=d, regla=r, movimiento=m)
                  for d, r, m in zip(lugares, reglas, movimientos)]
    p.procesos += [dict(entidad="Pieza", locacion=l, operacion=f"WAIT {servicio}", bloque="1", salida="Pieza", destino="EXIT",
                        regla="FIRST 1", movimiento="") for l in lugares]
    p.variables, p.atributos = variables or {}, atributos or {}
    p.asignar_ids()
    return p


def idas(p, minutos=600, semilla=42):
    return list(simular(p, minutos, semilla)["rutas"].values())[:2]


def test_turn_alternates():
    a, b = idas(ramas(("TURN", "TURN"), servicio="0.4 min"))
    assert abs(a-b) <= 1 and a+b == 601
    # FIRST 1 y ALT usan siempre la primera, que está libre.
    assert idas(ramas(("FIRST 1", "ALT"), servicio="0.4 min"))[1] == 0


def test_turn_takes_the_other_when_its_place_is_full():
    p = ramas(("TURN", "TURN"), servicio="0.4 min")
    p.procesos[-1]["operacion"] = "WAIT 1000 min"
    a, b = idas(p)
    assert b == 1 and a == 600


def test_random_and_least_used():
    a, b = idas(ramas(("RANDOM", "RANDOM"), servicio="0.4 min"), 4000)
    assert a+b == 4001 and abs(a-b) < 4*math.sqrt(4001)
    a, b = idas(ramas(("LU", "LU"), servicio="0.4 min"))
    assert abs(a-b) <= 1


def test_most_available():
    p = ramas(("MOST", "MOST"), servicio="1.5 min")
    p.locaciones[2]["capacidad"] = "8"
    a, b = idas(p)
    assert a == 0 and b == 601


def test_condition_picks_the_route_and_else_the_rest():
    variables = {"cuenta": dict(tipo="Entera", inicial=0)}
    p = ramas(("IF cuenta MOD 3 = 0", "ELSE"), variables=variables, servicio="0.1 min")
    p.procesos[0]["operacion"] = "INC cuenta"
    a, b = idas(p, 299)
    assert (a, b) == (100, 200)


def test_condition_waits_until_it_is_met():
    # Nadie pasa hasta que el contador llega a 5; después se vacía la fila.
    p = ramas(("IF cuenta >= 5", "IF cuenta >= 5"), variables={"cuenta": dict(tipo="Entera", inicial=0)}, servicio="0.1 min")
    p.procesos[0]["operacion"] = "INC cuenta"
    assert sum(idas(p, 3.5)) == 0 and sum(idas(p, 60)) == 61


def test_condition_that_can_never_be_met_is_told():
    p = ramas(("IF cuenta > 5", "IF cuenta > 9"), variables={"cuenta": dict(tipo="Entera", inicial=0)})
    p.arribos[0]["ocurrencias"] = "2"
    with pytest.raises(ValueError, match="ninguna condición IF"):
        simular(p, 100)


@pytest.mark.parametrize("reglas", [("TURN", "ALT"), ("IF cuenta > 1", "TURN"), ("ELSE", "IF cuenta > 1"), ("FIRST 1", "IF cuenta > 1"),
                                    ("IF cuenta > ", "ELSE"), ("PROB 50%", "ELSE"), ("TURN", "RANDOM"), ("JOIN 1", "ALT")])
def test_rules_are_not_mixed(reglas):
    with pytest.raises(ValueError):
        validar(ramas(reglas, variables={"cuenta": dict(tipo="Entera", inicial=0)}))


def test_movement_with_assignments():
    assert separar("INC A; MOVE FOR 2 min; DEC B") == ("INC A", "MOVE FOR 2 min", "DEC B")
    assert separar("30 seg") == ("", "30 seg", "") and separar("DEC B") == ("DEC B", "", "") and separar("") == ("", "", "")
    assert separar("a = 1\nMOVE ON Red") == ("a = 1", "MOVE ON Red", "")
    assert cambiar("INC A; MOVE ON Red; DEC B", "MOVE ON Otra") == "INC A; MOVE ON Otra; DEC B"
    with pytest.raises(ValueError):
        separar("MOVE FOR 1; MOVE FOR 2")
    variables = {n: dict(tipo="Entera", inicial=0) for n in ("Salen", "Llegan")}
    p = ramas(("TURN", "TURN"), variables=variables, movimientos=("INC Salen; MOVE FOR 10 min; INC Llegan",)*2, llegada="100 min")
    x = simular(p, 505)
    # Con llegadas en 0, 100, … 500, la última todavía viaja en el minuto 505.
    assert x["variables"]["Salen"]["final"] == 6 and x["variables"]["Llegan"]["final"] == 5
    assert revisar_textos(p, movimiento="INC Salen; MOVE FOR 2 min") is None
    assert "movimiento no admitida" in revisar_textos(p, movimiento="INC Salen; MOVE FOR 2 min; WAIT 3")


def test_accumulate():
    p = ramas(("FIRST 1", "ALT"), servicio="0")
    p.locaciones[1]["capacidad"] = "10"
    p.procesos[2]["operacion"] = "ACCUM 4"
    assert simular(p, 9.5)["salidas"] == 8  # Llegaron 10; dos siguen esperando.
    p.procesos[2]["operacion"] = "ACCUM 11"
    with pytest.raises(ValueError, match="nunca se junta"):
        validar(p)
    p.procesos[2]["operacion"] = "ACCUM 0"
    with pytest.raises(ValueError):
        validar(p)


def test_network_can_be_renamed_with_assignments():
    from src.promodel_next.models import moviles, redes
    assert redes.red_citada("INC A; MOVE ON Pasillo") == "Pasillo"
    assert moviles.acompanante("MOVE WITH Op THEN FREE; DEC A") == ("Op", None, True)


def con_falla(**ficha):
    """Una estación que trabaja sin parar 7 minutos por pieza y falla cada 30."""
    p = ramas(("FIRST 1", "ALT"), servicio="7 min")
    p.procesos[1]["destino"], p.procesos = "A", [f for f in p.procesos if "B" not in (f["locacion"], f["destino"])]
    falla = dict(nombre="Paro", base="reloj", cada="30 min", dura="5 min", **({"desde": ficha.pop("desde")} if "desde" in ficha else {}))
    p.disponibilidad["locaciones"][p.locaciones[1]["id"]] = dict(turno="", fallas=[falla], **ficha)
    p.validar_estructura()
    return p


class Bitacora:
    def __init__(self):
        self.paros = []

    def __call__(self, *_):
        pass

    def paro(self, minuto, clase, nombre, estado):
        self.paros.append((minuto, estado))


def paros(p, minutos=100):
    b = Bitacora()
    simular(p, minutos, registrar=b)
    return [m for m, estado in b.paros if estado == 2], [m for m, estado in b.paros[1:] if estado == 0]


def test_downtime_counted_from_the_start_and_after_the_piece():
    assert paros(con_falla()) == ([30, 65, 100], [35, 70])
    assert paros(con_falla(desde="inicio")) == ([30, 60, 90], [35, 65, 95])
    # Piezas de 7 minutos: la que está en el minuto 30 sale en el 35; entonces para.
    assert paros(con_falla(desde="inicio", termina=True)) == ([35, 61, 94], [40, 66, 99])


def test_finishing_never_interrupts_a_piece():
    p = con_falla(desde="inicio", termina=True)
    x = simular(p, 1000)
    pieza = x["entidades"]["Pieza"]
    assert pieza["operacion"] == pytest.approx(7*pieza["medidas"]) and x["paros"][0]["falla"] == pytest.approx(.165, abs=.006)


def test_shift_that_ends_while_a_piece_is_finished():
    from src.promodel_next.models import turnos
    p = con_falla(termina=True)
    p.turnos["T"] = dict(dias=[0, 1, 2, 3, 4, 5, 6], inicio=480, fin=960, descansos=[[500, 504], [600, 615]])
    p.disponibilidad["locaciones"][p.locaciones[1]["id"]] = dict(turno="T", fallas=[], termina=True)
    p.procesos[1]["operacion"] = "WAIT 25 min"
    turnos.validar(p.turnos, p.disponibilidad, p.recursos, {l["id"] for l in p.locaciones})
    b = Bitacora()
    simular(p, 200, registrar=b)
    # El descanso del minuto 20 al 24 cabe dentro de la primera pieza y no se toma; el de 120 empieza al salir la quinta, en 125.
    assert [x for x in b.paros if x[1]] == [(125, 1)] and (135, 0) in b.paros


def test_optional_downtime_data_is_checked_and_saved(tmp_path):
    p = con_falla(desde="inicio", termina=True)
    save_project(p, tmp_path/"a.pmnext")
    assert load_project(tmp_path/"a.pmnext") == p
    from src.promodel_next.models import turnos
    clave = p.locaciones[1]["id"]
    datos = turnos.ficha(p, "locaciones", clave)
    datos["fallas"][0]["desde"], datos["termina"] = "fin", False
    turnos.guardar_ficha(p, "locaciones", clave, datos)
    assert "desde" not in datos["fallas"][0] and "termina" not in datos
    for cambio in (dict(desde="siempre"), dict(desde="inicio", base="uso")):
        with pytest.raises(ValueError):
            turnos.validar_falla(dict(datos["fallas"][0], **cambio), "locaciones")


def test_free_all():
    p = ramas(("FIRST 1", "ALT"), servicio="1 min")
    p.recursos = {"Op": 3, "Mesa": 1}
    p.procesos[2]["operacion"] = "GET 2 Op\nGET Mesa\nWAIT 1 min\nFREE ALL\nWAIT 1 min"
    x = simular(p, 100)
    assert x["salidas"] > 40 and x["recursos"]["Op"]["capturas"]-x["recursos"]["Op"]["liberaciones"] in (0, 2)


# ==================== TEXTO ====================

def test_text_with_every_kind_of_row(tmp_path):
    p = importar(tmp_path)
    assert [(f["entidad"], f["locacion"], f["destino"]) for f in p.procesos[:4]] == [
        ("Pieza", "Fila", "Torno"), ("Pieza", "Fila", "Fresa"), ("Placa", "Fila", "Torno"), ("Placa", "Fila", "Fresa")]
    assert p.variables == {"Total": dict(tipo="Entera", inicial=3), "Hechas": dict(tipo="Real", inicial=0.0)}
    assert p.atributos == {"azar1": dict(tipo="Real", inicial=0.0)}
    r = revisar(p)
    assert r.lista, r.problema
    q = r.proyecto
    assert q.procesos[1]["movimiento"] == "INC Hechas; MOVE FOR 1 min" and q.procesos[1]["regla"] == "TURN"
    assert any("variable local azar1" in a for a in r.avisos) and any("GRAPHIC" in a for a in r.avisos)
    assert any("«TURN 1» se escribe «TURN»" in c for c in r.cambios) and any("U(2, 4)" in c for c in r.cambios)
    x = simular(q, 480)
    assert 0 < x["salidas"] <= x["generadas"] and x["variables"]["Total"]["final"] > 3
    save_project(p, tmp_path/"m.pmnext")
    assert load_project(tmp_path/"m.pmnext") == p


def test_text_initialization_sets_variables(tmp_path):
    p = importar(tmp_path, "  Lógica de Inicialización:          Total = 7\r\n                                     VIEW \"Todo\"\r\n"
                 "                                     ACTIVATE Rutina()", VARIABLES)
    assert p.variables["Total"]["inicial"] == 7
    assert any("ACTIVATE Rutina()" in a for a in revisar(p).avisos)


def test_text_names_that_are_reserved_here(tmp_path):
    variables = [l.replace("Total ", "Clock ") for l in VARIABLES]
    p = importar(tmp_path, "", variables, procesos=[l.replace("INC Total", "INC Clock") for l in PROCESOS])
    assert "Clock_variable" in p.variables and p.procesos[0]["operacion"] == "INC Clock_variable"
    assert revisar(p).lista


def test_text_downtime_resources_and_missing_shift(tmp_path):
    paros = seccion("Tiempos Muertos por Reloj Locaciones",
                    "  Loc        Frecuencia   Primera Vez  Prioridad    Programado Deshab Lógica",
                    "  ---------- ------------ ------------ ------------ ---------- ------ ------------------",
                    '  Torno      200 min                   99           Sí         No     DISPLAY "Paro"',
                    "                                                                      wait T(10,15,20) min",
                    "  Fresa      90 min       30 min       99           Sí         No     GET Mecanico")
    recursos = seccion("Recursos",
                       "  Nombre   Unidades Estadíst   Buscar  Buscar     Ruta       Movimiento     Costos      ",
                       "  -------- ----- ---------- ------- ---------- ---------- -------------- ------------",
                       "  Mecanico 2     Por Unidad Ninguna Más Tiempo            Vacío: 150 Ppm             ",
                       "                                                          Lleno: 150 Ppm             ")
    asignaciones = seccion("Asignaciones de Turno",
                           "  Locaciones... Recursos... Archivo de Calendario...  Prioridades... Deshabilitar Lógica...",
                           "  ------------- ----------- ------------------------- -------------- ------------ ------------------",
                           "  Torno         Mecanico    C:\\Turnos\\Dia.sft         99,99,99,99    No           ")
    p = importar(tmp_path, "", VARIABLES, paros, recursos, asignaciones)
    assert p.recursos == {"Mecanico": 2} and not p.moviles and not p.turnos
    ids = {l["nombre"]: l["id"] for l in p.locaciones}
    assert [f["dura"] for f in p.disponibilidad["locaciones"][ids["Torno"]]["fallas"]] == ["wait T(10,15,20) min"[5:]]
    assert ids["Fresa"] not in p.disponibilidad["locaciones"]
    r = revisar(p)
    assert r.lista and any("falla de Fresa no se importó" in a for a in r.avisos) and any("No se encontró el turno Dia.sft" in a for a in r.avisos)
    falla = r.proyecto.disponibilidad["locaciones"][ids["Torno"]]["fallas"][0]
    assert falla["dura"] == "TRI(10, 15, 20) min" and falla["desde"] == "inicio"
    assert r.proyecto.disponibilidad["locaciones"][ids["Torno"]]["termina"] is True
    (tmp_path/"dia.SFT").write_text(CALENDARIO, encoding="utf-8")  # ProModel 2016 los guarda como .pmcal, iguales por dentro.
    p = importar_promodel(tmp_path/"Modelo.TXT")
    assert p.turnos == {"dia": dict(dias=[0, 1], inicio=480, fin=1020, descansos=[[600, 615]])}
    assert p.disponibilidad["recursos"]["Mecanico"]["turno"] == "dia" and p.disponibilidad["inicio"] == [0, 0]
    assert revisar(p).lista


CALENDARIO = """<?xml version="1.0"?><Calendar><Shifts><Shift><Name>Dia</Name>
<Data>s:1.8.0-1.17.0</Data><Data>b:1.10.0-1.10.15</Data><Data>s:2.8.0-2.17.0</Data><Data>b:2.10.0-2.10.15</Data></Shift></Shifts></Calendar>"""


@pytest.mark.parametrize("cambio", [("s:2.8.0-2.17.0", "s:1.18.0-1.20.0"), ("s:1.8.0-1.17.0", "x"), ("<?xml version=\"1.0\"?>", "<!DOCTYPE a>")])
def test_calendar_that_cannot_be_read(tmp_path, cambio):
    ruta = tmp_path/"a.sft"
    ruta.write_text(CALENDARIO.replace(*cambio), encoding="utf-8")
    with pytest.raises(ValueError):
        tablas.leer_calendario(ruta)


def test_downtime_without_unit_asks_for_it(tmp_path):
    p = importar(tmp_path)
    p.unidades_tiempo = ""
    assert not requiere_unidad(p)
    p.disponibilidad["locaciones"][p.locaciones[1]["id"]] = dict(turno="", fallas=[dict(nombre="Paro", base="reloj", cada="200", dura="3 min")])
    assert requiere_unidad(p)


def test_unreadable_mod_uses_the_text_with_the_same_name(tmp_path):
    (tmp_path/"Modelo.mod").write_bytes(b"\x88\xafgB"+bytes(300))
    with pytest.raises(ImportErrorProModel, match="Imprimir Texto"):
        importar_promodel(tmp_path/"Modelo.mod")
    importar(tmp_path)
    p = importar_promodel(tmp_path/"Modelo.mod")
    assert p.origen == "promodel-txt" and any("Modelo.mod no se pudo leer completo" in a for a in revisar(p).avisos)


# ==================== MUESTRAS PRIVADAS ====================

def contenido(p):
    nombres = {l["id"]: l["nombre"] for l in p.locaciones}

    def filas(tabla, *campos):
        return [[f[c].strip().upper() for c in campos] for f in tabla]
    return dict(
        procesos=filas(p.procesos, "entidad", "locacion", "operacion", "salida", "destino", "regla", "movimiento"),
        arribos=filas(p.arribos, "entidad", "locacion", "cantidad", "primera_vez", "ocurrencias", "frecuencia", "logica"),
        locaciones=filas(p.locaciones, "nombre", "capacidad"), recursos=p.recursos, moviles=p.moviles, variables=p.variables,
        atributos=p.atributos, turnos=p.turnos,
        paros={c: {nombres.get(k, k): v for k, v in p.disponibilidad[c].items()} for c in ("locaciones", "recursos")},
        redes={n: (r["tramos"], {nombres[k]: v for k, v in r["accesos"].items()}) for n, r in p.redes.items()})


def aislado(nombre, carpeta):
    """El .mod sin su .txt al lado: si no se puede leer, la app usaría el texto y ocultaría el fallo."""
    for archivo in (CARPETA/f"{nombre}.mod", *CARPETA.glob("*.sft")):
        shutil.copy(archivo, carpeta)
    return carpeta/f"{nombre}.mod"


@pytest.mark.skipif(not PARES, reason="Las muestras de ProModel son privadas.")
@pytest.mark.parametrize("ruta", PARES, ids=lambda r: r.stem)
def test_mod_and_text_say_the_same(ruta, tmp_path):
    """ProModel escribió los dos archivos desde el mismo modelo."""
    a, b = (revisar(importar_promodel(r)).proyecto for r in (ruta, aislado(ruta.stem, tmp_path)))
    assert contenido(a) == contenido(b)


def muestra(nombre):
    ruta = CARPETA/(nombre+".mod")
    if not ruta.exists():
        pytest.skip("Las muestras de ProModel son privadas.")
    r = revisar(importar_promodel(ruta))
    assert r.lista, r.problema
    return r.proyecto


def test_real_model_with_shift_starts_on_monday_morning():
    p = muestra("E07_Turnos")
    assert p.disponibilidad["inicio"] == [0, 480] and (p.duracion, p.unidad_duracion) == ("6300", "min")
    assert list(p.turnos.values()) == [dict(dias=[0, 1, 2, 3, 4], inicio=480, fin=1020, descansos=[[600, 615], [720, 765], [900, 915]])]


def test_real_model_with_two_networks_in_hours_and_meters(tmp_path):
    ruta = CARPETA/"E08_DosRedes.TXT"
    if not ruta.exists():
        pytest.skip("Las muestras de ProModel son privadas.")
    p = importar_promodel(ruta)
    assert (p.unidades_tiempo, p.unidades_distancia) == ("Horas", "Metros")
    assert [(m["red"], m["base"], m["regresa"]) for m in p.moviles.values()] == [("Net1", "N2", True), ("Net2", "N2", True)]
    assert "FREE ALL" in p.procesos[1]["operacion"]
    r = revisar(p)
    assert not r.lista and "OWNEDRESOURCE" in r.problema and "resource_generator" in r.proyecto.distribuciones
    q = importar_promodel(aislado("E08_DosRedes", tmp_path))
    a, b = contenido(q), contenido(p)
    assert [[c.split() for c in f] for f in a.pop("procesos")] == [[c.split() for c in f] for f in b.pop("procesos")]
    assert a == b and q.distribuciones == p.distribuciones


def test_ten_replicas_do_not_move_the_reading(tmp_path):
    ruta = CARPETA/"E06_RecursoRed.mod"
    if not ruta.exists():
        pytest.skip("Las muestras de ProModel son privadas.")
    from src.promodel_next.io.importers.revision import replicas
    datos = ruta.read_bytes()
    fin = datos.lower().index(b".glb")+4
    assert datos[fin:fin+3] == b"\x01\x001"
    (tmp_path/"m.mod").write_bytes(datos[:fin]+b"\x02\x0012"+datos[fin+3:])
    p = importar_promodel(tmp_path/"m.mod")
    assert replicas(p.descripcion) == 12 and p.recursos == {"Operator": 3} and p.unidades_distancia == "Pies"


def test_real_model_with_carrier():
    p = muestra("E06_RecursoRed")
    assert p.recursos == {"Operator": 3}
    m = p.moviles["Operator"]
    assert (m["base"], m["vacio"], m["cargado"], m["recoger"], m["dejar"]) == ("N1", 100, 100, 2, 2)
    p.validar_estructura()


def test_real_probabilities_and_inspection():
    p = muestra("E05_Fallas")
    x = simular(p, 60*400, 7)
    rutas = x["rutas"]
    cada_quinta = sum(v for k, v in rutas.items() if "Inspect_Q → Inspect" in k)
    resto = sum(v for k, v in rutas.items() if "Inspect_Q → EXIT" in k)
    # Inspect_Q es una banda: dos piezas que entran casi juntas ven el mismo contador. En ProModel, 400 horas dan 5,913 salidas.
    assert cada_quinta/resto == pytest.approx(.25, abs=.01) and x["salidas"] == pytest.approx(5913, rel=.02)
    # El torno para cada 120 minutos exactos y termina antes su pieza. En ProModel: 122, 245 y 366.
    assert {f["nombre"]: f["fallas"] for f in x["paros"]} == {"Mill": 120, "Lathe": 200}
    regresan = sum(v for k, v in rutas.items() if "Inspect → Input_Queue" in k)
    assert regresan/cada_quinta == pytest.approx(.3, abs=.04)

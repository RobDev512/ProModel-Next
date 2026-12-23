"""Escenarios (esquema 16): variantes del modelo que cambian algunos parámetros.

Project.escenarios es {"parametros": [[clase, clave, campo], ...], "casos": {nombre: [valor, ...]}}.
La clave es el id de un registro, o el nombre de un recurso o variable. Los valores son textos
en el orden de los parámetros; un texto vacío conserva el valor del modelo.
"""
from copy import deepcopy
import re

CAMPOS = {("recursos", "unidades"): "Unidades", ("locaciones", "capacidad"): "Capacidad",
          ("arribos", "frecuencia"): "Frecuencia de arribo", ("arribos", "cantidad"): "Cantidad por arribo",
          ("procesos", "operacion"): "Operación", ("variables", "inicial"): "Valor inicial"}
BASE = "Modelo actual"
MAXIMO = 20


def vacios():
    return {"parametros": [], "casos": {}}


def _registro(p, clase, clave):
    if clase in ("recursos", "variables"):
        return getattr(p, clase).get(clave)
    return next((f for f in getattr(p, clase) if f["id"] == clave), None)


def valido(p, parametro):
    clase, clave, campo = parametro
    return (clase, campo) in CAMPOS and _registro(p, clase, clave) is not None


def nombre_valido(p, nombre, anterior=None):
    if not re.fullmatch(r"\S(?:.{0,38}\S)?", nombre) or nombre.casefold() == BASE.casefold():
        raise ValueError("Escribe un nombre de escenario de hasta 40 letras, por ejemplo Dos prensas.")
    if any(n.casefold() == nombre.casefold() for n in p.escenarios["casos"] if n != anterior):
        raise ValueError("Ya existe un escenario con ese nombre.")


def validar(p):
    e = p.escenarios
    if not isinstance(e, dict) or set(e) != {"parametros", "casos"} or not isinstance(e["parametros"], list) or not isinstance(e["casos"], dict):
        raise ValueError("Catálogo de escenarios inválido.")
    vistos = []
    for x in e["parametros"]:
        if not isinstance(x, list) or len(x) != 3 or any(not isinstance(v, str) for v in x) or x in vistos or not valido(p, x):
            raise ValueError("Parámetro de escenario inválido.")
        vistos.append(x)
    if len(e["casos"]) > MAXIMO:
        raise ValueError(f"Usa hasta {MAXIMO} escenarios.")
    for nombre, valores in e["casos"].items():
        if not isinstance(nombre, str):
            raise ValueError("Nombre de escenario inválido.")
        nombre_valido(p, nombre, nombre)
        if not isinstance(valores, list) or len(valores) != len(vistos) or any(not isinstance(v, str) for v in valores):
            raise ValueError(f"{nombre}: valores de escenario inválidos.")


def etiqueta(p, parametro):
    clase, clave, campo = parametro
    if clase in ("recursos", "variables"):
        lugar = clave
    else:
        f = _registro(p, clase, clave)
        lugar = f["nombre"] if clase == "locaciones" else f"{f['entidad']} en {f['locacion']}"
    return f"{CAMPOS[clase, campo]} · {lugar}"


def valor_base(p, parametro):
    clase, clave, campo = parametro
    f = _registro(p, clase, clave)
    return str(f) if clase == "recursos" else f"{f['inicial']:.10g}" if clase == "variables" else f[campo]


def disponibles(p):
    """Parámetros que se pueden agregar, en el orden del modelo."""
    lista = [["recursos", n, "unidades"] for n in p.recursos]
    lista += [["locaciones", l["id"], "capacidad"] for l in p.locaciones]
    lista += [["arribos", a["id"], c] for a in p.arribos for c in ("frecuencia", "cantidad")]
    vistas = set()
    for f in p.procesos:  # La operación común se escribe en la primera fila del grupo.
        if (f["entidad"], f["locacion"]) not in vistas:
            vistas.add((f["entidad"], f["locacion"]))
            lista.append(["procesos", f["id"], "operacion"])
    lista += [["variables", n, "inicial"] for n in p.variables]
    return [x for x in lista if x not in p.escenarios["parametros"]]


def cambiar(p, parametro, texto):
    """Escribe un valor en un modelo y comprueba solo ese dato."""
    from .simbolos import numero
    from ..motor.simulador import revisar_textos
    clase, clave, campo = parametro
    if clase == "recursos":
        if not re.fullmatch(r"[1-9][0-9]{0,3}", texto):
            raise ValueError("Unidades: usa un entero de 1 a 9999.")
        p.recursos[clave] = int(texto)
        return
    f = _registro(p, clase, clave)
    if clase == "variables":
        f["inicial"] = numero(texto, f["tipo"])
        return
    if campo in ("capacidad", "cantidad"):
        texto = texto.upper()
        if not re.fullmatch(r"[1-9][0-9]*" + ("|INF" if campo == "capacidad" else ""), texto):
            raise ValueError("Capacidad: usa un entero positivo o INF." if campo == "capacidad" else "Cantidad: usa un entero positivo.")
    else:
        error = revisar_textos(p, **{campo: texto})
        if error:
            raise ValueError(error)
    f[campo] = texto
    if campo == "operacion":  # Las demás filas del grupo no pueden contradecir a la primera.
        for otra in p.procesos:
            if otra is not f and otra["operacion"].strip() and (otra["entidad"], otra["locacion"]) == (f["entidad"], f["locacion"]):
                otra["operacion"] = texto


def aplicar(p, nombre):
    """Copia del modelo con los valores del escenario. Con BASE es una copia sin cambios."""
    copia = deepcopy(p)
    for parametro, texto in zip(p.escenarios["parametros"], p.escenarios["casos"].get(nombre, ())):
        if texto:
            try:
                cambiar(copia, parametro, texto)
            except ValueError as error:
                raise ValueError(f"{nombre}, {etiqueta(p, parametro)}: {error}") from None
    return copia


def quitar_parametro(p, i):
    del p.escenarios["parametros"][i]
    for valores in p.escenarios["casos"].values():
        del valores[i]


def limpiar(p):
    """Quita los parámetros cuyo registro ya no existe."""
    for i in reversed(range(len(p.escenarios["parametros"]))):
        if not valido(p, p.escenarios["parametros"][i]):
            quitar_parametro(p, i)


def corregir_textos(p, funcion):
    """Aplica un cambio de nombre a las operaciones y frecuencias escritas en los escenarios."""
    for i, x in enumerate(p.escenarios["parametros"]):
        if x[2] in ("operacion", "frecuencia"):
            for valores in p.escenarios["casos"].values():
                valores[i] = funcion(valores[i])


def renombrar(p, clase, anterior, nombre):
    for x in p.escenarios["parametros"]:
        if x[:2] == [clase, anterior]:
            x[1] = nombre

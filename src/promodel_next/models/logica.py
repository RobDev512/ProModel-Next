"""Arreglos, subrutinas, macros y distribuciones de usuario (esquema 20).

    arreglos        {"tipo": "Real", "dimensiones": [3, 2], "inicial": [0]}      un valor, o uno por casilla
    subrutinas      {"parametros": [["x", "Real"]], "texto": "WAIT x min"}
    macros          texto que se copia donde aparece su nombre
    distribuciones  {"tipo": "Discreta", "acumulada": False, "puntos": [[30, 1], [70, 2]]}     porcentaje y valor
"""
from copy import deepcopy
import math
import re

from .simbolos import CATALOGOS, NUEVAS, RESERVADAS, TIPOS, textos

CLASES = ("arreglos", "subrutinas", "macros", "distribuciones")
FORMAS = ("Discreta", "Continua")
MAX_CASILLAS, MAX_TEXTO, MAX_PUNTOS, MAX_PASADAS = 10_000, 20_000, 200, 12
NOMBRE = re.compile(r"[^\W\d]\w{0,63}")


def _numero(valor):
    return type(valor) in (int, float) and math.isfinite(valor) and abs(valor) <= 1e15


def _arreglo(nombre, d):
    if not isinstance(d, dict) or set(d) != {"tipo", "dimensiones", "inicial"} or d["tipo"] not in TIPOS:
        raise ValueError(f"«{nombre}»: arreglo inválido.")
    dims = d["dimensiones"]
    if not isinstance(dims, list) or not 1 <= len(dims) <= 3 or any(type(n) is not int or n < 1 for n in dims):
        raise ValueError(f"«{nombre}»: usa de una a tres dimensiones, por ejemplo 5 o 3, 4.")
    if math.prod(dims) > MAX_CASILLAS:
        raise ValueError(f"«{nombre}»: un arreglo admite hasta {MAX_CASILLAS:,} casillas.")
    valores = d["inicial"]
    if not isinstance(valores, list) or len(valores) not in (1, math.prod(dims)) or not all(map(_numero, valores)):
        raise ValueError(f"«{nombre}»: escribe un valor inicial, o los {math.prod(dims)} en orden.")
    if d["tipo"] == "Entera" and any(v != int(v) for v in valores):
        raise ValueError(f"«{nombre}» es entero; usa valores sin decimales.")


def _subrutina(nombre, d):
    if (not isinstance(d, dict) or set(d) != {"parametros", "texto"} or not isinstance(d["texto"], str)
            or len(d["texto"]) > MAX_TEXTO or not isinstance(d["parametros"], list) or len(d["parametros"]) > 20):
        raise ValueError(f"«{nombre}»: subrutina inválida.")
    vistos = set()
    for p in d["parametros"]:
        if not isinstance(p, list) or len(p) != 2 or p[1] not in TIPOS or not isinstance(p[0], str) or not NOMBRE.fullmatch(p[0]):
            raise ValueError(f"«{nombre}»: revisa los parámetros, por ejemplo Tiempo, Piezas.")
        if p[0].casefold() in vistos or p[0].casefold() in RESERVADAS | NUEVAS:
            raise ValueError(f"«{nombre}»: el parámetro «{p[0]}» está repetido o es una palabra del lenguaje.")
        vistos.add(p[0].casefold())


def _macro(nombre, texto):
    if not isinstance(texto, str) or len(texto) > MAX_TEXTO:
        raise ValueError(f"«{nombre}»: macro inválida.")


def _distribucion(nombre, d):
    if (not isinstance(d, dict) or set(d) != {"tipo", "acumulada", "puntos"} or d["tipo"] not in FORMAS
            or type(d["acumulada"]) is not bool or not isinstance(d["puntos"], list)
            or any(not isinstance(f, list) or len(f) != 2 or not all(map(_numero, f)) for f in d["puntos"])):
        raise ValueError(f"«{nombre}»: distribución inválida.")
    puntos = d["puntos"]
    if not (2 if d["tipo"] == "Continua" else 1) <= len(puntos) <= MAX_PUNTOS:
        raise ValueError(f"«{nombre}»: escribe {'al menos dos renglones' if d['tipo'] == 'Continua' else 'al menos un renglón'} de porcentaje y valor.")
    partes = [f[0] for f in puntos]
    if any(p < 0 for p in partes) or d["acumulada"] and partes != sorted(partes):
        raise ValueError(f"«{nombre}»: los porcentajes {'acumulados van de menor a mayor' if d['acumulada'] else 'no pueden ser negativos'}.")
    if not math.isclose(partes[-1] if d["acumulada"] else math.fsum(partes), 100, abs_tol=1e-6):
        raise ValueError(f"«{nombre}»: los porcentajes deben {'terminar en' if d['acumulada'] else 'sumar'} 100.")
    if d["tipo"] == "Continua":
        if partes[0]:
            raise ValueError(f"«{nombre}»: el primer renglón de una distribución continua lleva 0 % y el valor mínimo.")
        if any(a[1] >= b[1] for a, b in zip(puntos, puntos[1:])):
            raise ValueError(f"«{nombre}»: en una distribución continua los valores van de menor a mayor.")


REVISAR = dict(arreglos=_arreglo, subrutinas=_subrutina, macros=_macro, distribuciones=_distribucion)


def validar(proyecto, **cambios):
    """Catálogos de lógica. `cambios` sustituye alguno por su versión nueva, todavía sin guardar."""
    def catalogo(clase):
        return cambios.get(clase, getattr(proyecto, clase))
    vistos = {}
    for clase, palabras in (("recursos", "un recurso"), ("redes", "una red de caminos"), *CATALOGOS.items()):
        datos = catalogo(clase)
        if not isinstance(datos, dict):
            raise ValueError("Catálogo de lógica inválido.")
        for nombre, dato in datos.items():
            if not isinstance(nombre, str):
                raise ValueError("Catálogo de lógica inválido.")
            clave = nombre.casefold()
            if clase in CLASES:
                if not NOMBRE.fullmatch(nombre):
                    raise ValueError("Usa un nombre sin espacios de hasta 64 caracteres, que empiece con letra. Por ejemplo Tiempo_base.")
                if clave in RESERVADAS or clave in NUEVAS:
                    raise ValueError(f"«{nombre}» es una palabra del lenguaje de simulación. Usa otro nombre.")
                REVISAR[clase](nombre, dato)
            if clave in vistos and (clase in CLASES or vistos[clave][0] in CLASES):
                raise ValueError(f"«{nombre}» ya es el nombre de {vistos[clave][1]}.")
            vistos[clave] = clase, palabras
    for nombre, dato in catalogo("subrutinas").items():
        repetido = next((p for p, _ in dato["parametros"] if p.casefold() in vistos), None)
        if repetido:
            raise ValueError(f"«{nombre}»: el parámetro «{repetido}» ya es el nombre de {vistos[repetido.casefold()][1]}.")


# Lectura de lo que se escribe en la interfaz ------------------------------

def leer_dimensiones(texto):
    partes = [p.strip() for p in re.split(r"[,;x×]", texto) if p.strip()]
    if not partes or not all(re.fullmatch(r"[0-9]{1,5}", p) for p in partes):
        raise ValueError("Tamaño: escribe cuántas casillas tiene, por ejemplo 5. Una tabla de 3 por 4 se escribe 3, 4.")
    return [int(p) for p in partes]


def leer_numeros(texto):
    partes = [p for p in re.split(r"[,;\s]+", texto.strip()) if p] or ["0"]
    try:
        valores = [float(p) for p in partes]
    except ValueError:
        raise ValueError("Valores: escribe números separados por comas. Usa punto decimal.") from None
    return [int(v) if math.isfinite(v) and v == int(v) else v for v in valores]


def leer_parametros(texto):
    """`Tiempo, Entera Piezas` → [["Tiempo", "Real"], ["Piezas", "Entera"]]."""
    salida = []
    for parte in filter(None, (p.strip() for p in texto.split(","))):
        m = re.fullmatch(r"(?:(ENTERA|ENTERO|INT|INTEGER|REAL)\s+)?([^\W\d]\w*)", parte, re.I)
        if not m:
            raise ValueError("Parámetros: escribe nombres separados por comas, por ejemplo Tiempo, Entera Piezas.")
        salida.append([m[2], "Real" if (m[1] or "REAL").upper() == "REAL" else "Entera"])
    return salida


def escribir_parametros(parametros):
    return ", ".join(("Entera " if t == "Entera" else "")+n for n, t in parametros)


# Macros --------------------------------------------------------------------

def expandir(proyecto):
    """El mismo proyecto si no hay macros; si las hay, una copia con sus textos ya puestos."""
    if not proyecto.macros:
        return proyecto
    copia = deepcopy(proyecto)
    for lugar, registro, clave in textos(copia):
        if registro is not copia.macros:
            try:
                registro[clave] = expandir_texto(proyecto.macros, registro[clave])
            except ValueError as error:
                raise ValueError(f"{lugar}: {error}") from None
    copia.macros = {}
    return copia


def expandir_texto(macros, texto):
    if not macros:
        return texto
    nombres = {n.casefold(): t.strip() for n, t in macros.items()}
    patron = re.compile(r'"[^"]*"|(?<!\w)(?:'+"|".join(map(re.escape, macros))+r")(?!\w)", re.I)
    for _ in range(MAX_PASADAS):
        nuevo = patron.sub(lambda m: m[0] if m[0].startswith('"') else nombres[m[0].casefold()], texto)
        if nuevo == texto:
            return texto
        if len(nuevo) > MAX_TEXTO:
            break
        texto = nuevo
    raise ValueError("Una macro se contiene a sí misma o es demasiado larga.")

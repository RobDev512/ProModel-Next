"""Ciclos de arribo (esquema 17): llegadas que cambian a lo largo del tiempo, como una hora pico.

Project.ciclos asocia un nombre con {"azar": bool, "tramos": [[minutos, arribos], ...]}. Los tramos van
uno tras otro y el ciclo se repite al terminar. Un arribo lo usa con la frecuencia CICLO "Nombre";
sus ocurrencias cuentan ciclos y su primera vez es el inicio del primero.
"""
import math
import re

NOMBRE = r"[^\W\d][\w ]{0,39}"
MAXIMO = 100_000


def citado(texto):
    """Nombre del ciclo que usa una frecuencia, o None."""
    m = re.fullmatch(rf'\s*CICLO\s+(?:"([^"]+)"|({NOMBRE}?))\s*', texto, re.I)
    return (m[1] or m[2]).strip() if m else None


def cita(nombre):
    return f'CICLO "{nombre}"'


def buscar(p, nombre):
    """Nombre canónico del ciclo, sin distinguir mayúsculas."""
    real = next((n for n in p.ciclos if n.casefold() == nombre.casefold()), None)
    if real is None:
        raise ValueError(f"No existe el ciclo «{nombre}». Créalo en Arribos, Ciclos de arribo.")
    return real


def duracion(c):
    return math.fsum(d for d, _ in c["tramos"])


def total(c):
    return sum(n for _, n in c["tramos"])


def validar_ciclo(nombre, c):
    if not isinstance(nombre, str) or not re.fullmatch(NOMBRE, nombre) or nombre != nombre.strip():
        raise ValueError("Escribe un nombre de ciclo de hasta 40 letras, por ejemplo Hora de comida.")
    if not isinstance(c, dict) or set(c) != {"azar", "tramos"} or type(c["azar"]) is not bool or not isinstance(c["tramos"], list) or not 1 <= len(c["tramos"]) <= 200:
        raise ValueError(f"{nombre}: datos de ciclo inválidos.")
    for t in c["tramos"]:
        if not isinstance(t, list) or len(t) != 2 or type(t[0]) not in (int, float) or not math.isfinite(t[0]) or not 0 < t[0] <= 1e7:
            raise ValueError(f"{nombre}: cada tramo necesita una duración mayor que cero.")
        if type(t[1]) is not int or not 0 <= t[1] <= MAXIMO:
            raise ValueError(f"{nombre}: los arribos de un tramo van de 0 a {MAXIMO:,}.")
    if not total(c):
        raise ValueError(f"{nombre}: escribe al menos un arribo en algún tramo.")


def validar(ciclos):
    if not isinstance(ciclos, dict):
        raise ValueError("Catálogo de ciclos inválido.")
    for nombre, c in ciclos.items():
        validar_ciclo(nombre, c)
    if len({n.casefold() for n in ciclos}) != len(ciclos):
        raise ValueError("Hay dos ciclos con el mismo nombre.")


def usos(p, nombre):
    """Arribos y escenarios que usan el ciclo."""
    igual = lambda texto: (citado(texto) or "").casefold() == nombre.casefold()
    lugares = [f"{a['entidad']} en {a['locacion']}" for a in p.arribos if igual(a["frecuencia"])]
    for i, x in enumerate(p.escenarios["parametros"]):
        if x[2] == "frecuencia":
            lugares += [f"escenario {n}" for n, valores in p.escenarios["casos"].items() if igual(valores[i])]
    return lugares


def guardar(p, anterior, nombre, datos):
    """Crea (anterior None) o modifica un ciclo y corrige las frecuencias que lo usan."""
    from .escenarios import corregir_textos
    validar_ciclo(nombre, datos)
    if any(n.casefold() == nombre.casefold() for n in p.ciclos if n != anterior):
        raise ValueError("Ya existe un ciclo con ese nombre.")
    if anterior is None:
        p.ciclos[nombre] = datos
        return
    p.ciclos = {nombre if n == anterior else n: datos if n == anterior else c for n, c in p.ciclos.items()}
    if nombre != anterior:
        cambia = lambda texto: cita(nombre) if (citado(texto) or "").casefold() == anterior.casefold() else texto
        for a in p.arribos:
            a["frecuencia"] = cambia(a["frecuencia"])
        corregir_textos(p, cambia)


def eliminar(p, nombre):
    lugares = usos(p, nombre)
    if lugares:
        raise ValueError(f"{nombre} se usa en: {'; '.join(lugares[:4])}. Cambia primero esa frecuencia.")
    del p.ciclos[nombre]


def sortear(c, inicio, rng):
    """Instantes de llegada de un ciclo completo, en orden."""
    instantes = []
    for minutos, arribos in c["tramos"]:
        if c["azar"] and arribos:
            t, media = rng.expovariate(1)*minutos/arribos, minutos/arribos
            while t < minutos:  # Llegadas de Poisson: la cantidad también varía.
                instantes.append(inicio+t)
                t += rng.expovariate(1)*media
        else:
            instantes += sorted(inicio+rng.random()*minutos for _ in range(arribos))
        inicio += minutos
    return instantes

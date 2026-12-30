"""Transportadores, medidas de las entidades y costos de los recursos (esquema 21).

    transportadores  {id de locación: {"largo": 20, "velocidad": 10, "acumula": True, "orientacion": "largo"}}
    medidas          {id de entidad: [largo, ancho]}      sin medidas, una entidad mide 1 por 1
    costos_recursos  {nombre: {"hora": 80, "uso": 0}}

Las distancias usan la unidad del modelo y la velocidad es por minuto, como la de las entidades.
"""
import math
import re

ORIENTACIONES = ("largo", "ancho")
MEDIDA = [1, 1]
MAXIMO = 1_000_000
# Instrucciones que cambian cuántas piezas hay: sobre una banda no tendrían lugar.
PROHIBIDAS = ("ACCUM", "GROUP", "COMBINE", "SPLIT", "CREATE", "UNGROUP", "UNLOAD")


def nuevo():
    return dict(largo=20, velocidad=20, acumula=True, orientacion="largo")


def _positivo(valor):
    return type(valor) in (int, float) and math.isfinite(valor) and 0 < valor <= MAXIMO


def validar(p):
    if not isinstance(p.transportadores, dict) or not p.transportadores.keys() <= {l["id"] for l in p.locaciones}:
        raise ValueError("Transportadores inválidos.")
    for t in p.transportadores.values():
        if (not isinstance(t, dict) or set(t) != {"largo", "velocidad", "acumula", "orientacion"} or type(t["acumula"]) is not bool
                or t["orientacion"] not in ORIENTACIONES or not _positivo(t["largo"]) or not _positivo(t["velocidad"])):
            raise ValueError("Transportador: el largo y la velocidad deben ser mayores que cero.")
    if not isinstance(p.medidas, dict) or not p.medidas.keys() <= {e["id"] for e in p.entidades}:
        raise ValueError("Medidas de entidad inválidas.")
    if any(not isinstance(m, list) or len(m) != 2 or not all(map(_positivo, m)) for m in p.medidas.values()):
        raise ValueError("El largo y el ancho de una entidad deben ser mayores que cero.")
    if not isinstance(p.costos_recursos, dict) or not p.costos_recursos.keys() <= p.recursos.keys():
        raise ValueError("Costos de recursos inválidos.")
    for c in p.costos_recursos.values():
        if (not isinstance(c, dict) or set(c) != {"hora", "uso"}
                or any(type(v) not in (int, float) or not 0 <= v <= 1e12 for v in c.values())):
            raise ValueError("Los costos de un recurso son números desde cero.")


def por_nombre(p):
    """Datos de cada transportador por el nombre de su locación."""
    return {l["nombre"]: p.transportadores[l["id"]] for l in p.locaciones if l["id"] in p.transportadores}


def espacios(p, transportador):
    """Lo que ocupa cada entidad a lo largo de la banda."""
    lado = ORIENTACIONES.index(transportador["orientacion"])
    return {e["nombre"]: p.medidas.get(e["id"], MEDIDA)[lado] for e in p.entidades}


def guardar_medida(p, identidad, largo, ancho):
    if [largo, ancho] == MEDIDA:
        p.medidas.pop(identidad, None)
    else:
        p.medidas[identidad] = [largo, ancho]


def guardar_costo(p, recurso, hora, uso):
    if hora or uso:
        p.costos_recursos[recurso] = dict(hora=hora, uso=uso)
    else:
        p.costos_recursos.pop(recurso, None)


def numero(texto, nombre, cero=False):
    """Convierte lo que se escribe en la interfaz."""
    texto = texto.strip().replace(",", ".")
    if not re.fullmatch(r"\d+(?:\.\d+)?|\.\d+", texto) or not (cero or float(texto) > 0) or float(texto) > (1e12 if cero else MAXIMO):
        raise ValueError(f"{nombre}: escribe un número {'desde cero' if cero else 'mayor que cero'}.")
    valor = float(texto)
    return int(valor) if valor == int(valor) else valor


def costo(texto, lugar):
    """Costo escrito en la tabla de entidades o de locaciones. Vacío es cero."""
    return numero(texto, f"Costo de {lugar}", cero=True) if texto.strip() else 0

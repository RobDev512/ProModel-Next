"""Recursos móviles (esquema 14).

Project.moviles asocia el nombre de un recurso con {"red", "base", "cargado", "vacio",
"recoger", "dejar", "regresa", "figura"}. Las velocidades son distancia por minuto y
recoger y dejar son minutos. Un recurso que no aparece aquí es fijo.
"""
import math
import re

from .movimientos import traslado
from .redes import camino

CAMPOS = {"red", "base", "cargado", "vacio", "recoger", "dejar", "regresa", "figura"}
NOMBRE = r"[^\W\d]\w{0,63}"


def nuevo(red, base):
    return {"red": red, "base": base, "cargado": 150.0, "vacio": 150.0, "recoger": 0.0, "dejar": 0.0,
            "regresa": True, "figura": "forklift"}


def validar(moviles, recursos, redes):
    if not isinstance(moviles, dict) or not moviles.keys() <= recursos.keys():
        raise ValueError("Catálogo de recursos móviles inválido.")
    for nombre, m in moviles.items():
        if not isinstance(m, dict) or set(m) != CAMPOS or m["red"] not in redes or type(m["regresa"]) is not bool:
            raise ValueError(f"{nombre}: datos de recurso móvil inválidos.")
        if m["base"] != "" and m["base"] not in redes[m["red"]]["nodos"]:
            raise ValueError(f"{nombre}: la base no existe en la red {m['red']}.")
        for campo, texto, cero in (("cargado", "velocidad con carga", False), ("vacio", "velocidad sin carga", False),
                                   ("recoger", "tiempo para recoger", True), ("dejar", "tiempo para dejar", True)):
            v = m[campo]
            if type(v) not in (int, float) or not math.isfinite(v) or not 0 <= v <= 1e9 or (not v and not cero):
                raise ValueError(f"{nombre}, {texto}: usa un número {'desde cero' if cero else 'mayor que cero'}.")
        if not isinstance(m["figura"], str) or not re.fullmatch("|[a-z][a-z0-9_]{0,63}", m["figura"]):
            raise ValueError(f"{nombre}: figura inválida.")


def limpiar_bases(proyecto):
    """Una base borrada del plano queda pendiente de elegir."""
    for m in proyecto.moviles.values():
        if m["base"] not in proyecto.redes[m["red"]]["nodos"]:
            m["base"] = ""


def acompanante(movimiento):
    """MOVE WITH recurso [FOR tiempo] [THEN FREE] como (recurso, tiempo o None, libera), o None."""
    m = re.fullmatch(rf"\s*MOVE\s+WITH\s+({NOMBRE})(?:\s+FOR\s+(.+?))?(\s+THEN\s+FREE)?\s*", traslado(movimiento), re.I)
    return (m[1], m[2], bool(m[3])) if m else None


def citas(proyecto, nombre):
    return [f for f in proyecto.procesos if (acompanante(f["movimiento"]) or ("",))[0].casefold() == nombre.casefold()]


def renombrar(proyecto, anterior, nombre):
    for fila in citas(proyecto, anterior):
        fila["movimiento"] = re.sub(rf"(MOVE\s+WITH\s+){re.escape(anterior)}(?!\w)", lambda m: m[1]+nombre,
                                    fila["movimiento"], count=1, flags=re.I)


def acceso(proyecto, nombre, locacion):
    """Nodo por el que un recurso móvil atiende una locación."""
    m = proyecto.moviles[nombre]
    uid = next((l["id"] for l in proyecto.locaciones if l["nombre"] == locacion), None)
    nodo = proyecto.redes[m["red"]]["accesos"].get(uid)
    if nodo is None:
        raise ValueError(f"{nombre} no puede llegar a {locacion}: no tiene acceso a la red {m['red']}. Agrégalo en Redes de caminos.")
    return nodo


def comprobar(proyecto, usados):
    """usados: recurso móvil a los nodos donde trabaja. Debe poder ir y volver entre todos."""
    for nombre, nodos in usados.items():
        m = proyecto.moviles[nombre]
        if not m["base"]:
            raise ValueError(f"{nombre}: elige su nodo base en Recursos.")
        red = proyecto.redes[m["red"]]
        for nodo in sorted(nodos):
            for a, b in ((m["base"], nodo), (nodo, m["base"])):
                if camino(red, a, b) is None:
                    raise ValueError(f"{nombre}: la red {m['red']} no tiene un camino de {a} a {b}. Revisa tramos y sentidos.")

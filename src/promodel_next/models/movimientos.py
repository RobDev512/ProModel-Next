"""Texto de la columna Movimiento: el traslado y las asignaciones que lo acompañan.

    INC Total; MOVE FOR 2 min            la variable cambia al salir
    MOVE WITH Operario THEN FREE; DEC EnProceso    la variable cambia al llegar
"""
import re

LOGICA = re.compile(r"\s*(?:(?:INC|DEC|IF)\b|[^\W\d]\w*\s*(?:\[[^\]\n]*\]\s*)?=)", re.I)


def separar(texto):
    """(asignaciones al salir, traslado, asignaciones al llegar)."""
    texto = texto.strip()
    if not re.search(r"[;\n=]", texto) and not LOGICA.match(texto):
        return "", texto, ""
    lineas = [l.strip() for l in re.split(r"[;\n]", texto) if l.strip()]
    traslados = [i for i, l in enumerate(lineas) if re.match(r"MOVE\b", l, re.I)]
    if len(traslados) > 1:
        raise ValueError("Escribe un solo MOVE en cada movimiento.")
    if traslados:
        i = traslados[0]
        return "; ".join(lineas[:i]), lineas[i], "; ".join(lineas[i+1:])
    if len(lineas) == 1 and not LOGICA.match(lineas[0]):
        return "", lineas[0], ""
    return "; ".join(lineas), "", ""


def traslado(texto):
    """Solo el traslado. Un texto mal escrito se devuelve entero para que lo explique el validador."""
    try:
        return separar(texto)[1]
    except ValueError:
        return texto


def cambiar(texto, nuevo):
    """Cambia el traslado y conserva las asignaciones."""
    antes, _, despues = separar(texto)
    return "; ".join(p for p in (antes, nuevo, despues) if p)

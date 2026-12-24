"""Precisión del reloj: el paso mínimo de tiempo, como en ProModel. Vacía significa exacta."""
import re

UNIDADES = {"segundo": 1/60, "minuto": 1, "hora": 60, "día": 1440}
OPCIONES = ("", "0.001 minuto", "0.01 minuto", "0.1 minuto", "0.001 hora", "0.001 día")


def minutos(texto):
    """Paso del reloj en minutos, o 0 si es exacto."""
    if texto == "":
        return 0.
    dato = re.fullmatch(r"(1|0\.1|0\.01|0\.001|0\.0001|0\.00001) (segundo|minuto|hora|día)", texto) if isinstance(texto, str) else None
    if not dato:
        raise ValueError("Precisión del reloj inválida.")
    return float(dato[1])*UNIDADES[dato[2]]


def nombre(texto):
    """Texto para mostrar, con su equivalencia cuando no está en minutos."""
    if not texto:
        return "Exacto"
    return texto if texto.endswith("minuto") else f"{texto} ({minutos(texto):.4g} min)"

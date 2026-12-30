"""Decoración independiente del motor y de Qt."""
import base64
import re
import struct

KINDS = ("Texto", "Rectángulo", "Elipse", "Imagen", "Línea", "Flecha", "Rombo", "Triángulo", "Variable")
LIMIT = 4_000_000


def valor(numero):
    """Un valor corto para el lienzo: hasta dos decimales, sin ceros de más."""
    if abs(numero) >= 1e12:
        return f"{numero:.4g}"
    texto = f"{numero:.2f}".rstrip("0").rstrip(".")
    return "0" if texto == "-0" else texto


def mostradas(items):
    """Variables que se ven en el lienzo. En ellas, `text` es el nombre de la variable."""
    return {d["text"] for d in items if d["kind"] == "Variable"}


def validate(items, variables=()):
    if type(items) is not list or len(items) > 200:
        raise ValueError("Se admiten hasta 200 decoraciones.")
    total = 0
    for d in items:
        if type(d) is not dict or set(d) != set("kind x y w h text color size png".split()):
            raise ValueError("Estructura de decoración inválida.")
        for key, low, high in (("x",-100000,100000),("y",-100000,100000),
                               ("w",24,2400),("h",24,2400),("size",9,96)):
            if type(d[key]) is not int or not low <= d[key] <= high:
                raise ValueError("Medida de decoración inválida.")
        if (d["kind"] not in KINDS or type(d["text"]) is not str or len(d["text"]) > 160
                or type(d["color"]) is not str or not re.fullmatch("#[A-Fa-f0-9]{6}",d["color"])
                or type(d["png"]) is not str):
            raise ValueError("Decoración inválida.")
        if d["kind"] != "Imagen":
            if d["png"] or (d["kind"] == "Texto" and not d["text"].strip()):
                raise ValueError("Escribe un texto.")
            if d["kind"] == "Variable" and d["text"] not in variables:
                raise ValueError("Elige una variable que exista. Se crean en Variables y lógica.")
            continue
        total += len(d["png"])
        if total > LIMIT:
            raise ValueError("Las imágenes superan el límite del modelo. Reduce su tamaño.")
        raw = base64.b64decode(d["png"], validate=True)
        if (len(raw)<33 or not raw.startswith(bytes.fromhex("89504e470d0a1a0a0000000d49484452"))
                or not all(1 <= n <= 1024 for n in struct.unpack(">II",raw[16:24]))
                or not raw.endswith(bytes.fromhex("0000000049454e44ae426082"))):
            raise ValueError("PNG incrustado inválido.")

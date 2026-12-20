"""Geometría y validación de los gráficos de locaciones y entidades.

Este módulo es la única fuente de verdad para convertir la posición guardada de un
componente en coordenadas de la tarjeta del lienzo y viceversa. El lienzo, el
borrador, la herramienta Original y el editor de formularios deben usar estas
funciones en lugar de repetir fórmulas.

No depende de Qt: las medidas de texto se reciben ya calculadas por la interfaz.
"""
import re

TOOLS = ("Punto de entidad", "Contador", "Medidor", "Correa / fila", "Etiqueta", "Estado", "Región")

# Tarjeta de locación en unidades lógicas del lienzo.
CARD_WIDTH = 244
CARD_HEIGHT = 94

# Recuadro de la figura dentro de la tarjeta (sistema de los esquemas 5 y 6).
FIGURE_ORIGIN = (150, 1)
FIGURE_SCALE = 0.92
FIGURE_BOX = 100
FIGURE_CENTER = (FIGURE_ORIGIN[0] + FIGURE_SCALE * FIGURE_BOX / 2,
                 FIGURE_ORIGIN[1] + FIGURE_SCALE * FIGURE_BOX / 2)

# Los componentes conservan el tamaño visual que tenían dentro del recuadro.
GLYPH_SCALE = FIGURE_SCALE

# Semiextensiones de cada componente en unidades de dibujo (antes de GLYPH_SCALE).
EXTENTS = {
    "Región": (18, 13),
    "Correa / fila": (20, 5),
    "Medidor": (5, 11),
    "Contador": (10, 7),
}
DEFAULT_EXTENT = (6, 6)
LABEL_MAX_WIDTH = 96
LABEL_TEXT_LIMIT = 40

# Zona de textos de la tarjeta (categoría, nombre y detalle): x0, y0, x1, y1.
TEXT_ZONE = (27, 11, 170, 80)

# Esquema 7: posición normalizada sobre toda la superficie de la locación.
# 0 es el borde izquierdo o superior y NORMALIZED el derecho o inferior. Al ser
# relativa, la posición se conserva si en el futuro cambia el tamaño de la tarjeta.
NORMALIZED = 10000


# --------------------------------------------------
# Conversiones del recuadro de figura
# --------------------------------------------------

def figure_to_card(x, y):
    """Punto del recuadro 0–100 de los esquemas 5 y 6 → punto de la tarjeta."""
    return (FIGURE_ORIGIN[0] + FIGURE_SCALE * x,
            FIGURE_ORIGIN[1] + FIGURE_SCALE * y)


def card_to_figure(px, py):
    return ((px - FIGURE_ORIGIN[0]) / FIGURE_SCALE,
            (py - FIGURE_ORIGIN[1]) / FIGURE_SCALE)


# --------------------------------------------------
# Posición guardada de un componente (esquema 7)
# --------------------------------------------------

def norm_to_card(u, v, surface=(CARD_WIDTH, CARD_HEIGHT)):
    return u * surface[0] / NORMALIZED, v * surface[1] / NORMALIZED


def card_to_norm(px, py, surface=(CARD_WIDTH, CARD_HEIGHT)):
    w, h = surface
    return [max(0, min(NORMALIZED, round(px * NORMALIZED / w))),
            max(0, min(NORMALIZED, round(py * NORMALIZED / h)))]


def item_to_card(item, surface=(CARD_WIDTH, CARD_HEIGHT)):
    """Centro de un componente guardado, en coordenadas de la tarjeta."""
    return norm_to_card(item[1], item[2], surface)


def card_to_item(px, py, surface=(CARD_WIDTH, CARD_HEIGHT)):
    """Punto de la tarjeta → coordenadas enteras guardables."""
    return card_to_norm(px, py, surface)


def figure_to_item(x, y):
    """Coordenadas de los esquemas 5 y 6 → coordenadas del esquema 7.

    El error de redondeo es menor de 0.013 unidades lógicas, invisible en pantalla.
    """
    return card_to_norm(*figure_to_card(x, y))


def item_to_figure(item):
    """Inversa aproximada de figure_to_item, útil para pruebas y diagnóstico."""
    return card_to_figure(*item_to_card(item))


# --------------------------------------------------
# Tamaño, colocación y detección
# --------------------------------------------------

def label_box_width(text_advance):
    """Ancho de dibujo de una etiqueta a partir del avance de su texto."""
    return min(LABEL_MAX_WIDTH, text_advance + 6)


def extent(kind, label_width=None):
    """Semiextensión (ancho, alto) del componente en unidades de la tarjeta."""
    w, h = EXTENTS.get(kind, DEFAULT_EXTENT)
    if kind == "Etiqueta":
        w, h = (label_width if label_width is not None else 12) / 2, 7
    return w * GLYPH_SCALE, h * GLYPH_SCALE


def place(kind, px, py, label_width=None, surface=(CARD_WIDTH, CARD_HEIGHT)):
    """Posición guardable para un componente colocado o arrastrado a (px, py).

    Se acepta cualquier punto de la tarjeta. El centro se ajusta lo justo para que
    el dibujo completo quede dentro de la superficie de la locación.
    """
    w, h = surface
    ex, ey = extent(kind, label_width)
    px = w / 2 if ex * 2 >= w else max(ex, min(w - ex, px))
    py = h / 2 if ey * 2 >= h else max(ey, min(h - ey, py))
    return card_to_item(px, py, surface)


def item_at(items, px, py, tolerance=8, surface=(CARD_WIDTH, CARD_HEIGHT)):
    """Índice del componente más reciente cuyo centro está cerca del punto, o -1."""
    for i in reversed(range(len(items))):
        cx, cy = item_to_card(items[i], surface)
        if abs(cx - px) <= tolerance and abs(cy - py) <= tolerance:
            return i
    return -1


def hit_box(item, px, py, label_width=None, margin=2 * GLYPH_SCALE,
            surface=(CARD_WIDTH, CARD_HEIGHT)):
    """Indica si el punto cae dentro del dibujo del componente (borrador)."""
    cx, cy = item_to_card(item, surface)
    w, h = extent(item[0], label_width)
    return abs(px - cx) <= w + margin and abs(py - cy) <= h + margin


def on_region_border(item, px, py, tolerance=3 * GLYPH_SCALE,
                     surface=(CARD_WIDTH, CARD_HEIGHT)):
    """Indica si el punto está sobre el borde punteado de una región."""
    if item[0] != "Región":
        return False
    cx, cy = item_to_card(item, surface)
    w, h = extent("Región")
    return abs(max(abs(px - cx) - w, abs(py - cy) - h)) <= tolerance


# --------------------------------------------------
# Migración y validación
# --------------------------------------------------

def migrate_legacy(spec):
    """Convierte un diseño de los esquemas 5 o 6 al esquema 7 sin desplazar puntos.

    Valida primero el formato antiguo (recuadro de figura 0–100) y devuelve un
    diseño nuevo; el original no se modifica.
    """
    if not isinstance(spec, dict):
        raise ValueError("Propiedades gráficas inválidas")
    items = spec.get("items")
    if items is None:
        return dict(spec)
    if not isinstance(items, list):
        raise ValueError("Componentes de locación inválidos")
    converted = []
    for item in items:
        if (not isinstance(item, list) or len(item) != 4 or item[0] not in TOOLS
                or any(type(n) is not int or not 0 <= n <= FIGURE_BOX for n in item[1:3])
                or not isinstance(item[3], str)):
            raise ValueError("Componente gráfico inválido")
        converted.append([item[0], *figure_to_item(item[1], item[2]), item[3]])
    return dict(spec, items=converted)


def validate(spec, location):
    if not isinstance(spec, dict) or spec.keys() - {"items", "width", "height", "angle", "color"}:
        raise ValueError("Propiedades gráficas inválidas")
    for key, lo, hi in (("width", 20, 100), ("height", 20, 100), ("angle", 0, 359)):
        value = spec.get(key, lo)
        if type(value) is not int or not lo <= value <= hi:
            raise ValueError("Dimensiones o giro inválidos")
    color = spec.get("color", "")
    if not isinstance(color, str) or color and not re.fullmatch("#[a-fA-F0-9]{6}", color):
        raise ValueError("Color inválido")
    items = spec.get("items", [])
    if not isinstance(items, list) or (items and not location):
        raise ValueError("Componentes de locación inválidos")
    for item in items:
        if (not isinstance(item, list) or len(item) != 4 or item[0] not in TOOLS
                or any(type(n) is not int or not 0 <= n <= NORMALIZED for n in item[1:3])
                or not isinstance(item[3], str) or len(item[3]) > LABEL_TEXT_LIMIT):
            raise ValueError("Componente gráfico inválido")

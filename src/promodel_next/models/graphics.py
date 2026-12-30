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

# Componentes con tamaño ajustable (esquema 8). Guardan además ancho y alto
# completos, normalizados sobre la tarjeta igual que la posición:
# [tipo, u, v, texto, ancho, alto]. Sin tamaño usan EXTENTS.
RESIZABLE = ("Región", "Correa / fila", "Medidor")
MIN_EXTENTS = {"Región": (6, 5), "Correa / fila": (8, 3), "Medidor": (3, 6)}
LABEL_MAX_WIDTH = 96
LABEL_TEXT_LIMIT = 40

# Zona de textos de la tarjeta (categoría, nombre y detalle): x0, y0, x1, y1.
TEXT_ZONE = (27, 11, 170, 80)

# Esquema 9: cada locación puede guardar su tamaño de tarjeta en su diseño,
# "tamano": [ancho, alto]. Sin él mide CARD_WIDTH × CARD_HEIGHT.
CARD_MIN = (CARD_WIDTH, CARD_HEIGHT)
CARD_MAX = (720, 360)
TEXT_MIN_WIDTH = 152

# Esquema 7: posición normalizada sobre toda la superficie de la locación.
# 0 es el borde izquierdo o superior y NORMALIZED el derecho o inferior. Al ser
# relativa, la posición se conserva si en el futuro cambia el tamaño de la tarjeta.
NORMALIZED = 10000


# --------------------------------------------------
# Tamaño de la tarjeta y recuadro de la figura
# --------------------------------------------------

def normal_place(index):
    """Lugar en el lienzo de la locación número index si nadie la ha movido. EXIT va después de la última."""
    return 250+(index % 3)*260, 100+(index//3)*160


def card_size(spec):
    """Tamaño (ancho, alto) de la tarjeta de una locación según su diseño."""
    size = (spec or {}).get("tamano")
    return (size[0], size[1]) if size else (CARD_WIDTH, CARD_HEIGHT)


def set_card_size(spec, width, height):
    """Fija el tamaño de la tarjeta dentro de los límites. Modifica spec y lo devuelve.

    El tamaño original no se guarda, para que los archivos queden igual que antes.
    """
    size = [max(CARD_MIN[0], min(CARD_MAX[0], round(width))),
            max(CARD_MIN[1], min(CARD_MAX[1], round(height)))]
    if tuple(size) == (CARD_WIDTH, CARD_HEIGHT):
        spec.pop("tamano", None)
    else:
        spec["tamano"] = size
    return spec


def resized_card(spec, width, height):
    """Nuevo diseño con la tarjeta de otro tamaño, sin modificar el original.

    Los componentes cuyo centro está sobre la figura la siguen: conservan su lugar
    relativo al recuadro de la figura, que crece con la altura, y los de tamaño
    propio crecen con ella. Los demás acompañan a los textos: conservan su
    distancia al borde izquierdo y se desplazan en vertical igual que los textos,
    que se centran; su tamaño no cambia. Todo queda dentro de la tarjeta.
    """
    old = card_size(spec)
    new = dict(spec, items=[list(i) for i in spec.get("items", [])])
    if "items" not in spec:
        new.pop("items")
    set_card_size(new, width, height)
    size = card_size(new)
    ox, oy, oside = figure_box(old)
    nx, ny, nside = figure_box(size)
    k = nside / oside
    dy = text_offset(size) - text_offset(old)
    for item in new.get("items", []):
        px, py = item_to_card(item, old)
        hw, hh = item_extent(item, surface=old)
        if ox <= px <= ox + oside and oy <= py <= oy + oside:
            px, py = nx + (px - ox) * k, ny + (py - oy) * k
            hw, hh = hw * k, hh * k
        else:
            py += dy
        if len(item) == 6:
            hw, hh = min(hw, size[0] / 2), min(hh, size[1] / 2)
            item[4:6] = [max(1, min(NORMALIZED, round(2 * hw * NORMALIZED / size[0]))),
                         max(1, min(NORMALIZED, round(2 * hh * NORMALIZED / size[1])))]
            px = max(hw, min(size[0] - hw, px))
            py = max(hh, min(size[1] - hh, py))
        item[1:3] = card_to_norm(px, py, size)
    return new


def figure_box(surface=(CARD_WIDTH, CARD_HEIGHT)):
    """Recuadro cuadrado de la figura: (x, y, lado). Crece con la altura de la tarjeta.

    En la tarjeta original coincide con FIGURE_ORIGIN y FIGURE_SCALE.
    """
    w, h = surface
    side = min(h - 2, w - TEXT_MIN_WIDTH)
    return w - side - 2, (h - side) / 2, side


def figure_scale(surface=(CARD_WIDTH, CARD_HEIGHT)):
    return figure_box(surface)[2] / FIGURE_BOX


def figure_center(surface=(CARD_WIDTH, CARD_HEIGHT)):
    x, y, side = figure_box(surface)
    return x + side / 2, y + side / 2


def text_offset(surface=(CARD_WIDTH, CARD_HEIGHT)):
    """Desplazamiento vertical que centra los textos en tarjetas más altas."""
    return (surface[1] - CARD_HEIGHT) / 2


def text_width(surface=(CARD_WIDTH, CARD_HEIGHT), has_figure=True):
    """Ancho disponible para el nombre: junto a la figura o en toda la tarjeta."""
    return figure_box(surface)[0] - 26 if has_figure else surface[0] - 104


# --------------------------------------------------
# Conversiones del recuadro de figura (esquemas 5 y 6)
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


def item_extent(item, label_width=None, surface=(CARD_WIDTH, CARD_HEIGHT)):
    """Semiextensión real de un componente guardado, con su tamaño si lo tiene."""
    if len(item) == 6:
        return (item[4] * surface[0] / NORMALIZED / 2,
                item[5] * surface[1] / NORMALIZED / 2)
    return extent(item[0], label_width)


def glyph_extent(item, surface=(CARD_WIDTH, CARD_HEIGHT)):
    """Semiextensión en unidades de dibujo, para dibujar un componente con tamaño."""
    w, h = item_extent(item, surface=surface)
    return w / GLYPH_SCALE, h / GLYPH_SCALE


def place(kind, px, py, label_width=None, surface=(CARD_WIDTH, CARD_HEIGHT), half=None):
    """Posición guardable para un componente colocado o arrastrado a (px, py).

    Se acepta cualquier punto de la tarjeta. El centro se ajusta lo justo para que
    el dibujo completo quede dentro de la superficie de la locación. half es la
    semiextensión real cuando el componente tiene tamaño propio.
    """
    w, h = surface
    ex, ey = half if half is not None else extent(kind, label_width)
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
    w, h = item_extent(item, label_width, surface)
    return abs(px - cx) <= w + margin and abs(py - cy) <= h + margin


def on_region_border(item, px, py, tolerance=3 * GLYPH_SCALE,
                     surface=(CARD_WIDTH, CARD_HEIGHT)):
    """Indica si el punto está sobre el borde punteado de una región."""
    if item[0] != "Región":
        return False
    cx, cy = item_to_card(item, surface)
    w, h = item_extent(item, surface=surface)
    return abs(max(abs(px - cx) - w, abs(py - cy) - h)) <= tolerance


def resize_handle(item, surface=(CARD_WIDTH, CARD_HEIGHT)):
    """Asa de tamaño (esquina inferior derecha) de un componente ajustable, o None."""
    if item[0] not in RESIZABLE:
        return None
    cx, cy = item_to_card(item, surface)
    w, h = item_extent(item, surface=surface)
    return cx + w, cy + h


def resize(item, px, py, surface=(CARD_WIDTH, CARD_HEIGHT)):
    """Cambia el tamaño arrastrando la esquina inferior derecha hasta (px, py).

    La esquina superior izquierda queda fija; el componente no sale de la tarjeta
    ni baja del tamaño mínimo de su tipo. Modifica item y lo devuelve.
    """
    if item[0] not in RESIZABLE:
        raise ValueError("Este componente no cambia de tamaño")
    sw, sh = surface
    cx, cy = item_to_card(item, surface)
    w, h = item_extent(item, surface=surface)
    left, top = cx - w, cy - h
    mw, mh = (m * GLYPH_SCALE * 2 for m in MIN_EXTENTS[item[0]])
    right = max(left + mw, min(sw, px))
    bottom = max(top + mh, min(sh, py))
    width, height = min(right - left, sw), min(bottom - top, sh)
    u, v = card_to_norm(left + width / 2, top + height / 2, surface)
    size = [max(1, min(NORMALIZED, round(width * NORMALIZED / sw))),
            max(1, min(NORMALIZED, round(height * NORMALIZED / sh)))]
    item[1:] = [u, v, item[3], *size]
    return item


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
    if not isinstance(spec, dict) or spec.keys() - {"items", "width", "height", "angle", "color", "tamano"}:
        raise ValueError("Propiedades gráficas inválidas")
    if "tamano" in spec:
        size = spec["tamano"]
        if (not location or not isinstance(size, list) or len(size) != 2
                or any(type(n) is not int for n in size)
                or not CARD_MIN[0] <= size[0] <= CARD_MAX[0]
                or not CARD_MIN[1] <= size[1] <= CARD_MAX[1]):
            raise ValueError("Tamaño de locación inválido")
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
        if (not isinstance(item, list) or len(item) not in (4, 6) or item[0] not in TOOLS
                or any(type(n) is not int or not 0 <= n <= NORMALIZED for n in item[1:3])
                or not isinstance(item[3], str) or len(item[3]) > LABEL_TEXT_LIMIT):
            raise ValueError("Componente gráfico inválido")
        if len(item) == 6 and (item[0] not in RESIZABLE or any(
                type(n) is not int or not 1 <= n <= NORMALIZED for n in item[4:6])):
            raise ValueError("Tamaño de componente inválido")

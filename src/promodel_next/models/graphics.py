import re

TOOLS = ("Punto de entidad", "Contador", "Medidor", "Correa / fila", "Etiqueta", "Estado", "Región")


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
                or any(type(n) is not int or not 0 <= n <= 100 for n in item[1:3])
                or not isinstance(item[3], str) or len(item[3]) > 40):
            raise ValueError("Componente gráfico inválido")

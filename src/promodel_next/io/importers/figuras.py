"""Figuras y posiciones de un .mod de ProModel llevadas al lienzo.

No se copia ningún dibujo de ProModel: cada número de su biblioteca estándar se cambia por la figura
propia más parecida.
"""
from ...models.graphics import card_size

BIBLIOTECA = "promod.glb"

# Número en la biblioteca estándar de ProModel 2016 (desde 1) y figura propia.
PARECIDAS = dict(enumerate((
    "coil", "gear", "box", "load", "pallet", "pipe", "worker", "worker", "worker", "worker", "worker", "trailer",
    "van", "forklift", "pallet_jack", "agv", "factory", "office", "warehouse", "cnc", "lathe", "lathe", "inspection",
    "drill", "press", "saw", "inspection", "station", "computer", "motor", "car", "drum", "drum", "supervisor",
    "crane", "robot"), 1))

SEPARACION = 64
ANCHO, ALTO = card_size(None)
CONTADOR = 140, 56  # Tamaño con que entra una variable.


def _chocan(a, b, dx=0, dy=0):
    return abs(a[0]-b[0]) < ANCHO+dx and abs(a[1]-b[1]) < ALTO+dy


def _escalar(puntos):
    """Función que conserva la distribución y la agranda lo justo para que quepan las tarjetas, o None."""
    escala = 1.0
    for i, a in enumerate(puntos):
        for b in puntos[:i]:
            opciones = [(tamano+SEPARACION)/d for d, tamano in ((abs(a[0]-b[0]), ANCHO), (abs(a[1]-b[1]), ALTO)) if d]
            if not opciones:
                return None
            escala = max(escala, min(opciones))
    if escala > 12:
        return None  # Casi encimadas en ProModel: se usa el acomodo normal.
    x0, y0 = min(p[0] for p in puntos), min(p[1] for p in puntos)
    return lambda x, y: [float(round((x-x0)*escala)), float(round((y-y0)*escala))]


def _lugar(cerca, ocupados):
    """Primer lugar libre alrededor de una tarjeta."""
    paso_x, paso_y = ANCHO+SEPARACION, ALTO+SEPARACION
    for n in range(1, 40):
        for dx, dy in ((-n, 0), (0, -n), (0, n), (n, 0)):
            lugar = [cerca[0]+dx*paso_x, cerca[1]+dy*paso_y]
            if not any(_chocan(lugar, o, 12, 12) for o in ocupados):
                return lugar
    return [cerca[0], cerca[1]-40*paso_y]


def _contadores(project, contadores, llevar, ocupados):
    """Las variables que ProModel muestra en su diseño, cerca de donde estaban y sin tapar nada."""
    puestos = []
    for i, (nombre, x, y) in enumerate(contadores):
        if nombre not in project.variables:
            continue
        x, y = llevar(x, y) if llevar else (i*(CONTADOR[0]+20.), -200.)
        while (any(x < ox+ANCHO+10 and ox < x+CONTADOR[0]+10 and y < oy+ALTO+10 and oy < y+CONTADOR[1]+10 for ox, oy in ocupados)
               or any(abs(x-ox) < CONTADOR[0]+10 and abs(y-oy) < CONTADOR[1]+10 for ox, oy in puestos)):
            y += 10
        puestos.append((x, y))
        project.decoraciones.append(dict(kind="Variable", text=nombre, x=round(x), y=round(y), w=CONTADOR[0], h=CONTADOR[1],
                                         color="#fbbf24", size=22, png=""))


def aplicar(project, data, contadores=()):
    """Completa figuras y posiciones de un proyecto recién leído. Devuelve cuántas figuras no se conocen."""
    estandar = data["biblioteca"].casefold() == BIBLIOTECA
    perdidas = 0
    for tabla in ("entidades", "locaciones"):
        for fila, original in zip(getattr(project, tabla), data[tabla]):
            numero = original["figura"]
            if estandar and numero in PARECIDAS:
                project.figuras[fila["id"]] = PARECIDAS[numero]
            elif numero:
                perdidas += 1
    puntos = [l["posicion"] for l in data["locaciones"]]
    conocidos = [p for p in puntos if p]
    llevar = _escalar(conocidos) if conocidos and 2*len(conocidos) >= len(puntos) else None
    ocupados = []
    if llevar:
        lugares = [llevar(*p) for p in conocidos]
        # Una locación sin dibujo reconocido queda junto a la anterior.
        propios = iter(lugares)
        completos = [next(propios) if p else None for p in puntos]
        ocupados = list(lugares)
        for i, lugar in enumerate(completos):
            if lugar is None:
                completos[i] = _lugar(completos[i-1] if i else lugares[0], ocupados)
                ocupados.append(completos[i])
        lugares = completos
        por_nombre = dict(zip((l["nombre"] for l in project.locaciones), lugares))
        ocupados = list(lugares)
        posiciones = project.posiciones_graficas
        for i, lugar in enumerate(lugares):
            posiciones[project.clave_grafica("location", i)] = lugar
        for i, a in enumerate(project.arribos):
            lugar = _lugar(por_nombre[a["locacion"]], ocupados)
            ocupados.append(lugar)
            posiciones[project.clave_grafica("arrival", i)] = lugar
        salidas = [f["locacion"] for f in project.procesos if f["destino"].upper() == "EXIT"]
        if salidas:
            posiciones["exit:0"] = _lugar(por_nombre[salidas[-1]], ocupados)
            ocupados.append(posiciones["exit:0"])
    _contadores(project, contadores, llevar, ocupados)
    return perdidas

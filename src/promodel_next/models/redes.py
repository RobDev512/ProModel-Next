"""Redes de caminos (esquema 13).

Una red es {"escala", "nodos", "tramos", "accesos"}:
- escala: distancia que representa un cuadro del lienzo.
- nodos: nombre a [x, y], en las coordenadas del lienzo.
- tramos: {"desde", "hasta", "distancia", "auto", "doble", "factor"}. auto indica que
  la distancia se mide del dibujo; factor multiplica la velocidad de la entidad.
- accesos: identidad de una locación a su nodo.
"""
import heapq
import math
import re

from .movimientos import cambiar, traslado

CUADRO = 24
CAMPOS_RED = {"escala", "nodos", "tramos", "accesos"}
CAMPOS_TRAMO = {"desde", "hasta", "distancia", "auto", "doble", "factor"}
MAX_NODOS, MAX_TRAMOS = 500, 1000
NOMBRE = r"[^\W\d]\w{0,63}"


def nueva():
    return {"escala": 1.0, "nodos": {}, "tramos": [], "accesos": {}}


def _positivo(valor, nombre, maximo=1e9):
    if type(valor) not in (int, float) or not math.isfinite(valor) or not 0 < valor <= maximo:
        raise ValueError(f"{nombre}: usa un número mayor que cero.")


def validar(redes, locaciones):
    if not isinstance(redes, dict) or len(redes) > 50:
        raise ValueError("Catálogo de redes inválido. Se admiten hasta 50.")
    vistos = set()
    for nombre, red in redes.items():
        if not isinstance(nombre, str) or not re.fullmatch(NOMBRE, nombre):
            raise ValueError("Nombra la red sin espacios, por ejemplo Pasillo_1.")
        if nombre.casefold() in vistos:
            raise ValueError(f"Red repetida: {nombre}")
        vistos.add(nombre.casefold())
        if not isinstance(red, dict) or set(red) != CAMPOS_RED:
            raise ValueError(f"Red {nombre}: estructura inválida.")
        _positivo(red["escala"], f"Red {nombre}, distancia por cuadro")
        nodos, tramos, accesos = red["nodos"], red["tramos"], red["accesos"]
        if not isinstance(nodos, dict) or len(nodos) > MAX_NODOS or any(
                not isinstance(n, str) or not re.fullmatch(NOMBRE, n) or not isinstance(p, list) or len(p) != 2
                or any(type(v) not in (int, float) or not -1e6 <= v <= 1e6 for v in p) for n, p in nodos.items()):
            raise ValueError(f"Red {nombre}: nodos inválidos.")
        if not isinstance(tramos, list) or len(tramos) > MAX_TRAMOS:
            raise ValueError(f"Red {nombre}: tramos inválidos.")
        pares = set()
        for t in tramos:
            if (not isinstance(t, dict) or set(t) != CAMPOS_TRAMO or type(t["auto"]) is not bool
                    or type(t["doble"]) is not bool or t["desde"] not in nodos or t["hasta"] not in nodos
                    or t["desde"] == t["hasta"]):
                raise ValueError(f"Red {nombre}: tramo inválido.")
            par = frozenset((t["desde"], t["hasta"]))
            if par in pares:
                raise ValueError(f"Red {nombre}: el tramo {t['desde']} – {t['hasta']} está repetido.")
            pares.add(par)
            _positivo(t["distancia"], f"Distancia de {t['desde']} – {t['hasta']}")
            _positivo(t["factor"], f"Velocidad de {t['desde']} – {t['hasta']}", 100)
        if not isinstance(accesos, dict) or not accesos.keys() <= locaciones or any(n not in nodos for n in accesos.values()):
            raise ValueError(f"Red {nombre}: acceso inválido.")


# ---------------------------------------------------------------- edición

def crear(proyecto, nombre, anterior=None):
    """Crea una red o cambia su nombre; actualiza los movimientos que la citan."""
    nombre = nombre.strip()
    if anterior is None:
        if nombre in proyecto.redes:
            raise ValueError(f"«{nombre}» ya existe.")
        redes = dict(proyecto.redes, **{nombre: nueva()})
    else:
        if nombre != anterior and nombre in proyecto.redes:
            raise ValueError(f"«{nombre}» ya existe.")
        redes = {nombre if k == anterior else k: v for k, v in proyecto.redes.items()}
    comprobar(proyecto, redes)
    if anterior and nombre != anterior:
        for fila in citas(proyecto, anterior):
            fila["movimiento"] = cambiar(fila["movimiento"], f"MOVE ON {nombre}")
        for movil in proyecto.moviles.values():
            if movil["red"] == anterior:
                movil["red"] = nombre
    proyecto.redes = redes


def comprobar(proyecto, redes):
    from .simbolos import validar as nombres
    validar(redes, {l["id"] for l in proyecto.locaciones})
    nombres(proyecto.variables, proyecto.atributos, proyecto.recursos, redes)


def red_citada(movimiento):
    """Nombre escrito en MOVE ON, o None si el movimiento es de otro tipo."""
    cita = re.fullmatch(rf"\s*MOVE\s+ON\s+({NOMBRE})\s*", traslado(movimiento), re.I)
    return cita[1] if cita else None


def citas(proyecto, nombre):
    return [f for f in proyecto.procesos if (red_citada(f["movimiento"]) or "").casefold() == nombre.casefold()]


def eliminar(proyecto, nombre):
    usos = citas(proyecto, nombre)
    if usos:
        raise ValueError(f"«{nombre}» se usa en el movimiento de {usos[0]['entidad']} de {usos[0]['locacion']} a "
                         f"{usos[0]['destino']}. Cámbialo primero en Procesos.")
    movil = next((n for n, m in proyecto.moviles.items() if m["red"] == nombre), None)
    if movil:
        raise ValueError(f"El recurso {movil} se mueve por «{nombre}». Cámbialo primero en Recursos.")
    proyecto.redes = {k: v for k, v in proyecto.redes.items() if k != nombre}


def nombre_nodo(red):
    n = 1
    while f"N{n}" in red["nodos"]:
        n += 1
    return f"N{n}"


def agregar_nodo(red, x, y, locacion=None):
    nombre = nombre_nodo(red)
    red["nodos"][nombre] = [round(float(x), 2), round(float(y), 2)]
    if locacion:
        red["accesos"][locacion] = nombre
    return nombre


def medir(red, tramo):
    """Distancia del dibujo según la escala, redondeada a centésimas."""
    (ax, ay), (bx, by) = red["nodos"][tramo["desde"]], red["nodos"][tramo["hasta"]]
    return max(.01, round(math.hypot(ax-bx, ay-by) / CUADRO * red["escala"], 2))


def remedir(red):
    for t in red["tramos"]:
        if t["auto"]:
            t["distancia"] = medir(red, t)


def unir(red, desde, hasta):
    """Agrega un tramo de doble sentido. Devuelve False si ya existía."""
    if desde == hasta or any({t["desde"], t["hasta"]} == {desde, hasta} for t in red["tramos"]):
        return False
    tramo = {"desde": desde, "hasta": hasta, "distancia": 1.0, "auto": True, "doble": True, "factor": 1.0}
    tramo["distancia"] = medir(red, tramo)
    red["tramos"].append(tramo)
    return True


def partir(red, indice, x, y):
    """Inserta un nodo en un tramo. Una distancia escrita a mano se reparte en proporción."""
    t = red["tramos"][indice]
    (ax, ay), (bx, by) = red["nodos"][t["desde"]], red["nodos"][t["hasta"]]
    largo = (bx-ax)**2 + (by-ay)**2
    k = min(.95, max(.05, ((x-ax)*(bx-ax) + (y-ay)*(by-ay)) / largo)) if largo else .5
    nombre = agregar_nodo(red, ax+(bx-ax)*k, ay+(by-ay)*k)
    otro = dict(t, desde=nombre, distancia=t["distancia"]*(1-k))
    t.update(hasta=nombre, distancia=t["distancia"]*k)
    red["tramos"].insert(indice+1, otro)
    remedir(red)
    return nombre


def quitar_nodo(red, nombre):
    del red["nodos"][nombre]
    red["tramos"] = [t for t in red["tramos"] if nombre not in (t["desde"], t["hasta"])]
    red["accesos"] = {l: n for l, n in red["accesos"].items() if n != nombre}


def quitar_locacion(proyecto, identidad):
    for red in proyecto.redes.values():
        red["accesos"].pop(identidad, None)


# ---------------------------------------------------------------- recorridos

def camino(red, inicio, fin):
    """Recorrido más rápido: lista de (índice de tramo, nodo de salida, nodo de llegada), o None."""
    vecinos = {n: [] for n in red["nodos"]}
    for i, t in enumerate(red["tramos"]):
        costo = t["distancia"] / t["factor"]
        vecinos[t["desde"]].append((costo, i, t["hasta"]))
        if t["doble"]:
            vecinos[t["hasta"]].append((costo, i, t["desde"]))
    mejor, previo = {inicio: 0.0}, {}
    cola, orden = [(0.0, 0, inicio)], 0
    while cola:
        costo, _, nodo = heapq.heappop(cola)
        if nodo == fin:
            pasos = []
            while nodo != inicio:
                i, antes = previo[nodo]
                pasos.append((i, antes, nodo))
                nodo = antes
            return pasos[::-1]
        if costo > mejor[nodo]:
            continue
        for extra, i, otro in vecinos[nodo]:
            total = costo + extra
            if total < mejor.get(otro, math.inf):
                mejor[otro] = total
                previo[otro] = i, nodo
                orden += 1
                heapq.heappush(cola, (total, orden, otro))
    return None


def recorrido(proyecto, fila):
    """Red y pasos con su duración en minutos para un proceso con MOVE ON; None con otro movimiento.

    Cada paso es (índice de tramo, nodo de salida, nodo de llegada, minutos).
    """
    citada = red_citada(fila["movimiento"])
    if citada is None:
        return None
    lugar = f"Movimiento de {fila['entidad']} de {fila['locacion']} a {fila['destino']}"
    nombre = next((n for n in proyecto.redes if n.casefold() == citada.casefold()), None)
    if nombre is None:
        raise ValueError(f"{lugar}: no existe la red «{citada}». Créala en Redes de caminos.")
    red = proyecto.redes[nombre]
    if fila["destino"].upper() == "EXIT":
        raise ValueError(f"{lugar}: EXIT no tiene acceso a una red. Usa MOVE FOR o una locación de salida.")
    ids = {l["nombre"]: l["id"] for l in proyecto.locaciones}
    puntas = []
    for locacion in (fila["locacion"], fila["destino"]):
        nodo = red["accesos"].get(ids.get(locacion))
        if nodo is None:
            raise ValueError(f"{lugar}: {locacion} no está conectada a la red {nombre}. Agrégale un acceso.")
        puntas.append(nodo)
    pasos = camino(red, *puntas)
    if pasos is None:
        raise ValueError(f"{lugar}: la red {nombre} no tiene un camino de {puntas[0]} a {puntas[1]}. Revisa tramos y sentidos.")
    salida = fila["salida"] or fila["entidad"]
    texto = next((e["velocidad"] for e in proyecto.entidades if e["nombre"] == salida), "").strip()
    if not re.fullmatch(r"\d+(?:\.\d+)?", texto) or not 0 < float(texto) < math.inf:
        raise ValueError(f"{lugar}: {salida} necesita una velocidad mayor que cero en Entidades ({proyecto.unidades_distancia.lower()} por minuto).")
    velocidad = float(texto)
    return nombre, [(i, a, b, red["tramos"][i]["distancia"] / (velocidad * red["tramos"][i]["factor"])) for i, a, b in pasos]

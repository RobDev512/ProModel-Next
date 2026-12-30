"""Instrucciones que juntan, separan, crean o piden piezas, y las comprobaciones que necesitan.

    GROUP 4 AS Caja     UNGROUP     COMBINE 2 AS Mesa     SPLIT 3 AS Tabla     CREATE 1 AS Nota     RENAME AS Lista
    JOIN 4 Rueda        LOAD 6      UNLOAD                 SEND 1 Pieza TO Anden                     ORDER 1 Pieza TO Almacen

Con un nombre nuevo, la pieza empieza el proceso de ese nombre en la misma locación. Sin él, sigue con la
instrucción siguiente. La corrida está en simulador.py.
"""
import re

from .expresiones import ErrorExpresion, Lector

# Reglas que dejan a la pieza esperando hasta que otra la pida con JOIN, LOAD o SEND.
PEDIDAS = ("JOIN", "LOAD", "SEND")
# Instrucciones después de las cuales la pieza puede dejar de ser la misma.
TRANSFORMAN = ("GROUP", "COMBINE", "SPLIT", "RENAME", "UNGROUP")
MAX_PIEZAS = 100_000


def cantidad(texto, base, simbolos, unidad, orden):
    """Número de piezas: un entero o una expresión que se calcula al ejecutar."""
    texto = texto.strip()
    if re.fullmatch(r"\d{1,6}", texto):
        if int(texto) < 1:
            raise ValueError(f"{orden} necesita un número de piezas mayor que cero.")
        return int(texto)
    return Lector(texto, simbolos, unidad, base).leer()


def _entidad(texto, simbolos):
    nombre = simbolos.entidades.get(texto.strip().strip('"').strip().casefold())
    if nombre is None:
        raise ErrorExpresion(f"No existe la entidad «{texto.strip()}». Créala en Entidades.")
    return nombre


def _cuantas_de(texto, base, simbolos, unidad, orden):
    """`2 Rueda`, `Rueda` o `Piezas + 1 Rueda`: cantidad y entidad."""
    texto = texto.strip()
    for corte in (0, *(m.end() for m in re.finditer(r"\s+", texto))):
        if texto[corte:].strip('"').strip().casefold() in simbolos.entidades:
            return cantidad(texto[:corte] or "1", base, simbolos, unidad, orden), _entidad(texto[corte:], simbolos)
    raise ErrorExpresion(f"{orden} necesita una entidad existente, por ejemplo {orden} 2 {next(iter(simbolos.entidades.values()), 'Pieza')}.")


def transformacion(linea, base, simbolos, unidad):
    """Instrucciones que juntan, separan, crean o cambian piezas. Devuelve None si es otra cosa."""
    m = re.match(r"(GROUP|UNGROUP|COMBINE|SPLIT|CREATE|RENAME|JOIN|LOAD|UNLOAD|SEND|ORDER)(?!\w)\s*(.*)", linea, re.I | re.S)
    if not m:
        return None
    orden, resto = m[1].upper(), m[2].strip()
    if orden in ("GROUP", "COMBINE", "SPLIT", "CREATE"):
        partido = re.fullmatch(r"(.*?)(?:\s+AS\s+(.+))?", resto, re.I | re.S)
        if re.search(r"(?<!\w)AS$", resto, re.I):
            raise ErrorExpresion(f"{orden}: falta la entidad después de AS.")
        if not partido[1]:
            raise ErrorExpresion(f"{orden} necesita un número de piezas, por ejemplo {orden} 4 AS Caja.")
        return orden, cantidad(partido[1], base, simbolos, unidad, orden), _entidad(partido[2], simbolos) if partido[2] else None
    if orden == "UNGROUP":
        if resto.upper() not in ("", "LIFO"):
            raise ErrorExpresion("Escribe UNGROUP, o UNGROUP LIFO para empezar por la última pieza.")
        return orden, None, int(bool(resto))
    if orden == "RENAME":
        nombre = re.sub(r"^AS\s+", "", resto, flags=re.I)
        if not nombre:
            raise ErrorExpresion("RENAME necesita el nombre nuevo, por ejemplo RENAME AS Terminada.")
        return orden, None, _entidad(nombre, simbolos)
    if orden == "JOIN":
        return orden, *_cuantas_de(resto, base, simbolos, unidad, orden)
    if orden in ("LOAD", "UNLOAD"):
        fijo = re.fullmatch(r"(.*?)\s+(?:PERMANENT|PERM)", resto, re.I | re.S) if orden == "LOAD" else None
        texto = fijo[1] if fijo else resto
        if not texto and orden == "LOAD":
            raise ErrorExpresion("LOAD necesita un número de piezas, por ejemplo LOAD 6.")
        return orden, cantidad(texto, base, simbolos, unidad, orden) if texto else None, int(bool(fijo))
    partido = re.fullmatch(r"(.+?)(?:\s+TO\s+(.+))?", resto, re.I | re.S)
    if not partido:
        raise ErrorExpresion(f"{orden} necesita cantidad, entidad y destino, por ejemplo {orden} 1 Pieza TO Almacen.")
    lugar = None
    if partido[2]:
        lugar = simbolos.locaciones.get(partido[2].strip().strip('"').strip().casefold())
        if lugar is None:
            raise ErrorExpresion(f"No existe la locación «{partido[2].strip()}».")
    elif orden == "SEND":
        raise ErrorExpresion("SEND necesita el destino, por ejemplo SEND 1 Pieza TO Almacen.")
    return orden, _cuantas_de(partido[1], base, simbolos, unidad, orden), lugar


def cambios(rutas, inicio):
    """Procesos que continúan en la misma locación después de juntar, separar o cambiar una pieza.

    Sigue también qué entidades puede llevar dentro cada grupo o carga, para saber quién sale de él.
    Devuelve dos diccionarios por proceso: los que relevan a la pieza y los que solo aparecen con ella.
    """
    dentro = {k: set() for k in inicio}  # proceso: entidades que puede contener la pieza
    llevan = {}  # entidad guardada: entidades que a su vez puede contener
    relevos, nuevos = {}, {}
    pendiente = True

    def anotar(tabla, clave, contenido):
        nonlocal pendiente
        if clave not in tabla:
            tabla[clave], pendiente = set(), True
        if not tabla[clave].issuperset(contenido):
            tabla[clave].update(contenido)
            pendiente = True

    while pendiente:
        pendiente = False
        for nodo in list(dentro):
            entidad, lugar = nodo
            propio = set(dentro[nodo])
            relevan, aparecen = relevos.setdefault(nodo, set()), nuevos.setdefault(nodo, set())
            for ruta in rutas.get(nodo, ()):
                if ruta[6][0] in ("JOIN", "LOAD"):
                    anotar(llevan, ruta[0], propio)
                elif ruta[1] not in ("EXIT", ""):
                    anotar(dentro, ruta[:2], propio)
            for cmd, valor, n in rutas[nodo][0][5] if nodo in rutas else ():
                otro = n if cmd in ("GROUP", "COMBINE", "SPLIT", "RENAME", "CREATE") and n != entidad else None
                if cmd == "GROUP":
                    anotar(llevan, entidad, propio)
                    anotar(dentro, (otro or entidad, lugar), {entidad})
                elif cmd == "LOAD" and not n:
                    anotar(dentro, nodo, {r[0] for g in rutas.values() for r in g if r[6][0] == "LOAD" and r[1] == lugar})
                elif cmd in ("UNGROUP", "UNLOAD"):
                    for otra in propio:
                        anotar(dentro, (otra, lugar), llevan.get(otra, ()))
                        (relevan if cmd == "UNGROUP" else aparecen).add((otra, lugar))
                elif cmd in ("SEND", "ORDER"):
                    anotar(dentro, (valor[1], n or lugar), ())
                    aparecen.add((valor[1], n or lugar))
                elif otro:
                    anotar(dentro, (otro, lugar), () if cmd == "CREATE" else propio)
                if otro:
                    (aparecen if cmd == "CREATE" else relevan).add((otro, lugar))
    return tuple({k: v-{k} for k, v in tabla.items()} for tabla in (relevos, nuevos))


def comprobar_pedidas(rutas):
    """Cada JOIN, LOAD o SEND necesita una ruta con su regla, y cada regla alguien que pida."""
    piden, esperan = set(), {}
    for (entidad, lugar), grupo in rutas.items():
        for cmd, valor, n in grupo[0][5]:
            if cmd == "JOIN":
                piden.add((cmd, lugar, n))
            elif cmd == "LOAD":
                piden.add((cmd, lugar, None))
            elif cmd == "SEND":
                piden.add((cmd, n, valor[1]))
        for r in grupo:
            if r[6][0] in PEDIDAS:
                esperan[r[6][0], r[1], None if r[6][0] == "LOAD" else r[0]] = entidad, lugar
    for tipo, lugar, entidad in piden-esperan.keys():
        raise ValueError(f"{tipo}{' '+entidad if entidad else ''} en {lugar}: ninguna ruta lleva "
                         f"{entidad or 'piezas'} a {lugar} con la regla {tipo}. Agrégala en Procesos.")
    for clave in esperan.keys()-piden:
        entidad, origen = esperan[clave]
        lugar = f"desde alguna operación con SEND 1 {clave[2]} TO {clave[1]}" if clave[0] == "SEND" else f"en la operación de {clave[1]}"
        raise ValueError(f"{entidad} en {origen}: con la regla {clave[0]} espera a que la pidan {lugar}, y nadie la pide.")

"""Lector del texto que ProModel escribe con Archivo › Imprimir Texto › A un archivo de Texto.

Cada sección es una tabla de ancho fijo: la línea de guiones marca sus columnas. Este módulo solo
separa celdas; `tablas.py` les da significado.
"""
import re
from pathlib import Path

SECCIONES = {
    "Locaciones": "locaciones", "Entidades": "entidades", "Redes de Ruta": "redes", "Interfaces": "interfaces",
    "Recursos": "recursos", "Procesamiento": "procesos", "Arribos": "arribos", "Atributos": "atributos",
    "Variables (global)": "variables", "Tiempos Muertos por Reloj Locaciones": "paros_locaciones",
    "Tiempos Muertos por Reloj Recursos": "paros_recursos", "Asignaciones de Turno": "turnos",
    # Mapeo repite los caminos de la red y Archivos Externos, los nombres citados en otras tablas.
    "Mapeo": None, "Archivos Externos": None,
    "Macros": "macros", "Subrutinas": "subrutinas", "Arreglos": "arreglos", "Distribución de Usuario": "distribuciones",
    "Ciclos de Arribo": "ciclos", "Tablas de Funciones": "funciones",
    "Tiempos Muertos por Uso Locaciones": "paros_uso_locaciones", "Tiempos Muertos por Uso Recursos": "paros_uso_recursos",
}


def leer(path):
    crudo = Path(path).read_bytes()
    try:
        return crudo.decode("utf-8-sig")
    except UnicodeDecodeError:
        return crudo.decode("cp1252")


def secciones(texto):
    """Título de cada tabla y sus líneas."""
    lineas, halladas, actual = texto.replace("\t", " ").splitlines(), {}, None
    borde = re.compile(r"\s*\*{20,}\s*")
    i = 0
    while i < len(lineas):
        titulo = re.fullmatch(r"\s*\*\s+(\S.*?)\s+\*\s*", lineas[i+1]) if i+2 < len(lineas) else None
        if titulo and borde.fullmatch(lineas[i]) and borde.fullmatch(lineas[i+2]):
            actual = halladas.setdefault(titulo[1], [])
            i += 3
            continue
        if actual is not None:
            actual.append(lineas[i])
        i += 1
    return halladas


def columnas(lineas):
    """Inicio de cada columna y las filas que siguen a la línea de guiones."""
    for i, linea in enumerate(lineas):
        if re.fullmatch(r"\s*-+(\s+-+)*\s*", linea):
            return [m.start() for m in re.finditer(r"-+", linea)], [l.rstrip() for l in lineas[i+1:]]
    return [], []


def celdas(linea, inicios):
    return [linea[a:b].strip() for a, b in zip(inicios, [*inicios[1:], None])]


def filas(lineas):
    """Filas de una tabla. Una fila que empieza sin su primera columna continúa la anterior."""
    inicios, cuerpo = columnas(lineas)
    resultado = []
    for linea in cuerpo:
        if not linea.strip():
            continue
        partes = celdas(linea, inicios)
        if partes[0] or not resultado:
            resultado.append([[p] for p in partes])
        else:
            for celda, parte in zip(resultado[-1], partes):
                celda.append(parte)
    return resultado


def dimensiones(texto):
    """[3, 5] de 3,5."""
    return [int(n) for n in re.findall(r"\d+", texto)]


def una(celda):
    """Texto de una celda que ocupa un solo renglón."""
    return next((p for p in celda if p), "")


def varias(celda):
    return "\n".join(p for p in celda if p)


def procesos(lineas, entidades, locaciones):
    """Procesos con todas sus rutas. Una operación larga invade las columnas de la derecha."""
    inicios, cuerpo = columnas(lineas)
    if len(inicios) != 8:
        raise ValueError("No se reconoció la tabla de procesamiento.")
    _, _, op, blk, sal, des, reg, mov = inicios
    tipos, destinos = {*entidades, "ALL"}, {*locaciones, "EXIT"}
    resultado = []
    for linea in cuerpo:
        if not linea.strip():
            continue
        salida, destino = linea[sal:des].strip(), re.sub(r",\s*\d+$", "", linea[des:reg].strip())  # Loc4,1 lleva su prioridad.
        ruta = (salida in tipos or not salida) and destino in destinos and linea[sal-1:sal].strip() == ""
        antes = linea[:blk if ruta else len(linea)]
        if linea[:op].strip():
            entidad, locacion = linea[:inicios[1]].strip(), linea[inicios[1]:op].strip()
            if entidad not in tipos or locacion not in locaciones:
                raise ValueError(f"No se reconoció el proceso «{linea.strip()}».")
            resultado.append(dict(entidad=entidad, locacion=locacion, operacion=[], rutas=[]))
        if not resultado:
            raise ValueError("La tabla de procesamiento empieza con una fila incompleta.")
        fila = resultado[-1]
        if not ruta and fila["rutas"] and not linea[:mov].strip():
            fila["rutas"][-1]["movimiento"].append(linea[mov:].strip())
            continue
        if antes[op:].strip():
            fila["operacion"].append(antes[op:].rstrip())
        if ruta:
            bloque = linea[blk:sal].strip() or (fila["rutas"][-1]["bloque"] if fila["rutas"] else "1")
            fila["rutas"].append(dict(bloque=bloque, salida=salida, destino=destino, regla=linea[reg:mov].strip(),
                                      movimiento=[linea[mov:].strip()] if linea[mov:].strip() else []))
    transforma = re.compile(r"(?i)(?<!\w)(?:GROUP|UNGROUP|COMBINE|SPLIT|RENAME)(?!\w)")
    for fila in resultado:
        if not fila["rutas"] and not transforma.search("\n".join(fila["operacion"])):
            raise ValueError(f"{fila['entidad']} en {fila['locacion']} no tiene ruta.")
        margen = min((len(l)-len(l.lstrip()) for l in fila["operacion"]), default=0)
        fila["operacion"] = "\n".join(l[margen:] for l in fila["operacion"])
    return resultado


def analizar(path):
    """Tablas del archivo por nombre, unidades y secciones que esta app no conoce."""
    texto = leer(path)
    datos = {clave: "" for clave in ("tiempo", "distancia")}
    for clave, nombre in (("tiempo", "Tiempo"), ("distancia", "Distancia")):
        dato = re.search(rf"^\s*Unidades de {nombre}:\s*(\S+)", texto, re.M)
        if dato:
            datos[clave] = dato[1]
    for clave, nombre in (("inicial", "Inicialización"), ("final", "Terminación")):
        logica = re.search(rf"^ *Lógica de {nombre}:([^\n]*(?:\n(?![ \t]*\*)(?! *[\w ]+:(?: |$))[^\n]*)*)", texto.replace("\r", ""), re.M)
        datos[clave] = "\n".join(l.strip() for l in logica[1].splitlines() if l.strip()) if logica else ""
    halladas = secciones(texto)
    for nombre in ("Locaciones", "Entidades", "Procesamiento", "Arribos"):
        if nombre not in halladas:
            raise ValueError(f"Falta la tabla {nombre}. Expórtalo en ProModel con Archivo › Imprimir Texto › A un archivo de Texto.")
    tablas = {destino: filas(halladas[nombre]) if destino != "procesos" else []
              for nombre, destino in SECCIONES.items() if destino and nombre in halladas}
    tablas["procesos"] = procesos(halladas["Procesamiento"], {una(f[0]) for f in tablas["entidades"]},
                                  {una(f[0]) for f in tablas["locaciones"]})
    return dict(datos, tablas=tablas, sin_leer=[n for n in halladas if n not in SECCIONES])

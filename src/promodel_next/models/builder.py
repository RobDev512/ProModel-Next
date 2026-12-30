"""Edición de catálogos y referencias directas del esquema 3."""
import re
from uuid import uuid4
from .project import CAMPOS_TABLAS
from .redes import quitar_locacion
from .simbolos import cita_entidad, renombrar_entidad, renombrar_locacion
from .escenarios import limpiar

REFERENCIAS = {
    "locaciones": ("locacion", "destino"),
    "entidades": ("entidad", "salida"),
}


def referencias(project, tabla, nombre):
    for row in project.arribos + project.procesos:
        for field in REFERENCIAS[tabla]:
            if field in row and row[field].strip().casefold() == nombre.casefold():
                yield row, field


def editar(project, tabla, indice, nombre, capacidad="1", **campos):
    rows = getattr(project, tabla)
    nombre = nombre.strip()
    if not nombre or nombre.casefold() == "exit":
        raise ValueError("Escribe un nombre válido. EXIT se reserva para la salida.")
    if any(i != indice and row["nombre"].strip().casefold() == nombre.casefold()
           for i, row in enumerate(rows)):
        raise ValueError("Ya existe ese nombre en el catálogo.")
    row = dict.fromkeys(CAMPOS_TABLAS[tabla], "") if indice is None else rows[indice].copy()
    if tabla == "locaciones":
        capacidad = capacidad.strip().upper()
        if capacidad != row["capacidad"] and not re.fullmatch(r"INF|[1-9][0-9]*", capacidad):
            raise ValueError("Usa una capacidad entera positiva o INF.")
        row["capacidad"] = capacidad
        if indice is None:
            row["unidades"] = "1"
    if "id" in campos or campos.keys() - row.keys() or any(not isinstance(v, str) for v in campos.values()):
        raise ValueError("Campos de catálogo inválidos.")
    if "unidades" in campos and campos["unidades"] != row["unidades"]:
        campos["unidades"] = campos["unidades"].strip()
        if not re.fullmatch(r"[1-9][0-9]*", campos["unidades"]):
            raise ValueError("Las unidades deben ser un entero positivo.")
    # Validar únicamente valores nuevos o modificados. Así se pueden corregir
    # registros antiguos campo a campo sin reescribir expresiones importadas.
    for key in ("velocidad", "costos"):
        if key not in campos or campos[key] == row[key]:
            continue
        value = campos[key].strip()
        if value:
            if not re.fullmatch(r"[0-9]+(?:[.,][0-9]+)?", value):
                raise ValueError(f"{key.capitalize()}: usa un número sin signo ni separadores de miles, o deja el campo vacío.")
            if key == "velocidad" and not re.search("[1-9]", value):
                raise ValueError("La velocidad debe ser mayor que cero o quedar vacía.")
        campos[key] = value.replace(",", ".")
    row.update(campos)
    anterior = row["nombre"]
    row["nombre"] = nombre
    if indice is None:
        row["id"] = uuid4().hex
        rows.append(row)
    elif row == rows[indice]:
        return False
    else:
        if anterior != nombre:
            for registro, campo in referencias(project, tabla, anterior):
                registro[campo] = nombre
            if tabla == "locaciones":
                renombrar_locacion(project, anterior, nombre)
            else:
                renombrar_entidad(project, anterior, nombre)
        rows[indice] = row
    return True


def eliminar(project, tabla, indice):
    rows = getattr(project, tabla)
    if any(referencias(project, tabla, rows[indice]["nombre"])):
        raise ValueError("Este elemento está en uso en arribos o procesos.")
    if tabla == "entidades" and (citas := cita_entidad(project, rows[indice]["nombre"])):
        raise ValueError(f"Este elemento se usa en la lógica de: {'; '.join(citas[:3])}.")
    if tabla == "locaciones":
        quitar_locacion(project, rows[indice]["id"])
        project.disponibilidad["locaciones"].pop(rows[indice]["id"], None)
        project.transportadores.pop(rows[indice]["id"], None)
        project.posiciones_graficas.pop(project.clave_grafica("location", indice), None)
    project.medidas.pop(rows[indice]["id"], None)
    project.graficos.pop(rows[indice]["id"], None)
    project.figuras.pop(rows[indice]["id"], None)
    del rows[indice]
    limpiar(project)


# ==================================================
# ARRIBOS Y PROCESOS (VB19)
# ==================================================

REGLA_PREDETERMINADA = "FIRST 1"


def nombre_en(project, tabla, nombre, campo):
    """Nombre canónico de un registro existente, sin distinguir mayúsculas."""
    nombre = (nombre or "").strip()
    for row in getattr(project, tabla):
        if row["nombre"].strip().casefold() == nombre.casefold():
            return row["nombre"]
    raise ValueError(f"{campo}: elige un registro existente.")


def _parentesis(texto, campo):
    nivel = 0
    for caracter in texto:
        nivel += {"(": 1, ")": -1}.get(caracter, 0)
        if nivel < 0:
            break
    if nivel:
        raise ValueError(f"{campo}: revisa los paréntesis.")
    return texto


def _guardar(project, tabla, indice, row):
    rows = getattr(project, tabla)
    if indice is None:
        row["id"] = uuid4().hex
        rows.append(row)
        return True
    row["id"] = rows[indice]["id"]
    if row == rows[indice]:
        return False
    rows[indice] = row
    return True


def _limpiar_exit(project):
    """La posición de EXIT solo existe mientras alguna ruta termina en EXIT."""
    if not any(p["destino"].strip().upper() == "EXIT" for p in project.procesos):
        project.posiciones_graficas.pop("exit:0", None)


def editar_arribo(project, indice, entidad, locacion, cantidad="1", primera_vez="0",
                  ocurrencias="INF", frecuencia="", logica=""):
    """Crea (indice None) o modifica un arribo. Devuelve True si hubo cambios."""
    cantidad = str(cantidad).strip()
    if not re.fullmatch(r"[1-9][0-9]*", cantidad) and not re.search(r"[^\W\d]", cantidad):
        raise ValueError("Cantidad por arribo: usa un entero positivo, o una expresión como U(2, 5).")
    primera_vez = str(primera_vez).strip() or "0"
    if not re.fullmatch(r"[0-9]+(?:[.,][0-9]+)?", primera_vez):
        raise ValueError("Primera vez: usa un número mayor o igual que cero.")
    ocurrencias = str(ocurrencias).strip().upper() or "INF"
    if not re.fullmatch(r"INF|[1-9][0-9]*", ocurrencias):
        raise ValueError("Ocurrencias: usa INF o un entero positivo.")
    frecuencia = str(frecuencia).strip()
    if not frecuencia:
        raise ValueError("Frecuencia: escribe el tiempo entre arribos, por ejemplo e(5)min.")
    row = {
        "entidad": nombre_en(project, "entidades", entidad, "Entidad"),
        "locacion": nombre_en(project, "locaciones", locacion, "Locación"),
        "cantidad": _parentesis(cantidad, "Cantidad por arribo"),
        "primera_vez": primera_vez.replace(",", "."),
        "ocurrencias": ocurrencias,
        "frecuencia": _parentesis(frecuencia, "Frecuencia"),
        "logica": _parentesis(str(logica).strip(), "Lógica"),
    }
    return _guardar(project, "arribos", indice, row)


def eliminar_arribo(project, indice):
    row = project.arribos[indice]
    project.posiciones_graficas.pop(f"arrival:{row['id']}", None)
    del project.arribos[indice]
    limpiar(project)


def editar_proceso(project, indice, entidad, locacion, destino, operacion="",
                   regla=REGLA_PREDETERMINADA, salida=None, movimiento="", bloque="1"):
    """Crea (indice None) o modifica una ruta de proceso. Devuelve True si hubo cambios.

    destino es una locación, EXIT o vacío si la operación la transforma (GROUP ... AS, SPLIT ... AS). salida es la entidad que sale; por omisión,
    la misma que entra.
    """
    entidad = nombre_en(project, "entidades", entidad, "Entidad")
    destino = (destino or "").strip()
    if not destino:
        regla, salida, movimiento = REGLA_PREDETERMINADA, entidad, ""  # Sin salida: la pieza cambia de nombre o se une a otra.
    elif destino.upper() == "EXIT":
        destino = "EXIT"
    else:
        destino = nombre_en(project, "locaciones", destino, "Destino")
    bloque = str(bloque).strip() or "1"
    if not re.fullmatch(r"[1-9][0-9]*", bloque):
        raise ValueError("Bloque: usa un entero positivo.")
    row = {
        "entidad": entidad,
        "locacion": nombre_en(project, "locaciones", locacion, "Locación"),
        "operacion": _parentesis(str(operacion).strip(), "Operación"),
        "bloque": bloque,
        "salida": nombre_en(project, "entidades", salida, "Salida") if salida else entidad,
        "destino": destino,
        "regla": str(regla).strip() or REGLA_PREDETERMINADA,
        "movimiento": _parentesis(str(movimiento).strip(), "Movimiento"),
    }
    changed = _guardar(project, "procesos", indice, row)
    _limpiar_exit(project)
    return changed


def eliminar_proceso(project, indice):
    del project.procesos[indice]
    limpiar(project)
    _limpiar_exit(project)


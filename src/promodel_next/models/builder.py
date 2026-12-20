"""Edición de catálogos y referencias directas del esquema 2."""
import re
from .project import CAMPOS_TABLAS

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
    if campos.keys() - row.keys() or any(not isinstance(v, str) for v in campos.values()):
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
        rows.append(row)
    elif row == rows[indice]:
        return False
    else:
        if anterior != nombre:
            for registro, campo in referencias(project, tabla, anterior):
                registro[campo] = nombre
        rows[indice] = row
    return True


def eliminar(project, tabla, indice):
    rows = getattr(project, tabla)
    if any(referencias(project, tabla, rows[indice]["nombre"])):
        raise ValueError("Este elemento está en uso en arribos o procesos.")
    del rows[indice]
    if tabla == "locaciones":
        posiciones = {}
        for key, pos in project.posiciones_graficas.items():
            if key.startswith("location:"):
                i = int(key.split(":")[1])
                if i == indice:
                    continue
                key = f"location:{i - int(i > indice)}"
            posiciones[key] = pos
        project.posiciones_graficas = posiciones

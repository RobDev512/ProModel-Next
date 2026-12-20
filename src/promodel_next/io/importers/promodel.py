from pathlib import Path

from ...models.project import Project, CAMPOS_TABLAS

from .mod_parser import parse as parse_mod
from .txt_parser import import_model as parse_txt


class ImportErrorProModel(ValueError):
    pass


CAMPOS_MOD = {
    "entidades": (
        "nombre",
        "velocidad",
    ),
    "locaciones": (
        "nombre",
        "capacidad",
    ),
    "arribos": (
        "entidad",
        "locacion",
        "cantidad",
        "primera_vez",
        "ocurrencias",
        "frecuencia",
    ),
    "procesos": (
        "entidad",
        "locacion",
        "operacion",
        "salida",
        "destino",
        "movimiento",
    ),
}


def convertir_tablas(data, binario=False):

    tablas = {}

    for nombre, campos in CAMPOS_TABLAS.items():

        registros = data[nombre]

        requeridos = (
            CAMPOS_MOD[nombre] if binario else campos
        )

        if not isinstance(registros, list):
            raise ImportErrorProModel(
                f"Tabla invalida: {nombre}"
            )

        tablas[nombre] = []

        for registro in registros:

            if not isinstance(registro, dict):
                raise ImportErrorProModel(
                    f"Registro invalido en {nombre}"
                )

            for campo in requeridos:
                if campo not in registro:
                    raise ImportErrorProModel(
                        f"Campo faltante: {nombre}.{campo}"
                    )

            nuevo = {
                campo: registro.get(campo, "")
                for campo in campos
            }

            tablas[nombre].append(nuevo)

    return tablas


def importar_mod(path):

    path = Path(path)

    if path.suffix.lower() != ".mod":
        raise ImportErrorProModel(
            "Se esperaba un archivo MOD"
        )

    try:

        data = parse_mod(path.read_bytes())

        duracion_texto = data["duracion_texto"].strip()
        partes = duracion_texto.split(maxsplit=1)

        duracion = partes[0] if partes else None

        unidad_duracion = (
            partes[1] if len(partes) > 1 else ""
        )

        project = Project(
            nombre=path.stem,

            descripcion=(
                "Modelo importado parcialmente desde "
                "ProModel. Existen propiedades binarias "
                "todavia no interpretadas."
            ),

            unidades_tiempo="",
            unidades_distancia="",

            duracion=duracion,
            unidad_duracion=unidad_duracion,

            origen="promodel-mod",
            archivo_origen=path.name,
            importacion_parcial=True,

            **convertir_tablas(data, binario=True),
        )

        project.asignar_ids()
        project.validar_estructura()

        return project

    except (
        OSError,
        ValueError,
        KeyError,
        TypeError,
        IndexError,
    ) as exc:

        raise ImportErrorProModel(
            f"No se pudo importar {path.name}: {exc}"
        ) from exc


def importar_txt(path):

    path = Path(path)

    if path.suffix.lower() != ".txt":
        raise ImportErrorProModel(
            "Se esperaba un archivo TXT"
        )

    try:

        data = parse_txt(path)

        project = Project(
            nombre=path.stem,

            descripcion=(
                "Modelo importado desde una exportacion "
                "de texto de ProModel. La configuracion "
                "completa y el diseno grafico no estan "
                "incluidos en la exportacion."
            ),

            unidades_tiempo=data["unidades_tiempo"],
            unidades_distancia=data["unidades_distancia"],

            origen="promodel-txt",
            archivo_origen=path.name,
            importacion_parcial=True,

            **convertir_tablas(data),
        )

        project.asignar_ids()
        project.validar_estructura()

        return project

    except (
        OSError,
        ValueError,
        KeyError,
        TypeError,
        IndexError,
        StopIteration,
    ) as exc:

        raise ImportErrorProModel(
            f"No se pudo importar {path.name}: {exc}"
        ) from exc


def importar_promodel(path):

    path = Path(path)
    extension = path.suffix.lower()

    if extension == ".mod":
        return importar_mod(path)

    if extension == ".txt":
        return importar_txt(path)

    raise ImportErrorProModel(
        f"Formato no compatible: {extension}"
    )

from dataclasses import dataclass, field, asdict, fields


FORMAT_NAME = "promodel-next"
SCHEMA_VERSION = 2


CAMPOS_TABLAS = {
    "entidades": (
        "nombre", "velocidad", "estadisticas", "costos"
    ),
    "locaciones": (
        "nombre", "capacidad", "unidades",
        "estadisticas", "reglas", "costos"
    ),
    "arribos": (
        "entidad", "locacion", "cantidad", "primera_vez",
        "ocurrencias", "frecuencia", "logica"
    ),
    "procesos": (
        "entidad", "locacion", "operacion", "bloque",
        "salida", "destino", "regla", "movimiento"
    ),
}


@dataclass
class Project:

    nombre: str = "Modelo sin titulo"
    descripcion: str = ""

    unidades_tiempo: str = "Minutos"
    unidades_distancia: str = "Pies"

    duracion: str | None = None
    unidad_duracion: str = ""

    entidades: list[dict[str, str]] = field(default_factory=list)
    locaciones: list[dict[str, str]] = field(default_factory=list)
    arribos: list[dict[str, str]] = field(default_factory=list)
    procesos: list[dict[str, str]] = field(default_factory=list)

    origen: str = "nativo"
    archivo_origen: str = ""
    importacion_parcial: bool = False

    posiciones_graficas: dict[str, list[float]] = field(
        default_factory=dict
    )

    def validar_estructura(self):

        campos_texto = (
            "nombre",
            "descripcion",
            "unidades_tiempo",
            "unidades_distancia",
            "unidad_duracion",
            "origen",
            "archivo_origen",
        )

        for campo in campos_texto:
            if not isinstance(getattr(self, campo), str):
                raise ValueError(f"Campo invalido: {campo}")

        if not self.nombre.strip():
            raise ValueError("El proyecto necesita un nombre")

        if self.duracion is not None:
            if not isinstance(self.duracion, str):
                raise ValueError("Duracion invalida")

        if type(self.importacion_parcial) is not bool:
            raise ValueError("Indicador de importacion invalido")

        for tabla, campos in CAMPOS_TABLAS.items():

            registros = getattr(self, tabla)

            if not isinstance(registros, list):
                raise ValueError(f"Tabla invalida: {tabla}")

            for indice, registro in enumerate(registros):

                if not isinstance(registro, dict):
                    raise ValueError(
                        f"Registro invalido: {tabla}[{indice}]"
                    )

                if set(registro) != set(campos):
                    raise ValueError(
                        f"Campos invalidos: {tabla}[{indice}]"
                    )

                for valor in registro.values():
                    if not isinstance(valor, str):
                        raise ValueError(
                            f"Valor invalido: {tabla}[{indice}]"
                        )

        self.validar_posiciones()

    def validar_posiciones(self):

        if not isinstance(self.posiciones_graficas, dict):

            raise ValueError(
                "Posiciones graficas invalidas"
            )

        allowed = {
            f"location:{index}"
            for index in range(len(self.locaciones))
        }

        allowed.update(
            f"arrival:{index}"
            for index in range(len(self.arribos))
        )

        if any(
            process["destino"].upper() == "EXIT"
            for process in self.procesos
        ):

            allowed.add("exit:0")

        for key, position in self.posiciones_graficas.items():

            if key not in allowed:

                raise ValueError(
                    f"Elemento grafico desconocido: {key}"
                )

            if (
                not isinstance(position, list)
                or len(position) != 2
            ):

                raise ValueError(
                    f"Coordenadas invalidas: {key}"
                )

            for coordinate in position:

                if (
                    type(coordinate) not in (int, float)
                    or not -1000000 <= coordinate <= 1000000
                ):

                    raise ValueError(
                        f"Coordenada invalida: {key}"
                    )

    def to_dict(self):

        self.validar_estructura()

        return {
            "formato": FORMAT_NAME,
            "version_esquema": SCHEMA_VERSION,
            "proyecto": asdict(self),
        }

    @classmethod
    def from_dict(cls, data):

        if not isinstance(data, dict):
            raise ValueError("Archivo de proyecto invalido")

        if data.get("formato") != FORMAT_NAME:
            raise ValueError("Formato de proyecto no reconocido")

        version = data.get("version_esquema")

        if type(version) is not int or version not in (1, SCHEMA_VERSION):
            raise ValueError(
                f"Version de esquema no compatible: {version}"
            )

        contenido = data.get("proyecto")

        if not isinstance(contenido, dict):
            raise ValueError("Contenido del proyecto invalido")

        esperados = {campo.name for campo in fields(cls)}

        # Migracion de archivos PMNEXT de esquema 1.
        if version == 1:

            previous_fields = esperados - {
                "posiciones_graficas"
            }

            if set(contenido) != previous_fields:

                raise ValueError(
                    "Estructura de esquema 1 invalida"
                )

            contenido = dict(contenido)

            contenido["posiciones_graficas"] = {}

        if set(contenido) != esperados:
            raise ValueError("Estructura del proyecto incompleta o desconocida")

        project = cls(**contenido)
        project.validar_estructura()

        return project

    def resumen(self):

        return {
            "entidades": len(self.entidades),
            "locaciones": len(self.locaciones),
            "arribos": len(self.arribos),
            "procesos": len(self.procesos),
        }

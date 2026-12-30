from copy import deepcopy
from uuid import uuid4
import re
from dataclasses import dataclass, field, asdict, fields

from .turnos import vacia as turnos_vacios
from .escenarios import vacios as escenarios_vacios


FORMAT_NAME = "promodel-next"
SCHEMA_VERSION = 21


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

    graficos: dict[str, dict] = field(default_factory=dict)
    figuras: dict[str, str] = field(default_factory=dict)
    posiciones_graficas: dict[str, list[float]] = field(
        default_factory=dict
    )

    recursos: dict[str, int] = field(default_factory=dict)

    variables: dict[str, dict] = field(default_factory=dict)
    atributos: dict[str, dict] = field(default_factory=dict)

    decoraciones: list[dict] = field(default_factory=list)

    redes: dict[str, dict] = field(default_factory=dict)
    moviles: dict[str, dict] = field(default_factory=dict)

    turnos: dict[str, dict] = field(default_factory=dict)
    disponibilidad: dict[str, object] = field(default_factory=turnos_vacios)
    escenarios: dict[str, object] = field(default_factory=escenarios_vacios)
    ciclos: dict[str, dict] = field(default_factory=dict)
    precision_reloj: str = ""

    arreglos: dict[str, dict] = field(default_factory=dict)
    subrutinas: dict[str, dict] = field(default_factory=dict)
    macros: dict[str, str] = field(default_factory=dict)
    distribuciones: dict[str, dict] = field(default_factory=dict)

    transportadores: dict[str, dict] = field(default_factory=dict)
    medidas: dict[str, list[float]] = field(default_factory=dict)
    costos_recursos: dict[str, dict] = field(default_factory=dict)

    def validar_recursos(self):
        if not isinstance(self.recursos, dict):
            raise ValueError("Catálogo de recursos inválido.")
        vistos = set()
        for nombre, unidades in self.recursos.items():
            if not isinstance(nombre,str) or not re.fullmatch(r"[^\W\d]\w{0,63}",nombre):
                raise ValueError("Usa un nombre sin espacios de hasta 64 caracteres, por ejemplo Operario_1.")
            if nombre.casefold() in vistos:
                raise ValueError(f"Recurso repetido: {nombre}")
            vistos.add(nombre.casefold())
            if type(unidades) is not int or not 1 <= unidades <= 9999:
                raise ValueError("Cada recurso requiere entre 1 y 9999 unidades.")
        from .simbolos import validar
        validar(self.variables, self.atributos, self.recursos, self.redes)
        from .logica import validar as validar_logica
        validar_logica(self)

    def asignar_ids(self):
        """Completar registros nuevos o importados, conservando identidades existentes."""
        for tabla in CAMPOS_TABLAS:
            rows = getattr(self, tabla)
            if not isinstance(rows, list):
                raise ValueError(f"Tabla inválida: {tabla}")
            for row in rows:
                if not isinstance(row, dict):
                    raise ValueError(f"Registro inválido: {tabla}")
                if "id" not in row:
                    row["id"] = uuid4().hex

    def indice(self, tabla, identidad):
        for i, row in enumerate(getattr(self, tabla)):
            if row["id"] == identidad:
                return i
        raise ValueError("Registro desconocido")

    def clave_grafica(self, tipo, indice):
        if tipo == "exit":
            return "exit:0"
        filas = {"location": self.locaciones, "arrival": self.arribos}[tipo]
        return f"{tipo}:{filas[indice]['id']}"

    def migrar_indices(self):
        """Convertir claves antiguas solo cuando corresponden a filas existentes."""
        if not isinstance(self.posiciones_graficas, dict):
            raise ValueError("Posiciones inválidas")
        equivalencias = {"exit:0": "exit:0"}
        for tipo, filas in (("location", self.locaciones), ("arrival", self.arribos)):
            for i in range(len(filas)):
                equivalencias[f"{tipo}:{i}"] = self.clave_grafica(tipo, i)
        if not self.posiciones_graficas.keys() <= equivalencias.keys():
            raise ValueError("Posición sin registro en proyecto anterior")
        self.posiciones_graficas = {
            equivalencias[key]: coord for key, coord in self.posiciones_graficas.items()
        }

    def validar_estructura(self):
        self.validar_recursos()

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

        vistos = set()
        for tabla, campos in CAMPOS_TABLAS.items():

            registros = getattr(self, tabla)

            if not isinstance(registros, list):
                raise ValueError(f"Tabla invalida: {tabla}")

            for indice, registro in enumerate(registros):

                if not isinstance(registro, dict):
                    raise ValueError(
                        f"Registro invalido: {tabla}[{indice}]"
                    )

                if set(registro) != set(campos) | {"id"}:
                    raise ValueError(
                        f"Campos invalidos: {tabla}[{indice}]"
                    )

                identidad = registro["id"]
                if not isinstance(identidad, str) or not re.fullmatch("[a-f0-9]{32}", identidad):
                    raise ValueError(f"ID inválido en {tabla}[{indice}]")
                if identidad in vistos:
                    raise ValueError(f"ID duplicado en {tabla}[{indice}]")
                vistos.add(identidad)

                for valor in registro.values():
                    if not isinstance(valor, str):
                        raise ValueError(
                            f"Valor invalido: {tabla}[{indice}]"
                        )

        destinos = {r["id"] for r in self.locaciones + self.entidades}
        locations = {r["id"] for r in self.locaciones}
        from .redes import validar as validar_redes
        validar_redes(self.redes, locations)
        from .moviles import validar as validar_moviles
        validar_moviles(self.moviles, self.recursos, self.redes)
        from .turnos import validar as validar_turnos
        validar_turnos(self.turnos, self.disponibilidad, self.recursos, locations)
        from .cintas import validar as validar_cintas
        validar_cintas(self)
        from .ciclos import validar as validar_ciclos
        validar_ciclos(self.ciclos)
        from .reloj import minutos as leer_reloj
        leer_reloj(self.precision_reloj)
        from .escenarios import validar as validar_escenarios
        validar_escenarios(self)
        if not isinstance(self.graficos, dict) or not self.graficos.keys() <= destinos:
            raise ValueError("Destino gráfico inválido")
        from .graphics import validate
        for uid, spec in self.graficos.items():
            validate(spec, uid in locations)
        if not isinstance(self.figuras, dict) or not self.figuras.keys() <= destinos:
            raise ValueError("Destino de figura inválido")
        for clave in self.figuras.values():
            if not isinstance(clave, str) or not re.fullmatch("[a-z][a-z0-9_]{0,63}", clave):
                raise ValueError("Clave de figura inválida")
        from .decoration import validate as validate_decor
        validate_decor(self.decoraciones, self.variables)
        self.validar_posiciones()

    def validar_posiciones(self):

        if not isinstance(self.posiciones_graficas, dict):

            raise ValueError(
                "Posiciones graficas invalidas"
            )

        allowed = {
            self.clave_grafica("location", index)
            for index in range(len(self.locaciones))
        }

        allowed.update(
            self.clave_grafica("arrival", index)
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

        data = asdict(self)
        return {
            "formato": FORMAT_NAME,
            "version_esquema": SCHEMA_VERSION,
            "proyecto": data,
        }

    @classmethod
    def from_dict(cls, data):

        if not isinstance(data, dict):
            raise ValueError("Archivo de proyecto invalido")

        if data.get("formato") != FORMAT_NAME:
            raise ValueError("Formato de proyecto no reconocido")

        version = data.get("version_esquema")

        if type(version) is not int or version not in (1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 19, 20, SCHEMA_VERSION):
            raise ValueError(
                f"Version de esquema no compatible: {version}"
            )

        contenido = data.get("proyecto")

        if not isinstance(contenido, dict):
            raise ValueError("Contenido del proyecto invalido")

        esperados = {campo.name for campo in fields(cls)}

        if version < 21:
            for clase in ("transportadores", "medidas", "costos_recursos"):
                if contenido.get(clase, {}) != {}:
                    raise ValueError("Transportadores o costos en versión anterior")
                contenido = dict(contenido, **{clase: {}})
        if version < 20:
            for clase in ("arreglos", "subrutinas", "macros", "distribuciones"):
                if contenido.get(clase, {}) != {}:
                    raise ValueError("Lógica avanzada en versión anterior")
                contenido = dict(contenido, **{clase: {}})
        if version < 18:
            if contenido.get("precision_reloj", "") != "":
                raise ValueError("Precisión del reloj en versión anterior")
            contenido = dict(contenido, precision_reloj="")
        if version < 17:
            if contenido.get("ciclos", {}) != {}:
                raise ValueError("Ciclos en versión anterior")
            contenido = dict(contenido, ciclos={})
        if version < 16:
            if contenido.get("escenarios", escenarios_vacios()) != escenarios_vacios():
                raise ValueError("Escenarios en versión anterior")
            contenido = dict(contenido, escenarios=escenarios_vacios())
        if version < 15:
            if contenido.get("turnos", {}) != {} or contenido.get("disponibilidad", turnos_vacios()) != turnos_vacios():
                raise ValueError("Turnos en versión anterior")
            contenido = dict(contenido, turnos={}, disponibilidad=turnos_vacios())
        if version < 14:
            if contenido.get("moviles", {}) != {}:
                raise ValueError("Recursos móviles en versión anterior")
            contenido = dict(contenido, moviles={})
        if version < 13:
            if contenido.get("redes", {}) != {}:
                raise ValueError("Redes en versión anterior")
            contenido = dict(contenido, redes={})
        if version < 12:
            if contenido.get("variables", {}) != {} or contenido.get("atributos", {}) != {}:
                raise ValueError("Variables o atributos en versión anterior")
            contenido = dict(contenido, variables={}, atributos={})
        if version < 11:
            if contenido.get("decoraciones", []) != []:
                raise ValueError("Decoraciones en versión anterior")
            contenido = dict(contenido, decoraciones=[])
        if version < 10:
            if contenido.get("recursos", {}) != {}:
                raise ValueError("Recursos en versión anterior")
            contenido = dict(contenido, recursos={})
        if version < 5:
            if "marcadores" in contenido:
                raise ValueError("Marcadores en versión anterior")
            contenido = dict(contenido, marcadores={})
        if version < 6:
            contenido = dict(contenido)
            old = contenido.pop("marcadores", None)
            if "graficos" in contenido or not isinstance(old, dict):
                raise ValueError("Marcadores inválidos")
            positions = {"izquierda": 18, "centro": 50, "derecha": 82}
            contenido["graficos"] = {}
            for uid, side in old.items():
                if not isinstance(side, str) or side not in positions:
                    raise ValueError("Punto de entidad inválido")
                contenido["graficos"][uid] = {"items": [["Punto de entidad", positions[side], 12, ""]]}
        if version < 7:
            # Esquema 7: componentes normalizados sobre toda la tarjeta.
            graficos = contenido.get("graficos")
            if not isinstance(graficos, dict):
                raise ValueError("Gráficos inválidos en esquema anterior")
            from .graphics import migrate_legacy
            contenido = dict(contenido)
            contenido["graficos"] = {uid: migrate_legacy(spec) for uid, spec in graficos.items()}
        if version < 4:
            if "figuras" in contenido:
                raise ValueError("Campo inesperado en esquema anterior")
            contenido = dict(contenido, figuras={})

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

        project = cls(**deepcopy(contenido))
        if version < 3:
            for tabla, campos in CAMPOS_TABLAS.items():
                rows = getattr(project, tabla)
                if not isinstance(rows, list) or any(
                    not isinstance(row, dict) or set(row) != set(campos) for row in rows
                ):
                    raise ValueError(f"Tabla anterior inválida: {tabla}")
            project.asignar_ids()
            project.migrar_indices()
        project.validar_estructura()

        return project

    def resumen(self):

        return {
            "entidades": len(self.entidades),
            "locaciones": len(self.locaciones),
            "arribos": len(self.arribos),
            "procesos": len(self.procesos),
        }

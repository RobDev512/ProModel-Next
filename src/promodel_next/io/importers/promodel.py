import re
from pathlib import Path

from ...models.project import Project, CAMPOS_TABLAS

from .mod_parser import parse as parse_mod
from .figuras import aplicar as aplicar_figuras
from .revision import NOTA, REPLICAS, SIN_FIGURA, SIN_LEER
from .tablas import Traslado, bloques, buscar, expandir_all, juntar_unidades, minutos, repetidos
from .texto import analizar, dimensiones, una, varias


class ImportErrorProModel(ValueError):
    pass


EXPORTA = (
    "Puedes importarlo como texto: en ProModel abre el modelo, elige Archivo › Imprimir Texto › "
    "A un archivo de Texto, y abre aquí ese archivo"
)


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


PASO = "Paso_proceso", "Integer", "Entidad"
SIN_RUTA = dict(bloque="1", salida="", destino="", regla="", movimiento=[])  # La operación la agrupa, combina o divide.


def filas_proceso(procesos):
    """Una fila por ruta; la operación va solo en la primera."""

    return [
        dict(
            entidad=p["entidad"], locacion=p["locacion"], operacion="" if i else p["operacion"],
            bloque=r["bloque"], salida=r["salida"], destino=r["destino"], regla=r["regla"],
            movimiento="\n".join(r["movimiento"]),
        )
        for p in procesos for i, r in enumerate(p["rutas"] or [SIN_RUTA])
    ]


def importar_mod(path):

    path = Path(path)

    if path.suffix.lower() != ".mod":
        raise ImportErrorProModel(
            "Se esperaba un archivo MOD"
        )

    try:

        data = parse_mod(path.read_bytes())

        duracion, _, unidad_duracion = data["duracion_texto"].partition(" ")
        horario = data["horario"] or {}
        if horario.get("minutos", 0) > 0:
            duracion, unidad_duracion = str(horario["minutos"]), "min"

        notas = []
        if repetidos(data["procesos"], notas.append):
            data["atributos"].append(PASO)
        data["procesos"] = filas_proceso(data["procesos"])
        hijas = juntar_unidades(data)

        project = Project(
            nombre=path.stem,

            descripcion="Modelo importado desde un archivo de ProModel.",

            unidades_tiempo=data["tiempo"],
            unidades_distancia=data["distancia"],

            duracion=duracion or None,
            unidad_duracion=unidad_duracion.strip(),

            origen="promodel-mod",
            archivo_origen=path.name,
            importacion_parcial=True,

            **convertir_tablas(data, binario=True),
        )

        if horario and "minutos" not in horario:
            notas.append("ProModel simula este modelo entre dos fechas. Revisa la duración y el día de inicio.")
        if data["calentamiento"] not in ("", "0"):
            notas.append(f"ProModel usa un calentamiento de «{data['calentamiento']}», en horas si no dice otra unidad. Escríbelo en Simulación.")
        notas.extend(f"Eso no está disponible y se omitió: {que}, en {', '.join(donde[:6])}{' y otros' if len(donde) > 6 else ''}."
                     for que, donde in data["sin_equivalente"])
        if data["deshabilitadas"]:
            notas.append(f"No se importaron las fallas que estaban deshabilitadas en ProModel: {', '.join(dict.fromkeys(data['deshabilitadas']))}.")
        if data["turnos"] is None:
            notas.append(f"No se reconoció a quién se asigna el turno {', '.join(data['calendarios'])}. "
                         "Créalo en Turnos y fallas, o importa el texto del modelo.")

        traslado = trasladar(project, dict(
            data, turnos=data["turnos"] or (),
            bandas=[(f["nombre"], f["banda"]) for f in data["locaciones"]],
            medidas=[(f["nombre"], f["medida"]) for f in data["entidades"]],
        ), path.parent, notas, hijas)
        if horario.get("minutos", 0) > 0:
            project.disponibilidad["inicio"] = horario["inicio"]

        project.precision_reloj = data["reloj"]
        perdidas = aplicar_figuras(project, data, [(traslado.cambios.get(n, n), *lugar) for n, *lugar in data["contadores"]])
        if perdidas:
            project.descripcion += f" {SIN_FIGURA}{data['biblioteca']} ({perdidas})."
        if data["replicas"].isdecimal() and int(data["replicas"]) > 1:
            project.descripcion += f" {REPLICAS}{int(data['replicas'])}."
        cerrar(project, traslado)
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
            f"No se pudo importar {path.name}: {exc}. {EXPORTA}"
        ) from exc


def tablas_basicas(tablas):
    """Locaciones, entidades, arribos y procesos del texto, una fila por ruta."""

    basicas = {
        nombre: [dict(zip(CAMPOS_TABLAS[nombre], map(una, fila))) for fila in tablas[nombre]]
        for nombre in ("locaciones", "entidades", "arribos")
    }

    for fila, celdas in zip(basicas["arribos"], tablas["arribos"]):
        fila["logica"] = varias(celdas[6]) if len(celdas) > 6 else ""

    basicas["procesos"] = filas_proceso(tablas["procesos"])

    return convertir_tablas(basicas)


def dato(celda, *nombres):
    """Valor de una celda con renglones como Vacío: 150 Ppm."""

    for renglon in celda:
        nombre, _, valor = renglon.partition(":")
        if valor and nombre.strip().casefold() in nombres:
            return valor.strip()
    return ""


def numero(texto, omision):

    partes = texto.split()
    return float(partes[0]) if partes else omision


USO = re.compile(r"(?i)/\s*us\w*$")


def leer_recurso(celdas):

    nombre, unidades, _, _, _, ruta, movimiento = celdas[:7]
    costos = celdas[7] if len(celdas) > 7 else []
    red = next((r for r in ruta if r and ":" not in r and not r.startswith("(")), "")

    return dict(
        nombre=una(nombre), unidades=una(unidades), red=red, base=dato(ruta, "home", "base"),
        regresa=any("regres" in r.casefold() or "return" in r.casefold() for r in ruta),
        vacio=numero(dato(movimiento, "vacío", "vacio", "empty"), 150.0),
        cargado=numero(dato(movimiento, "lleno", "full"), 150.0),
        recoger=60*minutos(dato(movimiento, "tomar", "pickup") or "0"),
        dejar=60*minutos(dato(movimiento, "dejar", "deposit") or "0"),
        costo_hora=next((c for c in costos if c and not USO.search(c)), ""),
        costo_uso=next((USO.sub("", c) for c in costos if USO.search(c)), ""),
    )


def renglones(filas, repetidas):
    """Un registro por renglón; las primeras columnas vacías repiten el valor de arriba."""

    for celdas in filas:
        previas = [""] * repetidas
        for valores in zip(*celdas):
            previas = [v or p for v, p in zip(valores, previas)]
            if any(valores[repetidas:]):
                yield (*previas, *valores[repetidas:])


def leer_asignaciones(filas):
    """Cada asignación empieza en el renglón que nombra su calendario."""

    grupos = []
    for celdas in filas:
        locaciones, recursos = ([x for x in c if x] for c in celdas[:2])
        if una(celdas[2]) or not grupos:
            grupos.append((locaciones, recursos, una(celdas[2]), una(celdas[3]) if len(celdas) > 3 else ""))
        else:
            grupos[-1][0].extend(locaciones)
            grupos[-1][1].extend(recursos)
    return grupos


def ordenar(tablas):
    """Secciones avanzadas del texto en la misma forma que entrega el lector del .mod."""

    return dict(
        redes=list(renglones(tablas.get("redes", ()), 3)),
        interfaces=list(renglones(tablas.get("interfaces", ()), 2)),
        recursos=[leer_recurso(f) for f in tablas.get("recursos", ())],
        variables=[tuple(map(una, f[:3])) for f in tablas.get("variables", ())],
        atributos=[tuple(map(una, f[:3])) for f in tablas.get("atributos", ())],
        turnos=leer_asignaciones(tablas.get("turnos", ())),
        **{f"paros{base}_{clase}": [
            (una(f[0]), una(f[1]), una(f[2]), varias(f[-1]), una(f[3])) for f in tablas.get(f"paros{base}_{clase}", ())
        ] for clase in ("locaciones", "recursos") for base in ("", "_uso")},
        macros=[(una(f[0]), varias(f[1])) for f in tablas.get("macros", ())],
        arreglos=[(una(f[0]), dimensiones(una(f[1])), una(f[2])) for f in tablas.get("arreglos", ())],
        subrutinas=[(una(f[0]), [(n, t) for n, t in zip(f[2], f[3]) if n], varias(f[4])) for f in tablas.get("subrutinas", ())],
        distribuciones=[(una(f[0]), una(f[1]), una(f[2]).casefold()[:1] in "sy", puntos(f[3], f[4])) for f in tablas.get("distribuciones", ())],
        ciclos=[(una(f[0]), not una(f[1]).casefold().startswith(("porc", "perc")), una(f[2]).casefold()[:1] in "sy", puntos(f[3], f[4]))
                for f in tablas.get("ciclos", ())],
        funciones=[(una(f[0]), puntos(f[1], f[2])) for f in tablas.get("funciones", ())],
    )


def puntos(a, b):
    """Renglones de dos columnas."""

    return [(x, y) for x, y in zip(a, b) if x or y]


def trasladar(project, datos, carpeta, notas=(), hijas=None):
    """Completa el proyecto con las secciones avanzadas y anota lo que cambia."""

    traslado = Traslado(project, carpeta)
    traslado.hijas = hijas or {}
    for nota in notas:
        traslado.nota(nota)
    traslado.logica()
    expandir_all(project, traslado.nota)
    project.asignar_ids()

    traslado.macros(datos["macros"])  # Las demás tablas pueden usar sus textos.
    traslado.redes(datos["redes"], datos["interfaces"])
    traslado.recursos(datos["recursos"])
    traslado.variables(datos["variables"], datos["atributos"])
    traslado.arreglos(datos["arreglos"])
    traslado.arranque(datos.get("inicial", ""), datos.get("final", ""))
    traslado.distribuciones(datos["distribuciones"])
    traslado.funciones(datos["funciones"])
    traslado.subrutinas(datos["subrutinas"])
    traslado.cantidades()
    traslado.ciclos(datos["ciclos"])
    traslado.costos([(r["nombre"], r["costo_hora"], r["costo_uso"]) for r in datos["recursos"]])
    traslado.bandas(datos.get("bandas", ()))
    traslado.medidas(datos.get("medidas", ()))
    for clase in ("locaciones", "recursos"):
        for base in ("reloj", "uso"):
            traslado.paros(datos[f"paros{'_uso' if base == 'uso' else ''}_{clase}"], clase, base)
    traslado.turnos(datos["turnos"])
    bloques(traslado)
    project.asignar_ids()

    return traslado


def cerrar(project, traslado):

    traslado.terminar()
    project.descripcion += "".join(f"\n{NOTA}{n}" for n in traslado.notas)


def importar_txt(path):

    path = Path(path)

    if path.suffix.lower() != ".txt":
        raise ImportErrorProModel(
            "Se esperaba un archivo TXT"
        )

    try:

        data = analizar(path)
        notas = []
        paso = repetidos(data["tablas"]["procesos"], notas.append)
        basicas = tablas_basicas(data["tablas"])
        hijas = juntar_unidades(basicas)

        project = Project(
            nombre=path.stem,

            descripcion=(
                "Modelo importado desde una exportacion "
                "de texto de ProModel. El diseno grafico y "
                "la duracion no vienen en ese archivo."
                + (f" {SIN_LEER}{', '.join(data['sin_leer'])}." if data["sin_leer"] else "")
            ),

            unidades_tiempo=data["tiempo"],
            unidades_distancia=data["distancia"],

            origen="promodel-txt",
            archivo_origen=path.name,
            importacion_parcial=True,

            **basicas,
        )

        datos = dict(ordenar(data["tablas"]), inicial=data["inicial"], final=data["final"])
        if paso:
            datos["atributos"].append(PASO)
        traslado = trasladar(project, datos, path.parent, notas, hijas)
        if any(re.search(r"(?i)conv|banda|transp", l["nombre"]) for l in project.locaciones):
            traslado.nota("El texto de ProModel no dice qué locaciones son transportadores. Si las hay, importa el .mod o márcalas en Locaciones.")
        if project.turnos:
            traslado.nota("El texto no dice cuándo empieza la simulación. Aquí empieza el lunes a las 00:00, como en ProModel cuando no se elige "
                          "una fecha. Puedes cambiarlo en Turnos y fallas.")
        cerrar(project, traslado)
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
        try:
            return importar_mod(path)
        except ImportErrorProModel:
            texto = buscar(path.parent, path.stem + ".txt")
            if texto is None:
                raise
            project = importar_txt(texto)
            project.descripcion += (
                f"\n{NOTA}El archivo {path.name} no se pudo leer completo, así que se usó su texto, {texto.name}. "
                "Comprueba que los dos sean de la misma versión del modelo."
            )
            return project

    if extension == ".txt":
        return importar_txt(path)

    raise ImportErrorProModel(
        f"Formato no compatible: {extension}"
    )

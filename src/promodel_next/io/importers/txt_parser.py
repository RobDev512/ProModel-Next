import json
import re

from pathlib import Path


# ==================== DIRECTORIOS ====================

BASE_DIR = Path(__file__).resolve().parent.parent

EXPORTS_DIR = BASE_DIR / "exports"
ANALYSIS_DIR = BASE_DIR / "analysis"


# ==================== LECTURA DE ARCHIVOS ====================

def read_text(path):
    raw = path.read_bytes()

    try:
        return raw.decode("utf-8-sig")
    except UnicodeDecodeError:
        return raw.decode("cp1252")


# ==================== LECTURA DE TABLAS ====================

def read_table(lines, title, fields):

    heading = next(
        i for i, line in enumerate(lines)
        if line.strip("* ").strip() == title
    )

    separator = next(
        i for i in range(heading + 1, len(lines))
        if re.fullmatch(
            r"\s*-+(?:\s+-+)+\s*",
            lines[i]
        )
    )

    starts = [
        match.start()
        for match in re.finditer(
            r"-+", lines[separator]
        )
    ]

    if len(starts) != len(fields):
        raise ValueError(
            f"Columnas inesperadas: {title}"
        )

    ends = starts[1:] + [None]

    rows = []
    pending = None

    for line in lines[separator + 1:]:

        if not line.strip():
            break

        if line.lstrip().startswith("*"):
            break

        values = [
            line[start:end].strip()
            for start, end in zip(starts, ends)
        ]

        row = dict(zip(fields, values))

        # Procesamiento de operaciones multilínea

        if title == "Procesamiento":

            if pending is not None:

                if (
                    row["entidad"]
                    or row["locacion"]
                    or row["operacion"]
                    or not row["bloque"].isdigit()
                    or not row["destino"]
                ):
                    raise ValueError(
                        "Continuación de proceso no compatible"
                    )

                pending.update({
                    key: row[key]
                    for key in fields[3:]
                })

                row = pending
                pending = None

            elif (
                row["entidad"]
                and row["locacion"]
                and not row["destino"]
            ):

                row["operacion"] = (
                    line[starts[2]:].strip()
                )

                pending = row
                continue

            if (
                not row["entidad"]
                or not row["locacion"]
                or not row["bloque"].isdigit()
                or not row["destino"]
            ):
                raise ValueError(
                    f"Proceso no compatible: {line}"
                )

        elif not values[0] or not values[1]:

            raise ValueError(
                f"Fila incompleta: {line}"
            )

        rows.append(row)

    if pending is not None:
        raise ValueError(
            "Proceso sin enrutamiento"
        )

    return rows


def unread_sections(lines):
    """Títulos de las tablas del archivo que este importador no conoce."""
    known = {"Locaciones", "Entidades", "Procesamiento", "Arribos"}
    found = []
    for before, line, after in zip(lines, lines[1:], lines[2:]):
        title = re.fullmatch(r"\*\s+(\S.*?)\s+\*", line.strip())
        if (title and title[1] not in known
                and all(re.fullmatch(r"\*{20,}", edge.strip()) for edge in (before, after))):
            found.append(title[1])
    return found


# ==================== IMPORTADOR ====================

def import_model(path):

    text = read_text(path)
    lines = text.splitlines()

    def get_unit(label):

        return next(
            line.split(":", 1)[1].strip()
            for line in lines
            if line.strip().startswith(label + ":")
        )

    model = {

        "secciones_sin_leer": unread_sections(lines),

        "formato": "promodel-next-import-experimental",
        "origen": path.name,

        "unidades_tiempo": get_unit(
            "Unidades de Tiempo"
        ),

        "unidades_distancia": get_unit(
            "Unidades de Distancia"
        ),

        "locaciones": read_table(
            lines,
            "Locaciones",
            [
                "nombre",
                "capacidad",
                "unidades",
                "estadisticas",
                "reglas",
                "costos"
            ]
        ),

        "entidades": read_table(
            lines,
            "Entidades",
            [
                "nombre",
                "velocidad",
                "estadisticas",
                "costos"
            ]
        ),

        "procesos": read_table(
            lines,
            "Procesamiento",
            [
                "entidad",
                "locacion",
                "operacion",
                "bloque",
                "salida",
                "destino",
                "regla",
                "movimiento"
            ]
        ),

        "arribos": read_table(
            lines,
            "Arribos",
            [
                "entidad",
                "locacion",
                "cantidad",
                "primera_vez",
                "ocurrencias",
                "frecuencia",
                "logica"
            ]
        )
    }

    return model


# ==================== VALIDACIÓN ====================

def validate_model(model):

    entities = {
        item["nombre"]
        for item in model["entidades"]
    }

    locations = {
        item["nombre"]
        for item in model["locaciones"]
    }

    errors = []

    for process in model["procesos"]:

        if process["entidad"] not in entities:

            errors.append(
                f"Entidad desconocida: "
                f"{process['entidad']}"
            )

        if process["locacion"] not in locations:

            errors.append(
                f"Locación desconocida: "
                f"{process['locacion']}"
            )

        destination = process["destino"]

        if (
            destination.upper() != "EXIT"
            and destination not in locations
        ):
            errors.append(
                f"Destino desconocido: {destination}"
            )

        output = process["salida"]

        if output and output not in entities:

            errors.append(
                f"Entidad de salida desconocida: {output}"
            )

    for arrival in model["arribos"]:

        if arrival["entidad"] not in entities:

            errors.append(
                f"Entidad de arribo desconocida: "
                f"{arrival['entidad']}"
            )

        if arrival["locacion"] not in locations:

            errors.append(
                f"Locación de arribo desconocida: "
                f"{arrival['locacion']}"
            )

    return errors


# ==================== EXPORTACIÓN JSON ====================

def export_json(model, source):

    ANALYSIS_DIR.mkdir(
        parents=True,
        exist_ok=True
    )

    output = ANALYSIS_DIR / (
        source.stem + "_imported.json"
    )

    output.write_text(
        json.dumps(
            model,
            ensure_ascii=False,
            indent=4
        ),
        encoding="utf-8"
    )

    return output


# ==================== PROGRAMA PRINCIPAL ====================

def main():

    print("=" * 60)
    print("PROMODEL NEXT - IMPORTADOR EXPERIMENTAL")
    print("=" * 60)

    print("\nBuscando modelos exportados...")

    if not EXPORTS_DIR.exists():

        print("ERROR: No existe el directorio exports.")
        return 1

    files = sorted(
        path
        for path in EXPORTS_DIR.iterdir()
        if path.is_file()
        and path.suffix.lower() == ".txt"
    )

    if not files:

        print("No se encontraron archivos TXT.")
        return 1

    successful = 0
    failed = 0

    for path in files:

        print("\n" + "-" * 60)
        print(f"Archivo: {path.name}")

        try:

            model = import_model(path)
            errors = validate_model(model)

            print(
                f"Locaciones: {len(model['locaciones'])}"
            )

            print(
                f"Entidades:  {len(model['entidades'])}"
            )

            print(
                f"Procesos:   {len(model['procesos'])}"
            )

            print(
                f"Arribos:    {len(model['arribos'])}"
            )

            if errors:

                print("\nErrores de validación:")

                for error in errors:
                    print(f"  - {error}")

                failed += 1
                continue

            output = export_json(model, path)

            print("Validación de referencias: OK")
            print(f"JSON generado: {output.name}")

            successful += 1

        except Exception as error:

            print(f"ERROR: {error}")
            failed += 1

    print("\n" + "=" * 60)
    print("RESUMEN DE IMPORTACIÓN")
    print("=" * 60)

    print(f"Archivos encontrados: {len(files)}")
    print(f"Importados correctamente: {successful}")
    print(f"Importaciones fallidas: {failed}")

    return 0 if failed == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())

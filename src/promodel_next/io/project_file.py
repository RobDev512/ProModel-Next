import json
import os
import tempfile

from pathlib import Path

from ..models.project import Project


PROJECT_EXTENSION = ".pmnext"


def validar_extension(path):

    path = Path(path)

    if path.suffix.lower() != PROJECT_EXTENSION:
        raise ValueError(
            f"El archivo debe tener la extension {PROJECT_EXTENSION}"
        )

    return path


def save_project(project: Project, path):

    path = validar_extension(path)
    data = project.to_dict()

    temporal = None

    try:

        with tempfile.NamedTemporaryFile(
            mode="w",
            encoding="utf-8",
            dir=path.parent,
            prefix=f".{path.stem}_",
            suffix=".tmp",
            delete=False,
        ) as file:

            temporal = Path(file.name)

            json.dump(
                data,
                file,
                ensure_ascii=False,
                indent=4,
                allow_nan=False,
            )

            file.flush()
            os.fsync(file.fileno())

        os.replace(temporal, path)

    finally:

        if temporal is not None and temporal.exists():
            temporal.unlink()

    return path


def load_project(path):

    path = validar_extension(path)

    with path.open("r", encoding="utf-8-sig") as file:
        data = json.load(file)

    return Project.from_dict(data)

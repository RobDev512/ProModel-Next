from pathlib import Path

import pytest

from src.promodel_next.io.importers.promodel import (
    CAMPOS_MOD,
    ImportErrorProModel,
    importar_promodel,
)

from src.promodel_next.io.project_file import (
    save_project,
    load_project,
)


ROOT = Path(__file__).resolve().parents[1]

SAMPLES = ROOT / "research" / "promodel" / "samples"

EXPORTS = ROOT / "research" / "promodel" / "exports"


ACTIVIDADES = [
    ("Actividad0", 1, 2, 1, 2),
    ("Actividad1RodríguezMagaña", 3, 2, 3, 6),
    ("Actividad2RodríguezMagaña", 2, 6, 2, 8),
    ("Actividad3RodríguezMagaña", 1, 7, 1, 7),
]


def buscar_muestra(carpeta, nombre, extension):

    encontrados = [
        path
        for path in carpeta.rglob("*")
        if path.is_file()
        and path.stem == nombre
        and path.suffix.lower() == extension
    ]

    if not encontrados:
        pytest.skip(f"Muestra local no disponible: {nombre}")

    return encontrados[0]


def proyectar(project):

    return {
        tabla: [
            {
                campo: registro[campo]
                for campo in campos
            }
            for registro in getattr(project, tabla)
        ]
        for tabla, campos in CAMPOS_MOD.items()
    }


@pytest.mark.parametrize(
    "nombre,entidades,locaciones,arribos,procesos",
    ACTIVIDADES,
)
def test_importar_actividad(
    nombre,
    entidades,
    locaciones,
    arribos,
    procesos,
    tmp_path,
):

    mod = buscar_muestra(SAMPLES, nombre, ".mod")
    txt = buscar_muestra(EXPORTS, nombre, ".txt")

    project_mod = importar_promodel(mod)
    project_txt = importar_promodel(txt)

    esperado = {
        "entidades": entidades,
        "locaciones": locaciones,
        "arribos": arribos,
        "procesos": procesos,
    }

    assert project_mod.resumen() == esperado
    assert project_txt.resumen() == esperado

    assert proyectar(project_mod) == proyectar(project_txt)

    assert project_mod.importacion_parcial is True
    assert project_txt.importacion_parcial is True

    assert project_mod.origen == "promodel-mod"
    assert project_txt.origen == "promodel-txt"

    assert project_mod.unidades_tiempo == ""
    assert project_txt.unidades_tiempo == "Minutos"

    for project in (project_mod, project_txt):

        destino = tmp_path / f"{project.origen}.pmnext"

        save_project(project, destino)

        recuperado = load_project(destino)

        assert recuperado == project


def test_unidad_duracion_explicita():

    path = buscar_muestra(
        SAMPLES,
        "R13_UnidadDuracion",
        ".mod",
    )

    project = importar_promodel(path)

    assert project.duracion == "2400"
    assert project.unidad_duracion == "min"


def test_mod_corrupto(tmp_path):

    path = tmp_path / "Corrupto.mod"

    path.write_bytes(b"ARCHIVO INVALIDO")

    with pytest.raises(ImportErrorProModel):
        importar_promodel(path)


def test_txt_corrupto(tmp_path):

    path = tmp_path / "Corrupto.txt"

    path.write_text(
        "ARCHIVO INVALIDO",
        encoding="utf-8",
    )

    with pytest.raises(ImportErrorProModel):
        importar_promodel(path)


def test_formato_no_compatible(tmp_path):

    path = tmp_path / "Modelo.exe"

    with pytest.raises(ImportErrorProModel):
        importar_promodel(path)

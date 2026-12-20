import json

import pytest

from src.promodel_next.models.project import Project
from src.promodel_next.io.project_file import (
    save_project,
    load_project,
)


def test_proyecto_nuevo():

    project = Project()

    assert project.nombre == "Modelo sin titulo"

    assert project.resumen() == {
        "entidades": 0,
        "locaciones": 0,
        "arribos": 0,
        "procesos": 0,
    }


def test_proyectos_independientes():

    primero = Project()
    segundo = Project()

    primero.entidades.append({"nombre": "Pieza"})

    assert segundo.entidades == []


def test_guardar_proyecto(tmp_path):

    project = Project(nombre="Actividad 0")
    path = tmp_path / "Actividad0.pmnext"

    save_project(project, path)

    assert path.exists()


def test_abrir_proyecto(tmp_path):

    original = Project(nombre="Actividad 0")
    path = tmp_path / "Actividad0.pmnext"

    save_project(original, path)

    recuperado = load_project(path)

    assert recuperado == original


def test_conservar_acentos(tmp_path):

    original = Project(nombre="Línea de producción")
    path = tmp_path / "Produccion.pmnext"

    save_project(original, path)

    recuperado = load_project(path)

    assert recuperado.nombre == "Línea de producción"


def test_conservar_locaciones(tmp_path):

    project = Project(nombre="Prueba de locaciones")

    project.locaciones.append({
        "nombre": "Recepción",
        "capacidad": "INF",
        "unidades": "1",
        "estadisticas": "Series de tiempo",
        "reglas": "Más Tiempo, ,",
        "costos": "",
    })

    project.asignar_ids()
    path = tmp_path / "Locaciones.pmnext"

    save_project(project, path)

    recuperado = load_project(path)

    assert recuperado == project
    assert recuperado.locaciones[0]["capacidad"] == "INF"


def test_extension_invalida(tmp_path):

    project = Project()

    with pytest.raises(ValueError):
        save_project(project, tmp_path / "Modelo.mod")


def test_version_incompatible(tmp_path):

    path = tmp_path / "Modelo.pmnext"

    data = Project().to_dict()
    data["version_esquema"] = 999

    path.write_text(
        json.dumps(data),
        encoding="utf-8",
    )

    with pytest.raises(ValueError):
        load_project(path)


def test_json_corrupto(tmp_path):

    path = tmp_path / "Modelo.pmnext"

    path.write_text("archivo corrupto", encoding="utf-8")

    with pytest.raises(json.JSONDecodeError):
        load_project(path)


def test_importacion_parcial(tmp_path):

    original = Project(
        nombre="Modelo importado",
        origen="promodel-mod",
        archivo_origen="Actividad0.mod",
        importacion_parcial=True,
    )

    path = tmp_path / "Importado.pmnext"

    save_project(original, path)

    recuperado = load_project(path)

    assert recuperado.importacion_parcial is True
    assert recuperado == original


def test_rechazar_estructura_invalida(tmp_path):

    project = Project()

    project.entidades.append({
        "campo_desconocido": "Pieza"
    })

    with pytest.raises(ValueError):
        save_project(project, tmp_path / "Invalido.pmnext")


def test_actualizar_proyecto(tmp_path):

    project = Project(nombre="Original")
    path = tmp_path / "Modelo.pmnext"

    save_project(project, path)

    project.nombre = "Modificado"

    save_project(project, path)

    assert load_project(path).nombre == "Modificado"
    assert not list(tmp_path.glob("*.tmp"))

import pytest

from src.promodel_next.models.project import (
    Project,
    CAMPOS_TABLAS,
)

from src.promodel_next.io.project_file import (
    save_project,
    load_project,
)


def create_project():

    project = Project(
        nombre="Prueba de lienzo"
    )

    for name, capacity in (
        ("Fila", "INF"),
        ("Prensa", "1"),
    ):

        location = dict.fromkeys(
            CAMPOS_TABLAS["locaciones"],
            "",
        )

        location.update({
            "nombre": name,
            "capacidad": capacity,
        })

        project.locaciones.append(location)

    process = dict.fromkeys(
        CAMPOS_TABLAS["procesos"],
        "",
    )

    process.update({
        "entidad": "Pieza",
        "locacion": "Fila",
        "destino": "Prensa",
    })

    project.procesos.append(process)

    project.asignar_ids()
    return project


def test_migracion_esquema_1():

    data = create_project().to_dict()

    for tabla in CAMPOS_TABLAS:
        for row in data["proyecto"][tabla]:
            del row["id"]
    data["proyecto"].pop("graficos")
    data["proyecto"].pop("figuras")
    data["version_esquema"] = 1

    data["proyecto"].pop(
        "posiciones_graficas"
    )

    project = Project.from_dict(data)

    assert project.posiciones_graficas == {}

    assert project.to_dict()[
        "version_esquema"
    ] == 6


def test_guardar_posiciones(tmp_path):

    project = create_project()

    project.posiciones_graficas = {
        project.clave_grafica("location", 0): [250.0, 100.0],
        project.clave_grafica("location", 1): [500.0, 220.0],
    }

    path = tmp_path / "Workspace.pmnext"

    save_project(project, path)

    recovered = load_project(path)

    assert recovered == project

    assert recovered.posiciones_graficas == {
        project.clave_grafica("location", 0): [250.0, 100.0],
        project.clave_grafica("location", 1): [500.0, 220.0],
    }


@pytest.mark.parametrize(
    "positions",
    [
        {"unknown:0": [100, 100]},
        {"location:0": [100]},
        {"location:0": [True, 100]},
        {"location:0": [float("inf"), 100]},
        {"location:0": ["100", 100]},
    ],
)
def test_rechazar_posiciones_invalidas(positions):

    project = create_project()

    project.posiciones_graficas = {project.clave_grafica("location", 0) if k == "location:0" else k: v for k, v in positions.items()}

    with pytest.raises(ValueError):

        project.validar_estructura()


def test_movimiento_en_lienzo(tmp_path):

    from PySide6.QtWidgets import QApplication

    from src.promodel_next.ui.pages.workspace_page import (
        WorkspacePage,
    )

    app = QApplication.instance() or QApplication([])

    project = create_project()

    page = WorkspacePage()

    changes = []

    page.positions_changed.connect(
        lambda: changes.append(True)
    )

    page.set_project(project)

    # Abrir un proyecto no debe marcarlo
    # como modificado.

    assert changes == []

    assert len(page.nodes) == 2

    assert len(page.connections) == 1

    node = page.nodes[("location", 0)]

    previous_path = page.connections[0].path()

    node.setPos(350, 240)

    app.processEvents()

    assert changes

    assert project.posiciones_graficas[
        project.clave_grafica("location", 0)
    ] == [350.0, 240.0]

    assert (
        page.connections[0].path()
        != previous_path
    )

    # Guardar y recuperar el proyecto.

    path = tmp_path / "Visual.pmnext"

    save_project(project, path)

    recovered = load_project(path)

    changes.clear()

    page.set_project(recovered)

    restored = page.nodes[("location", 0)]

    assert restored.pos().x() == 350

    assert restored.pos().y() == 240

    assert changes == []

    page.close()

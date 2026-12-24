import pytest
from src.promodel_next.models.builder import editar, eliminar
from src.promodel_next.models.project import Project, CAMPOS_TABLAS
from src.promodel_next.io.project_file import save_project, load_project


def test_borrar_conserva_posicion(tmp_path):
    p = Project()
    for nombre in ("Fila", "Prensa"):
        editar(p, "locaciones", None, nombre, "inf")
    clave = p.clave_grafica("location", 1)
    p.posiciones_graficas = {p.clave_grafica("location", 0): [45, 34], clave: [77, 88]}
    eliminar(p, "locaciones", 0)
    path = tmp_path / "nuevo.pmnext"
    save_project(p, path)
    assert load_project(path).posiciones_graficas == {clave: [77, 88]}


@pytest.mark.parametrize("nombre,cap", [("", "1"), ("EXIT", "1"), (" fila ", "1"),
                                       ("Prensa", "0"), ("Prensa", "2.5")])
def test_validaciones(nombre, cap):
    p = Project()
    editar(p, "locaciones", None, "Fila")
    with pytest.raises(ValueError):
        editar(p, "locaciones", None, nombre, cap)
    assert len(p.locaciones) == 1


def test_referencias():
    p = Project()
    editar(p, "locaciones", None, "Fila")
    editar(p, "entidades", None, "Pieza")
    for tabla in ("arribos", "procesos"):
        row = dict.fromkeys(CAMPOS_TABLAS[tabla], "")
        row.update(locacion="Fila", entidad="Pieza")
        getattr(p, tabla).append(row)
    p.procesos[0].update(destino="Fila", salida="Pieza", operacion="WAIT E(3) MIN")
    for tabla, nuevo in (("locaciones", "Cola"), ("entidades", "Caja")):
        editar(p, tabla, 0, nuevo)
        with pytest.raises(ValueError):
            eliminar(p, tabla, 0)
    assert p.procesos[0]["destino"] == p.arribos[0]["locacion"] == "Cola"
    assert p.procesos[0]["salida"] == p.arribos[0]["entidad"] == "Caja"
    assert p.procesos[0]["operacion"] == "WAIT E(3) MIN"


def test_formulario():
    from PySide6.QtWidgets import QApplication
    from PySide6.QtCore import QTimer
    from src.promodel_next.ui.pages.workspace_page import WorkspacePage
    app = QApplication.instance() or QApplication([])
    page = WorkspacePage()
    p = Project()
    page.set_project(p)
    changes = []
    page.catalog_changed.connect(lambda: changes.append(True))

    def aceptar():
        dialog = app.activeModalWidget()
        dialog.nombre.setText("Prensa")
        dialog.capacidad.setText("2")
        dialog.guardar.click()

    QTimer.singleShot(0, aceptar)
    page.open_catalog("locaciones")
    assert changes == [True]
    page.set_project(p)
    assert page.nodes["location", 0].name == "Prensa"
    assert p.locaciones[0]["capacidad"] == "2"
    QTimer.singleShot(0, lambda: app.activeModalWidget().reject())
    page.open_catalog("entidades")
    assert not p.entidades and changes == [True]
    page.close()

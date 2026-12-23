"""VB19 · Arribos y rutas editables."""
import pytest
from PySide6.QtCore import QEvent, QPointF, Qt
from PySide6.QtGui import QMouseEvent, QTransform
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication

from src.promodel_next.io.project_file import load_project, save_project
from src.promodel_next.models.builder import (editar, editar_arribo, editar_proceso, eliminar_arribo,
    eliminar_proceso)
from src.promodel_next.models.project import Project
from src.promodel_next.ui.pages.project_pages import TablePage
from src.promodel_next.ui.pages.workspace_page import ModelConnection, ModelNode, WorkspacePage
from src.promodel_next.ui.widgets import flow_editor
from src.promodel_next.ui.widgets.flow_editor import ArrivalDialog, ProcessDialog, entidad_sugerida


def app():
    return QApplication.instance() or QApplication([])


def actividad0():
    """Modelo de Actividad0 construido con las funciones nuevas."""
    p = Project()
    editar(p, "locaciones", None, "Fila", "INF")
    editar(p, "locaciones", None, "Prensa")
    editar(p, "entidades", None, "Pieza", velocidad="150")
    editar_arribo(p, None, "Pieza", "Fila", "1", "0", "INF", "e(5)min")
    editar_proceso(p, None, "Pieza", "Fila", "Prensa")
    editar_proceso(p, None, "Pieza", "Prensa", "EXIT", "wait e(4)min")
    return p


# --------------------------------------------------
# Modelo
# --------------------------------------------------

def test_actividad0_from_scratch(tmp_path):
    p = actividad0()
    assert p.arribos[0] | {"id": ""} == {"entidad": "Pieza", "locacion": "Fila", "cantidad": "1", "primera_vez": "0",
                                         "ocurrencias": "INF", "frecuencia": "e(5)min", "logica": "", "id": ""}
    assert [(r["locacion"], r["operacion"], r["destino"], r["regla"], r["salida"]) for r in p.procesos] == [
        ("Fila", "", "Prensa", "FIRST 1", "Pieza"), ("Prensa", "wait e(4)min", "EXIT", "FIRST 1", "Pieza")]
    path = tmp_path / "Actividad0.pmnext"
    save_project(p, path)
    assert load_project(path).to_dict() == p.to_dict()


@pytest.mark.parametrize("kwargs, message", [
    (dict(cantidad="0"), "Cantidad"), (dict(cantidad="1.5"), "Cantidad"),
    (dict(primera_vez="-1"), "Primera vez"), (dict(ocurrencias="0"), "Ocurrencias"),
    (dict(frecuencia=""), "Frecuencia"), (dict(frecuencia="e(5"), "paréntesis"),
    (dict(entidad="Tornillo"), "Entidad"), (dict(locacion="Almacén"), "Locación"),
])
def test_arrival_validation(kwargs, message):
    p = actividad0()
    values = dict(entidad="Pieza", locacion="Fila", cantidad="2", primera_vez="0", ocurrencias="INF", frecuencia="e(3)min")
    values.update(kwargs)
    with pytest.raises(ValueError, match=message):
        editar_arribo(p, None, **values)
    assert len(p.arribos) == 1


def test_names_are_canonical_and_renames_propagate():
    p = actividad0()
    editar_arribo(p, 0, "PIEZA", "fila", "3", "15", "10", "N(4,1)min")
    assert (p.arribos[0]["entidad"], p.arribos[0]["locacion"], p.arribos[0]["ocurrencias"]) == ("Pieza", "Fila", "10")
    assert not editar_arribo(p, 0, "Pieza", "Fila", "3", "15", "10", "N(4,1)min")
    editar(p, "locaciones", 1, "Maquina")
    assert p.procesos[0]["destino"] == "Maquina" and p.procesos[1]["locacion"] == "Maquina"
    with pytest.raises(ValueError):
        editar_proceso(p, None, "Pieza", "Fila", "Prensa")


def test_exit_position_and_arrival_position_are_cleaned():
    p = actividad0()
    p.posiciones_graficas["exit:0"] = [10.0, 10.0]
    p.posiciones_graficas[f"arrival:{p.arribos[0]['id']}"] = [0.0, 100.0]
    p.to_dict()
    editar_proceso(p, 1, "Pieza", "Prensa", "Fila")
    assert "exit:0" not in p.posiciones_graficas
    editar_proceso(p, 1, "Pieza", "Prensa", "exit")
    assert p.procesos[1]["destino"] == "EXIT"
    eliminar_arribo(p, 0)
    assert not any(k.startswith("arrival:") for k in p.posiciones_graficas)
    p.posiciones_graficas["exit:0"] = [10.0, 10.0]
    eliminar_proceso(p, 1)
    assert "exit:0" not in p.posiciones_graficas
    p.to_dict()


def test_suggested_entity():
    p = actividad0()
    editar(p, "entidades", None, "Caja")
    editar_proceso(p, 0, "Pieza", "Fila", "Prensa", salida="Caja")
    assert entidad_sugerida(p, "Fila") == "Pieza"
    assert entidad_sugerida(p, "Prensa") == "Caja"


# --------------------------------------------------
# Formularios
# --------------------------------------------------

def test_dialogs_create_edit_and_delete():
    app()
    p = actividad0()
    d = ArrivalDialog(None, p, locacion="Prensa")
    assert d.locacion.currentText() == "Prensa" and not d.borrar.isVisible()
    d.frecuencia.setText("")
    d.aplicar(False)
    assert d.error.isVisibleTo(d) and "Frecuencia" in d.error.text() and len(p.arribos) == 1
    d.frecuencia.setText("e(7)min")
    d.cantidad.plus.click()
    d.aplicar(False)
    assert d.result() == ArrivalDialog.DialogCode.Accepted
    assert (p.arribos[1]["locacion"], p.arribos[1]["cantidad"], p.arribos[1]["frecuencia"]) == ("Prensa", "2", "e(7)min")
    d = ProcessDialog(None, p, locacion="Prensa", destino="Fila")
    assert (d.entidad.currentText(), d.locacion.currentText(), d.destino.currentText()) == ("Pieza", "Prensa", "Fila")
    d.operacion.setText("wait 2 min")
    d.aplicar(False)
    assert p.procesos[-1]["destino"] == "Fila" and p.procesos[-1]["operacion"] == "wait 2 min"
    d = ProcessDialog(None, p, len(p.procesos) - 1)
    assert d.borrar.isVisibleTo(d) and d.operacion.text() == "wait 2 min"
    d.aplicar(True)
    assert len(p.procesos) == 2
    empty = Project()
    d = ArrivalDialog(None, empty)
    assert not d.guardar.isEnabled() and "entidad" in d.error.text()


# --------------------------------------------------
# Lienzo
# --------------------------------------------------

@pytest.fixture
def canvas(monkeypatch):
    application = app()
    w = WorkspacePage()
    w.resize(1200, 820)
    project = actividad0()
    # Locaciones separadas, como las acomodaría un usuario, para que las flechas se vean.
    project.posiciones_graficas[project.clave_grafica("location", 0)] = [250.0, 100.0]
    project.posiciones_graficas[project.clave_grafica("location", 1)] = [650.0, 320.0]
    project.posiciones_graficas["exit:0"] = [1000.0, 100.0]
    w.set_project(project)
    w.catalog_changed.connect(lambda: w.set_project(w.project))
    w.show()
    w.view.setTransform(QTransform.fromScale(.8, .8))
    w.view.centerOn(w.nodes["location", 0])
    application.processEvents()
    opened = []

    def fake_exec(dialog, fill=None):
        opened.append(dialog)
        if canvas_fill:
            canvas_fill[0](dialog)
            dialog.aplicar(False)
        return dialog.result()

    canvas_fill = []
    monkeypatch.setattr(flow_editor.FlowDialog, "exec", fake_exec)
    w.opened, w.fill = opened, canvas_fill
    yield w
    w.close()
    w.deleteLater()
    application.processEvents()


def scene_point(w, node, x=None, y=None):
    rect = node.body
    local = QPointF(rect.center().x() if x is None else x, rect.center().y() if y is None else y)
    return w.view.mapFromScene(node.mapToScene(local))


def test_toolbar_flow_row(canvas):
    w = canvas
    arrival, route = w.graph_buttons["Nuevo arribo"], w.graph_buttons["Nueva ruta"]
    assert arrival.y() == route.y() and arrival.x() != route.x()
    assert w.undo_button.y() > arrival.y() > w.graph_buttons["Original"].y()
    assert w.tool_strip.verticalScrollBar().maximum() == 0


def test_new_arrival_tool(canvas):
    w = canvas
    w.graph_buttons["Nuevo arribo"].click()
    w.fill.append(lambda d: d.frecuencia.setText("e(10)min"))
    QTest.mouseClick(w.view.viewport(), Qt.LeftButton, pos=scene_point(w, w.nodes["location", 1]))
    assert w.opened[-1].locacion.currentText() == "Prensa"
    assert len(w.project.arribos) == 2 and w.project.arribos[1]["locacion"] == "Prensa"
    assert w.graph_buttons["Nuevo arribo"].isChecked()
    assert ("arrival", 1) in w.nodes
    # Sobre un arribo existente, lo edita.
    QTest.mouseClick(w.view.viewport(), Qt.LeftButton, pos=scene_point(w, w.nodes["arrival", 0]))
    assert w.opened[-1].indice == 0
    assert len(w.undo_stack) == 2
    w.undo()
    w.undo()
    assert len(w.project.arribos) == 1 and w.project.arribos[0]["frecuencia"] == "e(5)min"


def drag(w, a, b):
    viewport = w.view.viewport()
    QTest.mousePress(viewport, Qt.LeftButton, pos=a)
    for k in range(1, 6):
        p = a + (b - a) * k / 5
        QApplication.sendEvent(viewport, QMouseEvent(QEvent.MouseMove, QPointF(p), QPointF(viewport.mapToGlobal(p)),
                                                     Qt.NoButton, Qt.LeftButton, Qt.NoModifier))
    QTest.mouseRelease(viewport, Qt.LeftButton, pos=b)
    QApplication.processEvents()


def test_new_route_by_dragging(canvas):
    w = canvas
    w.graph_buttons["Nueva ruta"].click()
    w.fill.append(lambda d: d.operacion.setText("wait 1 min"))
    drag(w, scene_point(w, w.nodes["location", 1]), scene_point(w, w.nodes["location", 0]))
    d = w.opened[-1]
    assert (d.locacion.currentText(), d.destino.currentText()) == ("Prensa", "Fila")
    assert w.project.procesos[-1]["destino"] == "Fila" and len(w.project.procesos) == 3
    assert not [i for i in w.scene.items() if i.__class__.__name__ == "QGraphicsLineItem"]
    # Hasta EXIT. El lienzo se reconstruye tras cada cambio: se vuelven a leer los bloques.
    drag(w, scene_point(w, w.nodes["location", 0]), scene_point(w, w.nodes["exit", 0]))
    assert w.opened[-1].destino.currentText() == "EXIT"
    # Clic sin arrastrar: destino por defecto EXIT, se elige en el formulario.
    w.fill[0] = lambda d: d.destino.setCurrentText("Prensa")
    QTest.mouseClick(w.view.viewport(), Qt.LeftButton, pos=scene_point(w, w.nodes["location", 0]))
    assert w.project.procesos[-1]["locacion"] == "Fila" and w.project.procesos[-1]["destino"] == "Prensa"
    assert w.graph_buttons["Nueva ruta"].isChecked()


def connection(w, process_id=None, arrival=False):
    for c in w.connections:
        if (arrival and c.arrival_id) or (process_id and process_id in c.processes):
            return c
    raise AssertionError("Sin flecha")


def midpoint(w, conn):
    return w.view.mapFromScene(conn.path().pointAtPercent(.5))


def test_eraser_removes_arrivals_and_routes_with_undo(canvas, monkeypatch):
    monkeypatch.setattr("src.promodel_next.ui.removal.confirm",lambda *a:True)
    w = canvas
    w.graph_buttons["Borrar componente"].click()
    first = w.project.procesos[0]["id"]
    QTest.mouseClick(w.view.viewport(), Qt.LeftButton, pos=midpoint(w, connection(w, first)))
    assert [p["id"] for p in w.project.procesos] != [] and first not in [p["id"] for p in w.project.procesos]
    QTest.mouseClick(w.view.viewport(), Qt.LeftButton, pos=scene_point(w, w.nodes["arrival", 0]))
    assert not w.project.arribos
    w.undo()
    w.undo()
    assert len(w.project.arribos) == 1 and w.project.procesos[0]["id"] == first
    # Una flecha que agrupa dos rutas pregunta cuál borrar.
    editar_proceso(w.project, None, "Pieza", "Fila", "Prensa", "wait 3 min")
    w.set_project(w.project)
    conn = connection(w, first)
    assert len(conn.processes) == 2
    monkeypatch.setattr(w, "pick_process", lambda c, p, t: c.processes[1])
    QTest.mouseClick(w.view.viewport(), Qt.LeftButton, pos=midpoint(w, conn))
    assert [p["id"] for p in w.project.procesos if p["locacion"] == "Fila"] == [first]


def test_double_click_edits_arrival_and_route(canvas):
    w = canvas
    w.graph_exit()
    QTest.mouseDClick(w.view.viewport(), Qt.LeftButton, pos=scene_point(w, w.nodes["arrival", 0]))
    assert isinstance(w.opened[-1], ArrivalDialog) and w.opened[-1].indice == 0
    second = w.project.procesos[1]["id"]
    QTest.mouseDClick(w.view.viewport(), Qt.LeftButton, pos=midpoint(w, connection(w, second)))
    assert isinstance(w.opened[-1], ProcessDialog) and w.opened[-1].indice == 1


# --------------------------------------------------
# Tablas
# --------------------------------------------------

@pytest.mark.parametrize("key", ["arribos", "procesos"])
def test_tables_open_flow_dialogs(key, monkeypatch):
    app()
    page = TablePage(key)
    assert not page.add_button.isEnabled()
    p = actividad0()
    page.set_project(p)
    assert page.add_button.isEnabled() and "Doble clic" in page.note.text()
    changes = []
    page.record_changed.connect(lambda: changes.append(1))

    def fake_exec(dialog):
        if key == "arribos" and dialog.indice is None:
            dialog.frecuencia.setText("e(9)min")
        dialog.aplicar(False)
        return dialog.result()

    monkeypatch.setattr(flow_editor.FlowDialog, "exec", fake_exec)
    page.add_button.click()
    assert changes and len(getattr(p, key)) == (2 if key == "arribos" else 3)
    page.set_project(p)
    index = page.table.model().index(0, 0)
    page.edit_flow(index)
    assert len(changes) == 1  # sin cambios, no se marca el proyecto


def test_route_between_close_neighbours_is_clickable(monkeypatch):
    """Con la disposición automática (16 px entre locaciones) la flecha se puede pulsar."""
    application = app()
    w = WorkspacePage()
    w.resize(1200, 820)
    w.set_project(actividad0())
    w.show()
    w.view.setTransform(QTransform.fromScale(2, 2))
    fila, prensa = w.nodes["location", 0], w.nodes["location", 1]
    assert prensa.x() - (fila.x() + fila.body.width()) == 16
    w.view.centerOn(prensa)
    application.processEvents()
    conn = connection(w, w.project.procesos[0]["id"])
    gap = QPointF(fila.x() + fila.body.width() + 8, fila.y() + fila.body.height() / 2)
    assert w.view.itemAt(w.view.mapFromScene(gap)) is conn
    w.close()

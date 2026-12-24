"""VB17 · Tamaño de región, correa y medidor; deshacer y rehacer en el lienzo."""
import json

import pytest
from PySide6.QtCore import QEvent, QPoint, QPointF, Qt
from PySide6.QtGui import QMouseEvent, QTransform
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication

from src.promodel_next.io.project_file import load_project, save_project
from src.promodel_next.models.builder import editar
from src.promodel_next.models.graphics import (CARD_HEIGHT, CARD_WIDTH, GLYPH_SCALE, MIN_EXTENTS,
    NORMALIZED, RESIZABLE, item_extent, item_to_card, place, resize, resize_handle, validate)
from src.promodel_next.models.project import SCHEMA_VERSION, Project
from src.promodel_next.ui.pages.workspace_page import WorkspacePage
from src.promodel_next.ui.widgets.composer import Composer


def app():
    return QApplication.instance() or QApplication([])


# --------------------------------------------------
# Modelo
# --------------------------------------------------

@pytest.mark.parametrize("kind", RESIZABLE)
def test_resize_keeps_top_left_and_limits(kind):
    item = [kind, *place(kind, 120, 47), ""]
    cx, cy = item_to_card(item)
    w, h = item_extent(item)
    left, top = cx - w, cy - h
    resize(item, left + 70, top + 30)
    assert len(item) == 6
    nx, ny = item_to_card(item)
    nw, nh = item_extent(item)
    assert (nx - nw, ny - nh) == pytest.approx((left, top), abs=.05)
    assert (2 * nw, 2 * nh) == pytest.approx((70, 30), abs=.05)
    # Nunca baja del mínimo ni sale de la tarjeta.
    resize(item, left - 50, top - 50)
    mw, mh = MIN_EXTENTS[kind]
    assert item_extent(item) == pytest.approx((mw * GLYPH_SCALE, mh * GLYPH_SCALE), abs=.05)
    resize(item, CARD_WIDTH + 80, CARD_HEIGHT + 80)
    x, y = item_to_card(item)
    w, h = item_extent(item)
    assert x + w <= CARD_WIDTH + .05 and y + h <= CARD_HEIGHT + .05
    validate({"items": [item]}, True)
    assert resize_handle(item) == pytest.approx((x + w, y + h))


def test_size_validation_and_schema():
    with pytest.raises(ValueError):
        resize(["Estado", 5000, 5000, ""], 10, 10)
    assert resize_handle(["Estado", 5000, 5000, ""]) is None
    with pytest.raises(ValueError):
        validate({"items": [["Estado", 5000, 5000, "", 100, 100]]}, True)
    with pytest.raises(ValueError):
        validate({"items": [["Región", 5000, 5000, "", 0, 100]]}, True)
    with pytest.raises(ValueError):
        validate({"items": [["Región", 5000, 5000, "", 10]]}, True)
    assert SCHEMA_VERSION >= 8


def test_v7_file_opens_and_sizes_roundtrip(tmp_path):
    p = Project()
    editar(p, "locaciones", None, "Fila")
    uid = p.locaciones[0]["id"]
    old = [["Región", 5000, 5000, ""], ["Estado", 2000, 3000, ""]]
    data = p.to_dict()
    data["version_esquema"] = 7
    data["proyecto"]["graficos"] = {uid: {"items": old}}
    path = tmp_path / "v7.pmnext"
    path.write_text(json.dumps(data), encoding="utf-8")
    project = load_project(path)
    assert project.graficos[uid]["items"] == old
    resize(project.graficos[uid]["items"][0], 200, 80)
    save_project(project, path)
    saved = json.loads(path.read_text(encoding="utf-8"))
    assert saved["version_esquema"] == SCHEMA_VERSION
    assert load_project(path).graficos[uid]["items"] == project.graficos[uid]["items"]
    assert len(saved["proyecto"]["graficos"][uid]["items"][0]) == 6


# --------------------------------------------------
# Lienzo
# --------------------------------------------------

@pytest.fixture
def canvas():
    application = app()
    w = WorkspacePage()
    p = Project()
    editar(p, "locaciones", None, "Fila")
    editar(p, "locaciones", None, "Prensa")
    editar(p, "entidades", None, "Pieza")
    w.resize(1100, 800)
    w.set_project(p)
    w.catalog_changed.connect(lambda: w.set_project(w.project))
    w.show()
    w.activateWindow()
    w.view.setTransform(QTransform.fromScale(1.5, 1.5))
    w.view.centerOn(w.nodes["location", 0])
    application.processEvents()
    yield w
    w.close()
    w.deleteLater()
    application.processEvents()


def node(w, i=0):
    return w.nodes["location", i]


def at(w, x, y, i=0):
    return w.view.mapFromScene(node(w, i).mapToScene(QPointF(x, y)))


def click(w, x, y):
    QTest.mouseClick(w.view.viewport(), Qt.LeftButton, pos=at(w, x, y))


def drag(w, start, end, steps=4):
    """Arrastre real con el botón presionado durante el movimiento."""
    viewport = w.view.viewport()
    a, b = at(w, *start), at(w, *end)
    QTest.mousePress(viewport, Qt.LeftButton, pos=a)
    for k in range(1, steps + 1):
        p = a + (b - a) * k / steps
        event = QMouseEvent(QEvent.MouseMove, QPointF(p), QPointF(viewport.mapToGlobal(p)),
                            Qt.NoButton, Qt.LeftButton, Qt.NoModifier)
        QApplication.sendEvent(viewport, event)
    QTest.mouseRelease(viewport, Qt.LeftButton, pos=b)
    QApplication.processEvents()


def items(w, i=0):
    uid = w.project.locaciones[i]["id"]
    return w.project.graficos.get(uid, {}).get("items", [])


def test_toolbar_has_undo_redo_row(canvas):
    w = canvas
    assert not w.undo_button.isEnabled() and not w.redo_button.isEnabled()
    assert w.undo_button.y() == w.redo_button.y() and w.undo_button.x() != w.redo_button.x()
    assert w.undo_button.y() > max(b.y() for b in w.graph_buttons.values() if b.parent() is w.graph_panel)
    assert w.tool_strip.verticalScrollBar().maximum() == 0
    assert "Ctrl+Z" in w.undo_button.toolTip() and "Ctrl+Y" in w.redo_button.toolTip()


def test_resize_region_on_canvas_and_undo(canvas):
    w = canvas
    w.graph_buttons["Región"].click()
    click(w, 80, 47)
    w.choose_graph_tool(None)
    click(w, 80, 47)
    assert w.graph_index == 0
    hx, hy = resize_handle(items(w)[0])
    # El asa responde aunque el clic caiga unos píxeles de pantalla fuera de ella.
    offset = 10 / w.view.transform().m11()
    drag(w, (hx - offset, hy - offset), (hx + 40, hy + 15), steps=6)
    region = items(w)[0]
    assert len(region) == 6
    width, height = (2 * e for e in item_extent(region))
    assert width == pytest.approx(36 * GLYPH_SCALE + 40, abs=1.5)
    assert height == pytest.approx(26 * GLYPH_SCALE + 15, abs=1.5)
    # Todo el arrastre de tamaño es un solo paso.
    assert len(w.undo_stack) == 2
    w.undo()
    assert len(items(w)[0]) == 4
    w.redo()
    assert items(w)[0] == region


def test_undo_redo_add_move_erase(canvas):
    w = canvas
    w.graph_buttons["Punto de entidad"].click()
    click(w, 40, 40)
    first = [list(i) for i in items(w)]
    w.choose_graph_tool(None)
    drag(w, (40, 40), (200, 60), steps=8)
    moved = [list(i) for i in items(w)]
    w.graph_buttons["Borrar componente"].click()
    click(w, 200, 60)
    assert items(w) == [] and len(w.undo_stack) == 3
    w.undo()
    assert items(w) == moved
    w.undo()
    assert items(w) == first
    w.undo()
    assert items(w) == [] and not w.undo_button.isEnabled()
    w.redo()
    w.redo()
    assert items(w) == moved and w.redo_button.isEnabled()
    # Una operación nueva descarta lo que quedaba por rehacer.
    w.graph_buttons["Estado"].click()
    click(w, 120, 30)
    assert not w.redo_stack and not w.redo_button.isEnabled()


def test_shortcuts_and_node_move(canvas):
    w = canvas
    key = w.project.clave_grafica("location", 0)
    before = [node(w).pos().x(), node(w).pos().y()]
    drag(w, (60, 20), (140, 60), steps=5)
    after = w.project.posiciones_graficas[key]
    assert after != before and len(w.undo_stack) == 1
    w.view.setFocus()
    QTest.keyClick(w.view.viewport(), Qt.Key_Z, Qt.ControlModifier)
    assert [node(w).pos().x(), node(w).pos().y()] == pytest.approx(before)
    QTest.keyClick(w.view.viewport(), Qt.Key_Y, Qt.ControlModifier)
    assert w.project.posiciones_graficas[key] == after


def test_figure_assignment_and_external_change_are_steps(canvas):
    w = canvas
    uid = w.project.locaciones[0]["id"]
    w.choose_graph_tool("box")
    click(w, 100, 47)
    assert w.project.figuras[uid] == "box" and len(w.undo_stack) == 1
    w.graph_exit()
    # Un cambio hecho desde un formulario o una tabla también se puede deshacer.
    w.project.graficos[uid] = {"color": "#336699"}
    w.set_project(w.project)
    assert len(w.undo_stack) == 2
    w.undo()
    assert uid not in w.project.graficos
    w.undo()
    assert uid not in w.project.figuras


def test_history_preserves_catalog_and_resets_on_project_change(canvas):
    w = canvas
    w.graph_buttons["Estado"].click()
    click(w, 60, 47)
    assert w.undo_stack
    editar(w.project, "locaciones", None, "Nueva")
    w.set_project(w.project)
    assert w.undo_stack and w.undo_button.isEnabled()
    w.undo()
    assert all(row["nombre"]!="Nueva" for row in w.project.locaciones)
    w.redo()
    assert w.project.locaciones[-1]["nombre"]=="Nueva"
    w.graph_buttons["Estado"].click()
    click(w, 60, 47)
    assert w.undo_stack
    other = Project()
    editar(other, "locaciones", None, "Otra")
    w.set_project(other)
    assert not w.undo_stack and not w.redo_stack


def test_history_is_bounded(canvas):
    w = canvas
    w.graph_buttons["Estado"].click()
    for k in range(w.HISTORY_LIMIT + 5):
        click(w, 20 + (k % 20) * 10, 20 + (k // 20) * 12)
    assert len(w.undo_stack) == w.HISTORY_LIMIT


# --------------------------------------------------
# Editor de formularios
# --------------------------------------------------

def test_composer_resize_handle():
    application = app()
    d = Composer(None, "box", {"items": [["Correa / fila", *place("Correa / fila", 80, 50), ""]]}, True, "Fila")
    d.show()
    application.processEvents()
    board = d.board

    def pt(x, y):
        return QPoint(round(board.CARD_PAD + x * board.CARD_SCALE), round(board.CARD_PAD + y * board.CARD_SCALE))

    QTest.mouseClick(board, Qt.LeftButton, pos=pt(80, 50))
    assert board.index == 0
    hx, hy = resize_handle(d.spec["items"][0])
    QTest.mousePress(board, Qt.LeftButton, pos=pt(hx, hy))
    QTest.mouseMove(board, pt(hx + 50, hy + 4))
    QTest.mouseRelease(board, Qt.LeftButton, pos=pt(hx + 50, hy + 4))
    belt = d.spec["items"][0]
    assert len(belt) == 6
    assert 2 * item_extent(belt)[0] == pytest.approx(40 * GLYPH_SCALE + 50, abs=1)
    # Arrastrar desde el centro sigue moviendo sin cambiar el tamaño.
    size = belt[4:]
    cx, cy = item_to_card(belt)
    QTest.mousePress(board, Qt.LeftButton, pos=pt(cx, cy))
    QTest.mouseMove(board, pt(cx - 30, cy))
    QTest.mouseRelease(board, Qt.LeftButton, pos=pt(cx - 30, cy))
    assert d.spec["items"][0][4:] == size
    assert item_to_card(d.spec["items"][0])[0] == pytest.approx(cx - 30, abs=.6)
    d.close()

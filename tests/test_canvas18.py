"""VB18 · Tamaño de las locaciones."""
import json

import pytest
from PySide6.QtCore import QEvent, QPointF, QRectF, Qt
from PySide6.QtGui import QMouseEvent, QTransform
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication

from src.promodel_next.io.project_file import load_project, save_project
from src.promodel_next.models.builder import editar
from src.promodel_next.models.graphics import (CARD_HEIGHT, CARD_MAX, CARD_MIN, CARD_WIDTH, FIGURE_CENTER,
    FIGURE_ORIGIN, FIGURE_SCALE, card_size, figure_box, figure_center, figure_to_item, item_extent,
    item_to_card, place, resize, resized_card, set_card_size, text_width, validate)
from src.promodel_next.models.project import SCHEMA_VERSION, Project
from src.promodel_next.ui.pages.workspace_page import WorkspacePage
from src.promodel_next.ui.widgets.composer import Composer


def app():
    return QApplication.instance() or QApplication([])


# --------------------------------------------------
# Modelo
# --------------------------------------------------

def test_default_card_matches_previous_layout():
    assert figure_box() == (FIGURE_ORIGIN[0], FIGURE_ORIGIN[1], FIGURE_SCALE * 100)
    assert figure_center() == FIGURE_CENTER
    assert text_width() == 124 and text_width(has_figure=False) == 140
    assert card_size({}) == (CARD_WIDTH, CARD_HEIGHT) == CARD_MIN


def test_card_size_limits_and_validation():
    spec = {}
    set_card_size(spec, 10, 10)
    assert "tamano" not in spec
    set_card_size(spec, 5000, 5000)
    assert spec["tamano"] == list(CARD_MAX)
    set_card_size(spec, 400.4, 150.6)
    assert spec["tamano"] == [400, 151]
    validate(spec, True)
    for bad in ([243, 100], [400, 361], [400.0, 150], [400], "400x150"):
        with pytest.raises(ValueError):
            validate({"tamano": bad}, True)
    with pytest.raises(ValueError):
        validate({"tamano": [400, 150]}, False)
    assert SCHEMA_VERSION >= 9


def test_resized_card_moves_figure_components_with_figure():
    on_figure = ["Punto de entidad", *figure_to_item(12, 88), ""]
    on_text = ["Estado", *place("Estado", 40, 70), ""]
    region = ["Región", *place("Región", 60, 30), ""]
    resize(region, 100, 50)
    spec = {"items": [on_figure, on_text, region], "color": "#123456"}
    original = json.loads(json.dumps(spec))
    new = resized_card(spec, 480, 220)
    assert spec == original
    assert new["tamano"] == [480, 220] and new["color"] == "#123456"
    size = card_size(new)
    fx, fy, side = figure_box(size)
    # El punto sigue en la misma esquina de la figura.
    assert item_to_card(new["items"][0], size) == pytest.approx((fx + .12 * side, fy + .88 * side), abs=.05)
    # Lo que no estaba sobre la figura acompaña a los textos: misma distancia al
    # borde izquierdo, mismo desplazamiento vertical que los textos y mismo tamaño.
    dy = (220 - CARD_HEIGHT) / 2
    for old, moved in ((on_text, new["items"][1]), (region, new["items"][2])):
        ox, oy = item_to_card(old)
        assert item_to_card(moved, size) == pytest.approx((ox, oy + dy), abs=.05)
    assert item_extent(new["items"][2], surface=size) == pytest.approx(item_extent(region), abs=.05)
    # Volver al tamaño original devuelve la figura y sus puntos a su lugar.
    back = resized_card(new, CARD_WIDTH, CARD_HEIGHT)
    assert "tamano" not in back
    assert item_to_card(back["items"][0]) == pytest.approx(item_to_card(on_figure), abs=.05)
    assert item_to_card(back["items"][1]) == pytest.approx(item_to_card(on_text), abs=.05)


def test_schema8_file_opens_and_saves_as_9(tmp_path):
    p = Project()
    editar(p, "locaciones", None, "Fila")
    uid = p.locaciones[0]["id"]
    data = p.to_dict()
    data["version_esquema"] = 8
    data["proyecto"]["graficos"] = {uid: {"items": [["Región", 5000, 5000, "", 2000, 3000]]}}
    path = tmp_path / "v8.pmnext"
    path.write_text(json.dumps(data), encoding="utf-8")
    project = load_project(path)
    project.graficos[uid] = resized_card(project.graficos[uid], 500, 200)
    save_project(project, path)
    saved = json.loads(path.read_text(encoding="utf-8"))
    assert saved["version_esquema"] == SCHEMA_VERSION
    assert saved["proyecto"]["graficos"][uid]["tamano"] == [500, 200]


# --------------------------------------------------
# Lienzo
# --------------------------------------------------

@pytest.fixture
def canvas():
    application = app()
    w = WorkspacePage()
    p = Project()
    editar(p, "locaciones", None, "Fila")
    p.figuras[p.locaciones[0]["id"]] = "rack"
    w.resize(1200, 820)
    w.set_project(p)
    w.catalog_changed.connect(lambda: w.set_project(w.project))
    w.show()
    w.activateWindow()
    w.view.setTransform(QTransform.fromScale(1.2, 1.2))
    w.view.centerOn(w.nodes["location", 0])
    application.processEvents()
    yield w
    w.close()
    w.deleteLater()
    application.processEvents()


def view_point(w, x, y):
    return w.view.mapFromScene(w.nodes["location", 0].mapToScene(QPointF(x, y)))


def drag(w, start, end, steps=5):
    viewport = w.view.viewport()
    a, b = view_point(w, *start), view_point(w, *end)
    QTest.mousePress(viewport, Qt.LeftButton, pos=a)
    for k in range(1, steps + 1):
        p = a + (b - a) * k / steps
        QApplication.sendEvent(viewport, QMouseEvent(QEvent.MouseMove, QPointF(p), QPointF(viewport.mapToGlobal(p)),
                                                     Qt.NoButton, Qt.LeftButton, Qt.NoModifier))
    QTest.mouseRelease(viewport, Qt.LeftButton, pos=b)
    QApplication.processEvents()


def test_resize_card_on_canvas_undo_and_reopen(canvas, tmp_path):
    w = canvas
    uid = w.project.locaciones[0]["id"]
    w.choose_graph_tool(None)
    QTest.mouseClick(w.view.viewport(), Qt.LeftButton, pos=view_point(w, 60, 20))
    node = w.nodes["location", 0]
    assert node.editing
    drag(w, (CARD_WIDTH, CARD_HEIGHT), (430, 190), steps=8)
    node = w.nodes["location", 0]
    assert node.surface() == (430, 190)
    assert w.project.graficos[uid]["tamano"] == [430, 190]
    assert len(w.undo_stack) == 1
    # Un componente en el extremo de la tarjeta grande queda ahí.
    w.graph_buttons["Estado"].click()
    QTest.mouseClick(w.view.viewport(), Qt.LeftButton, pos=view_point(w, 415, 178))
    item = w.project.graficos[uid]["items"][0]
    assert item_to_card(item, (430, 190)) == pytest.approx((415, 178), abs=1.2)
    path = tmp_path / "Grande.pmnext"
    save_project(w.project, path)
    reopened = load_project(path)
    w.set_project(reopened)
    QApplication.processEvents()
    assert w.nodes["location", 0].surface() == (430, 190)
    # Deshacer el tamaño en el proyecto abierto: primero hay que volver a cambiarlo.
    w.view.centerOn(w.nodes["location", 0])
    w.choose_graph_tool(None)
    QTest.mouseClick(w.view.viewport(), Qt.LeftButton, pos=view_point(w, 60, 20))
    drag(w, (430, 190), (300, 120), steps=4)
    assert w.nodes["location", 0].surface() == (300, 120)
    w.undo()
    assert w.nodes["location", 0].surface() == (430, 190)
    w.redo()
    assert w.nodes["location", 0].surface() == (300, 120)


def test_new_locations_avoid_enlarged_card():
    application = app()
    p = Project()
    editar(p, "locaciones", None, "Grande")
    editar(p, "locaciones", None, "Vecina")
    editar(p, "locaciones", None, "Otra")
    uid = p.locaciones[0]["id"]
    p.graficos[uid] = set_card_size({}, 700, 340)
    p.posiciones_graficas[p.clave_grafica("location", 0)] = [250.0, 100.0]
    w = WorkspacePage()
    w.set_project(p)
    rects = [QRectF(n.pos(), QPointF(n.pos().x() + n.surface()[0], n.pos().y() + n.surface()[1]))
             for k, n in w.nodes.items() if k[0] == "location"]
    assert len(rects) == 3
    for i in range(3):
        for j in range(i + 1, 3):
            assert not rects[i].intersects(rects[j])
    w.close()


def test_default_projects_keep_previous_positions():
    p = Project()
    for name in ("A", "B", "C", "D"):
        editar(p, "locaciones", None, name)
    w = WorkspacePage()
    w.set_project(p)
    positions = [(n.pos().x(), n.pos().y()) for k, n in sorted(w.nodes.items()) if k[0] == "location"]
    assert positions == [(250, 100), (510, 100), (770, 100), (250, 260)]
    w.close()


# --------------------------------------------------
# Editor de formularios
# --------------------------------------------------

def test_composer_card_size_fields():
    application = app()
    spec = {"items": [["Punto de entidad", *figure_to_item(85, 16), ""]]}
    d = Composer(None, "rack", spec, True, "Fila")
    d.show()
    application.processEvents()
    before = d.board.size()
    d.card_spins[0].setValue(600)
    d.card_spins[1].setValue(300)
    assert d.spec["tamano"] == [600, 300]
    assert d.board.surface == (600, 300)
    assert d.board.width() <= d.board.MAX_BOARD[0] + 2 * d.board.CARD_PAD + 1
    assert d.board.height() <= d.board.MAX_BOARD[1] + 2 * d.board.CARD_PAD + 1
    assert d.board.size() != before
    fx, fy, side = figure_box((600, 300))
    assert item_to_card(d.spec["items"][0], (600, 300)) == pytest.approx((fx + .85 * side, fy + .16 * side), abs=.1)
    d.card_spins[0].setValue(CARD_WIDTH)
    d.card_spins[1].setValue(CARD_HEIGHT)
    assert "tamano" not in d.spec
    d.close()
    entity = Composer(None, "gear", {}, False)
    assert not entity.card_spins
    entity.close()

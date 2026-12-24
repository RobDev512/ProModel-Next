"""Ocho puntos para cambiar el tamaño con Seleccionar activo."""
import pytest
from PySide6.QtCore import QEvent, QPointF, Qt
from PySide6.QtGui import QMouseEvent
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication

from src.promodel_next.models.decoration import validate
from src.promodel_next.models.graphics import card_size
from src.promodel_next.ui.pages import decor
from src.promodel_next.ui.pages.resize_frame import LADOS
from test_manual import first_model
from test_motor03 import window


@pytest.fixture
def page(window):
    p = first_model("1")
    p.decoraciones = [dict(kind="Rectángulo", x=100, y=400, w=200, h=100, text="", color="#3388ff", size=16, png=""),
                      dict(kind="Texto", x=500, y=400, w=200, h=60, text="Entrada", color="#3388ff", size=20, png="")]
    window.set_project(p)
    window.navigation.setCurrentRow(2)
    window.resize(1400, 900)
    window.show()
    window.dirty = False
    yield window.workspace_page
    window.dirty = False


def layer(page, kind):
    return next(i for i in page.scene.items() if isinstance(i, decor.LayerItem) and i.d["kind"] == kind)


def choose(page, item):
    page.scene.clearSelection()
    item.setSelected(True)
    return {d.side: d for d in page.resize_frame.dots}


def drag(page, dot, dx, dy, key=Qt.KeyboardModifier.NoModifier):
    """Arrastre real con el ratón sobre la vista."""
    view = page.view
    view.centerOn(dot.pos())
    a = view.mapFromScene(dot.pos())
    b = view.mapFromScene(dot.pos()+QPointF(dx, dy))
    port = view.viewport()
    QTest.mousePress(port, Qt.MouseButton.LeftButton, key, a)
    for point in ((a+b)/2, b):
        QApplication.sendEvent(port, QMouseEvent(QEvent.Type.MouseMove, QPointF(point), QPointF(port.mapToGlobal(point)),
                                                 Qt.MouseButton.NoButton, Qt.MouseButton.LeftButton, key))
    QTest.mouseRelease(port, Qt.MouseButton.LeftButton, key, b)


def location(page, name="Prensa"):
    return next(n for n in page.nodes.values() if n.kind == "location" and n.name == name)


def test_eight_dots_only_for_one_resizable_element(page):
    assert set(choose(page, location(page))) == set(LADOS)
    layer(page, "Texto").setSelected(True)
    assert not page.resize_frame.dots
    others = [n for n in page.nodes.values() if n.kind != "location"]
    assert others
    for node in others:
        assert not choose(page, node)


@pytest.mark.parametrize("side", LADOS)
def test_shape_keeps_the_opposite_side(page, window, side):
    item = layer(page, "Rectángulo")
    dots = choose(page, item)
    before = page.resize_frame.rect()
    drag(page, dots[side], 40*side[0], 30*side[1])
    after = page.resize_frame.rect()
    assert after.width() == pytest.approx(before.width()+40*abs(side[0]), abs=3)
    assert after.height() == pytest.approx(before.height()+30*abs(side[1]), abs=3)
    assert (after.right() if side[0] < 0 else after.left()) == pytest.approx(before.right() if side[0] < 0 else before.left(), abs=1)
    assert (after.bottom() if side[1] < 0 else after.top()) == pytest.approx(before.bottom() if side[1] < 0 else before.top(), abs=1)
    assert all(type(item.d[k]) is int for k in "xywh") and window.dirty
    validate(window.project.decoraciones)


def test_limits_and_proportion(page, window):
    item = layer(page, "Rectángulo")
    drag(page, choose(page, item)[1, 1], -500, -500)
    assert (item.d["w"], item.d["h"], item.d["x"], item.d["y"]) == (24, 24, 100, 400)
    page.undo()
    item = layer(page, "Rectángulo")
    drag(page, choose(page, item)[1, 1], 100, 0, Qt.KeyboardModifier.ShiftModifier)
    assert item.d["w"]/item.d["h"] == pytest.approx(2, abs=.02) and item.d["w"] > 280


def test_text_scales_from_corners_only(page):
    item = layer(page, "Texto")
    drag(page, choose(page, item)[1, 0], 100, 0)
    assert item.d["size"] == 20
    drag(page, choose(page, item)[1, 1], item.d["w"], item.d["h"])
    assert 38 <= item.d["size"] <= 41


def test_location_grows_moves_and_is_one_undo_step(page, window):
    node = location(page)
    before = (node.x(), node.y(), *node.surface())
    steps = len(page.undo_stack)
    drag(page, choose(page, node)[-1, -1], -80, -60)
    w, h = node.surface()
    assert w > before[2]+70 and h > before[3]+50
    assert node.x()+w == pytest.approx(before[0]+before[2], abs=1) and node.y()+h == pytest.approx(before[1]+before[3], abs=1)
    assert card_size(node.spec) == (w, h) and len(page.undo_stack) == steps+1 and window.dirty
    page.undo()
    node = location(page)
    assert (node.x(), node.y(), *node.surface()) == pytest.approx(before)
    assert not page.resize_frame.dots
    page.redo()
    assert location(page).surface() == (w, h)


def test_location_never_goes_below_its_minimum(page):
    node = location(page)
    x, y = node.x(), node.y()
    drag(page, choose(page, node)[-1, -1], 400, 300)
    assert node.surface() == card_size({}) or node.surface() == card_size(None)
    assert (node.x(), node.y()) == pytest.approx((x, y), abs=1)


def test_dots_follow_the_element_and_hide_while_drawing(page):
    node = location(page)
    dots = choose(page, node)
    node.setPos(node.x()+48, node.y()+24)
    assert dots[-1, -1].pos() == node.pos()
    page.choose_graph_tool("box")
    assert not page.resize_frame.dots
    page.graph_exit()
    assert not page.resize_frame.dots or page.resize_frame.target is node


def test_moving_still_works(page):
    item = layer(page, "Rectángulo")
    choose(page, item)
    x = item.x()
    view = page.view
    view.centerOn(item)
    a = view.mapFromScene(item.pos()+QPointF(100, 50))
    port = view.viewport()
    QTest.mousePress(port, Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier, a)
    b = a+view.mapFromScene(QPointF(60, 0))-view.mapFromScene(QPointF(0, 0))
    QApplication.sendEvent(port, QMouseEvent(QEvent.Type.MouseMove, QPointF(b), QPointF(port.mapToGlobal(b)),
                                             Qt.MouseButton.NoButton, Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier))
    QTest.mouseRelease(port, Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier, b)
    assert item.x() == pytest.approx(x+60, abs=4) and (item.d["w"], item.d["h"]) == (200, 100)
    assert page.resize_frame.dots[0].pos() == item.pos()

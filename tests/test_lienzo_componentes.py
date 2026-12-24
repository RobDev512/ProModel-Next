"""VB16 · Componentes en toda la tarjeta y esquema 7 normalizado."""
import hashlib
import json
import shutil
from pathlib import Path

import pytest
from PySide6.QtCore import Qt, QPoint, QPointF, QRectF
from PySide6.QtGui import QColor, QImage, QPainter, QPen, QTransform
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication

from src.promodel_next.io.project_file import load_project, save_project
from src.promodel_next.models import graphics
from src.promodel_next.models.builder import editar
from src.promodel_next.models.graphics import (CARD_HEIGHT, CARD_WIDTH, NORMALIZED, TOOLS,
    extent, figure_to_card, figure_to_item, item_to_card, place, validate)
from src.promodel_next.models.project import SCHEMA_VERSION, Project
from src.promodel_next.ui.pages.workspace_page import WorkspacePage
from src.promodel_next.ui.widgets.composer import Composer, artwork, render_card

ROOT = Path(__file__).resolve().parents[1]
EXAMPLES = ROOT / "src/promodel_next/ayuda/ejemplos"
# Componentes de Fila en PruebaVisualBuilderV5 (esquema 6). Se incluyen aquí porque
# los ejemplos de prueba no forman parte del repositorio.
V5_ITEMS = [["Punto de entidad", 81, 87, ""], ["Punto de entidad", 12, 88, ""],
            ["Punto de entidad", 14, 17, ""], ["Punto de entidad", 85, 16, ""],
            ["Contador", 47, 89, ""]]


def legacy_v6_file(path):
    """Proyecto de esquema 6 equivalente a la Fila de V5, escrito en disco."""
    p = Project()
    editar(p, "locaciones", None, "Fila", "INF")
    editar(p, "locaciones", None, "Prensa")
    uid = p.locaciones[0]["id"]
    p.figuras[uid] = "rack"
    data = p.to_dict()
    data["version_esquema"] = 6
    data["proyecto"]["graficos"] = {uid: {"width": 100, "angle": 0, "items": V5_ITEMS}}
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    return path


def app():
    return QApplication.instance() or QApplication([])


# --------------------------------------------------
# Referencia VB15: dibujo de componentes en el recuadro de figura.
# --------------------------------------------------

def vb15_render(q, spec):
    """Copia del dibujo de componentes de VB15 (sin figura) para comparar píxeles."""
    from PySide6.QtGui import QFont
    q.save()
    q.translate(150, 1)
    q.scale(.92, .92)
    q.setRenderHint(QPainter.Antialiasing)
    font = QFont("Segoe UI")
    font.setPixelSize(10)
    font.setBold(True)
    for kind, x, y, text in spec.get("items", []):
        q.save()
        q.translate(x, y)
        q.setFont(font)
        q.setPen(QPen(QColor("white"), 1))
        q.setBrush(QColor("#142438"))
        if kind == "Punto de entidad":
            q.fillRect(-6, -6, 12, 12, QColor("#dc2626"))
            q.setPen(QPen(QColor("white"), 2))
            q.drawLine(-5, -5, 5, 5)
            q.drawLine(-5, 5, 5, -5)
        elif kind == "Estado":
            q.setBrush(QColor("#3585ff"))
            q.drawEllipse(-6, -6, 12, 12)
        elif kind == "Región":
            q.setBrush(Qt.NoBrush)
            q.setPen(QPen(QColor("#39cfe8"), 1.5, Qt.DashLine))
            q.drawRect(-18, -13, 36, 26)
        elif kind == "Medidor":
            # Mismas coordenadas VB15 con el perfil redondeado de VB22.
            q.drawRoundedRect(QRectF(-5,-11,10,22),5,5)
            q.setPen(Qt.NoPen)
            q.setBrush(QColor("#2dd4bf"))
            q.drawRoundedRect(QRectF(-4,0,8,10),4,4)
        elif kind == "Correa / fila":
            q.drawRect(-20, -5, 40, 10)
            for n in range(-16, 20, 4):
                q.drawLine(n, -5, n, 5)
        else:
            label = text if kind == "Etiqueta" else "00"
            width = min(96, q.fontMetrics().horizontalAdvance(label) + 6)
            box = QRectF(-width / 2, -7, width, 14)
            q.drawRoundedRect(box, 2, 2)
            q.drawText(box, Qt.AlignCenter, q.fontMetrics().elidedText(label, Qt.ElideRight, width - 3))
        q.restore()
    q.restore()


def image(paint, scale=4):
    img = QImage(CARD_WIDTH * scale, CARD_HEIGHT * scale, QImage.Format_ARGB32)
    img.fill(QColor("#162339"))
    q = QPainter(img)
    q.scale(scale, scale)
    paint(q)
    q.end()
    return img


def differing_pixels(a, b, threshold=40):
    count = 0
    for y in range(a.height()):
        for x in range(a.width()):
            ca, cb = a.pixelColor(x, y), b.pixelColor(x, y)
            if max(abs(ca.red() - cb.red()), abs(ca.green() - cb.green()), abs(ca.blue() - cb.blue())) > threshold:
                count += 1
    return count


def test_legacy_drawing_is_pixel_equivalent():
    app()
    legacy = {"items": [[kind, x, y, "Texto" if kind == "Etiqueta" else ""]
                        for kind, (x, y) in zip(TOOLS, [(0, 0), (12, 88), (50, 50), (81, 87), (47, 89), (100, 100), (14, 17)])]}
    migrated = graphics.migrate_legacy(legacy)
    before = image(lambda q: vb15_render(q, legacy))
    after = image(lambda q: render_card(q, None, migrated))
    # Diferencias por debajo del umbral corresponden a suavizado subpíxel.
    assert differing_pixels(before, after) <= 3


def test_conversion_precision_and_bounds():
    worst = 0
    for x in range(101):
        for y in range(101):
            item = ["Estado", *figure_to_item(x, y), ""]
            px, py = item_to_card(item)
            ex, ey = figure_to_card(x, y)
            worst = max(worst, abs(px - ex), abs(py - ey))
            assert 0 <= item[1] <= NORMALIZED and 0 <= item[2] <= NORMALIZED
    assert worst < 0.013
    assert graphics.card_to_norm(0, 0) == [0, 0]
    assert graphics.card_to_norm(CARD_WIDTH, CARD_HEIGHT) == [NORMALIZED, NORMALIZED]


def test_relative_position_survives_future_resize():
    item = ["Estado", *place("Estado", 61, 23.5), ""]
    px, py = item_to_card(item)
    bx, by = item_to_card(item, (CARD_WIDTH * 2, CARD_HEIGHT * 3))
    assert by == pytest.approx(py * 3) and bx == pytest.approx(px * 2)


def test_place_keeps_whole_component_inside_card():
    for kind in TOOLS:
        label = 40 if kind in ("Etiqueta", "Contador") else None
        ex, ey = extent(kind, label)
        for corner in ((-30, -30), (CARD_WIDTH + 30, CARD_HEIGHT + 30), (0, CARD_HEIGHT)):
            px, py = item_to_card(["x", *place(kind, *corner, label), ""])
            assert ex - .05 <= px <= CARD_WIDTH - ex + .05
            assert ey - .05 <= py <= CARD_HEIGHT - ey + .05
    # Un punto interior se guarda donde se pulsó, incluso en la zona del nombre.
    assert item_to_card(["x", *place("Punto de entidad", 60, 45), ""]) == pytest.approx((60, 45), abs=.02)


def test_schema_validation():
    validate({"items": [["Estado", NORMALIZED, 0, ""]]}, True)
    with pytest.raises(ValueError):
        validate({"items": [["Estado", NORMALIZED + 1, 0, ""]]}, True)
    with pytest.raises(ValueError):
        graphics.migrate_legacy({"items": [["Estado", 101, 0, ""]]})
    with pytest.raises(ValueError):
        graphics.migrate_legacy({"items": [["Desconocido", 1, 0, ""]]})
    p = Project()
    editar(p, "locaciones", None, "A")
    data = p.to_dict()
    assert data["version_esquema"] == SCHEMA_VERSION >= 7
    data["version_esquema"] = SCHEMA_VERSION + 1
    with pytest.raises(ValueError):
        Project.from_dict(data)


def test_v5_example_migrates_saves_and_reopens(tmp_path):
    copy = legacy_v6_file(tmp_path / "CopiaV5.pmnext")
    digest = hashlib.sha256(copy.read_bytes()).hexdigest()
    legacy = json.loads(copy.read_text(encoding="utf-8"))
    assert legacy["version_esquema"] == 6
    project = load_project(copy)
    for uid, spec in legacy["proyecto"]["graficos"].items():
        new = project.graficos[uid]
        assert {k: v for k, v in new.items() if k != "items"} == {k: v for k, v in spec.items() if k != "items"}
        for old, item in zip(spec["items"], new["items"]):
            assert item[0] == old[0] and item[3] == old[3]
            assert item_to_card(item) == pytest.approx(figure_to_card(*old[1:3]), abs=.013)
    target = tmp_path / "CopiaV5_v7.pmnext"
    save_project(project, target)
    saved = json.loads(target.read_text(encoding="utf-8"))
    assert saved["version_esquema"] == SCHEMA_VERSION
    assert load_project(target).graficos == project.graficos
    assert hashlib.sha256(copy.read_bytes()).hexdigest() == digest


@pytest.mark.parametrize("name", ["PrimerModelo", "PruebaVisualBuilder", "PruebaVisualBuilderV3",
                                  "PruebaVisualBuilderV5"])
def test_older_examples_still_open(name, tmp_path):
    source = EXAMPLES / f"{name}.pmnext"
    if not source.exists():
        pytest.skip(f"Ejemplo local no disponible: {source.name}")
    copy = tmp_path / f"{name}.pmnext"
    shutil.copy(source, copy)
    project = load_project(copy)
    save_project(project, tmp_path / f"{name}_v7.pmnext")
    assert load_project(tmp_path / f"{name}_v7.pmnext").to_dict() == project.to_dict()


# --------------------------------------------------
# Lienzo
# --------------------------------------------------

@pytest.fixture
def canvas():
    application = app()
    w = WorkspacePage()
    p = Project()
    editar(p, "locaciones", None, "Fila con nombre largo")
    editar(p, "entidades", None, "Pieza")
    p.figuras[p.locaciones[0]["id"]] = "box"
    w.resize(1100, 800)
    w.set_project(p)
    w.catalog_changed.connect(lambda: w.set_project(w.project))
    w.show()
    w.activateWindow()
    application.processEvents()
    yield w
    w.close()
    w.deleteLater()
    application.processEvents()


def zoom_to(w, factor):
    node = w.nodes["location", 0]
    w.view.setTransform(QTransform.fromScale(factor, factor))
    w.view.centerOn(node)
    QApplication.processEvents()


def view_point(w, x, y):
    node = w.nodes["location", 0]
    return w.view.mapFromScene(node.mapToScene(QPointF(x, y)))


def click(w, x, y):
    QTest.mouseClick(w.view.viewport(), Qt.LeftButton, pos=view_point(w, x, y))


def items(w):
    return w.nodes["location", 0].spec.get("items", [])


@pytest.mark.parametrize("factor", [0.6, 1.0, 2.2])
def test_place_on_both_halves_with_zoom(canvas, factor, tmp_path):
    w = canvas
    zoom_to(w, factor)
    w.graph_buttons["Punto de entidad"].click()
    points = [(12, 47), (60, 45), (110, 20), (196, 47), (236, 86)]
    for x, y in points:
        click(w, x, y)
    assert len(items(w)) == len(points)
    tolerance = 1.2 / factor + .1
    ex, ey = extent("Punto de entidad")
    for item, (x, y) in zip(items(w), points):
        px, py = item_to_card(item)
        assert px == pytest.approx(max(ex, min(CARD_WIDTH - ex, x)), abs=tolerance)
        assert py == pytest.approx(max(ey, min(CARD_HEIGHT - ey, y)), abs=tolerance)
    path = tmp_path / "Lienzo.pmnext"
    save_project(w.project, path)
    reopened = load_project(path)
    assert reopened.graficos[w.project.locaciones[0]["id"]]["items"] == items(w)
    w.set_project(reopened)
    QApplication.processEvents()
    assert items(w) == reopened.graficos[reopened.locaciones[0]["id"]]["items"]


def test_select_drag_across_card_and_erase_left(canvas):
    w = canvas
    zoom_to(w, 1.4)
    w.graph_buttons["Estado"].click()
    click(w, 200, 30)
    w.choose_graph_tool(None)
    viewport = w.view.viewport()
    QTest.mousePress(viewport, Qt.LeftButton, pos=view_point(w, 200, 30))
    assert w.graph_index == 0
    QTest.mouseMove(viewport, view_point(w, 120, 60))
    QTest.mouseMove(viewport, view_point(w, 40, 70))
    QTest.mouseRelease(viewport, Qt.LeftButton, pos=view_point(w, 40, 70))
    px, py = item_to_card(items(w)[0])
    assert px == pytest.approx(40, abs=1) and py == pytest.approx(70, abs=1)
    uid = w.project.locaciones[0]["id"]
    assert w.project.graficos[uid]["items"] == items(w)
    w.choose_graph_tool("Borrar componente")
    click(w, 100, 20)
    assert len(items(w)) == 1
    click(w, 41, 70)
    assert not items(w)


def test_original_removes_region_on_left_half(canvas):
    w = canvas
    uid = w.project.locaciones[0]["id"]
    left = place("Región", 50, 47)
    w.project.graficos[uid] = {"items": [["Región", *left, ""], ["Región", *place("Región", 200, 47), ""]]}
    w.set_project(w.project)
    QApplication.processEvents()
    w.choose_graph_tool("Original")
    cx, cy = item_to_card(["Región", *left, ""])
    ex, _ = extent("Región")
    click(w, cx + ex, cy)
    assert w.project.graficos[uid]["items"] == [["Región", *place("Región", 200, 47), ""]]


def test_label_on_name_zone_keeps_text_legible(canvas):
    w = canvas
    node = w.nodes["location", 0]
    rect = QRectF(27, 32, 124, 26)

    def pixels(spec, test):
        node.spec = spec
        img = QImage(CARD_WIDTH, CARD_HEIGHT, QImage.Format_ARGB32)
        img.fill(Qt.transparent)
        q = QPainter(img)
        node.paint(q, None)
        q.end()
        return sum(1 for y in range(int(rect.top()), int(rect.bottom()))
                   for x in range(int(rect.left()), int(rect.right()))
                   if test(img.pixelColor(x, y)))

    def red_pixels(spec):
        return pixels(spec, lambda c: c.red() > 180 and c.green() < 80 and c.blue() < 80)

    def text_pixels(spec):
        return pixels(spec, lambda c: min(c.red(), c.green(), c.blue()) > 200)

    spec = {"items": [["Punto de entidad", *place("Punto de entidad", x, 45), ""] for x in range(34, 150, 14)]}
    bare = QImage(CARD_WIDTH, CARD_HEIGHT, QImage.Format_ARGB32)
    bare.fill(Qt.transparent)
    q = QPainter(bare)
    render_card(q, None, spec)
    q.end()
    raw = sum(1 for y in range(32, 58) for x in range(27, 151)
              if (c := bare.pixelColor(x, y)).red() > 180 and c.green() < 80 and c.blue() < 80)
    assert raw > 300
    # El nombre conserva sus trazos sobre los componentes (el trazado suaviza los
    # bordes algo más que drawText, de ahí el margen).
    assert text_pixels(spec) >= text_pixels({}) * .85
    # ...y los componentes siguen visibles alrededor de las letras (sin recuadro opaco).
    assert raw * .08 < red_pixels(spec) < raw * .5
    assert red_pixels({}) == 0


# --------------------------------------------------
# Editor de formularios
# --------------------------------------------------

def test_composer_board_covers_whole_card():
    application = app()
    p = Project()
    editar(p, "locaciones", None, "Prensa")
    uid = p.locaciones[0]["id"]
    d = Composer(None, "press", {"items": []}, True, "Prensa")
    d.show()
    application.processEvents()
    board = d.board
    assert board.width() / board.height() == pytest.approx(
        (CARD_WIDTH * board.CARD_SCALE + 2 * board.CARD_PAD) / (CARD_HEIGHT * board.CARD_SCALE + 2 * board.CARD_PAD), abs=.01)

    def at(x, y):
        return QPoint(round(board.CARD_PAD + x * board.CARD_SCALE), round(board.CARD_PAD + y * board.CARD_SCALE))

    d.choose_tool("Punto de entidad")
    for x, y in ((15, 47), (90, 45), (200, 47)):
        QTest.mouseClick(board, Qt.LeftButton, pos=at(x, y))
    d.choose_tool("Seleccionar")
    spots = [item_to_card(i) for i in d.spec["items"]]
    assert spots == [pytest.approx(s, abs=.5) for s in ((15, 47), (90, 45), (200, 47))]
    QTest.mousePress(board, Qt.LeftButton, pos=at(90, 45))
    QTest.mouseMove(board, at(230, 80))
    QTest.mouseRelease(board, Qt.LeftButton, pos=at(230, 80))
    assert item_to_card(d.spec["items"][1]) == pytest.approx((230, 80), abs=.5)
    p.graficos[uid] = d.spec
    assert Project.from_dict(p.to_dict()).graficos[uid] == d.spec
    d.close()


def test_composer_entity_keeps_figure_board():
    application = app()
    d = Composer(None, "gear", {}, False)
    d.show()
    application.processEvents()
    assert d.board.width() == d.board.height() == 360
    QTest.mouseClick(d.board, Qt.LeftButton, pos=QPoint(100, 100))
    assert "items" not in d.spec
    assert not artwork("gear", d.spec).isNull()
    d.close()

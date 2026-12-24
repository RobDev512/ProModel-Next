"""v1.0.0-alpha.2: textos decorativos legibles en ambos temas."""
from PySide6.QtCore import Qt
from PySide6.QtGui import QColor, QImage, QPainter
from PySide6.QtWidgets import QApplication
import pytest

from test_motor_variables import ROOT
from src.promodel_next.io.project_file import load_project
from src.promodel_next.ui.pages import decor
from src.promodel_next.ui.theme import PALETTES

BACKGROUNDS = [PALETTES[m]["background"] for m in ("dark", "light")] + ["#0c1627"]


def text(color="#a7f3d0", **changes):
    return dict(dict(kind="Texto", text="ZONA", x=0, y=0, w=200, h=60, color=color, size=30, png=""), **changes)


def darkest(d, background):
    image = QImage(200, 60, QImage.Format_RGB32)
    image.fill(QColor(background))
    q = QPainter(image)
    decor.draw(q, d, background=decor.text_background(d, [d], background))
    q.end()
    return max(decor.contrast(image.pixelColor(x, y), background) for x in range(200) for y in range(60))


@pytest.mark.parametrize("background", BACKGROUNDS)
def test_text_is_readable(background):
    for color in ("#000000", "#ffffff", "#808080", "#a7f3d0", "#75baff", "#fde047", "#1e3a8a", "#ff0000"):
        shown = decor.readable(color, background)
        assert decor.contrast(shown, background) >= 4.5, (color, shown)
        if decor.contrast(color, background) >= 4.5:
            assert shown == color  # si ya se lee, no cambia
    assert darkest(text(), background) >= 4.5


def test_hue_is_kept():
    for color in ("#a7f3d0", "#75baff", "#fde047"):
        shown = QColor(decor.readable(color, PALETTES["light"]["background"]))
        assert abs(shown.hslHue() - QColor(color).hslHue()) <= 3


def test_text_over_image_and_shapes_keep_color():
    label, image = text(), text(kind="Imagen", x=100)
    assert decor.text_background(label, [image, label], "#ffffff") is None
    assert decor.text_background(label, [text(kind="Imagen", x=500), label], "#ffffff") == "#ffffff"
    assert decor.text_background(text(kind="Elipse"), [], "#ffffff") is None


def test_canvas_changes_with_theme_but_not_the_model(window):
    path = ROOT/"src/promodel_next/ayuda/ejemplos/ZonaProduccion.pmnext"
    project = load_project(path)
    before = project.to_dict()
    window.set_project(project, path)
    page = window.workspace_page
    layer = next(i for i in page.scene.items() if isinstance(i, decor.LayerItem) and i.d["text"].endswith("PRODUCCIÓN"))
    for mode in ("light", "dark"):
        page.set_theme(mode)
        background = page.view.colors["background"]
        image = QImage(int(layer.d["w"]), int(layer.d["h"]), QImage.Format_RGB32)
        image.fill(QColor(background))
        q = QPainter(image)
        layer.paint(q)
        q.end()
        best = max(decor.contrast(image.pixelColor(x, y), background)
                   for x in range(image.width()) for y in range(image.height()))
        assert best >= 4.3, mode
    assert project.to_dict() == before

"""Biblioteca de 96 figuras: 24 originales y 72 nuevas."""
from xml.etree import ElementTree

from PySide6.QtCore import QRectF, Qt
from PySide6.QtGui import QColor, QImage, QPainter
from PySide6.QtSvg import QSvgRenderer
from PySide6.QtWidgets import QApplication
import pytest

from test_motor03 import window
from src.promodel_next.io.project_file import load_project, save_project
from src.promodel_next.models.builder import editar
from src.promodel_next.models.project import Project
from src.promodel_next.ui.widgets.gallery import FIGURES, GROUPS, ROOT, Gallery

ORIGINAL = """forklift worker silo tank station cart bottle cone press oven robot inspection rack belt truck load
box pallet drum container gear bearing chip battery""".split()


def test_catalog():
    assert len(FIGURES) == sum(map(len, GROUPS.values())) == 96  # sin claves repetidas
    assert len(set(FIGURES.values())) == 96
    assert set(ORIGINAL) < set(FIGURES)  # los modelos guardados conservan sus figuras
    assert {f.stem for f in ROOT.glob("*.svg")} == set(FIGURES)


@pytest.mark.parametrize("key", FIGURES)
def test_drawing(window, key):
    """Archivo propio y completo, que no se corta en los bordes."""
    path = ROOT/f"{key}.svg"
    root = ElementTree.parse(path).getroot()
    assert root.get("viewBox") == "0 0 100 100"
    assert not any(tag in path.read_text(encoding="utf-8") for tag in ("<image", "<script", "href"))
    image = QImage(120, 120, QImage.Format_ARGB32)
    image.fill(Qt.transparent)
    painter = QPainter(image)
    renderer = QSvgRenderer(str(path))
    renderer.setAspectRatioMode(Qt.KeepAspectRatio)
    renderer.render(painter, QRectF(0, 0, 120, 120))
    painter.end()
    alpha = [[QColor.fromRgba(image.pixel(x, y)).alpha() for x in range(120)] for y in range(120)]
    assert sum(a > 0 for row in alpha for a in row) > 120*120*.12
    assert not any(alpha[0]) and not any(alpha[119]) and not any(row[0] or row[119] for row in alpha)


def test_library_and_canvas_list_them(window):
    gallery = Gallery(window)
    gallery.prepare(fixed=True)
    assert gallery.grid.count() == 96
    for name, group in GROUPS.items():
        gallery.category.setCurrentIndex(gallery.category.findText(name))
        assert gallery.grid.count() == len(group)
    gallery.category.setCurrentIndex(0)
    for text, key in (("grua", "crane"), ("bascula", "scale"), ("andén", "dock"), ("torno", "lathe")):
        gallery.search.setText(text)
        assert [gallery.grid.item(i).data(Qt.UserRole) for i in range(gallery.grid.count())] == [key]
    gallery.deleteLater()


def test_save_new_figure(tmp_path):
    project = Project()
    editar(project, "locaciones", None, "Torno 1")
    uid = project.locaciones[0]["id"]
    project.figuras[uid] = "lathe"
    assert load_project(save_project(project, tmp_path/"m.pmnext")).figuras == {uid: "lathe"}


def test_canvas_category_filter(window):
    from src.promodel_next.ui.pages.workspace_page import WorkspacePage
    page = WorkspacePage()
    page.set_project(None)
    assert page.quick_category.isHidden()
    page.set_project(Project())
    grid = page.quick_figures
    shown = lambda: [k for i, k in enumerate(FIGURES) if not grid.isRowHidden(i)]
    assert shown() == list(FIGURES)
    page.quick_category.setCurrentIndex(page.quick_category.findText("Transporte"))
    assert shown() == list(GROUPS["Transporte"])
    page.resize(1000, 700)
    page.show()
    QApplication.processEvents()
    from PySide6.QtWidgets import QStyle, QStyleOptionComboBox
    option = QStyleOptionComboBox()
    page.quick_category.initStyleOption(option)
    room = page.quick_category.style().subControlRect(QStyle.CC_ComboBox, option, QStyle.SC_ComboBoxEditField, page.quick_category).width()
    texts = [page.quick_category.itemText(i) for i in range(page.quick_category.count())]
    assert max(map(page.quick_category.fontMetrics().horizontalAdvance, texts)) + 8 <= room  # «Componentes» completo
    first = grid.item(list(FIGURES).index("truck"))
    assert grid.itemAt(grid.visualItemRect(first).center()) is first and grid.visualItemRect(first).top() < 20
    grid.picked.emit(first)
    assert page.graph_tool == "truck" and first.isSelected()
    page.quick_category.setCurrentIndex(0)
    assert shown() == list(FIGURES) and page.graph_tool == "truck"
    page.close()

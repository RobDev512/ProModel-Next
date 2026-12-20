from PySide6.QtCore import Qt, QPointF
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication
from src.promodel_next.ui.pages.workspace_page import WorkspacePage, FIGURES
from src.promodel_next.models.project import Project
from src.promodel_next.models.builder import editar
from src.promodel_next.ui.theme import get_theme


def test_repeated_tools_and_sidebars():
    app = QApplication.instance() or QApplication([])
    page = WorkspacePage()
    page.setStyleSheet(get_theme())
    page.set_theme("dark")
    p = Project()
    editar(p, "locaciones", None, "Fila")
    page.resize(980, 590)
    page.set_project(p)
    page.show()
    app.processEvents()
    grid = page.quick_figures
    assert grid.count() == len(FIGURES)
    assert len({grid.visualItemRect(grid.item(i)).x() for i in range(grid.count())}) == 2
    assert grid.verticalScrollBar().maximum() > 0
    # VB16: la barra de herramientas usa dos columnas y cabe sin desplazamiento.
    buttons = [b for b in page.graph_buttons.values() if b.parent() is page.graph_panel] + [page.select_button]
    assert len({b.x() for b in buttons}) == 2 and len(buttons) == 15
    assert page.tool_strip.verticalScrollBar().maximum() == 0
    node = next(iter(page.nodes.values()))
    for kind in ("Punto de entidad", "Contador"):
        btn = page.graph_buttons[kind]
        QTest.mouseClick(btn, Qt.LeftButton)
        for x in (165, 190, 218):
            pos = page.view.mapFromScene(node.mapToScene(QPointF(x, 45)))
            QTest.mouseClick(page.view.viewport(), Qt.LeftButton, pos=pos)
            assert btn.isChecked() and not btn.text()
            assert sum(b.isChecked() for b in page.graph_buttons.values()) == 1
    assert [it[0] for it in node.spec["items"]] == ["Punto de entidad"]*3 + ["Contador"]*3
    page.set_project(p)
    assert page.graph_buttons["Contador"].isChecked()
    page.set_project(None)
    assert not page.tool_strip.isVisible() and not grid.isVisible()
    page.close()

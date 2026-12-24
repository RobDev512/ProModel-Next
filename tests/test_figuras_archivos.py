from PySide6.QtWidgets import QApplication
from PySide6.QtCore import Qt, QMimeData, QEvent
from src.promodel_next.ui.widgets.catalog_editor import CatalogEditor
from src.promodel_next.ui.widgets.gallery import MIME
from src.promodel_next.ui.pages.workspace_page import WorkspacePage
from src.promodel_next.ui.pages import project_pages
from src.promodel_next.models.project import Project
from src.promodel_next.models.builder import eliminar
import pytest
from src.promodel_next.models.graphics import figure_to_item


@pytest.mark.parametrize("key", ["locaciones", "entidades"])
def test_figure_paths(key, monkeypatch):
    app = QApplication.instance() or QApplication([])
    page = WorkspacePage()
    p = Project()
    page.set_project(p)
    editor = CatalogEditor(page, key)
    editor.nombre.setText("A")
    editor.figure = "box"
    if key == "locaciones":
        editor.spec = {"items": [["Punto de entidad", *figure_to_item(50, 12), ""]]}
    editor.aplicar(False)
    uid = getattr(p, key)[0]["id"]
    assert p.figuras[uid] == "box"
    editor = CatalogEditor(page, key, 0)
    editor.figure = "worker"
    editor.aplicar(False)
    assert p.figuras[uid] == "worker"
    table = project_pages.TablePage(key)
    table.set_project(p)
    monkeypatch.setattr(project_pages, "choose", lambda *args: "truck")
    table.start_edit(table.table.model().index(0, table.fields.index("Figura")))
    assert p.figuras[uid] == "truck"
    page.set_project(p)
    page.resize(920, 650)
    page.show()
    app.processEvents()
    if key == "locaciones":
        view = page.view
        node = page.nodes["location", 0]
        point = view.mapFromScene(node.sceneBoundingRect().center())
        assert Project.from_dict(p.to_dict()).graficos[uid]["items"][0][1:3] == figure_to_item(50, 12)
    else:
        view = page.entity_cards
        point = view.visualItemRect(view.item(0)).center()
    from PySide6.QtGui import QDropEvent
    class Drop(QDropEvent):
        def source(self):
            return page.gallery.grid
    data = QMimeData()
    data.setData(MIME, b"forklift")
    event = Drop(point, Qt.CopyAction, data, Qt.LeftButton, Qt.NoModifier)
    assert page.eventFilter(view.viewport(), event)
    assert event.isAccepted() and p.figuras[uid] == "forklift"
    eliminar(p, key, 0)
    assert not p.graficos and not p.figuras
    page.close()


def test_migrate_v4():
    data = Project().to_dict()
    data["version_esquema"] = 4
    del data["proyecto"]["graficos"]
    assert Project.from_dict(data).graficos == {}

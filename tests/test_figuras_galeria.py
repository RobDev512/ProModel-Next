import pytest
from PySide6.QtWidgets import QApplication
from PySide6.QtSvg import QSvgRenderer
from src.promodel_next.ui.widgets.gallery import Gallery, FIGURES, ROOT
from src.promodel_next.models.project import Project
from src.promodel_next.models.builder import editar, eliminar


def test_gallery_assets():
    app = QApplication.instance() or QApplication([])
    assert len(FIGURES) >= 16
    assert all(QSvgRenderer(str(ROOT / (key + ".svg"))).isValid() for key in FIGURES)


@pytest.mark.parametrize("table", ["locaciones", "entidades"])
def test_assign(table):
    app = QApplication.instance() or QApplication([])
    p = Project()
    editar(p, table, None, "A")
    g = Gallery()
    g.prepare(fixed=True)
    assert not g.apply.isEnabled()
    g.search.setText("robot")
    assert g.grid.count() == 1
    g.grid.setCurrentRow(0)
    assert g.apply.isEnabled()
    from src.promodel_next.ui.widgets.gallery import assign
    from PySide6.QtCore import Qt
    uid = getattr(p, table)[0]["id"]
    assert assign(p.figuras, uid, g.grid.currentItem().data(Qt.UserRole))
    editar(p, table, 0, "B")
    p = Project.from_dict(p.to_dict())
    assert p.figuras == {getattr(p, table)[0]["id"]: "robot"}
    g.prepare(fixed=True, current="robot")
    assert g.remove.isEnabled()
    g.clear_choice()
    assert g.grid.currentItem() is None
    assert assign(p.figuras, uid, None) and not p.figuras
    assign(p.figuras, uid, "robot")
    eliminar(p, table, 0)
    assert not p.figuras


def test_old_project():
    data = Project().to_dict()
    data["version_esquema"] = 3
    del data["proyecto"]["graficos"]
    del data["proyecto"]["figuras"]
    assert Project.from_dict(data).figuras == {}


def test_unknown_target():
    with pytest.raises(ValueError):
        Project(figuras={"missing": "gear"}).to_dict()


def test_workspace_gallery():
    from PySide6.QtCore import QTimer
    from src.promodel_next.ui.pages.workspace_page import WorkspacePage
    app = QApplication.instance() or QApplication([])
    p = Project()
    editar(p, "locaciones", None, "Horno")
    w = WorkspacePage()
    w.set_project(p)
    w.catalog_changed.connect(lambda: w.set_project(p))
    w.open_gallery()
    app.processEvents()
    assert not hasattr(w.gallery, "target")
    assert w.gallery.grid.dragEnabled()
    assert w.gallery.apply.isHidden()
    w.gallery.close()
    w.close()

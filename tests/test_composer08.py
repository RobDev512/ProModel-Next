import pytest
from PySide6.QtCore import Qt, QPoint
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication
from src.promodel_next.ui.widgets.composer import Composer
from src.promodel_next.ui.pages.project_pages import TablePage
from src.promodel_next.models.project import Project
from src.promodel_next.models.builder import editar
from src.promodel_next.models.graphics import item_to_figure


def test_points():
    app = QApplication.instance() or QApplication([])
    p = Project()
    editar(p, "locaciones", None, "A")
    uid = p.locaciones[0]["id"]
    spec = {"items":[]}
    d = Composer(None, "rack", spec, True)
    d.show()
    app.processEvents()
    d.choose_tool("Punto de entidad")
    for x in (90,180,270):
        QTest.mouseClick(d.board,Qt.LeftButton,pos=QPoint(x,180))
    d.change("angle",90)
    d.change("color","#8844ff")
    d.change("width",70)
    d.remove()
    assert not spec["items"]
    p.graficos[uid] = d.spec
    assert len(Project.from_dict(p.to_dict()).graficos[uid]["items"]) == 2
    d.close()


@pytest.mark.parametrize("key",["locaciones","entidades"])
def test_first_column(key):
    app = QApplication.instance() or QApplication([])
    page = TablePage(key)
    page.set_project(Project())
    assert page.fields[page.table.horizontalHeader().logicalIndex(0)] == "Figura"


def test_legacy_points():
    p = Project()
    editar(p, "locaciones", None, "A")
    uid = p.locaciones[0]["id"]
    data = p.to_dict()
    del data["proyecto"]["graficos"]
    data["proyecto"]["marcadores"] = {uid:"centro"}
    data["version_esquema"] = 5
    new = Project.from_dict(data)
    x, y = item_to_figure(new.graficos[uid]["items"][0])
    assert round(x) == 50 and round(y) == 12
    new.graficos[uid]["items"][0][2] = -12
    with pytest.raises(ValueError):
        new.to_dict()

from copy import deepcopy
import pytest
from PySide6.QtCore import Qt
from PySide6.QtGui import QImage,QPainter
from PySide6.QtWidgets import QApplication
from test_motor03 import window
from src.promodel_next.ui.widgets.gallery import FIGURES
from src.promodel_next.ui.pages.simulation import Progress


def render(node):
    image=QImage(250,100,QImage.Format_ARGB32)
    image.fill(Qt.transparent)
    painter=QPainter(image)
    try:
        node.paint(painter,None)
    finally:
        painter.end()
    return image


def test_three_modes(window):
    model=window.project
    model.figuras[model.locaciones[0]["id"]]=next(iter(FIGURES))
    window.set_project(model)
    page=window.workspace_page
    before=deepcopy(model.to_dict())
    nodes=dict(page.nodes)
    coords=[n.pos() for n in nodes.values()]
    assert page.display.currentText()=="Híbrido"
    images=[]
    for i in range(3):
        page.display.setCurrentIndex(i)
        images.append(render(nodes["location",0]))
        assert not render(nodes["location",1]).isNull()
        assert [n.pos() for n in page.nodes.values()]==coords
        assert model.to_dict()==before and not window.dirty
    assert images[0]!=images[1] and images[1]!=images[2] and images[2]!=images[0]
    page.display.setCurrentIndex(0)
    assert images[0]==render(nodes["location",0])


@pytest.mark.parametrize("mode",["Gráfico","Esquemático","Híbrido"])
def test_modes_sim(window,monkeypatch,mode):
    page=window.workspace_page
    page.display.setCurrentText(mode)
    window.simulation.live.setChecked(True)
    def execute(d):
        assert d.stage.display_mode==mode
        d.finish_fast()
        while not d.done_running:
            d.advance()
        return 1
    monkeypatch.setattr(Progress,"exec",execute)
    window.run_simulation()
    r=window.results.replay
    assert r.display.currentText()==mode
    r.scrub(50000)
    old=r.stage.clock(),r.stage.index,r.stage.exits
    for i in range(3):
        r.display.setCurrentIndex(i)
        assert not r.stage.grab().isNull()
        assert (r.stage.clock(),r.stage.index,r.stage.exits)==old
    assert page.display.currentText()==mode
    assert "13.03" in window.results.summary.text()

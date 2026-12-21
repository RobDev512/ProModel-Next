from PySide6.QtWidgets import QApplication
from test_motor03 import window
from test_vb20 import render
from src.promodel_next.ui.pages.resource_strip import ResourceStrip

def test_solid_graphic(window):
    page = window.workspace_page
    page.display.setCurrentIndex(2)
    image = render(page.nodes["location",0])
    assert image.pixelColor(55,50).alpha() == 255

def test_strip(window):
    strip = ResourceStrip()
    strip.load({"Tecnico":2})
    strip.resize(480,62)
    QApplication.processEvents()
    assert not strip.widget().autoFillBackground()
    assert not strip.viewport().autoFillBackground()
    assert "border-radius:10px" in strip.styleSheet()
    assert strip.bars["Tecnico"].maximum() == 2
    strip.close()

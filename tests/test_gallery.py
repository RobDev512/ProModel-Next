from PySide6.QtWidgets import QApplication
from PySide6.QtSvgWidgets import QSvgWidget
from src.promodel_next.ui.widgets.gallery import FIGURES, Gallery


def test_gallery_assets():
    app = QApplication.instance() or QApplication([])
    gallery = Gallery()
    icons = gallery.findChildren(QSvgWidget)
    assert len(icons) == len(set(key for key, _ in FIGURES)) == 8
    assert all(icon.renderer().isValid() for icon in icons)
    gallery.show()
    app.processEvents()
    gallery.reject()
    assert not gallery.isVisible()

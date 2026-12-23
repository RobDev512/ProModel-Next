from math import hypot
from PySide6.QtCore import QSize, QSizeF
from src.promodel_next.ui.main_window import window_minimum


def test_monitor_minimum():
    size = window_minimum(QSize(1920,1080), QSize(1920,1040), QSizeF(531,299))
    # El ancho sigue la diagonal de 14.5 pulgadas; el alto nunca baja de 800 si la pantalla lo permite.
    assert 14.5 <= size.width()*hypot(531/1920, 299/1080*1080/1920)/25.4 < 14.53
    assert size.height() == 800
    assert window_minimum(QSize(1920,1080), QSize(1920,800), QSizeF(531,299)).height() == 800
    assert window_minimum(QSize(3840,2160), QSize(3840,2100), QSizeF(344,194)).height() > 800


def test_small_and_unknown_display():
    for mm in [QSizeF(280,158), QSizeF(0,0)]:
        size = window_minimum(QSize(1366,768), QSize(1366,728), mm)
        assert 950 <= size.width() <= 1318 and 640 <= size.height() <= 680


def test_menu_inside_title_bar():
    from PySide6.QtWidgets import QApplication
    from src.promodel_next.ui.main_window import MainWindow
    app = QApplication.instance() or QApplication([])
    w = MainWindow()
    w.resize(1400, 800)
    w.showNormal()
    app.processEvents()
    bar = w.window_header.title_bar
    assert bar.layout().indexOf(w.app_menu_bar) == bar.layout().indexOf(bar.brand) + 1
    assert w.window_header.height() == bar.height()
    assert [a.text() for a in w.app_menu_bar.actions()] == ["Archivo", "Construir", "Simulación", "Ver", "Ayuda"]
    w.setWindowTitle("ProModel Next — " + "Modelo con un nombre muy largo " * 6)
    app.processEvents()
    shown = bar.title.text()
    assert not shown or bar.title.fontMetrics().horizontalAdvance(shown) <= bar.title.width()
    w.close()

from math import hypot
from PySide6.QtCore import QSize, QSizeF
from src.promodel_next.ui.main_window import window_minimum


def test_monitor_minimum():
    size = window_minimum(QSize(1920,1080), QSize(1920,1040), QSizeF(531,299))
    assert 14.5 <= hypot(size.width()*531/1920, size.height()*299/1080)/25.4 < 14.53


def test_small_and_unknown_display():
    for mm in [QSizeF(280,158), QSizeF(0,0)]:
        size = window_minimum(QSize(1366,768), QSize(1366,728), mm)
        assert 950 <= size.width() <= 1318 and 640 <= size.height() <= 680

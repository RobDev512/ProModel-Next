"""Libera ventanas y recursos gráficos antes del cierre del intérprete."""
import gc
import pytest
from PySide6.QtCore import QEvent
from PySide6.QtGui import QPixmapCache
from PySide6.QtWidgets import QApplication


@pytest.fixture(scope="session", autouse=True)
def qt_lifetime():
    yield
    app = QApplication.instance()
    if app is None:
        return
    app.sendPostedEvents(None, QEvent.DeferredDelete)
    for window in app.topLevelWidgets():
        if type(window).__module__.startswith("src.promodel_next") and window.parent() is None:
            window.deleteLater()
    app.sendPostedEvents(None, QEvent.DeferredDelete)
    gc.collect()
    app.sendPostedEvents(None, QEvent.DeferredDelete)
    QPixmapCache.clear()

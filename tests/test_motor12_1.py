"""Motor 12.1: selector visual de distribuciones y separación del botón ƒx."""
from PySide6.QtCore import QEvent, QPoint, QPointF, Qt
from PySide6.QtGui import QKeyEvent, QMouseEvent
from PySide6.QtWidgets import QApplication, QPushButton
import pytest

from test_motor03 import window
from src.promodel_next.ui.widgets.distribution_picker import CARDS, COLUMNS, curve
from src.promodel_next.ui.widgets.flow_editor import FX_GAP, ArrivalDialog, ProcessDialog
from src.promodel_next.ui.widgets.time_editor import FAMILIES, TimeEditor


def key(widget, code, modifiers=Qt.NoModifier):
    QApplication.sendEvent(widget, QKeyEvent(QEvent.KeyPress, code, modifiers))


def click(widget, pos, kind=QEvent.MouseButtonPress):
    event = QMouseEvent(kind, QPointF(pos), QPointF(widget.mapToGlobal(pos)),
                        Qt.LeftButton, Qt.LeftButton, Qt.NoModifier)
    QApplication.sendEvent(widget, event)


@pytest.fixture
def editor(window):
    d = TimeEditor(window, "GAMMA(2,2.5) min", "min", True)
    d.show()
    QApplication.processEvents()
    yield d
    d.family.hidePopup()
    d.deleteLater()


def test_cards_follow_families():
    assert [c[0] for c in CARDS] == list(FAMILIES)
    assert [c[1] for c in CARDS] == [f[0] for f in FAMILIES.values()]
    for _, _, _, shape in CARDS[1:]:
        values = [curve(shape, i / 40) for i in range(41)]
        assert max(values) == pytest.approx(1, abs=.08) or shape == "uniform"
        assert min(values) >= 0


def test_picker_replaces_combo(editor):
    picker = editor.family
    assert picker.count() == 8 and picker.currentText() == "Gamma"
    assert "Media = forma × escala" in picker.toolTip()
    for i in range(8):
        picker.setCurrentIndex(i)
        assert editor.key == list(FAMILIES)[i]
        assert len(editor.hist.values) == 512 and editor.apply.isEnabled()
    assert editor.expression.text() == "LOGN(4, 0.35) min"


def test_gallery_keyboard_and_escape(editor):
    picker = editor.family
    picker.setCurrentIndex(0)
    picker.setFocus()
    key(picker, Qt.Key_Space)
    gallery = picker.gallery
    assert picker.isPopupVisible() and gallery.focus == 0
    key(gallery, Qt.Key_Right)
    key(gallery, Qt.Key_Down)
    assert gallery.focus == 1 + COLUMNS
    key(gallery, Qt.Key_End)
    key(gallery, Qt.Key_Left)
    key(gallery, Qt.Key_Up)
    assert gallery.focus == 2
    key(gallery, Qt.Key_Escape)
    assert not picker.isPopupVisible() and picker.currentIndex() == 0
    assert editor.isVisible()
    key(picker, Qt.Key_Down, Qt.AltModifier)
    key(gallery, Qt.Key_Tab)
    key(gallery, Qt.Key_Return)
    assert not picker.isPopupVisible() and picker.currentText() == "Exponencial"
    assert editor.expression.text().startswith("E(")
    key(picker, Qt.Key_Down)
    assert picker.currentText() == "Uniforme" and not picker.isPopupVisible()


def test_gallery_mouse_and_outside_click(editor):
    picker = editor.family
    picker.showPopup()
    gallery = picker.gallery
    target = gallery.card_rect(6).center()
    QApplication.sendEvent(gallery, QMouseEvent(QEvent.MouseMove, QPointF(target),
        QPointF(gallery.mapToGlobal(target)), Qt.NoButton, Qt.NoButton, Qt.NoModifier))
    assert gallery.hover == 6
    for _ in range(20):
        gallery.step()
    assert gallery.glow[6] == 1 and not gallery.timer.isActive()
    click(gallery, target)
    click(gallery, target, QEvent.MouseButtonRelease)
    assert picker.currentText() == "Weibull" and not picker.isPopupVisible()
    picker.showPopup()
    outside = editor.apply
    event = QMouseEvent(QEvent.MouseButtonPress, QPointF(2, 2),
        QPointF(outside.mapToGlobal(QPoint(2, 2))), Qt.LeftButton, Qt.LeftButton, Qt.NoModifier)
    assert gallery.eventFilter(outside, event) and not picker.isPopupVisible()
    picker.showPopup()
    gallery.eventFilter(outside, QEvent(QEvent.ApplicationDeactivate))
    assert not picker.isPopupVisible()
    picker.showPopup()
    editor.reject()
    QApplication.processEvents()
    assert not picker.isPopupVisible()


def test_cancel_keeps_text(editor):
    editor.family.setCurrentIndex(1)
    editor.reject()
    assert editor.result() == 0


def test_fx_gap(window):
    project = window.project
    arrival, process = ArrivalDialog(window, project, 0), ProcessDialog(window, project, 0)
    for dialog, fields in ((arrival, [arrival.frecuencia]),
                           (process, [process.operacion, process.movimiento])):
        dialog.show()
        QApplication.processEvents()
        buttons = [b for b in dialog.findChildren(QPushButton) if b.text() == "ƒx"]
        assert len(buttons) == len(fields)
        for field in fields:
            button = min(buttons, key=lambda b: abs(b.geometry().center().y() - field.geometry().center().y()))
            a, b = field.geometry(), button.geometry()
            assert 6 <= b.left() - a.right() - 1 <= 8 and FX_GAP == 7
            assert abs(a.center().y() - b.center().y()) <= 1
            assert b.height() >= a.height() - 2 and button.objectName() == "fxButton"
        dialog.deleteLater()


def test_parameter_titles_fit(editor):
    editor.family.setCurrentIndex(list(FAMILIES).index("LOGN"))
    QApplication.processEvents()
    title = editor.fields[1][0]
    assert title.text() == "Desviación de ln(t)"
    assert title.width() >= title.fontMetrics().horizontalAdvance(title.text())
    longest = title.fontMetrics().horizontalAdvance("Desviación de ln(t)")
    assert all(t.minimumWidth() >= longest for t, _ in editor.fields)


def test_zona_components_clear_figure():
    from pathlib import Path
    from src.promodel_next.io.project_file import load_project
    from src.promodel_next.models.graphics import figure_box, item_extent, item_to_card
    project = load_project(Path("examples/ZonaProduccion.pmnext"))
    prensa = next(l for l in project.locaciones if l["nombre"] == "Prensa")
    items = project.graficos[prensa["id"]]["items"]
    left = figure_box()[0]
    for item in items:
        x, _ = item_to_card(item)
        half = {"Contador": 20, "Estado": 11}.get(item[0]) or item_extent(item)[0]
        assert x + half <= left, item
        assert x - half >= 80, item  # deja libre el nombre de la tarjeta del editor

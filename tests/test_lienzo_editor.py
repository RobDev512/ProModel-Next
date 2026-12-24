"""VB18 · Editor gráfico con botones cuadrados y controles numéricos propios."""
import pytest
from PySide6.QtCore import QPoint, Qt
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication, QListWidget, QPushButton, QSpinBox

from src.promodel_next.models.graphics import TOOLS, item_to_card
from src.promodel_next.ui.widgets.composer import Composer
from src.promodel_next.ui.widgets.controls import Stepper


def app():
    return QApplication.instance() or QApplication([])


def at(board, x, y):
    return QPoint(round(board.CARD_PAD + x * board.CARD_SCALE), round(board.CARD_PAD + y * board.CARD_SCALE))


def test_tool_buttons_replace_list():
    application = app()
    d = Composer(None, "rack", {"items": []}, True, "Fila")
    d.show()
    application.processEvents()
    assert not d.findChildren(QListWidget)
    assert list(d.tool_buttons) == ["Seleccionar", *TOOLS, "Color", "Borrar", "Original"]
    for button in d.tool_buttons.values():
        assert button.isCheckable() and not button.text() and button.toolTip() and button.size().width() == 36
    assert d.tool_buttons["Seleccionar"].isChecked() and d.current_tool == "Seleccionar"
    # Con Seleccionar, un clic en vacío no agrega nada.
    QTest.mouseClick(d.board, Qt.LeftButton, pos=at(d.board, 30, 30))
    assert d.spec["items"] == []
    d.tool_buttons["Estado"].click()
    assert d.current_tool == "Estado"
    assert sum(b.isChecked() for b in d.tool_buttons.values()) == 1
    QTest.mouseClick(d.board, Qt.LeftButton, pos=at(d.board, 60, 40))
    assert d.spec["items"][0][0] == "Estado"
    assert item_to_card(d.spec["items"][0]) == pytest.approx((60, 40), abs=.5)
    # La herramienta sigue activa: otro clic, aunque sea encima, agrega otro.
    QTest.mouseClick(d.board, Qt.LeftButton, pos=at(d.board, 60, 40))
    assert len(d.spec["items"]) == 2 and d.tool_buttons["Estado"].isChecked()
    d.close()


def test_persistent_eraser_original_and_color(monkeypatch):
    from PySide6.QtGui import QColor
    from PySide6.QtWidgets import QColorDialog
    from src.promodel_next.models.graphics import place
    application = app()
    items = [["Estado", *place("Estado", 40, 40), ""], ["Punto de entidad", *place("Punto de entidad", 90, 60), ""],
             ["Región", *place("Región", 60, 50), ""]]
    d = Composer(None, "rack", {"items": items, "color": "#123456"}, True, "Fila")
    d.show()
    application.processEvents()
    d.tool_buttons["Borrar"].click()
    QTest.mouseClick(d.board, Qt.LeftButton, pos=at(d.board, 40, 40))
    QTest.mouseClick(d.board, Qt.LeftButton, pos=at(d.board, 90, 60))
    assert [i[0] for i in d.spec["items"]] == ["Región"] and d.tool_buttons["Borrar"].isChecked()
    d.tool_buttons["Original"].click()
    x, y = item_to_card(d.spec["items"][0])
    QTest.mouseClick(d.board, Qt.LeftButton, pos=at(d.board, x + 18 * .92, y))
    assert d.spec["items"] == [] and d.spec["color"] == "#123456"
    QTest.mouseClick(d.board, Qt.LeftButton, pos=at(d.board, 196, 47))
    assert "color" not in d.spec
    monkeypatch.setattr(QColorDialog, "getColor", lambda *a: QColor("#ff0022"))
    d.tool_buttons["Color"].click()
    QTest.mouseClick(d.board, Qt.LeftButton, pos=at(d.board, 60, 47))
    assert "color" not in d.spec
    QTest.mouseClick(d.board, Qt.LeftButton, pos=at(d.board, 196, 47))
    assert d.spec["color"] == "#ff0022"
    d.close()


def test_steppers_have_no_native_arrows():
    application = app()
    d = Composer(None, "rack", {"items": []}, True, "Fila")
    d.show()
    application.processEvents()
    # Sin QSpinBox: el estilo de Windows 11 lo dibujaba vacío sin sus flechas.
    assert not d.findChildren(QSpinBox)
    steppers = d.findChildren(Stepper)
    assert len(steppers) == 5
    assert all(s.field.text() for s in steppers)
    assert steppers[0].field.text() == "244"
    width = d.card_spins[0]
    width.plus.click()
    assert width.value() == 254 and d.spec["tamano"] == [254, 94]
    width.minus.click()
    assert width.value() == 244 and "tamano" not in d.spec
    assert not width.minus.isEnabled() and width.plus.isEnabled()
    angle = next(s for s in steppers if s.suffix() == "°")
    angle.minus.click()
    assert angle.value() == 345 and d.spec["angle"] == 345
    angle.setValue(350)
    angle.plus.click()
    assert angle.value() == 5 and angle.field.text() == "5°"
    # Escribir un número, con o sin sufijo, y usar las flechas del teclado.
    height = d.card_spins[1]
    height.field.setText("150")
    height.field.editingFinished.emit()
    assert d.spec["tamano"][1] == 150 and height.field.text() == "150"
    height.field.setText("9999 px")
    height.field.editingFinished.emit()
    assert height.value() == height.maximum()
    height.field.setText("abc")
    height.field.editingFinished.emit()
    assert height.value() == height.maximum()
    QTest.keyClick(height.field, Qt.Key_Down)
    assert height.value() == height.maximum() - 10
    d.close()


def test_action_buttons_are_square_icons():
    application = app()
    d = Composer(None, "rack", {"items": [["Estado", 5000, 5000, ""]]}, True, "Fila")
    d.show()
    application.processEvents()
    buttons = [b for b in d.findChildren(QPushButton) if b.parent() is d]
    assert buttons and all(not b.text() and b.toolTip() and b.width() == b.height() == 36 for b in buttons)
    assert set(d.action_buttons) == {"Ver", "Aceptar", "Cancelar"}
    QTest.mouseClick(d.board, Qt.RightButton, pos=at(d.board, 122, 47))
    assert d.board.index == 0
    d.remove()
    assert d.spec["items"] == []
    d.action_buttons["Aceptar"].click()
    assert d.result() == Composer.DialogCode.Accepted
    entity = Composer(None, "gear", {}, False)
    assert not entity.tool_buttons and {"Color", "Original", "Ver"} <= set(entity.action_buttons)
    entity.action_buttons["Cancelar"].click()
    assert entity.result() == Composer.DialogCode.Rejected

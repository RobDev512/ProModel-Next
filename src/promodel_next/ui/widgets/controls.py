"""Controles compartidos con el estilo del lienzo: botones cuadrados con icono y
campos numéricos con botones − y + propios en lugar de las flechas nativas."""
from PySide6.QtCore import QEvent, QSize, Qt, Signal
from PySide6.QtWidgets import QHBoxLayout, QLineEdit, QPushButton, QWidget

from ..icons import make_icon

SQUARE = 36

SQUARE_STYLE = """
    QPushButton#graphButton { padding: 0; margin: 0; border: 2px solid transparent; min-width: 32px; min-height: 32px; max-width: 32px; max-height: 32px; }
    QPushButton#graphButton:hover { background: #135968; }
    QPushButton#graphButton:checked { background: #193f78; border: 2px solid #60a5fa; }
    QPushButton#graphButton:pressed { background: #265595; }
"""

ACCENT_STYLE = """
    QPushButton#graphButton { padding: 0; margin: 0; border: none; background: #2563eb; min-width: 36px; min-height: 36px; max-width: 36px; max-height: 36px; }
    QPushButton#graphButton:hover { background: #1d4ed8; }
    QPushButton#graphButton:pressed { background: #1e40af; }
"""


def square_button(label, icon, checkable=False, accent=False, color="#60A5FA"):
    """Botón cuadrado de 36 px con un icono y la ayuda emergente label."""
    button = QPushButton()
    button.setObjectName("graphButton")
    button.setToolTip(label)
    button.setAccessibleName(label)
    button.setIcon(make_icon(icon, "#ffffff" if accent else color))
    button.setIconSize(QSize(22, 22))
    button.setFixedSize(SQUARE, SQUARE)
    button.setCheckable(checkable)
    button.setAutoDefault(False)
    button.setCursor(Qt.CursorShape.PointingHandCursor)
    button.setStyleSheet(ACCENT_STYLE if accent else SQUARE_STYLE)
    return button


class Stepper(QWidget):
    """Campo numérico con botones − y + cuadrados. Imita la interfaz de QSpinBox.

    El valor se muestra en un QLineEdit con validación en lugar de un QSpinBox:
    el estilo nativo de Windows 11 dibuja vacío un QSpinBox sin flechas.
    Se puede escribir el número, usar − y + (mantener presionado repite) o las
    flechas del teclado y la rueda del ratón.
    """

    valueChanged = Signal(int)

    def __init__(self, minimum=0, maximum=100, value=0, suffix="", step=1, label="", wrapping=False):
        super().__init__()
        self._min, self._max, self._step = minimum, maximum, step
        self._suffix, self._value = suffix, minimum
        self.wrapping = wrapping
        layout = QHBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(3)
        self.field = QLineEdit()
        self.field.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.field.setMinimumHeight(36)
        self.field.setMinimumWidth(96)
        self.field.setStyleSheet("QLineEdit { padding: 0px 6px; }")
        self.field.setAccessibleName(label)
        self.field.editingFinished.connect(self.commit_text)
        self.field.installEventFilter(self)
        self.minus = square_button(f"Disminuir {label}".strip(), "minus")
        self.plus = square_button(f"Aumentar {label}".strip(), "plus")
        for button in (self.minus, self.plus):
            button.setAutoRepeat(True)
            button.setAutoRepeatDelay(350)
            button.setAutoRepeatInterval(60)
        self.minus.clicked.connect(lambda: self.step(-1))
        self.plus.clicked.connect(lambda: self.step(1))
        layout.addWidget(self.minus)
        layout.addWidget(self.field, 1)
        layout.addWidget(self.plus)
        self._value = self.clamp(value)
        self.refresh()

    # Interfaz compatible con QSpinBox.

    def value(self):
        return self._value

    def setValue(self, value):
        value = self.clamp(value)
        changed = value != self._value
        self._value = value
        self.refresh()
        if changed:
            self.valueChanged.emit(value)

    def setRange(self, minimum, maximum):
        self._min, self._max = minimum, maximum
        self.setValue(self._value)
        self.refresh()

    def setSuffix(self, suffix):
        self._suffix = suffix
        self.refresh()

    def suffix(self):
        return self._suffix

    def setSingleStep(self, step):
        self._step = step

    def singleStep(self):
        return self._step

    def minimum(self):
        return self._min

    def maximum(self):
        return self._max

    # Comportamiento.

    def clamp(self, value):
        return max(self._min, min(self._max, int(value)))

    def step(self, direction):
        """Avanza un paso. Con ciclo (como el giro), 0 − 15 da 345 y 350 + 15 da 5."""
        value = self._value + direction * self._step
        if self.wrapping:
            span = self._max - self._min + 1
            value = self._min + (value - self._min) % span
        self.setValue(value)

    def commit_text(self):
        digits = "".join(c for c in self.field.text() if c.isdigit() or c == "-")
        try:
            self.setValue(int(digits))
        except ValueError:
            self.refresh()

    def refresh(self):
        self.field.setText(f"{self._value}{self._suffix}")
        if not self.wrapping:
            self.minus.setEnabled(self._value > self._min)
            self.plus.setEnabled(self._value < self._max)

    def eventFilter(self, obj, event):
        if obj is self.field:
            if event.type() == QEvent.Type.KeyPress and event.key() in (Qt.Key.Key_Up, Qt.Key.Key_Down):
                self.commit_text()
                self.step(1 if event.key() == Qt.Key.Key_Up else -1)
                return True
            if event.type() == QEvent.Type.Wheel and self.field.hasFocus():
                self.step(1 if event.angleDelta().y() > 0 else -1)
                return True
        return super().eventFilter(obj, event)

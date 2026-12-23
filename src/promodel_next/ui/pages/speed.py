"""Velocidad de la animación: un botón compacto que abre un panel con barra deslizable."""
from time import monotonic

from PySide6.QtCore import QEvent, QPoint, QPointF, QSize, Qt, Signal
from PySide6.QtGui import QColor, QPainter
from PySide6.QtWidgets import (QApplication, QButtonGroup, QFrame, QHBoxLayout, QLabel, QPushButton,
                               QVBoxLayout, QWidget)

from ..icons import make_icon
from ..widgets.controls import square_button
from .visual_controls import Timeline

# Nueve pasos lentos y nueve rápidos: 1× queda al centro de la barra.
STEPS = (0.1, 0.15, 0.2, 0.25, 0.3, 0.4, 0.5, 0.6, 0.8, 1,
         1.25, 1.5, 2, 2.5, 3, 4, 5, 7.5, 10)
PRESETS = (0.1, 0.2, 0.5, 1, 2, 5, 10)
NORMAL = STEPS.index(1)


class SpeedSlider(Timeline):
    """Barra con una marca en cada velocidad directa. Su valor es la posición en STEPS."""

    def __init__(self):
        super().__init__()
        self.setAccessibleName("Velocidad de la animación")
        self.setRange(0, len(STEPS)-1)
        self.setPageStep(3)
        self.valueChanged.connect(self.follow)
        self.setValue(NORMAL)

    def follow(self, value):
        self.progress = value/self.maximum()
        self.update()

    def paintEvent(self, event):
        q = QPainter(self)
        q.setRenderHint(QPainter.Antialiasing)
        q.setPen(Qt.NoPen)
        q.setBrush(QColor("#7f97b3"))
        for value in PRESETS:
            x = 10+(self.width()-20)*STEPS.index(value)/self.maximum()
            q.drawEllipse(QPointF(x, self.height()/2+11), 1.8, 1.8)
        q.end()
        super().paintEvent(event)


class SpeedPanel(QWidget):
    """Panel emergente. Se cierra con Esc, clic fuera o al cambiar de aplicación."""

    closed = Signal()

    def __init__(self, owner):
        super().__init__(owner, Qt.Popup | Qt.FramelessWindowHint | Qt.NoDropShadowWindowHint)
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.setAccessibleName("Velocidad de la animación")
        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        frame = QFrame()
        frame.setObjectName("speedPanel")
        outer.addWidget(frame)
        layout = QVBoxLayout(frame)
        layout.setContentsMargins(14, 10, 14, 14)
        layout.setSpacing(8)
        self.value = QLabel()
        self.value.setObjectName("speedValue")
        self.value.setAlignment(Qt.AlignCenter)
        layout.addWidget(self.value)
        self.slider = SpeedSlider()
        self.minus = square_button("Más lento", "minus")
        self.plus = square_button("Más rápido", "plus")
        for button, change in ((self.minus, -1), (self.plus, 1)):
            button.setFocusPolicy(Qt.NoFocus)  # Las flechas siguen en la barra.
            button.setAutoRepeat(True)
            button.setAutoRepeatDelay(350)
            button.setAutoRepeatInterval(90)
            button.clicked.connect(lambda _=False, change=change: self.slider.setValue(self.slider.value()+change))
        row = QHBoxLayout()
        row.setSpacing(6)
        row.addWidget(self.minus)
        row.addWidget(self.slider, 1)
        row.addWidget(self.plus)
        layout.addLayout(row)
        self.group = QButtonGroup(self)
        self.group.setExclusive(False)  # Una velocidad intermedia no marca ninguna.
        row = QHBoxLayout()
        row.setSpacing(6)
        for i, value in enumerate(PRESETS):
            button = QPushButton(f"{value:g}×")
            button.setObjectName("speedPreset")
            button.setAccessibleName(f"Velocidad {value:g}")
            button.setCheckable(True)
            button.setAutoDefault(False)
            button.setFocusPolicy(Qt.NoFocus)
            button.setFixedSize(46, 32)
            button.setCursor(Qt.PointingHandCursor)
            self.group.addButton(button, i)
            row.addWidget(button)
        layout.addLayout(row)
        self.group.idClicked.connect(self.preset)

    def preset(self, i):
        self.slider.setValue(STEPS.index(PRESETS[i]))
        self.show_value()  # Pulsar la opción activa no la desmarca.

    def show_value(self):
        i = self.slider.value()
        self.value.setText(f"{STEPS[i]:g}×")
        self.minus.setEnabled(i > 0)
        self.plus.setEnabled(i < len(STEPS)-1)
        for button, value in zip(self.group.buttons(), PRESETS):
            button.setChecked(value == STEPS[i])

    def open_at(self, point):
        self.move(point)
        QApplication.instance().installEventFilter(self)
        self.show()
        self.raise_()
        self.activateWindow()
        self.slider.setFocus(Qt.PopupFocusReason)

    def hideEvent(self, event):
        QApplication.instance().removeEventFilter(self)
        self.slider.setSliderDown(False)
        super().hideEvent(event)
        self.closed.emit()

    def eventFilter(self, obj, event):
        if not self.isVisible():
            return False
        kind = event.type()
        if kind == QEvent.ApplicationDeactivate:
            self.hide()
        elif kind in (QEvent.KeyPress, QEvent.ShortcutOverride) and event.key() == Qt.Key_Escape:
            event.accept()
            if kind == QEvent.KeyPress:
                self.hide()
            return True
        elif kind in (QEvent.MouseButtonPress, QEvent.MouseButtonDblClick):
            if not self.frameGeometry().contains(event.globalPosition().toPoint()):
                self.hide()
                return True
        return False


class Speed(QPushButton):
    """Muestra la velocidad actual y abre el panel para cambiarla."""

    def __init__(self):
        super().__init__()
        self.setIcon(make_icon("speed"))
        self.setIconSize(QSize(20, 20))
        self.setFixedSize(96, 36)
        self.setAutoDefault(False)
        self.setCursor(Qt.PointingHandCursor)
        self.setObjectName("speedButton")
        self.panel = SpeedPanel(self)
        self.group = self.panel.group
        self.slider = self.panel.slider
        self.closed_at = 0.
        self.reopen = True
        self.panel.closed.connect(self.panel_closed)
        self.slider.valueChanged.connect(self.refresh)
        self.pressed.connect(self.remember)
        self.clicked.connect(self.toggle_panel)
        self.refresh()

    def currentData(self):
        return STEPS[self.slider.value()]

    def choose(self, value):
        self.slider.setValue(STEPS.index(value))

    def refresh(self):
        text = f"{self.currentData():g}×"
        self.panel.show_value()
        self.setText(text)
        self.setAccessibleName(f"Velocidad de la animación: {text}")
        self.setToolTip("Velocidad de la animación")

    def panel_closed(self):
        self.closed_at = monotonic()

    def remember(self):
        # El clic que cierra el panel no debe abrirlo otra vez.
        self.reopen = monotonic()-self.closed_at > .25

    def toggle_panel(self):
        if self.panel.isVisible():
            self.panel.hide()
        elif self.reopen:
            self.show_panel()
        self.reopen = True

    def show_panel(self):
        self.panel.ensurePolished()
        size = self.panel.sizeHint()
        area = self.screen().availableGeometry()
        corner = self.mapToGlobal(QPoint(0, 0))
        y = corner.y()-size.height()-6
        if y < area.top():
            y = corner.y()+self.height()+6
        x = max(area.left()+4, min(corner.x(), area.right()-size.width()-4))
        self.panel.open_at(QPoint(x, y))

    def hideEvent(self, event):
        self.panel.hide()
        super().hideEvent(event)

    def changeEvent(self, event):
        if event.type() == QEvent.EnabledChange and not self.isEnabled():
            self.panel.hide()
        super().changeEvent(event)

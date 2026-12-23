"""Selector visual de distribuciones (Motor 12.1).

Un botón muestra la distribución elegida con su miniatura. Al abrirlo aparece
una galería de tarjetas en una sola superficie pintada: así el foco, el teclado
y el cierre dependen de un único widget y no de ocho hijos independientes.

Interfaz compatible con el uso anterior de Selector en TimeEditor:
currentIndex, setCurrentIndex, currentText, count y currentIndexChanged.
Las miniaturas son ilustrativas; el histograma del asistente muestra los
parámetros reales.
"""
import math

from PySide6.QtCore import (Qt, QEvent, QPoint, QPointF, QRect, QRectF, QSize,
    QTimer, Signal)
from PySide6.QtGui import (QColor, QFont, QLinearGradient, QPainter,
    QPainterPath, QPen)
from PySide6.QtWidgets import QApplication, QWidget

COLUMNS = 4
CARD = QSize(92, 88)
GAP = 6
PAD = 8
ANIMATION_MS = 160
TICK_MS = 16

# Clave interna, nombre visible, notación y forma de la miniatura.
CARDS = (
    ("", "Fijo", "5 min", "fixed"),
    ("E", "Exponencial", "E(media)", "exponential"),
    ("U", "Uniforme", "U(a, b)", "uniform"),
    ("TRI", "Triangular", "TRI(a, m, b)", "triangular"),
    ("N", "Normal positiva", "N(μ, σ)", "normal"),
    ("GAMMA", "Gamma", "GAMMA(k, θ)", "gamma"),
    ("WEIBULL", "Weibull", "WEIBULL(k, λ)", "weibull"),
    ("LOGN", "Lognormal", "LOGN(m, σ)", "lognormal"),
)


def curve(shape, x):
    """Densidad relativa en x ∈ [0, 1] para dibujar la miniatura."""
    if shape == "exponential":
        return math.exp(-3.4 * x)
    if shape == "uniform":
        return 0.62 if 0.18 <= x <= 0.82 else 0.0
    if shape == "triangular":
        a, m, b = 0.1, 0.38, 0.92
        if x <= a or x >= b:
            return 0.0
        return (x - a) / (m - a) if x <= m else (b - x) / (b - m)
    if shape == "normal":
        return math.exp(-((x - 0.5) / 0.15) ** 2 / 2)
    if shape == "gamma":
        t = 9 * x
        return (t ** 1.5) * math.exp(-t) / (1.5 ** 1.5 * math.exp(-1.5))
    if shape == "weibull":
        k, t = 3.4, x / 0.62
        peak = ((k - 1) / k) ** (1 / k)
        f = lambda u: u ** (k - 1) * math.exp(-u ** k) if u > 0 else 0.0
        return f(t) / f(peak)
    if shape == "lognormal":
        if x <= 0:
            return 0.0
        t, s = x / 0.22, 0.55
        f = lambda u: math.exp(-(math.log(u)) ** 2 / (2 * s * s)) / u
        return f(t) / f(math.exp(-s * s))
    return 0.0


_THEME = {"sheet": None, "dark": True}


def is_dark(widget):
    """El tema se aplica por hoja de estilos; la paleta Qt no lo refleja."""
    sheet = QApplication.instance().styleSheet()
    if sheet != _THEME["sheet"]:
        from ..theme import get_theme
        _THEME["sheet"] = sheet
        _THEME["dark"] = sheet != get_theme("light") if sheet else widget.palette().window().color().lightness() < 128
    return _THEME["dark"]


def colors(widget):
    """Colores según el tema activo (oscuro o claro)."""
    dark = is_dark(widget)
    if dark:
        return {"panel": "#172235", "card": "#1E293B", "hover": "#243650",
                "border": "#334155", "text": "#E2E8F0", "muted": "#94A3B8",
                "accent": "#60A5FA", "chosen": "#1D3A66", "curve": "#38CFBD"}
    return {"panel": "#F1F5F9", "card": "#FFFFFF", "hover": "#E0ECFB",
            "border": "#CBD5E1", "text": "#1E293B", "muted": "#64748B",
            "accent": "#2563EB", "chosen": "#DBEAFE", "curve": "#0E9384"}


def paint_thumbnail(painter, rect, shape, color, strong=1.0):
    """Dibuja la miniatura de una distribución dentro de rect."""
    painter.save()
    painter.setRenderHint(QPainter.Antialiasing)
    base = rect.bottom() - 2
    height = rect.height() - 6
    line = QColor(color)
    fill = QColor(color)
    if shape == "fixed":
        x = rect.center().x()
        pen = QPen(line, 3)
        pen.setCapStyle(Qt.RoundCap)
        painter.setPen(pen)
        painter.drawLine(QPointF(x, base), QPointF(x, base - height))
        painter.setPen(Qt.NoPen)
        painter.setBrush(line)
        painter.drawEllipse(QPointF(x, base - height), 3.2, 3.2)
    else:
        steps = 48
        points = []
        for i in range(steps + 1):
            u = i / steps
            points.append(QPointF(rect.left() + u * rect.width(),
                                  base - height * max(0.0, min(1.0, curve(shape, u)))))
        area = QPainterPath(QPointF(rect.left(), base))
        for p in points:
            area.lineTo(p)
        area.lineTo(QPointF(rect.right(), base))
        area.closeSubpath()
        gradient = QLinearGradient(0, rect.top(), 0, base)
        fill.setAlphaF(0.42 * strong)
        gradient.setColorAt(0, fill)
        fill.setAlphaF(0.04)
        gradient.setColorAt(1, fill)
        painter.setPen(Qt.NoPen)
        painter.setBrush(gradient)
        painter.drawPath(area)
        stroke = QPainterPath(points[0])
        for p in points[1:]:
            stroke.lineTo(p)
        painter.setBrush(Qt.NoBrush)
        painter.setPen(QPen(line, 1.8, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
        painter.drawPath(stroke)
    axis = QColor(color)
    axis.setAlphaF(0.35)
    painter.setPen(QPen(axis, 1))
    painter.drawLine(QPointF(rect.left(), base + 0.5), QPointF(rect.right(), base + 0.5))
    painter.restore()


def mix(a, b, t):
    a, b = QColor(a), QColor(b)
    return QColor(round(a.red() + (b.red() - a.red()) * t),
                  round(a.green() + (b.green() - a.green()) * t),
                  round(a.blue() + (b.blue() - a.blue()) * t))


class Gallery(QWidget):
    """Galería emergente. Se cierra con Esc, clic fuera o al cambiar de aplicación."""

    chosen = Signal(int)

    def __init__(self, owner):
        super().__init__(owner, Qt.Popup | Qt.FramelessWindowHint | Qt.NoDropShadowWindowHint)
        self.owner = owner
        self.setObjectName("distributionGallery")
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.setMouseTracking(True)
        self.setFocusPolicy(Qt.StrongFocus)
        self.setAccessibleName("Galería de distribuciones")
        self.focus = 0
        self.hover = -1
        self.glow = [0.0] * len(CARDS)
        self.reveal = 1.0
        self.timer = QTimer(self)
        self.timer.setInterval(TICK_MS)
        self.timer.timeout.connect(self.step)
        rows = math.ceil(len(CARDS) / COLUMNS)
        self.setFixedSize(PAD * 2 + COLUMNS * CARD.width() + (COLUMNS - 1) * GAP,
                          PAD * 2 + rows * CARD.height() + (rows - 1) * GAP)

    # Geometría -----------------------------------------------------------
    def card_rect(self, index):
        row, column = divmod(index, COLUMNS)
        return QRect(PAD + column * (CARD.width() + GAP),
                     PAD + row * (CARD.height() + GAP), CARD.width(), CARD.height())

    def index_at(self, pos):
        for i in range(len(CARDS)):
            if self.card_rect(i).contains(pos):
                return i
        return -1

    # Apertura y cierre ---------------------------------------------------
    def open_at(self, point, current):
        self.focus = max(0, current)
        self.hover = -1
        self.glow = [0.0] * len(CARDS)
        self.reveal = 0.0
        self.move(point)
        QApplication.instance().installEventFilter(self)
        self.show()
        self.raise_()
        self.activateWindow()
        self.setFocus(Qt.PopupFocusReason)
        self.timer.start()
        self.announce()

    def close_gallery(self):
        if self.isVisible():
            self.hide()

    def hideEvent(self, event):
        QApplication.instance().removeEventFilter(self)
        self.timer.stop()
        self.hover = -1
        super().hideEvent(event)
        self.owner.gallery_closed()

    def eventFilter(self, obj, event):
        # Red de seguridad: el cierre no depende solo del comportamiento nativo de Qt.Popup.
        if not self.isVisible():
            return False
        kind = event.type()
        if kind == QEvent.ApplicationDeactivate:
            self.close_gallery()
        elif kind in (QEvent.KeyPress, QEvent.ShortcutOverride) and event.key() == Qt.Key_Escape:
            event.accept()
            if kind == QEvent.KeyPress:
                self.close_gallery()
            return True
        elif kind in (QEvent.MouseButtonPress, QEvent.MouseButtonDblClick):
            if not self.frameGeometry().contains(event.globalPosition().toPoint()):
                self.close_gallery()
                return True
        return False

    # Animación -----------------------------------------------------------
    def step(self):
        rate = TICK_MS / ANIMATION_MS
        moving = False
        if self.reveal < 1:
            self.reveal = min(1.0, self.reveal + rate * 1.4)
            moving = True
        for i in range(len(CARDS)):
            target = 1.0 if i in (self.hover, self.focus) else 0.0
            value = self.glow[i]
            if value != target:
                value = min(target, value + rate) if value < target else max(target, value - rate)
                self.glow[i] = value
                moving = True
        self.update()
        if not moving:
            self.timer.stop()

    def animate(self):
        if self.isVisible() and not self.timer.isActive():
            self.timer.start()

    # Interacción ---------------------------------------------------------
    def announce(self):
        key, name, notation, _ = CARDS[self.focus]
        self.setAccessibleDescription(f"{name}. {notation}")

    def move_focus(self, index):
        self.focus = max(0, min(len(CARDS) - 1, index))
        self.announce()
        self.animate()

    def choose(self, index):
        if 0 <= index < len(CARDS):
            self.close_gallery()
            self.chosen.emit(index)

    def keyPressEvent(self, event):
        key = event.key()
        if key == Qt.Key_Escape:
            self.close_gallery()
        elif key == Qt.Key_Right:
            self.move_focus(self.focus + 1)
        elif key == Qt.Key_Left:
            self.move_focus(self.focus - 1)
        elif key == Qt.Key_Down:
            self.move_focus(self.focus + COLUMNS)
        elif key == Qt.Key_Up:
            self.move_focus(self.focus - COLUMNS)
        elif key == Qt.Key_Home:
            self.move_focus(0)
        elif key == Qt.Key_End:
            self.move_focus(len(CARDS) - 1)
        elif key == Qt.Key_Tab:
            self.move_focus((self.focus + 1) % len(CARDS))
        elif key == Qt.Key_Backtab:
            self.move_focus((self.focus - 1) % len(CARDS))
        elif key in (Qt.Key_Return, Qt.Key_Enter, Qt.Key_Space):
            self.choose(self.focus)
        else:
            super().keyPressEvent(event)
            return
        event.accept()

    def focusNextPrevChild(self, forward):
        # Tab recorre tarjetas y no saca el foco de la galería.
        return False

    def mouseMoveEvent(self, event):
        index = self.index_at(event.position().toPoint())
        if index != self.hover:
            self.hover = index
            self.setCursor(Qt.PointingHandCursor if index >= 0 else Qt.ArrowCursor)
            if index >= 0:
                self.setToolTip(self.owner.tips[index])
            self.animate()

    def leaveEvent(self, event):
        self.hover = -1
        self.animate()
        super().leaveEvent(event)

    def mousePressEvent(self, event):
        if event.button() == Qt.LeftButton:
            index = self.index_at(event.position().toPoint())
            if index >= 0:
                self.focus = index
                self.animate()
        event.accept()

    def mouseReleaseEvent(self, event):
        if event.button() == Qt.LeftButton:
            index = self.index_at(event.position().toPoint())
            if index >= 0:
                self.choose(index)
        event.accept()

    # Dibujo --------------------------------------------------------------
    def paintEvent(self, event):
        c = colors(self.owner)
        q = QPainter(self)
        try:
            q.setRenderHint(QPainter.Antialiasing)
            ease = 1 - (1 - self.reveal) ** 3
            q.setOpacity(0.25 + 0.75 * ease)
            q.translate(0, (1 - ease) * -5)
            q.setPen(QPen(QColor(c["border"]), 1))
            q.setBrush(QColor(c["panel"]))
            q.drawRoundedRect(QRectF(self.rect()).adjusted(0.5, 0.5, -0.5, -0.5), 11, 11)
            current = self.owner.currentIndex()
            name_font = QFont(self.font())
            name_font.setPointSizeF(max(7.5, self.font().pointSizeF() - 0.5))
            name_font.setBold(True)
            small = QFont(self.font())
            small.setPointSizeF(max(7.0, self.font().pointSizeF() - 1.5))
            for i, (_, name, notation, shape) in enumerate(CARDS):
                r = QRectF(self.card_rect(i))
                g = self.glow[i]
                chosen = i == current
                background = mix(c["chosen"] if chosen else c["card"], c["hover"], g * (0.55 if chosen else 1))
                q.setBrush(background)
                if chosen:
                    q.setPen(QPen(QColor(c["accent"]), 2))
                    q.drawRoundedRect(r.adjusted(1, 1, -1, -1), 9, 9)
                else:
                    q.setPen(QPen(mix(c["border"], c["accent"], g * 0.7), 1))
                    q.drawRoundedRect(r.adjusted(0.5, 0.5, -0.5, -0.5), 9, 9)
                if i == self.focus and self.hasFocus():
                    dash = QPen(QColor(c["accent"]), 1, Qt.DotLine)
                    q.setPen(dash)
                    q.setBrush(Qt.NoBrush)
                    q.drawRoundedRect(r.adjusted(3.5, 3.5, -3.5, -3.5), 7, 7)
                lift = -1.5 * g
                thumb = QRectF(r.left() + 10, r.top() + 9 + lift, r.width() - 20, 36)
                paint_thumbnail(q, thumb, shape, c["accent"] if chosen else c["curve"], 0.75 + 0.25 * g)
                q.setPen(QColor(c["text"]))
                q.setFont(name_font)
                metrics = q.fontMetrics()
                text_rect = QRectF(r.left() + 4, r.top() + 49, r.width() - 8, 18)
                q.drawText(text_rect, Qt.AlignCenter,
                           metrics.elidedText(name, Qt.ElideRight, int(text_rect.width())))
                q.setPen(QColor(c["muted"]))
                q.setFont(small)
                metrics = q.fontMetrics()
                note_rect = QRectF(r.left() + 4, r.top() + 66, r.width() - 8, 16)
                q.drawText(note_rect, Qt.AlignCenter,
                           metrics.elidedText(notation, Qt.ElideRight, int(note_rect.width())))
                if chosen:
                    q.setPen(Qt.NoPen)
                    q.setBrush(QColor(c["accent"]))
                    q.drawEllipse(QPointF(r.right() - 11, r.top() + 11), 6, 6)
                    q.setPen(QPen(QColor("white"), 1.6, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
                    cx, cy = r.right() - 11, r.top() + 11
                    q.drawPolyline([QPointF(cx - 3, cy), QPointF(cx - 0.8, cy + 2.3), QPointF(cx + 3.2, cy - 2.4)])
        finally:
            q.end()


class DistributionPicker(QWidget):
    """Botón con la distribución elegida que abre la galería de tarjetas."""

    currentIndexChanged = Signal(int)

    def __init__(self, tips=None):
        super().__init__()
        self.setObjectName("distributionPicker")
        self.setFocusPolicy(Qt.StrongFocus)
        self.setMinimumHeight(52)
        self.setMouseTracking(True)
        self.setCursor(Qt.PointingHandCursor)
        self.tips = list(tips or [name for _, name, _, _ in CARDS])
        self._index = 0
        self._hover = False
        self._closed_at = 0
        self.gallery = Gallery(self)
        self.gallery.chosen.connect(self.setCurrentIndex)
        self._update_accessibility()

    # Interfaz compatible con QComboBox --------------------------------
    def count(self):
        return len(CARDS)

    def currentIndex(self):
        return self._index

    def currentText(self):
        return CARDS[self._index][1]

    def itemText(self, index):
        return CARDS[index][1]

    def setCurrentIndex(self, index):
        index = int(index)
        if not 0 <= index < len(CARDS) or index == self._index:
            return
        self._index = index
        self._update_accessibility()
        self.update()
        self.currentIndexChanged.emit(index)

    def _update_accessibility(self):
        self.setAccessibleName("Distribución: " + self.currentText())
        self.setToolTip(self.tips[self._index])

    # Galería ------------------------------------------------------------
    def isPopupVisible(self):
        return self.gallery.isVisible()

    def showPopup(self):
        if self.gallery.isVisible() or not self.isEnabled():
            return
        size = self.gallery.size()
        below = self.mapToGlobal(QPoint(0, self.height() + 4))
        screen = self.screen().availableGeometry()
        x = min(max(screen.left() + 4, below.x()), screen.right() - size.width() - 4)
        y = below.y()
        if y + size.height() > screen.bottom():
            above = self.mapToGlobal(QPoint(0, -4)).y() - size.height()
            y = max(screen.top() + 4, above)
        self.gallery.open_at(QPoint(x, y), self._index)
        self.update()

    def hidePopup(self):
        self.gallery.close_gallery()

    def gallery_closed(self):
        from time import monotonic
        self._closed_at = monotonic()
        self.update()
        if self.isVisible() and self.window().isActiveWindow():
            self.setFocus(Qt.PopupFocusReason)

    def hideEvent(self, event):
        self.hidePopup()
        super().hideEvent(event)

    # Eventos -------------------------------------------------------------
    def mousePressEvent(self, event):
        from time import monotonic
        if event.button() == Qt.LeftButton:
            # Un clic sobre el botón con la galería abierta solo la cierra.
            if monotonic() - self._closed_at > 0.25:
                self.showPopup()
            event.accept()
            return
        super().mousePressEvent(event)

    def keyPressEvent(self, event):
        key = event.key()
        alt = event.modifiers() & Qt.AltModifier
        if key in (Qt.Key_Space, Qt.Key_Return, Qt.Key_Enter, Qt.Key_F4) or (alt and key == Qt.Key_Down):
            self.showPopup()
        elif key in (Qt.Key_Down, Qt.Key_Right):
            self.setCurrentIndex(min(self.count() - 1, self._index + 1))
        elif key in (Qt.Key_Up, Qt.Key_Left):
            self.setCurrentIndex(max(0, self._index - 1))
        elif key == Qt.Key_Home:
            self.setCurrentIndex(0)
        elif key == Qt.Key_End:
            self.setCurrentIndex(self.count() - 1)
        else:
            super().keyPressEvent(event)
            return
        event.accept()

    def wheelEvent(self, event):
        # La rueda no cambia la distribución por accidente al desplazar el diálogo.
        event.ignore()

    def enterEvent(self, event):
        self._hover = True
        self.update()
        super().enterEvent(event)

    def leaveEvent(self, event):
        self._hover = False
        self.update()
        super().leaveEvent(event)

    def focusInEvent(self, event):
        self.update()
        super().focusInEvent(event)

    def focusOutEvent(self, event):
        self.update()
        super().focusOutEvent(event)

    def sizeHint(self):
        return QSize(260, 52)

    def paintEvent(self, event):
        c = colors(self)
        q = QPainter(self)
        try:
            q.setRenderHint(QPainter.Antialiasing)
            r = QRectF(self.rect()).adjusted(0.5, 0.5, -0.5, -0.5)
            active = self.hasFocus() or self.gallery.isVisible()
            q.setBrush(QColor(c["hover"] if self._hover and self.isEnabled() else c["card"]))
            q.setPen(QPen(QColor(c["accent"] if active else c["border"]), 1.5 if active else 1))
            q.drawRoundedRect(r, 7, 7)
            _, name, notation, shape = CARDS[self._index]
            thumb = QRectF(r.left() + 12, r.top() + 9, 58, r.height() - 18)
            paint_thumbnail(q, thumb, shape, c["curve"])
            font = QFont(self.font())
            font.setBold(True)
            q.setFont(font)
            q.setPen(QColor(c["text"]))
            q.drawText(QRectF(r.left() + 84, r.top() + 6, r.width() - 124, r.height() / 2 - 4),
                       Qt.AlignLeft | Qt.AlignBottom, name)
            small = QFont(self.font())
            small.setPointSizeF(max(7.0, self.font().pointSizeF() - 1))
            q.setFont(small)
            q.setPen(QColor(c["muted"]))
            q.drawText(QRectF(r.left() + 84, r.center().y() + 1, r.width() - 124, r.height() / 2 - 6),
                       Qt.AlignLeft | Qt.AlignTop, notation)
            q.setPen(QPen(QColor("#549bdf"), 2, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
            x, y = r.right() - 18, r.center().y()
            if self.gallery.isVisible():
                q.drawPolyline([QPointF(x - 5, y + 2), QPointF(x, y - 3), QPointF(x + 5, y + 2)])
            else:
                q.drawPolyline([QPointF(x - 5, y - 2), QPointF(x, y + 3), QPointF(x + 5, y - 2)])
        finally:
            q.end()

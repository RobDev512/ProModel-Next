"""Series: cómo cambia una medida durante la simulación, en una réplica o en el promedio de todas."""
from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QPainter, QPainterPath, QPen, QPolygonF
from PySide6.QtWidgets import QHBoxLayout, QLabel, QVBoxLayout, QWidget

from ..widgets.gallery import Selector


def ticks(low, high, count=5):
    """Marcas redondas (1, 2 o 5 por una potencia de diez)."""
    from math import ceil, floor, log10
    raw = (high-low)/count or 1
    power = 10**floor(log10(raw))
    step = next(m*power for m in (1, 2, 5, 10) if m*power >= raw*.999)
    return [step*i for i in range(ceil(low/step-1e-9), floor(high/step+1e-9)+1)]


class SeriesChart(QWidget):
    def __init__(self):
        super().__init__()
        self.setMouseTracking(True)
        self.setMinimumHeight(260)
        self.setAccessibleName("Serie de tiempo")
        self.line = []
        self.hover = None

    def load(self, line, low, high, horizon, warm, unit):
        self.line, self.low, self.high = line, low, high
        self.horizon, self.warm, self.unit = horizon, warm, unit
        self.top = max(high or line or [0]) or 1
        self.update()

    def area(self):
        return QRectF(62, 14, max(1, self.width()-84), max(1, self.height()-58))

    def point(self, i, value):
        box = self.area()
        return QPointF(box.left()+box.width()*(i+.5)/len(self.line), box.bottom()-box.height()*value/(self.top*1.06))

    def mouseMoveEvent(self, event):
        box = self.area()
        inside = self.line and box.contains(event.position())
        self.hover = min(len(self.line)-1, int((event.position().x()-box.left())/box.width()*len(self.line))) if inside else None
        self.update()

    def leaveEvent(self, event):
        self.hover = None
        self.update()

    def paintEvent(self, event):
        q = QPainter(self)
        q.setRenderHint(QPainter.Antialiasing)
        q.setPen(Qt.NoPen)
        q.setBrush(QColor("#111e32"))
        q.drawRoundedRect(QRectF(self.rect()), 10, 10)
        text, grid = QColor("#c5d8ee"), QColor("#2a3d57")
        if not self.line:
            q.end()
            return
        box = self.area()
        for v in ticks(0, self.top*1.06):
            y = box.bottom()-box.height()*v/(self.top*1.06)
            q.setPen(grid)
            q.drawLine(QPointF(box.left(), y), QPointF(box.right(), y))
            q.setPen(text)
            q.drawText(QRectF(0, y-10, 54, 20), Qt.AlignRight | Qt.AlignVCenter, f"{v:.4g}")
        for v in ticks(0, self.horizon, 8):
            x = box.left()+box.width()*v/self.horizon
            q.setPen(grid)
            q.drawLine(QPointF(x, box.top()), QPointF(x, box.bottom()))
            q.setPen(text)
            q.drawText(QRectF(x-40, box.bottom()+4, 80, 18), Qt.AlignCenter, f"{v:.6g}")
        q.drawText(QRectF(box.left(), box.bottom()+22, box.width(), 18), Qt.AlignCenter, f"Tiempo ({self.unit})")
        if self.high:
            band = QPolygonF([self.point(i, v) for i, v in enumerate(self.high)] +
                             [self.point(i, self.low[i]) for i in reversed(range(len(self.low)))])
            q.setPen(Qt.NoPen)
            q.setBrush(QColor(90, 160, 240, 55))
            q.drawPolygon(band)
        path = QPainterPath(self.point(0, self.line[0]))
        for i, v in enumerate(self.line[1:], 1):
            path.lineTo(self.point(i, v))
        q.setBrush(Qt.NoBrush)
        q.setPen(QPen(QColor("#43dac5"), 2))
        q.drawPath(path)
        if self.warm:
            x = box.left()+box.width()*self.warm/self.horizon
            q.setPen(QPen(QColor("#ffc375"), 1.5, Qt.DashLine))
            q.drawLine(QPointF(x, box.top()), QPointF(x, box.bottom()))
            q.drawText(QRectF(x+5, box.top(), 160, 18), Qt.AlignLeft, "Fin del calentamiento")
        if self.hover is not None:
            p = self.point(self.hover, self.line[self.hover])
            q.setPen(QPen(QColor("#8fb4dc"), 1, Qt.DotLine))
            q.drawLine(QPointF(p.x(), box.top()), QPointF(p.x(), box.bottom()))
            q.setPen(QPen(QColor("#111e32"), 2))
            q.setBrush(QColor("#43dac5"))
            q.drawEllipse(p, 5, 5)
            label = f"{self.horizon*(self.hover+.5)/len(self.line):.5g} {self.unit}: {self.line[self.hover]:.4g}"
            if self.high:
                label += f"  (de {self.low[self.hover]:.4g} a {self.high[self.hover]:.4g})"
            width = q.fontMetrics().horizontalAdvance(label)+18
            tag = QRectF(min(max(box.left(), p.x()-width/2), box.right()-width), box.top()+2, width, 24)
            q.setPen(QColor("#4d6a8c"))
            q.setBrush(QColor("#1d2f49"))
            q.drawRoundedRect(tag, 6, 6)
            q.setPen(QColor("white"))
            q.drawText(tag, Qt.AlignCenter, label)
        q.end()


class SeriesView(QWidget):
    def __init__(self):
        super().__init__()
        self.rows = []
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(9)
        row = QHBoxLayout()
        self.measure, self.replica = Selector(), Selector()
        self.measure.setAccessibleName("Medida")
        self.replica.setAccessibleName("Réplica de la serie")
        self.replica.setMinimumWidth(190)
        for box in (self.measure, self.replica):
            box.currentIndexChanged.connect(self.show_series)
        row.addWidget(QLabel("Medida"))
        row.addWidget(self.measure, 1)
        row.addWidget(QLabel("Mostrar"))
        row.addWidget(self.replica)
        layout.addLayout(row)
        self.chart = SeriesChart()
        layout.addWidget(self.chart, 1)
        self.note = QLabel()
        self.note.setWordWrap(True)
        layout.addWidget(self.note)

    def load(self, job):
        previous = self.measure.currentText()
        self.rows = [r["series"] for r in job.rows]
        self.horizon, self.warm = job.minutes/job.scale, job.warm/job.scale
        self.unit = job.unit
        for box in (self.measure, self.replica):
            box.blockSignals(True)
            box.clear()
        names = list(self.rows[0])
        self.measure.addItems(names)
        self.measure.setCurrentIndex(names.index(previous) if previous in names else 0)
        if len(self.rows) > 1:
            self.replica.addItem("Promedio de réplicas")
        self.replica.addItems([f"Réplica {i}  ·  Semilla {job.seed+i-1}" for i in range(1, len(self.rows)+1)])
        for box in (self.measure, self.replica):
            box.blockSignals(False)
        self.replica.setEnabled(len(self.rows) > 1)
        self.show_series()

    def data(self, name):
        """Línea y, en el promedio, el mínimo y el máximo entre réplicas."""
        lists = [r[name] for r in self.rows]
        chosen = self.replica.currentIndex()-(len(lists) > 1)
        if chosen >= 0:
            return lists[chosen], None, None
        points = list(zip(*lists))
        return [sum(p)/len(p) for p in points], [min(p) for p in points], [max(p) for p in points]

    def show_series(self, *_):
        if not self.rows or self.measure.currentIndex() < 0:
            return
        line, low, high = self.data(self.measure.currentText())
        self.chart.load(line, low, high, self.horizon, self.warm, self.unit)
        every = self.horizon/len(line)
        self.note.setText(f"Cada punto es el promedio de {every:.4g} {self.unit}. " +
                          ("La banda va de la réplica más baja a la más alta. " if high else "") +
                          "Sirve para elegir el calentamiento: termina donde la línea deja de subir y se estabiliza.")

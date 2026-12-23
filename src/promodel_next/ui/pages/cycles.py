"""Ciclos de arribo: cuántas llegadas hay en cada tramo de un periodo que se repite."""
from copy import deepcopy

from PySide6.QtCore import QRectF, Qt, Signal
from PySide6.QtGui import QColor, QPainter
from PySide6.QtWidgets import (QDialog, QHBoxLayout, QLabel, QLineEdit, QListWidget, QMessageBox, QPushButton,
                               QVBoxLayout, QWidget)

from ...models import ciclos
from ..widgets.gallery import Selector
from .shifts import cell, table
from .visual_controls import Switch


def clock(minutes):
    return f"{int(minutes)//60}:{int(minutes)%60:02d}"


class CycleChart(QWidget):
    """Llegadas por hora en cada tramo; el ancho de la barra es su duración."""

    def __init__(self):
        super().__init__()
        self.spans = []
        self.setMinimumHeight(120)
        self.setAccessibleName("Llegadas por hora del ciclo")

    def load(self, data):
        self.spans = data["tramos"] if data else []
        self.update()

    def paintEvent(self, event):
        q = QPainter(self)
        q.setRenderHint(QPainter.Antialiasing)
        color = self.palette().text().color()
        q.setPen(color)
        if self.spans:
            total = sum(d for d, _ in self.spans)
            rates = [60*n/d for d, n in self.spans]
            peak, x = max(rates) or 1, 4.
            width, height = self.width()-8, self.height()-38
            q.drawText(QRectF(4, 0, width, 16), Qt.AlignLeft, "Llegadas por hora")
            for (d, _), rate in zip(self.spans, rates):
                w = width*d/total
                h = height*rate/peak
                q.setPen(Qt.NoPen)
                q.setBrush(QColor("#3b82f6"))
                q.drawRoundedRect(QRectF(x+1, 18+height-h, max(1, w-2), h), 3, 3)
                if w > 34:
                    q.setPen(QColor("white") if h > 20 else color)
                    q.drawText(QRectF(x, 18+height-h if h > 20 else 18+height-h-17, w, 17), Qt.AlignCenter, f"{rate:.3g}")
                x += w
            q.setPen(color)
            q.drawText(QRectF(4, self.height()-18, width, 16), Qt.AlignLeft, "0:00")
            q.drawText(QRectF(4, self.height()-18, width, 16), Qt.AlignRight, clock(total))
        q.end()


class CyclesDialog(QDialog):
    changed = Signal()

    def __init__(self, parent, project):
        super().__init__(parent)
        self.project, self.loading, self.current = project, False, None
        self.setWindowTitle("Ciclos de arribo")
        self.resize(820, 580)
        layout = QVBoxLayout(self)
        layout.setSpacing(9)
        note = QLabel("Un ciclo reparte las llegadas en tramos, por ejemplo más gente a la hora de la comida, y se repite al terminar. "
                      "Empieza en la Primera vez del arribo, y sus Ocurrencias cuentan ciclos completos.")
        note.setWordWrap(True)
        layout.addWidget(note)
        body = QHBoxLayout()
        layout.addLayout(body, 1)
        left = QVBoxLayout()
        self.list = QListWidget()
        self.list.setObjectName("cycleList")
        self.list.setFixedWidth(210)
        self.list.setAccessibleName("Ciclos")
        self.list.currentRowChanged.connect(self.pick)
        left.addWidget(self.list, 1)
        row = QHBoxLayout()
        self.add_button, self.remove_button = QPushButton("Nuevo"), QPushButton("Eliminar")
        self.add_button.clicked.connect(self.add)
        self.remove_button.clicked.connect(self.remove)
        row.addWidget(self.add_button)
        row.addWidget(self.remove_button)
        left.addLayout(row)
        body.addLayout(left)
        self.panel = QWidget()
        right = QVBoxLayout(self.panel)
        right.setContentsMargins(6, 0, 0, 0)
        row = QHBoxLayout()
        self.name = QLineEdit()
        self.name.setMaxLength(40)
        self.name.setAccessibleName("Nombre del ciclo")
        self.name.editingFinished.connect(self.rename)
        self.random = Switch("Cantidad al azar")
        self.random.setToolTip("Las llegadas siguen un proceso de Poisson: la cantidad escrita es el promedio y varía en cada ciclo.")
        self.random.toggled.connect(self.set_random)
        row.addWidget(QLabel("Nombre"))
        row.addWidget(self.name, 1)
        row.addWidget(self.random)
        right.addLayout(row)
        self.table = table(["Desde", "Hasta", "Duración (min)", "Arribos"], editable=True)
        self.table.cellChanged.connect(self.edit)
        right.addWidget(self.table, 1)
        row = QHBoxLayout()
        self.add_span, self.remove_span = QPushButton("Añadir tramo"), QPushButton("Quitar tramo")
        self.add_span.clicked.connect(self.new_span)
        self.remove_span.clicked.connect(self.drop_span)
        self.total = QLabel()
        row.addWidget(self.add_span)
        row.addWidget(self.remove_span)
        row.addWidget(self.total, 1, Qt.AlignRight)
        right.addLayout(row)
        self.chart = CycleChart()
        right.addWidget(self.chart)
        row = QHBoxLayout()
        self.target = Selector()
        self.target.setAccessibleName("Arribo que usará el ciclo")
        self.target.addItems([f"{i}. {a['entidad']} en {a['locacion']}" for i, a in enumerate(project.arribos, 1)])
        self.assign_button = QPushButton("Usar en este arribo")
        self.assign_button.clicked.connect(self.assign)
        row.addWidget(self.target, 1)
        row.addWidget(self.assign_button)
        right.addLayout(row)
        self.used = QLabel()
        self.used.setWordWrap(True)
        right.addWidget(self.used)
        body.addWidget(self.panel, 1)
        row = QHBoxLayout()
        row.addStretch()
        close = QPushButton("Cerrar")
        close.clicked.connect(self.accept)
        row.addWidget(close)
        layout.addLayout(row)
        for button in self.findChildren(QPushButton):
            button.setAutoDefault(False)
        self.load()

    def load(self):
        self.loading = True
        names = list(self.project.ciclos)
        if self.current not in names:
            self.current = names[0] if names else None
        self.list.clear()
        self.list.addItems(names)
        if self.current:
            self.list.setCurrentRow(names.index(self.current))
        self.loading = False
        self.show_current()

    def show_current(self):
        self.loading = True
        data = self.project.ciclos.get(self.current)
        self.panel.setEnabled(data is not None)
        self.remove_button.setEnabled(data is not None)
        self.name.setText(self.current or "")
        self.random.setChecked(bool(data and data["azar"]))
        spans = data["tramos"] if data else []
        self.table.setRowCount(len(spans))
        start = 0
        for i, (minutes, count) in enumerate(spans):
            for j, (text, editable) in enumerate(((clock(start), False), (clock(start+minutes), False), (f"{minutes:g}", True), (str(count), True))):
                self.table.setItem(i, j, cell(text, editable))
            start += minutes
        self.total.setText(f"{ciclos.total(data)} arribos en {clock(start)} horas" if data else "")
        self.chart.load(data)
        used = ciclos.usos(self.project, self.current) if data else []
        self.used.setText(f"Lo usa: {'; '.join(used)}." if used else "Ningún arribo lo usa todavía." if data else "Pulsa Nuevo para crear un ciclo.")
        self.assign_button.setEnabled(bool(data and self.project.arribos))
        self.remove_span.setEnabled(len(spans) > 1)
        self.loading = False

    def pick(self, row):
        if not self.loading and row >= 0:
            self.current = list(self.project.ciclos)[row]
            self.show_current()

    def save(self, name, data, previous):
        try:
            ciclos.guardar(self.project, previous, name, data)
        except ValueError as error:
            self.show_current()
            self.loading = True  # el aviso quita el foco y repetiría la señal
            QMessageBox.warning(self, "Ciclos de arribo", str(error))
            self.loading = False
            return False
        self.current = name
        self.changed.emit()
        self.load()
        return True

    def add(self):
        used = {n.casefold() for n in self.project.ciclos}
        name = next(n for n in ("Ciclo", *(f"Ciclo {i}" for i in range(2, 9999))) if n.casefold() not in used)
        self.save(name, {"azar": True, "tramos": [[240, 24], [120, 30], [120, 12]]}, None)

    def remove(self):
        from ..removal import confirm
        if ciclos.usos(self.project, self.current) or confirm(self, f"el ciclo «{self.current}»"):
            try:
                ciclos.eliminar(self.project, self.current)
            except ValueError as error:
                QMessageBox.warning(self, "Ciclos de arribo", str(error))
                return
            self.changed.emit()
            self.load()

    def rename(self):
        name = self.name.text().strip()
        if not self.loading and self.current and name != self.current:
            self.save(name, self.project.ciclos[self.current], self.current)

    def modify(self, change):
        data = deepcopy(self.project.ciclos[self.current])
        change(data)
        return self.save(self.current, data, self.current)

    def set_random(self, on):
        if not self.loading and self.current:
            self.modify(lambda d: d.update(azar=on))

    def new_span(self):
        self.modify(lambda d: d["tramos"].append([60, 6]))

    def drop_span(self):
        row = self.table.currentRow() if self.table.currentRow() >= 0 else self.table.rowCount()-1
        self.modify(lambda d: d["tramos"].pop(row))

    def edit(self, row, column):
        if self.loading or column < 2:
            return
        text = self.table.item(row, column).text().strip().replace(",", ".")
        try:
            value = float(text) if column == 2 else int(text)
        except ValueError:
            value = -1  # la validación explica qué se espera
        if isinstance(value, float) and value.is_integer():
            value = int(value)
        self.modify(lambda d: d["tramos"][row].__setitem__(column-2, value))

    def assign(self):
        self.project.arribos[self.target.currentIndex()]["frecuencia"] = ciclos.cita(self.current)
        self.changed.emit()
        self.show_current()

"""Turnos, descansos y fallas de locaciones y recursos (Motor 18)."""
from copy import deepcopy

from PySide6.QtCore import QRectF, Qt, Signal
from PySide6.QtGui import QColor, QPainter, QPen, QShortcut
from PySide6.QtWidgets import (QAbstractItemView, QButtonGroup, QFrame, QHBoxLayout, QHeaderView, QLabel, QLineEdit,
                               QMessageBox, QPushButton, QStackedWidget, QTableWidget, QTableWidgetItem,
                               QVBoxLayout, QWidget)

from ...models import turnos
from ...motor.simulador import leer_tiempo_paro
from ..widgets.gallery import Selector
from .resources import CellEditor
from .simulation import Switch

WORK, REST = QColor("#3b82f6"), QColor("#f59e0b")
CARD = "QFrame#shiftCard {border:1px solid #334760;border-radius:10px;}"
HEAD = "QLabel#shiftTitle {font-size:15px;font-weight:600;}"
FULL = "Siempre disponible"


def table(headers, editable=False):
    t = QTableWidget(0, len(headers))
    t.setHorizontalHeaderLabels(headers)
    t.verticalHeader().hide()
    t.verticalHeader().setDefaultSectionSize(max(38, t.fontMetrics().height()+16))
    t.setSelectionBehavior(QAbstractItemView.SelectRows)
    t.setSelectionMode(QAbstractItemView.SingleSelection)
    t.setAlternatingRowColors(True)
    t.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
    t.setItemDelegate(CellEditor(t))  # También da a las listas toda la altura de la celda.
    if not editable:
        t.setEditTriggers(QAbstractItemView.NoEditTriggers)
    return t


def cell(text, editable=False):
    item = QTableWidgetItem(text)
    item.setToolTip(text)
    if not editable:
        item.setFlags(item.flags() & ~Qt.ItemIsEditable)
    return item


def heading(text=""):
    label = QLabel(text)
    label.setObjectName("shiftTitle")
    label.setStyleSheet(HEAD)
    return label


class WeekChart(QWidget):
    """Semana del turno: azul trabaja, ámbar descansa. La línea marca el inicio de la simulación."""

    def __init__(self):
        super().__init__()
        self.setFixedHeight(7*13+17)
        self.spans, self.rests, self.start = [], [], None
        self.setAccessibleName("Semana del turno")

    def load(self, shift, start):
        self.spans = turnos.Calendario(shift, start).tramos if shift else []
        self.rests = []
        for day in shift["dias"] if shift else []:
            for a, b in shift["descansos"]:
                a, b = ((v-shift["inicio"]) % turnos.DIA+shift["inicio"]+day*turnos.DIA for v in (a, b))
                self.rests.append((a % turnos.SEMANA, a % turnos.SEMANA+b-a))
        self.start = start
        self.update()

    def pieces(self, spans):
        """Divide cada intervalo por día: (día, inicio, fin)."""
        for a, b in spans:
            while a < b:
                end = min(b, (a//turnos.DIA+1)*turnos.DIA)
                yield int(a//turnos.DIA) % 7, a % turnos.DIA, end-a//turnos.DIA*turnos.DIA
                a = end

    def paintEvent(self, event):
        q = QPainter(self)
        q.setRenderHint(QPainter.Antialiasing)
        text = self.palette().text().color()
        font = q.font()
        font.setPixelSize(10)
        q.setFont(font)
        left, width = 34, max(1, self.width()-46)
        q.setPen(text)
        for hour in range(0, 25, 3):
            q.drawText(QRectF(left+width*hour/24-20, 0, 40, 13), Qt.AlignCenter, f"{hour}")
        base = QColor(text)
        base.setAlpha(28)
        for day, name in enumerate(turnos.CORTOS):
            y = 15+13*day
            q.setPen(text)
            q.drawText(QRectF(0, y, left-6, 11), Qt.AlignVCenter | Qt.AlignRight, name)
            q.setPen(Qt.NoPen)
            q.setBrush(base)
            q.drawRoundedRect(QRectF(left, y, width, 10), 2, 2)
        for spans, color in ((self.spans, WORK), (self.rests, REST)):
            q.setBrush(color)
            for day, a, b in self.pieces(spans):
                q.drawRect(QRectF(left+width*a/turnos.DIA, 15+13*day, width*(b-a)/turnos.DIA, 10))
        if self.start and self.isEnabled():
            x, y = left+width*self.start[1]/turnos.DIA, 15+13*self.start[0]
            q.setPen(QPen(text, 2))
            q.drawLine(int(x), y-1, int(x), y+11)
        q.end()


class ShiftsTab(QWidget):
    changed = Signal()

    def __init__(self):
        super().__init__()
        self.project = self.current = None
        self.loading = False
        self.names = []
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(9)
        bar = QHBoxLayout()
        self.new_name = QLineEdit()
        self.new_name.setPlaceholderText("Nombre del turno, por ejemplo Matutino")
        self.new_name.setMaxLength(40)
        self.new_name.returnPressed.connect(self.add)
        self.add_button = QPushButton("Añadir turno")
        self.add_button.clicked.connect(self.add)
        self.remove_button = QPushButton("Eliminar")
        self.remove_button.clicked.connect(self.remove)
        bar.addWidget(self.new_name, 1)
        bar.addWidget(self.add_button)
        bar.addWidget(self.remove_button)
        layout.addLayout(bar)
        self.table = table(["Turno", "Días", "Horario", "Descansos", "Lo usan"])
        for column in range(3):
            self.table.horizontalHeader().setSectionResizeMode(column, QHeaderView.ResizeToContents)
        self.table.currentCellChanged.connect(self.pick)
        shortcut = QShortcut("Delete", self.table)
        shortcut.setContext(Qt.WidgetShortcut)
        shortcut.setAutoRepeat(False)
        shortcut.activated.connect(self.remove)
        layout.addWidget(self.table, 1)
        self.card = QFrame()
        self.card.setObjectName("shiftCard")
        self.card.setStyleSheet(CARD)
        box = QVBoxLayout(self.card)
        box.setContentsMargins(14, 10, 14, 10)
        box.setSpacing(7)
        row = QHBoxLayout()
        row.setSpacing(8)
        self.fields = {}
        for key, text, width in (("nombre", "Nombre", 0), ("inicio", "Entrada", 66), ("fin", "Salida", 66), ("descansos", "Descansos", 0)):
            field = QLineEdit()
            field.setAccessibleName(text)
            field.editingFinished.connect(self.edit)
            if width:
                field.setFixedWidth(width)
            self.fields[key] = field
            row.addWidget(QLabel(text))
            row.addWidget(field, 0 if width else 2 if key == "descansos" else 1)
        self.fields["nombre"].setMaxLength(40)
        self.fields["fin"].setToolTip("Si es igual o anterior a la entrada, el turno termina al día siguiente.")
        self.fields["descansos"].setPlaceholderText("10:00-10:15, 13:00-13:30")
        box.addLayout(row)
        row = QHBoxLayout()
        row.setSpacing(5)
        self.days = []
        for i, name in enumerate(turnos.CORTOS):
            button = QPushButton(name)
            button.setObjectName("dayButton")
            button.setAccessibleName(turnos.DIAS[i])
            button.setCheckable(True)
            button.setFixedSize(46, 30)
            button.setStyleSheet("QPushButton#dayButton {padding:0;} QPushButton#dayButton:checked {background:#245695;color:white;}")
            button.clicked.connect(self.edit)
            self.days.append(button)
            row.addWidget(button)
        self.hours = QLabel()
        row.addSpacing(8)
        row.addWidget(self.hours, 1)
        box.addLayout(row)
        self.chart = WeekChart()
        box.addWidget(self.chart)
        layout.addWidget(self.card)

    def load(self, project):
        self.loading = True
        try:
            self.project = project
            self.names = list(project.turnos) if project else []
            if self.current not in self.names:
                self.current = self.names[0] if self.names else None
            self.table.setRowCount(len(self.names))
            for i, name in enumerate(self.names):
                t = project.turnos[name]
                late = " (+1 día)" if t["fin"] <= t["inicio"] else ""
                for j, text in enumerate((name, turnos.escribir_dias(t["dias"]), f"{turnos.hora(t['inicio'])} a {turnos.hora(t['fin'])}{late}",
                                          turnos.escribir_descansos(t["descansos"]) or "Sin descansos",
                                          ", ".join(turnos.citas(project, name)) or "Nadie todavía")):
                    self.table.setItem(i, j, cell(text))
            if self.current:
                self.table.selectRow(self.names.index(self.current))
        finally:
            self.loading = False
        self.show_current()

    def show_current(self):
        t = self.project.turnos.get(self.current) if self.project else None
        self.card.setEnabled(t is not None)
        self.remove_button.setEnabled(t is not None)
        self.fields["nombre"].setText(self.current or "")
        for key in ("inicio", "fin"):
            self.fields[key].setText(turnos.hora(t[key]) if t else "")
        self.fields["descansos"].setText(turnos.escribir_descansos(t["descansos"]) if t else "")
        for i, button in enumerate(self.days):
            button.setChecked(bool(t) and i in t["dias"])
        self.chart.load(t, self.project.disponibilidad["inicio"] if self.project else None)
        total = sum(b-a for a, b in self.chart.spans)/60
        self.hours.setText(f"{total:g} horas de trabajo por semana" if t else "Añade un turno para definir su horario.")

    def pick(self, row, *_):
        if not self.loading and 0 <= row < len(self.names):
            self.current = self.names[row]
            self.show_current()

    def fail(self, error):
        # El aviso quita el foco y repetiría la señal del campo.
        self.loading = True
        try:
            self.show_current()
            QMessageBox.warning(self, "Turnos y fallas", str(error))
        finally:
            self.loading = False

    def add(self):
        name = self.new_name.text().strip()
        try:
            turnos.guardar_turno(self.project, None, name, dict(dias=[0, 1, 2, 3, 4], inicio=480, fin=960, descansos=[]))
        except ValueError as error:
            self.fail(error)
            return
        self.new_name.clear()
        self.current = name
        self.changed.emit()

    def edit(self, *_):
        if self.loading or not self.current:
            return
        previous = self.project.turnos[self.current]
        try:
            name = self.fields["nombre"].text().strip()
            data = dict(dias=[i for i, b in enumerate(self.days) if b.isChecked()],
                        inicio=turnos.leer_hora(self.fields["inicio"].text()), fin=turnos.leer_hora(self.fields["fin"].text()),
                        descansos=turnos.leer_descansos(self.fields["descansos"].text()))
            if data == previous and name == self.current:
                self.show_current()
                return
            turnos.guardar_turno(self.project, self.current, name, data)
        except ValueError as error:
            self.fail(error)
            return
        self.current = name
        self.changed.emit()

    def remove(self):
        from ..removal import confirm
        if not self.current:
            return
        # Si está asignado, el aviso va directo, sin pedir antes una confirmación.
        if turnos.citas(self.project, self.current) or confirm(self, f"el turno «{self.current}»"):
            try:
                turnos.eliminar_turno(self.project, self.current)
            except ValueError as error:
                self.fail(error)
                return
            self.changed.emit()


class AssignTab(QWidget):
    changed = Signal()

    def __init__(self):
        super().__init__()
        self.project = self.current = None
        self.loading = False
        self.keys = []
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(9)
        self.table = table(["Elemento", "Tipo", "Turno", "Fallas"])
        self.table.currentCellChanged.connect(self.pick)
        self.table.setMinimumHeight(124)
        layout.addWidget(self.table, 3)
        self.card = QFrame()
        self.card.setObjectName("shiftCard")
        self.card.setStyleSheet(CARD)
        box = QVBoxLayout(self.card)
        box.setContentsMargins(14, 10, 14, 10)
        box.setSpacing(7)
        row = QHBoxLayout()
        self.title = heading()
        self.add_button = QPushButton("Añadir falla")
        self.add_button.clicked.connect(self.add)
        self.remove_button = QPushButton("Eliminar falla")
        self.remove_button.clicked.connect(self.remove)
        row.addWidget(self.title, 1)
        row.addWidget(self.add_button)
        row.addWidget(self.remove_button)
        box.addLayout(row)
        self.failures = table(["Nombre", "Ocurre según", "Ocurre cada", "Contado desde", "Reparación"], editable=True)
        self.failures.setMinimumHeight(84)
        self.failures.cellChanged.connect(self.edit)
        shortcut = QShortcut("Delete", self.failures)
        shortcut.setContext(Qt.WidgetShortcut)
        shortcut.setAutoRepeat(False)
        shortcut.activated.connect(self.remove)
        box.addWidget(self.failures, 1)
        self.finish = Switch("Terminar las piezas antes de parar")
        self.finish.setToolTip("En un descanso, al salir de turno o al fallar, la locación deja de recibir piezas y para cuando queda vacía.")
        self.finish.toggled.connect(self.set_finish)
        box.addWidget(self.finish)
        self.note = QLabel()
        self.note.setWordWrap(True)
        box.addWidget(self.note)
        layout.addWidget(self.card, 2)

    @property
    def data(self):
        return deepcopy(turnos.ficha(self.project, *self.current))

    def label(self, key):
        return key[1] if key[0] == "recursos" else next(l["nombre"] for l in self.project.locaciones if l["id"] == key[1])

    def load(self, project):
        self.loading = True
        try:
            if project is not self.project:
                self.current = None
            self.project = project
            self.keys = ([("locaciones", l["id"]) for l in project.locaciones] +
                         [("recursos", n) for n in project.recursos]) if project else []
            if self.current not in self.keys:
                self.current = self.keys[0] if self.keys else None
            shifts = list(project.turnos) if project else []
            self.table.setRowCount(len(self.keys))
            for i, key in enumerate(self.keys):
                f = turnos.ficha(project, *key)
                self.table.setItem(i, 0, cell(self.label(key)))
                self.table.setItem(i, 1, cell("Locación" if key[0] == "locaciones" else "Recurso"))
                self.table.setItem(i, 2, cell(""))
                box = Selector()
                box.addItems([FULL, *shifts])
                box.setCurrentIndex(shifts.index(f["turno"])+1 if f["turno"] else 0)
                box.setAccessibleName(f"Turno de {self.label(key)}")
                box.currentIndexChanged.connect(lambda n, k=key: self.assign(k, n))
                self.table.setCellWidget(i, 2, box)
                self.table.setItem(i, 3, cell(", ".join(x["nombre"] for x in f["fallas"]) or "Sin fallas"))
            if self.current:
                self.table.selectRow(self.keys.index(self.current))
        finally:
            self.loading = False
        self.show_current()

    def show_current(self):
        self.card.setEnabled(self.current is not None)
        rows = self.data["fallas"] if self.current else []
        resource = bool(self.current) and self.current[0] == "recursos"
        self.title.setText(f"Fallas de {self.label(self.current)}" if self.current else "Fallas")
        self.loading = True
        try:
            self.failures.setRowCount(len(rows))
            for i, f in enumerate(rows):
                for j, key in ((0, "nombre"), (2, "cada"), (4, "dura")):
                    self.failures.setItem(i, j, cell(f[key], True))
                self.failures.setItem(i, 1, cell(turnos.BASES[f["base"]]))
                self.failures.setItem(i, 3, cell(turnos.DESDE[f.get("desde", "fin")]))
                self.failures.removeCellWidget(i, 1)
                self.failures.removeCellWidget(i, 3)
                if f["base"] == "reloj":
                    since = Selector()
                    since.addItems(turnos.DESDE.values())
                    since.setCurrentIndex(list(turnos.DESDE).index(f.get("desde", "fin")))
                    since.setAccessibleName(f"Contado desde, {f['nombre']}")
                    since.currentIndexChanged.connect(lambda n, i=i: self.recount(i, n))
                    self.failures.setCellWidget(i, 3, since)
                if not resource:
                    box = Selector()
                    box.addItems(turnos.BASES.values())
                    box.setCurrentIndex(list(turnos.BASES).index(f["base"]))
                    box.setAccessibleName(f"Ocurre según, {f['nombre']}")
                    box.currentIndexChanged.connect(lambda n, i=i: self.rebase(i, n))
                    self.failures.setCellWidget(i, 1, box)
            self.finish.setVisible(not resource)
            self.finish.setEnabled(bool(rows) or bool(self.current and self.data["turno"]))
            self.finish.setChecked(bool(self.current) and self.data.get("termina", False))
            if rows and self.failures.currentRow() < 0:
                self.failures.selectRow(0)
        finally:
            self.loading = False
        self.remove_button.setEnabled(bool(rows))
        self.note.setText("Cada unidad falla por su cuenta. Si está ocupada, termina su servicio antes de repararse." if resource else
                          ("La locación termina sus piezas y después para. " if self.current and self.data.get("termina") else
                           "La falla pausa la operación, que sigue después con el tiempo que faltaba. ") + "Horas de uso cuenta solo cuando trabaja. "
                          "Escribe tiempos fijos o distribuciones, por ejemplo e(4) hr o U(10, 20) min.")

    def pick(self, row, *_):
        if not self.loading and 0 <= row < len(self.keys):
            self.current = self.keys[row]
            self.failures.setCurrentCell(-1, -1)
            self.show_current()

    def save(self, data, key=None):
        key = key or self.current
        turnos.guardar_ficha(self.project, *key, data)
        self.changed.emit()

    def assign(self, key, index):
        if not self.loading:
            self.current = key
            data = self.data
            data["turno"] = list(self.project.turnos)[index-1] if index else ""
            self.save(data)

    def add(self):
        data = self.data
        used = {f["nombre"] for f in data["fallas"]}
        name = next(n for n in ("Falla", *(f"Falla {i}" for i in range(2, 999))) if n not in used)
        data["fallas"].append(dict(nombre=name, base="reloj", cada="e(4) hr", dura="U(10, 20) min"))
        self.save(data)
        self.failures.selectRow(len(data["fallas"])-1)

    def rebase(self, row, index):
        if not self.loading:
            data = self.data
            data["fallas"][row]["base"] = list(turnos.BASES)[index]
            if data["fallas"][row]["base"] == "uso":
                data["fallas"][row].pop("desde", None)
            self.save(data)

    def recount(self, row, index):
        if not self.loading:
            data = self.data
            data["fallas"][row]["desde"] = list(turnos.DESDE)[index]
            self.save(data)

    def set_finish(self, on):
        if not self.loading and self.current:
            data = self.data
            data["termina"] = on
            self.save(data)

    def edit(self, row, column):
        if self.loading:
            return
        data = self.data
        key = {0: "nombre", 2: "cada", 4: "dura"}.get(column)
        if key is None:
            return
        text = self.failures.item(row, column).text().strip()
        if text == data["fallas"][row][key]:
            return
        data["fallas"][row][key] = text
        try:
            turnos.validar_falla(data["fallas"][row], self.current[0])
            if sum(f["nombre"].casefold() == text.casefold() for f in data["fallas"]) > 1 and key == "nombre":
                raise ValueError("Ya hay una falla con ese nombre en este elemento.")
            if key != "nombre":
                try:
                    leer_tiempo_paro(self.project, text)
                except ValueError as error:
                    raise ValueError(f"{error}\n\nUsa un tiempo fijo o una distribución, por ejemplo 45 min, e(4) hr o U(10, 20) min.") from None
        except ValueError as error:
            QMessageBox.warning(self, "Turnos y fallas", str(error))
            self.show_current()
            return
        self.save(data)

    def remove(self):
        from ..removal import confirm
        row = self.failures.currentRow()
        data = self.data if self.current else {"fallas": []}
        if 0 <= row < len(data["fallas"]) and confirm(self, f"la falla «{data['fallas'][row]['nombre']}» de {self.label(self.current)}"):
            del data["fallas"][row]
            self.save(data)


class ShiftsPage(QWidget):
    changed = Signal()

    def __init__(self, title):
        super().__init__()
        self.project = None
        self.loading = False
        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 20, 24, 14)
        layout.setSpacing(9)
        layout.addWidget(title)
        bar = QHBoxLayout()
        bar.setSpacing(6)
        self.tabs = QButtonGroup(self)
        self.views = QStackedWidget()
        self.shifts, self.assign = ShiftsTab(), AssignTab()
        for i, (text, view) in enumerate((("Turnos", self.shifts), ("Asignación y fallas", self.assign))):
            button = QPushButton(text)
            button.setObjectName("shiftTab")
            button.setCheckable(True)
            button.setStyleSheet("QPushButton#shiftTab:checked {background:#245695;color:white;}")
            self.tabs.addButton(button, i)
            bar.addWidget(button)
            view.changed.connect(self.changed)
            self.views.addWidget(view)
        self.tabs.button(0).setChecked(True)
        self.tabs.idClicked.connect(self.views.setCurrentIndex)
        bar.addStretch()
        bar.addWidget(QLabel("La simulación empieza"))
        self.day = Selector()
        self.day.addItems(turnos.DIAS)
        self.day.setMinimumWidth(124)
        self.day.setAccessibleName("Día en que empieza la simulación")
        self.day.currentIndexChanged.connect(self.set_start)
        self.time = QLineEdit()
        self.time.setFixedWidth(66)
        self.time.setAccessibleName("Hora en que empieza la simulación")
        self.time.setToolTip("Hora del minuto cero, por ejemplo 08:00.")
        self.time.editingFinished.connect(self.set_start)
        bar.addWidget(self.day)
        bar.addWidget(self.time)
        layout.addLayout(bar)
        layout.addWidget(self.views, 1)

    def set_project(self, project):
        self.setEnabled(project is not None)
        self.loading = True
        try:
            self.project = project
            day, minute = project.disponibilidad["inicio"] if project else (0, 480)
            self.day.setCurrentIndex(day)
            self.time.setText(turnos.hora(minute))
        finally:
            self.loading = False
        self.shifts.load(project)
        self.assign.load(project)

    def set_start(self, *_):
        if self.loading or not self.project:
            return
        try:
            start = [self.day.currentIndex(), turnos.leer_hora(self.time.text())]
        except ValueError as error:
            self.loading = True
            self.time.setText(turnos.hora(self.project.disponibilidad["inicio"][1]))
            QMessageBox.warning(self, "Turnos y fallas", str(error))
            self.loading = False
            return
        if start != self.project.disponibilidad["inicio"]:
            self.project.disponibilidad["inicio"] = start
            self.changed.emit()
        else:
            self.time.setText(turnos.hora(start[1]))

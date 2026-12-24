"""Escenarios: tabla de valores por escenario y comparación con intervalos de confianza (Motor 19)."""
import csv
from copy import deepcopy

from PySide6.QtCore import QRectF, Qt, Signal
from PySide6.QtGui import QColor, QPainter, QPen
from PySide6.QtWidgets import (QAbstractItemView, QButtonGroup, QFileDialog, QFrame, QHBoxLayout, QHeaderView, QLabel,
                               QLineEdit, QMessageBox, QPushButton, QScrollArea, QStackedWidget, QTableWidget, QVBoxLayout, QWidget)

from ..carpetas import en_carpeta
from ..textos import contar
from ...models import escenarios
from ...motor.estadistica import comparar, indicadores, resumir
from ...motor.simulador import por_bloques, validar
from ..icons import make_icon
from ..widgets.controls import Stepper
from ..widgets.gallery import Selector
from .shifts import cell, table

BLUE, GREEN, GRAY = "#4b95ec", "#22b8a4", "#94a3b8"
CHANGE = {1: "Sube", -1: "Baja", 0: "Sin diferencia clara", None: "Falta otra réplica"}


def fmt(value):
    return "—" if value is None else f"{value:,.2f}"


class Experiment:
    """Corre todos los escenarios con las mismas semillas. Tiene la forma que espera Progress."""

    def __init__(self, project, minutes, warm, seed, replicas):
        self.minutes, self.warm, self.seed, self.replicas = minutes, warm, seed, replicas
        self.names = [escenarios.BASE, *project.escenarios["casos"]]
        self.projects = [escenarios.aplicar(project, n) for n in self.names]
        for name, p in zip(self.names, self.projects):
            try:
                validar(p)
            except ValueError as error:
                raise ValueError(f"{name}: {error}") from None
        self.count = replicas*len(self.names)
        self.rows, self.error, self.traces = [], "", []

    def steps(self):
        name, i = "", 0
        try:
            for name, p in zip(self.names, self.projects):
                for i in range(self.replicas):
                    self.rows.append((yield from por_bloques(p, self.minutes, self.seed+i, self.warm, series=False)))
                    yield
        except Exception as error:
            self.error = f"{name}, réplica {i+1}: {error}"

    def groups(self):
        n = self.replicas
        return {name: self.rows[i*n:(i+1)*n] for i, name in enumerate(self.names)}


class Whiskers(QWidget):
    """Media de cada escenario con su intervalo. La escala no empieza en cero cuando conviene ver diferencias."""

    def __init__(self):
        super().__init__()
        self.items = []
        self.setAccessibleName("Comparación de escenarios")

    def set_items(self, items):
        self.items = items
        self.setMinimumHeight(max(90, 34*len(items)+34))
        self.update()

    def paintEvent(self, event):
        q = QPainter(self)
        q.setRenderHint(QPainter.Antialiasing)
        text = self.palette().text().color()
        if not self.items:
            q.setPen(text)
            q.drawText(self.rect(), Qt.AlignCenter, "Ejecuta los escenarios para compararlos.")
            q.end()
            return
        low = min(d["media"]-(d["mitad"] or 0) for _, d, _ in self.items)
        high = max(d["media"]+(d["mitad"] or 0) for _, d, _ in self.items)
        pad = (high-low)*.12 or abs(high)*.1 or 1
        low, high = low-pad, high+pad
        left, right = min(210, int(self.width()*.3)), 90
        span = max(1, self.width()-left-right)
        place = lambda v: left+span*(v-low)/(high-low)
        step = min(46, (self.height()-26)/len(self.items))
        grid = QColor(text)
        grid.setAlpha(45)
        bottom = step*len(self.items)+4
        for i in range(5):
            v = low+(high-low)*i/4
            q.setPen(grid)
            q.drawLine(int(place(v)), 2, int(place(v)), int(bottom))
            q.setPen(text)
            q.drawText(QRectF(place(v)-45, bottom, 90, 18), Qt.AlignCenter, fmt(v))
        base = self.items[0][1]["media"]
        q.setPen(QPen(QColor(BLUE), 1, Qt.DashLine))
        q.drawLine(int(place(base)), 2, int(place(base)), int(bottom))
        for i, (name, d, color) in enumerate(self.items):
            y = (i+.5)*step+2
            q.setPen(text)
            q.drawText(QRectF(4, y-12, left-16, 24), Qt.AlignVCenter, q.fontMetrics().elidedText(name, Qt.ElideRight, left-16))
            q.drawText(QRectF(self.width()-right+6, y-12, right-10, 24), Qt.AlignVCenter | Qt.AlignRight, fmt(d["media"]))
            q.setPen(QPen(QColor(color), 3))
            if d["mitad"]:
                a, b = place(d["media"]-d["mitad"]), place(d["media"]+d["mitad"])
                q.drawLine(int(a), int(y), int(b), int(y))
                for x in (a, b):
                    q.drawLine(int(x), int(y-6), int(x), int(y+6))
            q.setPen(Qt.NoPen)
            q.setBrush(QColor(color))
            q.drawEllipse(QRectF(place(d["media"])-5, y-5, 10, 10))
        q.end()


class DefineTab(QWidget):
    changed = Signal()

    def __init__(self):
        super().__init__()
        self.project = None
        self.loading = False
        self.options = []
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(9)
        note = QLabel("Elige qué datos cambian y escribe su valor en cada escenario. Una celda vacía conserva el valor del modelo.")
        note.setWordWrap(True)
        layout.addWidget(note)
        row = QHBoxLayout()
        self.picker = Selector()
        self.picker.setAccessibleName("Dato que cambia")
        self.add_parameter = QPushButton("Añadir dato")
        self.remove_parameter = QPushButton("Quitar dato")
        self.add_parameter.clicked.connect(self.new_parameter)
        self.remove_parameter.clicked.connect(self.drop_parameter)
        row.addWidget(self.picker, 1)
        row.addWidget(self.add_parameter)
        row.addWidget(self.remove_parameter)
        layout.addLayout(row)
        row = QHBoxLayout()
        self.name = QLineEdit()
        self.name.setMaxLength(40)
        self.name.setPlaceholderText("Nombre del escenario, por ejemplo Dos prensas")
        self.name.returnPressed.connect(self.new_case)
        self.add_case = QPushButton("Añadir escenario")
        self.copy_case = QPushButton("Duplicar")
        self.rename_case = QPushButton("Renombrar")
        self.remove_case = QPushButton("Eliminar")
        self.copy_case.setToolTip("Copia los valores del escenario seleccionado con el nombre escrito.")
        self.rename_case.setToolTip("Pone el nombre escrito al escenario seleccionado.")
        row.addWidget(self.name, 1)
        for button, action in ((self.add_case, self.new_case), (self.copy_case, self.duplicate),
                               (self.rename_case, self.rename), (self.remove_case, self.drop_case)):
            button.clicked.connect(action)
            row.addWidget(button)
        layout.addLayout(row)
        self.table = table(["Dato", escenarios.BASE], editable=True)
        self.table.setSelectionBehavior(QAbstractItemView.SelectItems)
        self.table.cellChanged.connect(self.edit)
        self.table.currentCellChanged.connect(lambda *_: self.refresh_buttons())
        layout.addWidget(self.table, 1)

    @property
    def data(self):
        return self.project.escenarios

    def load(self, project):
        self.loading = True
        try:
            position = self.table.currentRow(), self.table.currentColumn()
            self.project = project
            self.options = escenarios.disponibles(project) if project else []
            self.picker.clear()
            self.picker.addItems([escenarios.etiqueta(project, x) for x in self.options])
            parameters = self.data["parametros"] if project else []
            cases = self.data["casos"] if project else {}
            self.table.setColumnCount(2+len(cases))
            self.table.setHorizontalHeaderLabels(["Dato", escenarios.BASE, *cases])
            header = self.table.horizontalHeader()
            header.setSectionResizeMode(QHeaderView.Interactive if len(cases) > 3 else QHeaderView.Stretch)
            header.setSectionResizeMode(0, QHeaderView.ResizeToContents)
            if len(cases) > 3:
                for column in range(1, 2+len(cases)):
                    self.table.setColumnWidth(column, 150)
            self.table.setRowCount(len(parameters))
            for i, x in enumerate(parameters):
                self.table.setItem(i, 0, cell(escenarios.etiqueta(project, x)))
                self.table.setItem(i, 1, cell(escenarios.valor_base(project, x) or "(vacía)"))
                for j, values in enumerate(cases.values(), 2):
                    self.table.setItem(i, j, cell(values[i], True))
            if parameters and position[0] >= 0:
                self.table.setCurrentCell(min(position[0], len(parameters)-1), min(position[1], self.table.columnCount()-1))
        finally:
            self.loading = False
        self.refresh_buttons()

    def refresh_buttons(self):
        active = self.project is not None
        self.add_parameter.setEnabled(bool(self.options))
        self.remove_parameter.setEnabled(active and self.table.currentRow() >= 0)
        for button in (self.copy_case, self.rename_case, self.remove_case):
            button.setEnabled(active and self.selected() is not None)

    def selected(self):
        column = self.table.currentColumn()
        cases = list(self.data["casos"]) if self.project else []
        if 2 <= column < 2+len(cases):
            return cases[column-2]
        # Sin datos no hay celdas que elegir: se toma el último escenario.
        return cases[-1] if cases and not self.data["parametros"] else None

    def fail(self, error):
        QMessageBox.warning(self, "Escenarios", str(error))

    def new_parameter(self):
        self.data["parametros"].append(self.options[self.picker.currentIndex()])
        for values in self.data["casos"].values():
            values.append("")
        self.changed.emit()

    def drop_parameter(self):
        from ..removal import confirm
        row = self.table.currentRow()
        if row >= 0 and confirm(self, f"«{self.table.item(row, 0).text()}» de los escenarios"):
            escenarios.quitar_parametro(self.project, row)
            self.changed.emit()

    def insert(self, values):
        name = self.name.text().strip()
        try:
            escenarios.nombre_valido(self.project, name)
            if len(self.data["casos"]) >= escenarios.MAXIMO:
                raise ValueError(f"Usa hasta {escenarios.MAXIMO} escenarios.")
        except ValueError as error:
            self.fail(error)
            return
        self.data["casos"][name] = values
        self.name.clear()
        self.changed.emit()
        if self.data["parametros"]:
            self.table.setCurrentCell(0, self.table.columnCount()-1)

    def new_case(self):
        self.insert([""]*len(self.data["parametros"]))

    def duplicate(self):
        self.insert(list(self.data["casos"][self.selected()]))

    def rename(self):
        name, old = self.name.text().strip(), self.selected()
        try:
            escenarios.nombre_valido(self.project, name, old)
        except ValueError as error:
            self.fail(error)
            return
        self.data["casos"] = {name if n == old else n: v for n, v in self.data["casos"].items()}
        self.name.clear()
        self.changed.emit()

    def drop_case(self):
        from ..removal import confirm
        name = self.selected()
        if confirm(self, f"el escenario «{name}»"):
            del self.data["casos"][name]
            self.changed.emit()

    def edit(self, row, column):
        if self.loading or column < 2:
            return
        name = list(self.data["casos"])[column-2]
        text, values = self.table.item(row, column).text().strip(), self.data["casos"][name]
        if text == values[row]:
            return
        if text:
            try:
                escenarios.cambiar(deepcopy(self.project), self.data["parametros"][row], text)
            except ValueError as error:
                self.loading = True
                self.table.item(row, column).setText(values[row])
                self.loading = False
                self.fail(error)
                return
        values[row] = text
        self.changed.emit()


class CompareTab(QWidget):
    def __init__(self):
        super().__init__()
        self.job = None
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(9)
        self.caption = QLabel()
        self.caption.setWordWrap(True)
        self.caption.setTextFormat(Qt.PlainText)
        layout.addWidget(self.caption)
        row = QHBoxLayout()
        row.addWidget(QLabel("Indicador"))
        self.indicator = Selector()
        self.indicator.setAccessibleName("Indicador que se compara")
        self.indicator.currentIndexChanged.connect(self.show_indicator)
        row.addWidget(self.indicator, 1)
        self.save = QPushButton("Exportar")
        self.save.clicked.connect(self.save_file)
        row.addWidget(self.save)
        layout.addLayout(row)
        card = QFrame()
        card.setObjectName("scenarioCard")
        card.setStyleSheet("QFrame#scenarioCard {border:1px solid #334760;border-radius:10px;}")
        box = QVBoxLayout(card)
        self.chart = Whiskers()
        area = QScrollArea()
        area.setWidgetResizable(True)
        area.setFrameShape(QFrame.NoFrame)
        area.setStyleSheet("QScrollArea {background:transparent;}")
        area.setWidget(self.chart)
        area.viewport().setAutoFillBackground(False)
        self.chart.setAutoFillBackground(False)
        box.addWidget(area)
        layout.addWidget(card, 3)
        self.table = table(["Escenario", "Media", "Intervalo", "Mínimo", "Máximo", "Diferencia", "Intervalo de la diferencia", "Conclusión"])
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeToContents)
        self.table.horizontalHeader().setStretchLastSection(True)
        layout.addWidget(self.table, 3)
        self.note = QLabel()
        self.note.setWordWrap(True)
        layout.addWidget(self.note)
        self.clear("Define escenarios y pulsa Ejecutar escenarios.")

    def clear(self, text):
        self.job = None
        self.caption.setText(text)
        self.indicator.blockSignals(True)
        self.indicator.clear()
        self.indicator.blockSignals(False)
        self.indicator.setEnabled(False)
        self.save.setEnabled(False)
        self.table.setRowCount(0)
        self.chart.set_items([])
        self.note.clear()

    def load(self, job, level):
        self.job, self.level = job, level
        self.groups = job.groups()
        self.values = {n: [indicadores(r) for r in rows] for n, rows in self.groups.items()}
        self.summary = {n: resumir(rows, level) for n, rows in self.groups.items()}
        self.jams = {n for n, rows in self.groups.items() if any(r["interbloqueos"]["casos"] for r in rows)}
        common = set.intersection(*(set(s) for s in self.summary.values()))
        self.keys = [k for k in self.summary[job.names[0]] if k in common]
        previous = self.indicator.currentText()
        self.indicator.blockSignals(True)
        self.indicator.clear()
        self.indicator.addItems([k[1] for k in self.keys])
        names = [k[1] for k in self.keys]
        self.indicator.setCurrentIndex(names.index(previous) if previous in names else 0)
        self.indicator.blockSignals(False)
        self.indicator.setEnabled(True)
        self.save.setEnabled(True)
        self.caption.setText(f"{contar(len(job.names), 'escenario', 'escenarios')}   ·   {contar(job.replicas, 'réplica', 'réplicas')} de {job.minutes:g} min   ·   Calentamiento {job.warm:g} min   ·   "
                             f"Semilla inicial {job.seed}   ·   Confianza {level} %")
        note = ("Todos usan las mismas semillas, así que la diferencia se mide réplica a réplica. «Sin diferencia clara» significa que el intervalo incluye el cero."
                if job.replicas > 1 else "Con una sola réplica no se puede calcular un intervalo. Usa al menos 10.")
        if self.jams:
            note += f" ⚠ Hay interbloqueos en: {', '.join(sorted(self.jams))}."
        self.note.setText(note)
        self.show_indicator()

    def rows_for(self, key):
        base = [d[key] for d in self.values[self.job.names[0]]]
        for name in self.job.names:
            d = self.summary[name][key]
            yield name, d, None if name == self.job.names[0] else comparar(base, [x[key] for x in self.values[name]], self.level)

    @staticmethod
    def texts(name, d, diff):
        span = lambda x: "—" if x["mitad"] is None else f"{fmt(x['media']-x['mitad'])} a {fmt(x['media']+x['mitad'])}"
        start = (name, fmt(d["media"]), span(d), fmt(d["minimo"]), fmt(d["maximo"]))
        return start+(("—", "—", "Referencia") if diff is None else (f"{diff['media']:+,.2f}", span(diff), CHANGE[diff["cambio"]]))

    def show_indicator(self, *_):
        if self.job is None or self.indicator.currentIndex() < 0:
            return
        rows = list(self.rows_for(self.keys[self.indicator.currentIndex()]))
        self.table.setRowCount(len(rows))
        items = []
        for i, (name, d, diff) in enumerate(rows):
            for j, value in enumerate(self.texts(name, d, diff)):
                self.table.setItem(i, j, cell(("⚠ " if not j and name in self.jams else "")+value))
            items.append((name, d, BLUE if diff is None else GRAY if not diff["cambio"] else GREEN))
        self.chart.set_items(items)

    def export(self, path):
        with open(path, "w", encoding="utf-8-sig", newline="") as out:
            writer = csv.writer(out)
            writer.writerow(("Indicador", "Escenario", "Réplicas", "Media", "Desviación", "± intervalo", "Mínimo", "Máximo",
                             "Diferencia", "± diferencia", "Conclusión"))
            number = lambda v: "" if v is None else f"{v:.6g}"
            for key in self.keys:
                for name, d, diff in self.rows_for(key):
                    safe = "'"+name if name.startswith(("=", "+", "-", "@")) else name
                    writer.writerow((key[1], safe, d["n"], *(number(d[k]) for k in ("media", "desviacion", "mitad", "minimo", "maximo")),
                                     *(("", "", "Referencia") if diff is None else (number(diff["media"]), number(diff["mitad"]), CHANGE[diff["cambio"]]))))

    def book(self):
        """Una hoja con todas las comparaciones y otra con el valor de cada réplica."""
        number = lambda v: None if v is None else float(v)
        head = ("Indicador", "Escenario", "Media", "Límite inferior", "Límite superior", "Desviación", "Mínimo", "Máximo", "Diferencia",
                "Diferencia, inferior", "Diferencia, superior", "Conclusión")
        side = lambda d: (None, None) if d["mitad"] is None else (float(d["media"]-d["mitad"]), float(d["media"]+d["mitad"]))
        rows = [(k[1], n, float(d["media"]), *side(d), number(d["desviacion"]), float(d["minimo"]), float(d["maximo"]),
                 *((None, None, None, "Referencia") if diff is None else (float(diff["media"]), *side(diff), CHANGE[diff["cambio"]])))
                for k in self.keys for n, d, diff in self.rows_for(k)]
        each = [(n, i, self.job.seed+i-1, *(float(d[k]) for k in self.keys)) for n, values in self.values.items() for i, d in enumerate(values, 1)]
        return [("Comparación", [head, *rows]), ("Réplicas", [("Escenario", "Réplica", "Semilla", *(k[1] for k in self.keys)), *each])]

    def save_file(self):
        path, kind = QFileDialog.getSaveFileName(self, "Guardar comparación", en_carpeta("Escenarios"), "Excel (*.xlsx);;CSV (*.csv)")
        if path:
            suffix = ".xlsx" if kind.startswith("Excel") else ".csv"
            if not path.lower().endswith(suffix):
                path += suffix
            try:
                if suffix == ".xlsx":
                    from ...io.excel import guardar
                    guardar(path, self.book())
                else:
                    self.export(path)
            except OSError as error:
                QMessageBox.warning(self, "Error de escritura", str(error))


class ScenariosPage(QWidget):
    changed = Signal()
    run_requested = Signal()

    def __init__(self, title):
        super().__init__()
        self.project = self.source = None
        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 20, 24, 14)
        layout.setSpacing(9)
        layout.addWidget(title)
        bar = QHBoxLayout()
        bar.setSpacing(6)
        self.tabs = QButtonGroup(self)
        self.views = QStackedWidget()
        self.define, self.compare = DefineTab(), CompareTab()
        self.define.changed.connect(self.changed)
        for i, (text, view) in enumerate((("Definir", self.define), ("Comparar", self.compare))):
            button = QPushButton(text)
            button.setObjectName("shiftTab")
            button.setCheckable(True)
            button.setStyleSheet("QPushButton#shiftTab:checked {background:#245695;color:white;}")
            self.tabs.addButton(button, i)
            bar.addWidget(button)
            self.views.addWidget(view)
        self.tabs.button(0).setChecked(True)
        self.tabs.idClicked.connect(self.views.setCurrentIndex)
        bar.addStretch()
        bar.addWidget(QLabel("Réplicas por escenario"))
        self.replicas = Stepper(1, 1000, 10, label="réplicas por escenario")
        self.replicas.setFixedWidth(150)
        self.replicas.field.setMinimumWidth(60)
        bar.addWidget(self.replicas)
        self.run = QPushButton("  Ejecutar escenarios")
        self.run.setIcon(make_icon("play", "#ffffff"))
        self.run.setStyleSheet("QPushButton {background:#126a79;color:white;font-weight:600;} QPushButton:hover {background:#178699;} "
                               "QPushButton:disabled {background:#334155;color:#96a7bb;}")
        self.run.setToolTip("Usa la duración, el calentamiento, la semilla y la confianza de la sección Simulación.")
        self.run.clicked.connect(self.run_requested)
        bar.addWidget(self.run)
        layout.addLayout(bar)
        layout.addWidget(self.views, 1)

    def show_tab(self, i):
        self.tabs.button(i).setChecked(True)
        self.views.setCurrentIndex(i)

    def set_project(self, project):
        if project is not self.project:
            self.source = None
            self.compare.clear("Define escenarios y pulsa Ejecutar escenarios.")
            self.show_tab(0)
        self.project = project
        self.setEnabled(project is not None)
        self.define.load(project)
        self.check()

    def check(self):
        """Los resultados dejan de valer si cambia el modelo o algún escenario."""
        self.run.setEnabled(self.project is not None and not self.project.importacion_parcial and bool(self.project.escenarios["casos"]))
        if self.source is not None and self.source != self.stamp():
            self.source = None
            self.compare.clear("El modelo o los escenarios cambiaron. Vuelve a ejecutarlos.")

    def stamp(self):
        return deepcopy({k: v for k, v in vars(self.project).items()
                         if k not in ("graficos", "figuras", "posiciones_graficas", "decoraciones", "descripcion")})

    def finish(self, job, level):
        self.source = self.stamp()
        self.compare.load(job, level)
        self.show_tab(1)

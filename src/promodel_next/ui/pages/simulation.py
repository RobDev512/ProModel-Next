"""Configuración por sesión, trabajador de réplicas y visor de resultados."""
from copy import deepcopy
from statistics import mean

from PySide6.QtCore import Qt, QTimer, QRegularExpression
from PySide6.QtGui import QRegularExpressionValidator
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QFormLayout, QComboBox, QLabel,
    QDialog, QPushButton, QProgressBar, QTabWidget, QTableWidget,
    QTableWidgetItem, QAbstractItemView, QHeaderView, QScrollArea,
)
from PySide6.QtWidgets import QCheckBox, QLineEdit, QStackedWidget
from .playback import Trace, Replay
from .dashboard import Dashboard
from ...motor.simulador import por_bloques, validar, Cancelada
from ..widgets.controls import Stepper, square_button


def title(text):
    label = QLabel(text)
    label.setStyleSheet("font-size: 24px; font-weight: 700;")
    return label


class Replicas:

    def __init__(self, project, minutes, warm, seed, count):
        self.project = deepcopy(project)
        self.minutes, self.warm, self.seed, self.count = minutes, warm, seed, count
        self.trace = Trace()
        self.rows = []
        self.error = ""

    def steps(self):
        try:
            for i in range(self.count):
                result = yield from por_bloques(self.project, self.minutes, self.seed+i,
                                                self.warm, registrar=self.trace if i == 0 else None)
                self.rows.append(result)
                if i+1 < self.count:
                    yield
        except Exception as exc:
            self.error = f"Réplica {len(self.rows)+1}: {exc}"

    def run(self):
        for _ in self.steps():
            pass


class Progress(QDialog):
    def __init__(self, parent, job):
        super().__init__(parent)
        self.job = job
        self.setWindowTitle("Simulación en curso")
        self.setMinimumWidth(360)
        layout = QVBoxLayout(self)
        layout.addWidget(QLabel("Procesando réplicas…"))
        self.bar = QProgressBar()
        self.bar.setRange(0, job.count)
        self.bar.setValue(0)
        self.bar.setFormat("%v de %m")
        layout.addWidget(self.bar)
        button = QPushButton("Cancelar")
        layout.addWidget(button)
        button.clicked.connect(self.reject)
        self.steps = job.steps()
        self.timer = QTimer(self)
        self.timer.timeout.connect(self.advance)
        self.done_running = False

    def exec(self):
        self.timer.start(1)
        try:
            return super().exec()
        finally:
            self.timer.stop()
            self.steps.close()

    def advance(self):
        from time import perf_counter
        deadline = perf_counter() + 0.008
        try:
            while perf_counter() < deadline:
                next(self.steps)
                self.bar.setValue(len(self.job.rows))
        except StopIteration:
            self.timer.stop()
            self.done_running = True
            self.accept()

    def reject(self):
        if not self.done_running:
            self.timer.stop()
            self.steps.close()
            self.job.error = "Simulación cancelada."
        super().reject()


class SimulationPage(QWidget):
    def __init__(self):
        super().__init__()
        outer = QVBoxLayout(self)
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QScrollArea.Shape.NoFrame)
        outer.addWidget(scroll)
        content = QWidget()
        scroll.setWidget(content)
        scroll.setStyleSheet("QScrollArea {background:transparent;}")
        scroll.viewport().setAutoFillBackground(False)
        content.setAutoFillBackground(False)
        layout = QVBoxLayout(content)
        layout.setSpacing(16)
        layout.addWidget(title("Simulación"))
        self.hint = QLabel()
        self.hint.setWordWrap(True)
        layout.addWidget(self.hint)
        form = QFormLayout()
        form.setVerticalSpacing(12)
        self.duration = Stepper(1, 10000000, 480, label="duración")
        self.unit = QComboBox()
        for label, scale in (("Minutos", 1), ("Horas", 60), ("Segundos", 1/60)):
            self.unit.addItem(label, scale)
        self.warm = Stepper(0, 10000000, 0, label="calentamiento")
        self.seed = Stepper(0, 2147483647, 42, label="semilla")
        self.count = Stepper(1, 100, 1, label="réplicas")
        for field in (self.duration, self.warm, self.seed, self.count):
            field.field.setValidator(QRegularExpressionValidator(QRegularExpression("[0-9]{1,10}"), field))
        self.run_name = QLineEdit()
        self.run_name.setPlaceholderText("Escenario base")
        self.run_name.setMaxLength(60)
        form.addRow("Nombre de ejecución", self.run_name)
        form.addRow("Unidad de ambos tiempos", self.unit)
        form.addRow("Duración total", self.duration)
        form.addRow("Calentamiento incluido", self.warm)
        form.addRow("Semilla inicial", self.seed)
        form.addRow("Réplicas", self.count)
        self.record = QCheckBox("Registrar animación de la primera réplica")
        self.record.setToolTip("Hasta 50 000 movimientos. Las estadísticas cubren toda la corrida.")
        self.paused = QCheckBox("Abrir animación en pausa")
        self.record.toggled.connect(self.paused.setEnabled)
        self.decimals = Stepper(0, 6, 3, label="decimales del reloj")
        form.addRow("Decimales del reloj visual", self.decimals)
        form.addRow(self.record)
        form.addRow(self.paused)
        panel = QWidget()
        panel.setMaximumWidth(550)
        panel.setLayout(form)
        layout.addWidget(panel)
        note = QLabel("Cada réplica suma 1 a la semilla inicial. El calentamiento se excluye de los promedios. "
                      "La configuración se conserva mientras el modelo esté abierto.")
        note.setWordWrap(True)
        layout.addWidget(note)
        line = QHBoxLayout()
        self.start = square_button("Ejecutar simulación (F5)", "play", accent=True)
        line.addWidget(self.start)
        line.addWidget(QLabel("Ejecutar simulación   ·   F5"))
        line.addStretch()
        layout.addLayout(line)
        self.message = QLabel()
        self.message.setWordWrap(True)
        self.message.setTextFormat(Qt.TextFormat.PlainText)
        layout.addWidget(self.message)
        layout.addStretch()
        self.reset(None)

    def reset(self, project):
        self.message.clear()
        self.decimals.setValue(3)
        self.run_name.clear()
        self.record.setChecked(True)
        self.paused.setChecked(True)
        self.unit.setCurrentIndex(0)
        for field, value in ((self.duration, 480), (self.warm, 0), (self.seed, 42), (self.count, 1)):
            field.setValue(value)
        if project is None:
            self.hint.setText("Abre o crea un modelo para ejecutar una simulación.")
        elif project.importacion_parcial:
            self.hint.setText("Ejecución desactivada para importaciones parciales.")
        else:
            self.hint.setText("Configura la corrida. Se admite una ruta FIRST 1 por entidad y locación, "
                              "con espera constante o exponencial y destino final EXIT.")
            if project.duracion:
                unit = (project.unidad_duracion or project.unidades_tiempo).strip().lower()
                index = {"minutos":0, "min":0, "horas":1, "h":1, "segundos":2, "s":2}.get(unit)
                if index is not None and len(project.duracion) <= 10 and project.duracion.isdecimal() and 1 <= int(project.duracion) <= 10000000:
                    self.unit.setCurrentIndex(index)
                    self.duration.setValue(int(project.duracion))
                else:
                    self.message.setText("Revisa la duración original. Se proponen 480 minutos.")

    def execute(self, project, results):
        self.message.clear()
        try:
            for field in (self.duration, self.warm, self.seed, self.count):
                field.commit_text()
            if self.warm.value() >= self.duration.value():
                raise ValueError("El calentamiento debe ser menor que la duración total.")
            validar(project)
        except (ValueError, KeyError, TypeError) as exc:
            self.message.setText(f"Revisa el modelo o la configuración. {exc}")
            return False
        scale = self.unit.currentData()
        job = Replicas(project, self.duration.value()*scale, self.warm.value()*scale,
                       self.seed.value(), self.count.value())
        if not self.record.isChecked():
            job.trace = None
        job.label = self.run_name.text().strip() or "Escenario base"
        job.autoplay = not self.paused.isChecked()
        job.precision = self.decimals.value()
        job.coords = {k: (node.x(), node.y()) for k, node in self.window().workspace_page.nodes.items()}
        dialog = Progress(self.window(), job)
        dialog.exec()
        dialog.deleteLater()
        if job.error or len(job.rows) != job.count:
            self.message.setText(job.error or "Simulación cancelada.")
            return False
        results.render(job)
        return True


def number(value):
    return "—" if value is None else f"{value:,.2f}"


class ResultsPage(QWidget):
    def __init__(self):
        super().__init__()
        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 20, 24, 16)
        layout.addWidget(title("Resultados"))
        self.caption = QLabel()
        self.caption.setWordWrap(True)
        self.caption.setTextFormat(Qt.TextFormat.PlainText)
        layout.addWidget(self.caption)
        self.summary = QLabel()
        self.summary.setWordWrap(True)
        self.summary.setStyleSheet("font-size: 17px; font-weight: 600; padding: 8px 0;")
        layout.addWidget(self.summary)
        self.dashboard = Dashboard()
        self.modes = QWidget()
        buttons = QHBoxLayout(self.modes)
        buttons.setContentsMargins(0, 0, 0, 0)
        self.views = QStackedWidget()
        self.replay = Replay()
        self.buttons = []
        self.views.addWidget(self.dashboard)
        self.views.addWidget(self.replay)
        for index, label in enumerate(("Resumen", "Gráficas", "Animación", "Tablas")):
            button = QPushButton(label)
            button.setCheckable(True)
            button.setStyleSheet("QPushButton:checked {background:#245695;color:white;}")
            button.clicked.connect(lambda _, i=index: self.switch(i))
            self.buttons.append(button)
            buttons.insertWidget((0, 1, 2, 1)[index], button)
        buttons.addStretch()
        layout.addWidget(self.modes)
        layout.addWidget(self.views, 1)
        self.note = QLabel()
        self.note.setWordWrap(True)
        layout.addWidget(self.note)
        self.clear()

    def switch(self, index):
        self.views.setCurrentIndex(int(index == 2))
        if index != 2:
            self.dashboard.mode(index)
        for i, button in enumerate(self.buttons):
            button.setChecked(index == i)
        self.note.setVisible(index != 2)
        if index != 2:
            self.replay.pause()

    def clear(self):
        self.replay.reset()
        self.views.hide()
        self.modes.hide()
        self.source = None
        self.caption.setText("Ejecuta una simulación con F5 para ver los resultados.")
        self.summary.clear()
        self.note.clear()
        self.dashboard.clear()

    def check(self, project):
        if self.source is not None and (project is None or any(
                getattr(project, k) != getattr(self.source, k)
                for k in ("entidades", "locaciones", "arribos", "procesos", "unidades_tiempo", "nombre"))):
            self.clear()
            self.caption.setText("El modelo cambió. Vuelve a ejecutar con F5.")

    def table(self, name, headers, rows):
        table = QTableWidget(len(rows), len(headers))
        table.setHorizontalHeaderLabels(headers)
        table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        table.setAlternatingRowColors(True)
        table.verticalHeader().hide()
        table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        table.horizontalHeader().setMinimumSectionSize(80)
        table.setHorizontalScrollMode(QAbstractItemView.ScrollPerPixel)
        table.setVerticalScrollMode(QAbstractItemView.ScrollPerPixel)
        table.setFixedHeight(54+min(len(rows), 7)*table.verticalHeader().defaultSectionSize())
        for i, row in enumerate(rows):
            for j, value in enumerate(row):
                if isinstance(value, QWidget):
                    table.setCellWidget(i, j, value)
                else:
                    table.setItem(i, j, QTableWidgetItem(str(value)))
        for col, label in enumerate(headers):
            table.horizontalHeader().setSectionResizeMode(col, QHeaderView.ResizeMode.Interactive)
            table.setColumnWidth(col, max(95, table.fontMetrics().horizontalAdvance(label)+28,
                                          min(220, table.sizeHintForColumn(col)+12)))
        table.horizontalHeader().setStretchLastSection(True)
        self.dashboard.add_table(table, name)

    def render(self, job):
        self.clear()
        self.source = job.project
        rows = job.rows
        self.caption.setText(f"{job.label}   ·   {job.project.nombre}   ·   {job.minutes:g} min   ·   "
                             f"Calentamiento {job.warm:g} min   ·   {job.count} réplica(s)   ·   "
                             f"Semilla inicial {job.seed}")
        measured = sum(r["salidas_medidas"] for r in rows)
        avg = sum((r["tiempo_medio"] or 0)*r["salidas_medidas"] for r in rows)/measured if measured else None
        self.summary.setText(f"Generadas {sum(r['generadas'] for r in rows)}    ·    "
                             f"Salidas {sum(r['salidas'] for r in rows)}    ·    "
                             f"Salidas medidas {measured}    ·    Tiempo medio {number(avg)} min")
        locations = []
        for loc in rows[0]["ocupacion_media"]:
            bar = "Sin límite"
            if loc in rows[0]["utilizacion"]:
                value = mean(r["utilizacion"][loc] for r in rows)*100
                bar = QProgressBar()
                bar.setRange(0, 10000)
                bar.setValue(round(value*100))
                bar.setFormat(f"{value:.2f} %")
                bar.setAlignment(Qt.AlignmentFlag.AlignCenter)
                bar.setStyleSheet("QProgressBar {border:0; border-radius:4px; background:#203049; color:white;}"
                                  "QProgressBar::chunk {background:#176c81; border-radius:4px;}")
            locations.append((loc, number(mean(r["ocupacion_media"][loc] for r in rows)),
                              number(mean(r["ocupacion_final"][loc] for r in rows)), bar))
        self.table("Locaciones", ["Locación", "Ocupación media", "Final promedio", "Utilización"], locations)
        entities = []
        for name in rows[0]["entidades"]:
            data = [r["entidades"][name] for r in rows]
            n = sum(x["medidas"] for x in data)
            entities.append((name, sum(x["generadas"] for x in data), sum(x["salidas"] for x in data),
                             n, number(sum(x["tiempo"] for x in data)/n if n else None)))
        self.table("Entidades", ["Entidad", "Generadas", "Salidas", "Medidas", "Media (min)"], entities)
        self.table("Réplicas", ["Semilla", "Generadas", "Salidas", "Externas al fin", "Medidas", "Media (min)"],
                   [(job.seed+i, r["generadas"], r["salidas"], r["externas"], r["salidas_medidas"],
                     number(r["tiempo_medio"])) for i, r in enumerate(rows)])
        self.note.setText("Los conteos suman todas las réplicas. El tiempo medio incluye la espera externa "
                          "de cada salida medida. La utilización incluye bloqueo. — indica que no hubo salidas medidas.")
        self.views.show()
        self.modes.show()
        self.dashboard.load(rows)
        self.buttons[2].setEnabled(job.trace is not None)
        if job.trace is not None:
            self.replay.load(job)
        self.switch(0 if job.trace is None or not job.autoplay else 2)
        if job.trace is not None and job.autoplay:
            self.replay.play()

"""Configuración por sesión, trabajador de réplicas y visor de resultados."""
from copy import deepcopy
from time import perf_counter
from statistics import mean

from PySide6.QtCore import QSignalBlocker, Signal, Qt, QTimer, QRegularExpression
from PySide6.QtGui import QRegularExpressionValidator
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QFormLayout, QComboBox, QLabel,
    QDialog, QPushButton, QProgressBar, QTabWidget, QTableWidget,
    QTableWidgetItem, QAbstractItemView, QHeaderView, QScrollArea,
)
from PySide6.QtWidgets import QCheckBox, QLineEdit, QStackedWidget
from ..carpetas import en_carpeta
from .playback import Activity, next_time, FRAME_MS, FrameClock, Trace, Replay, Stage, Speed, day_time, play_state, make_icon
from PySide6.QtWidgets import QMessageBox, QFileDialog, QFrame
from .dashboard import Dashboard
from ..textos import contar
from .report import casillas, conteo, costos, media, texto, transforma
from .visual_controls import Switch
from ..widgets.gallery import Selector
from ...models.reloj import OPCIONES, nombre as nombre_reloj
from ...motor.simulador import por_bloques, validar, Cancelada
from ...io.importers.revision import replicas
from ...motor.estadistica import NIVELES, replicas_para, resumir
from ...motor.interbloqueos import describir, describir_pieza
from ..widgets.controls import Stepper, square_button


def title(text):
    label = QLabel(text)
    label.setStyleSheet("font-size: 24px; font-weight: 700;")
    return label


MAX_CELLS = 500


class Replicas:

    def __init__(self, project, minutes, warm, seed, count):
        self.project = deepcopy(project)
        self.minutes, self.warm, self.seed, self.count = minutes, warm, seed, count
        self.trace = Trace()
        self.traces = []
        self.active = 0
        self.rows = []
        self.error = ""

    def steps(self):
        try:
            for i in range(self.count):
                self.active = i
                current = None
                if self.trace is not None:
                    current = self.trace if not i else Trace()
                    current.live = self.trace.live
                    self.traces.append(current)
                result = yield from por_bloques(self.project, self.minutes, self.seed+i,
                                                self.warm, registrar=current)
                self.rows.append(result)
                if i+1 < self.count or getattr(self,"live",False) or getattr(current,"live",False):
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
        self.setMinimumWidth(400)
        layout = QVBoxLayout(self)
        self.status = QLabel("Procesando réplicas…")
        layout.addWidget(self.status)
        self.live = getattr(job,"live",False)
        self.frames = FrameClock()
        self.pending_time = None
        self.tail = None
        self.now = 0
        if self.live:
            self.adaptive = job.adaptive
            self.window_time = None
            job.trace.live = not self.adaptive
            self.resize(min(940,self.screen().availableGeometry().width()-50),min(530,self.screen().availableGeometry().height()-70))
            self.setWindowTitle("Simulación · "+job.label)
            from .resource_strip import ResourceStrip
            self.resources = ResourceStrip()
            self.resources.load(job.project.recursos, job.project.disponibilidad["recursos"])
            layout.addWidget(self.resources)
            self.stage = Stage()
            self.stage.load(job)
            layout.addWidget(self.stage,1)
            row = QHBoxLayout()
            self.toggle = square_button("Pausa","pause",accent=True)
            self.toggle.clicked.connect(self.toggle_play)
            self.speed = Speed()
            self.fast = QPushButton("Terminar sin animación")
            self.fast.clicked.connect(self.finish_fast)
            row.addWidget(self.toggle)
            row.addWidget(self.speed)
            row.addStretch()
            row.addWidget(self.fast)
            layout.addLayout(row)
            self.running = not job.start_paused
            play_state(self.toggle,self.running)
        self.bar = QProgressBar()
        self.bar.setRange(0, job.count)
        self.bar.setValue(0)
        self.bar.setFormat("%v de %m réplicas")
        self.bar.setStyleSheet("QProgressBar {background:#1e3048;color:white;text-align:center;border:0;border-radius:5px;min-height:22px} QProgressBar::chunk {background:#13677a;border-radius:5px}")
        if self.live:
            self.bar.setRange(0,1000)
            self.bar.setFormat("%p% de la réplica actual")
        layout.addWidget(self.bar)
        self.cancel_button = button = QPushButton("Cancelar")
        layout.addWidget(button)
        button.clicked.connect(self.reject)
        self.steps = job.steps()
        self.timer = QTimer(self)
        self.timer.setTimerType(Qt.PreciseTimer)
        self.timer.timeout.connect(self.advance)
        self.done_running = False

    def exec(self):
        if self.live:
            self.draw_clock()
            if self.running:
                self.start_frames()
        else:
            self.timer.start(1)
        try:
            return super().exec()
        finally:
            self.timer.stop()
            self.steps.close()

    def start_frames(self):
        self.frames.start()
        self.timer.start(FRAME_MS)

    def toggle_play(self):
        self.running = not self.running
        play_state(self.toggle,self.running)
        if self.running:
            self.start_frames()
        else:
            self.timer.stop()

    def finish_fast(self):
        self.tail = None
        self.live = self.job.trace.live = False
        self.stage.trace.live = False
        self.bar.setRange(0,self.job.count)
        self.bar.setValue(len(self.job.rows))
        self.bar.setFormat("%v de %m réplicas")
        self.status.setText("Completando réplicas…")
        for child in (self.resources,self.stage,self.toggle,self.speed,self.fast):
            child.hide()
        self.timer.start(1)

    def draw_clock(self):
        j = self.job
        w = self.window_time
        ratio = w.ratio(self.now) if w else self.now/j.minutes
        label = w.label(j.scale,j.unit,j.precision) if w else ""
        self.bar.setValue(int(1000*ratio))
        self.resources.show_state(self.stage)
        self.stage.update()
        self.status.setText(f"Réplica {j.active+1} de {j.count}    ·    {label}Reloj  {self.now/j.scale:.{j.precision}f} / "
                            f"{j.minutes/j.scale:g} {j.unit}{day_time(j.project, self.now)}    ·    Salidas {self.stage.exits}    ·    "
                            f"En tránsito {len(self.stage.travel)}")

    def finish_replica(self, dt):
        """Mantiene el 100 % visible solo después de completar el horizonte."""
        self.tail += dt
        job = self.job
        last = len(job.rows) == job.count
        self.now = self.window_time.end if self.window_time else job.minutes
        self.draw_clock()
        self.bar.setFormat("100%  ·  " + ("Simulación completada" if last else
                            f"Réplica {job.active+1} de {job.count} completada"))
        elapsed = self.tail
        if last:
            for child in (self.toggle, self.speed, self.fast, self.cancel_button):
                child.setEnabled(False)
        hold = .55 if last else .32
        if elapsed < hold:
            return True
        if last and self.isVisible():
            fade = min(1., (elapsed-hold)/.22)
            self.setWindowOpacity(1-fade*fade)
            if fade < 1:
                return True
        self.tail = None
        self.window_time = None
        if not last:
            self.bar.setFormat("%p% de la réplica actual")
        return False

    def advance(self):
        deadline = perf_counter() + 0.008
        try:
            if self.live:
                stage = self.stage
                dt = self.frames.seconds()
                if self.tail is not None:
                    if self.finish_replica(dt):
                        return
                job = self.job
                if self.adaptive:
                    # Calcular solo la réplica actual, en bloques cancelables.
                    if self.window_time is None:
                        while True:
                            next(self.steps)
                            if stage.trace is not job.traces[-1]:
                                stage.trace = job.traces[-1]
                                stage.rewind()
                                self.bar.setValue(0)
                            if len(job.rows) > job.active:
                                break
                            if perf_counter() >= deadline:
                                self.status.setText(f"Preparando réplica {job.active+1} de {job.count}…")
                                return
                        self.window_time = w = Activity(job,job.active)
                        stage.visual_end = w.end
                        stage.flash_span = (w.end-w.start)*.24/w.seconds
                        self.now = w.start
                        self.bar.setFormat("%p% de la actividad")
                    w = self.window_time
                    self.now = w.advance(self.now,dt,self.speed.currentData())
                    stage.at_time(self.now)
                    if self.now >= w.end:
                        self.tail = 0.
                        self.finish_replica(0)
                    else:
                        self.draw_clock()
                    return
                target = next_time(self.now, job.minutes, dt, self.speed.currentData())
                while self.pending_time is None or self.pending_time <= target:
                    self.pending_time = next(self.steps)
                    current = job.traces[-1]
                    if current is not stage.trace:
                        stage.trace = current
                        stage.rewind()
                        self.now = 0
                        self.draw_clock()
                        return
                    if len(job.rows) > job.active:
                        self.now = job.minutes
                        stage.at_time(self.now)
                        self.tail = 0.0
                        self.finish_replica(0)
                        return
                    if perf_counter() >= deadline:
                        target = min(target, self.pending_time if self.pending_time is not None else self.now)
                        break
                self.now = target
                stage.at_time(self.now)
                self.draw_clock()
                return
            while perf_counter() < deadline:
                next(self.steps)
                self.bar.setValue(len(self.job.rows))
        except StopIteration:
            self.timer.stop()
            self.done_running = True
            self.accept()

    def reject(self):
        if self.tail is not None and len(self.job.rows)==self.job.count:
            self.timer.stop()
            self.done_running = True
            self.accept()
            return
        if not self.done_running:
            self.timer.stop()
            self.steps.close()
            self.job.error = "Simulación cancelada."
        super().reject()


class SimulationPage(QWidget):
    clock_changed = Signal(str)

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
        self.review = QPushButton("Revisar importación…")
        self.review.hide()
        layout.addWidget(self.review, 0, Qt.AlignLeft)
        form = QFormLayout()
        form.setVerticalSpacing(8)
        self.duration = Stepper(1, 10000000, 480, label="duración")
        self.unit = Selector()
        for label, scale in (("Minutos", 1), ("Horas", 60), ("Segundos", 1/60), ("Días", 1440)):
            self.unit.addItem(label, scale)
        self.warm = Stepper(0, 10000000, 0, label="calentamiento")
        self.seed = Stepper(0, 2147483647, 42, label="semilla")
        self.count = Stepper(1, 100, 1, label="réplicas")
        for field in (self.duration, self.warm, self.seed, self.count):
            field.field.setValidator(QRegularExpressionValidator(QRegularExpression("[0-9]{1,10}"), field))
        self.level = Selector()
        for value in NIVELES:
            self.level.addItem(f"{value} %", value)
        self.level.setToolTip("Confianza de los intervalos entre réplicas y entre escenarios.")
        self.run_name = QLineEdit()
        self.run_name.setPlaceholderText("Escenario base")
        self.run_name.setMaxLength(60)
        form.addRow("Nombre de ejecución", self.run_name)
        form.addRow("Unidad de ambos tiempos", self.unit)
        form.addRow("Duración total", self.duration)
        form.addRow("Calentamiento incluido", self.warm)
        form.addRow("Semilla inicial", self.seed)
        form.addRow("Réplicas", self.count)
        form.addRow("Nivel de confianza", self.level)
        self.clock = Selector()
        self.clock.setToolTip("Exacto no redondea los tiempos. Los otros los redondean a ese paso, como hace ProModel. Se guarda con el modelo.")
        self.load_clock("")
        self.clock.activated.connect(self.choose_clock)
        self.clock.currentIndexChanged.connect(self.choose_clock)
        form.addRow("Precisión del reloj", self.clock)
        self.record = Switch("Registrar animación de todas las réplicas")
        self.record.setToolTip("Las trazas grandes usan archivos temporales hasta cerrar los resultados.")
        self.paused = Switch("Abrir animación en pausa")
        self.record.toggled.connect(self.paused.setEnabled)
        self.record.toggled.connect(lambda on: self.live.setChecked(False) if not on else None)
        self.decimals = Stepper(0, 6, 3, label="decimales del reloj")
        form.addRow("Decimales del reloj visual", self.decimals)
        self.live = Switch("Ver animación durante todas las réplicas")
        self.initial = Switch("Iniciar la corrida en pausa")
        self.live.toggled.connect(self.initial.setEnabled)
        self.record.toggled.connect(self.live.setEnabled)
        self.adapt = Switch("Ajustar animación a la actividad de cada réplica")
        self.record.toggled.connect(self.adapt.setEnabled)
        self.export = Switch("Guardar resumen CSV al terminar")
        self.open_results = Switch("Abrir resultados al finalizar")
        self.live.toggled.connect(lambda on: self.paused.setEnabled(not on and self.record.isChecked()))
        self.paused.setText("Iniciar la reproducción posterior en pausa")
        self.record.setText("Registrar movimientos de todas las réplicas")
        self.initial.setText("Pausar al inicio de la animación en vivo")
        self.export.setText("Elegir dónde guardar los resultados al finalizar")
        panels = QHBoxLayout()
        panels.setSpacing(18)
        def section(name):
            frame = QFrame()
            frame.setObjectName("runCard")
            frame.setStyleSheet("QFrame#runCard {border:1px solid #334760;border-radius:10px;}")
            group = QVBoxLayout(frame)
            group.setContentsMargins(18,16,18,16)
            group.setSpacing(14)
            heading = QLabel(name)
            heading.setStyleSheet("font-size:16px;font-weight:600;color:#60a5fa")
            group.addWidget(heading)
            panels.addWidget(frame,1)
            return group
        times = section("Parámetros de la corrida")
        times.addLayout(form)
        times.addStretch()
        view = section("Animación y resultados")
        for check in (self.record,self.adapt,self.live,self.initial,self.paused,self.open_results,self.export):
            view.addWidget(check)
        help_text = QLabel("El ajuste reproduce del primer al último movimiento. La barra mide la actividad y las estadísticas cubren la duración total. Desactívalo para ver todo el reloj.")
        help_text.setWordWrap(True)
        view.addWidget(help_text)
        view.addStretch()
        layout.addLayout(panels)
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

    def load_clock(self, value):
        """Muestra la precisión del modelo abierto sin marcarla como cambio."""
        self.clock_value = value
        with QSignalBlocker(self.clock):
            self.clock.clear()
            for option in (*OPCIONES, *(() if value in OPCIONES else (value,))):
                self.clock.addItem(nombre_reloj(option), option)
            self.clock.setCurrentIndex(self.clock.findData(value))

    def choose_clock(self, *_):
        value = self.clock.currentData()
        if value is not None and value != self.clock_value:
            self.clock_value = value
            self.clock_changed.emit(value)

    def reset(self, project):
        self.message.clear()
        self.load_clock(project.precision_reloj if project else "")
        self.decimals.setValue(3)
        self.run_name.clear()
        self.live.setChecked(False)
        self.initial.setChecked(False)
        self.initial.setEnabled(False)
        self.export.setChecked(False)
        self.open_results.setChecked(True)
        self.record.setChecked(True)
        self.adapt.setChecked(True)
        self.paused.setChecked(True)
        self.unit.setCurrentIndex(0)
        self.level.setCurrentIndex(NIVELES.index(95))
        for field, value in ((self.duration, 480), (self.warm, 0), (self.seed, 42), (self.count, 1)):
            field.setValue(value)
        if project is None:
            self.hint.setText("Abre o crea un modelo para ejecutar una simulación.")
        elif project.importacion_parcial:
            self.hint.setText("Este modelo viene de ProModel. Revisa la importación para poder simularlo.")
        else:
            self.hint.setText("Rutas por orden de fila (FIRST 1 y ALT) por porcentaje (PROB 70% y PROB 30%), por turnos (TURN) o con una condición (IF). "
                              "Operación común en la primera fila. Movimiento opcional, por ejemplo MOVE FOR 2 min o MOVE ON Pasillo.")
            if project.duracion:
                unit = (project.unidad_duracion or project.unidades_tiempo).strip().lower()
                index, factor = {"minutos":(0,1), "min":(0,1), "horas":(1,1), "h":(1,1), "hr":(1,1), "segundos":(2,1), "s":(2,1),
                                 "sec":(2,1), "días":(1,24), "dias":(1,24), "day":(1,24)}.get(unit, (None,1))
                if index is not None and len(project.duracion) <= 10 and project.duracion.isdecimal() and 1 <= int(project.duracion)*factor <= 10000000:
                    self.unit.setCurrentIndex(index)
                    self.duration.setValue(int(project.duracion)*factor)
                    self.count.setValue(min(self.count.maximum(), replicas(project.descripcion)))
                else:
                    self.message.setText("Revisa la duración original. Se proponen 480 minutos.")

    def report_error(self, text):
        self.message.setText(text)
        box = QMessageBox(QMessageBox.Warning,"No se pudo simular",text,QMessageBox.Ok,self)
        box.setTextFormat(Qt.PlainText)
        box.setAttribute(Qt.WA_DeleteOnClose)
        box.open()

    def experiment(self, project, page):
        """Corre los escenarios con la configuración de esta sección."""
        from .scenarios import Experiment
        self.message.clear()
        try:
            for field in (self.duration, self.warm, self.seed, page.replicas):
                field.commit_text()
            if self.warm.value() >= self.duration.value():
                raise ValueError("El calentamiento debe ser menor que la duración total.")
            scale = self.unit.currentData()
            job = Experiment(project, self.duration.value()*scale, self.warm.value()*scale, self.seed.value(), page.replicas.value())
        except (ValueError, KeyError, TypeError) as exc:
            self.report_error(f"Revisa los escenarios. {exc}")
            return False
        dialog = Progress(self.window(), job)
        dialog.status.setText(f"Simulando {len(job.names)} escenarios…")
        dialog.exec()
        dialog.deleteLater()
        if job.error or len(job.rows) != job.count:
            if job.error and "cancelada" not in job.error:
                self.report_error(job.error)
            return False
        page.finish(job, self.level.currentData())
        return True

    def execute(self, project, results):
        self.message.clear()
        try:
            for field in (self.duration, self.warm, self.seed, self.count):
                field.commit_text()
            if self.warm.value() >= self.duration.value():
                raise ValueError("El calentamiento debe ser menor que la duración total.")
            validar(project)
        except (ValueError, KeyError, TypeError) as exc:
            self.report_error(f"Revisa el modelo o la configuración. {exc}")
            return False
        scale = self.unit.currentData()
        job = Replicas(project, self.duration.value()*scale, self.warm.value()*scale,
                       self.seed.value(), self.count.value())
        if not self.record.isChecked():
            job.trace = None
        job.level = self.level.currentData()
        job.label = self.run_name.text().strip() or "Escenario base"
        job.adaptive = self.adapt.isChecked()
        job.live = self.live.isChecked() and job.trace is not None
        job.start_paused = self.initial.isChecked()
        job.scale, job.unit = scale, self.unit.currentText().lower()
        job.autoplay = self.open_results.isChecked() and not job.live and not self.paused.isChecked()
        job.precision = self.decimals.value()
        job.display_mode = self.window().workspace_page.display.currentText()
        job.coords = {k: (node.x(), node.y()) for k, node in self.window().workspace_page.nodes.items()}
        dialog = Progress(self.window(), job)
        dialog.exec()
        dialog.deleteLater()
        if job.error or len(job.rows) != job.count:
            for trace in job.traces:
                trace.moves.close()
            if job.error and "cancelada" not in job.error:
                self.report_error(job.error)
            else:
                self.message.setText("Simulación cancelada.")
            return False
        results.render(job)
        jams = any(r["interbloqueos"]["casos"] for r in job.rows)
        self.message.setText("Corrida finalizada con interbloqueos. Consulta Resultados." if jams else "Corrida finalizada. Consulta Resultados.")
        if self.export.isChecked():
            results.save_file()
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
        self.alert = QLabel()
        self.alert.setObjectName("jamAlert")
        self.alert.setWordWrap(True)
        self.alert.setTextFormat(Qt.TextFormat.PlainText)
        self.alert.setStyleSheet("QLabel#jamAlert {background:#3a2a12;color:#fde3b0;border:1px solid #b7791f;"
                                 "border-radius:8px;padding:9px 12px;}")
        self.alert.hide()
        layout.addWidget(self.alert)
        self.dashboard = Dashboard()
        self.modes = QWidget()
        buttons = QHBoxLayout(self.modes)
        buttons.setContentsMargins(0, 0, 0, 0)
        self.views = QStackedWidget()
        self.replay = Replay()
        self.buttons = []
        from .report import Report
        self.report = Report()
        self.views.addWidget(self.dashboard)
        self.views.addWidget(self.replay)
        self.views.addWidget(self.report)
        from .series import SeriesView
        self.series = SeriesView()
        self.views.addWidget(self.series)
        for index, label in enumerate(("Resumen", "Gráficas", "Animación", "Tablas", "Series")):
            button = QPushButton(label)
            button.setCheckable(True)
            button.setStyleSheet("QPushButton:checked {background:#245695;color:white;}")
            button.clicked.connect(lambda _, i=index: self.switch(i))
            self.buttons.append(button)
            buttons.insertWidget((0, 1, 2, 1, 3)[index], button)
        buttons.addStretch()
        animation = self.buttons[2]
        buttons.removeWidget(animation)
        animation.setText("  Ver animación")
        animation.setIcon(make_icon("play","#ffffff"))
        animation.setStyleSheet("QPushButton{background:#126a79;color:white;font-weight:600;padding:9px 20px} QPushButton:hover,QPushButton:checked{background:#178699} QPushButton:disabled{background:#334155;color:#96a7bb}")
        buttons.addWidget(animation)
        save = QPushButton("Exportar")
        save.setToolTip("Excel con todas las tablas y series, o CSV.")
        save.clicked.connect(self.save_file)
        buttons.addWidget(save)
        layout.addWidget(self.modes)
        layout.addWidget(self.views, 1)
        self.note = QLabel()
        self.note.setWordWrap(True)
        layout.addWidget(self.note)
        self.clear()

    def save_file(self):
        path,kind = QFileDialog.getSaveFileName(self,"Guardar resultados",en_carpeta("Resultados"),"Excel (*.xlsx);;Indicadores CSV (*.csv);;Detalle CSV (*.csv)")
        if path:
            from pathlib import Path
            suffix = ".xlsx" if kind.startswith("Excel") else ".csv"
            if Path(path).suffix.lower() != suffix:
                path += suffix
            try:
                if suffix == ".xlsx":
                    from ...io.excel import guardar
                    guardar(path, self.report.book(self.job))
                else:
                    self.report.export(path,kind.startswith("Detalle"))
            except OSError as exc:
                QMessageBox.warning(self,"Error de escritura",str(exc))

    def switch(self, index):
        self.report.kpi.setVisible(index==0)
        self.views.setCurrentIndex(3 if index == 4 else 2 if index in (0,1) else int(index == 2))
        if index==3:
            self.dashboard.arrange()
        for i, button in enumerate(self.buttons):
            button.setChecked(index == i)
        self.note.setVisible(index not in (2, 4))
        if index != 2:
            self.replay.pause()

    def clear(self):
        self.replay.reset()
        self.views.hide()
        self.modes.hide()
        self.source = None
        self.caption.setText("Ejecuta una simulación con F5 para ver los resultados.")
        self.summary.clear()
        self.alert.clear()
        self.alert.hide()
        self.note.clear()
        self.dashboard.clear()

    def check(self, project):
        if self.source is not None and (project is None or any(
                getattr(project, k) != getattr(self.source, k)
                for k in ("entidades", "locaciones", "arribos", "procesos", "recursos", "variables", "atributos", "redes", "moviles", "turnos", "disponibilidad", "ciclos", "arreglos", "subrutinas", "macros", "distribuciones", "transportadores", "medidas", "costos_recursos", "unidades_distancia", "precision_reloj", "unidades_tiempo", "nombre"))):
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

    def show_jams(self, rows):
        """Aviso visible en todas las vistas y tabla con cada pieza del ciclo."""
        found = [(i, r["interbloqueos"]) for i, r in enumerate(rows, 1) if r["interbloqueos"]["casos"]]
        if not found:
            return
        replica, first = found[0]
        where = f"Interbloqueo en {len(found)} de {len(rows)} réplicas. Réplica {replica}. " if len(rows) > 1 else "Interbloqueo. "
        extra = len(first["casos"])-1
        self.alert.setText("⚠  " + where + describir(first["casos"][0]) +
                           (f" Hay {extra} interbloqueo(s) más en esa réplica." if extra else "") +
                           f"\nAl final, {first['detenidas']} pieza(s) ya no pueden avanzar, así que las salidas y los promedios "
                           "no representan un sistema estable. Detalle en Tablas.")
        self.alert.show()
        data = []
        for i, report in found:
            for number_, case in enumerate(report["casos"], 1):
                for piece in case["piezas"]:
                    holds, waits = describir_pieza(piece)
                    data.append((i, number_, number(case["minuto"]), f"{piece['entidad']} {piece['pieza']}",
                                 piece["locacion"], holds, waits, number(piece["desde"])))
        self.table("Interbloqueos · piezas que se esperan entre sí",
                   ["Réplica", "Caso", "Minuto", "Pieza", "Locación", "Retiene", "Espera", "Espera desde (min)"], data)

    def render(self, job):
        self.clear()
        self.source = job.project
        self.job = job
        rows = job.rows
        self.series.load(job)
        self.caption.setText(f"{job.label}   ·   {job.project.nombre}   ·   {job.minutes:g} min   ·   "
                             f"Calentamiento {job.warm:g} min   ·   {contar(job.count, 'réplica', 'réplicas')}   ·   "
                             f"Semilla inicial {job.seed}"
                             + (f"   ·   Reloj {nombre_reloj(job.project.precision_reloj)}" if job.project.precision_reloj else ""))
        # Con varias réplicas todo se muestra en promedio por réplica, como en ProModel.
        avg = media(r["tiempo_medio"] for r in rows)
        count = lambda k: f"{v:,}" if isinstance(v := conteo(r[k] for r in rows), int) else number(v)
        self.summary.setText((f"Promedio de {len(rows)} réplicas    ·    " if len(rows) > 1 else "") +
                             f"Generadas {count('generadas')}    ·    Salidas {count('salidas')}    ·    "
                             f"Salidas medidas {count('salidas_medidas')}    ·    Tiempo medio {number(avg)} min"
                             + (f" ({avg/1440:.2f} días)" if avg and avg >= 1440 else ""))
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
        entities, turned = [], transforma(rows)
        for name in rows[0]["entidades"]:
            data = [r["entidades"][name] for r in rows]
            entities.append((name, *(texto(conteo(x[k] for x in data)) for k in ("generadas", "salidas", "medidas")),
                             *(number(media(x[k]/x["medidas"] if x["medidas"] else None for x in data)) for k in ("tiempo", "operacion")),
                             *(texto(conteo(x[k] for x in data)) for k in ("creadas", "unidas") if turned),
                             *([number(media(x["costo"]/x["medidas"] if x["medidas"] else None for x in data))] if rows[0]["costos"] else [])))
        self.table("Entidades" + (" · promedio por réplica" if len(rows) > 1 else ""),
                   ["Entidad", "Generadas", "Total salidas", "Medidas", "Media (min)", "En operación (min)",
                    *(("Creadas en el modelo", "Unidas a otra") if turned else ()), *(("Costo medio",) if rows[0]["costos"] else ())], entities)
        self.table("Réplicas", ["Semilla", "Generadas", "Salidas", "Externas al fin", "En tránsito", "Medidas", "Media (min)"],
                   [(job.seed+i, r["generadas"], r["salidas"], r["externas"], r["en_transito"], r["salidas_medidas"],
                     number(r["tiempo_medio"])) for i, r in enumerate(rows)])
        if len(rows) > 1:
            level = getattr(job, "level", 95)
            self.table(f"Intervalos de confianza al {level} % entre {len(rows)} réplicas",
                       ["Indicador", "Media", "Intervalo", "± %", "Desviación", "Mínimo", "Máximo", "Réplicas para ±5 %"],
                       [(k[1], number(d["media"]), f"{number(d['media']-d['mitad'])} a {number(d['media']+d['mitad'])}",
                         f"{100*d['mitad']/abs(d['media']):.1f} %" if d["media"] else "—", number(d["desviacion"]),
                         number(d["minimo"]), number(d["maximo"]), replicas_para(d, level) or "—")
                        for k, d in resumir(rows, level).items()])
        self.note.setText(("Los conteos son promedios por réplica. " if len(rows) > 1 else "") + "El tiempo medio incluye la espera externa "
                          "de cada salida medida. La utilización incluye bloqueo. — indica que no hubo salidas medidas.")
        self.views.show()
        self.modes.show()
        self.report.load(rows, getattr(job, "level", 95))
        if any(r["movimiento"].strip() or r["regla"].strip().upper() not in ("", "FIRST 1")
               for r in job.project.procesos):
            self.table("Rutas · traslados iniciados", ["Ruta", "Total", "Media por réplica"],
                       [(k, sum(row["rutas"][k] for row in rows),
                         number(mean(row["rutas"][k] for row in rows)))
                        for k, r in zip(rows[0]["rutas"], job.project.procesos) if r["destino"]])
        for columns, lines in costos(rows):
            self.table("Costos por réplica · "+("recursos, sin contar el tiempo fuera de turno" if columns[1] == "Recurso" else "operación en cada locación"),
                       list(columns), [(*l[:2], *(number(v) for v in l[2:])) for l in lines])
        if job.project.transportadores:
            self.table("Transportadores por réplica", ["Réplica", "Transportador", "Largo ocupado", "Con la primera pieza detenida"],
                       [(i, n, *(f"{100*c[k]:.2f} %" for k in ("ocupado", "parada"))) for i, r in enumerate(rows, 1) for n, c in r["cintas"].items()])
        if job.project.recursos:
            self.table("Recursos por réplica · capturas y liberaciones en unidades, espera por solicitud atendida",
                       ["Réplica","Recurso","Unidades","Capturas","Liberaciones","Libres al fin","En cola al fin","Espera (min)","Utilización"],
                       [(i,n,g["unidades"],g["capturas"],g["liberaciones"],g["disponibles"],
                         g["en_cola"],number(g["espera_media"]),f'{100*g["utilizacion"]:.2f} %')
                        for i,r in enumerate(rows,1) for n,g in r["recursos"].items()])
        if job.project.moviles:
            self.table("Recursos móviles por réplica · porcentaje del tiempo de sus unidades",
                       ["Réplica", "Recurso", "Viajes con carga", "Con carga", "Va por piezas", "Regresa a base", "Distancia"],
                       [(i, n, m["viajes"], *(f"{100*m[k]:.2f} %" for k in ("cargado", "vacio", "regreso")), number(m["distancia"]))
                        for i, r in enumerate(rows, 1) for n, m in r["moviles"].items()])
        if rows[0]["paros"]:
            self.table("Turnos y fallas por réplica · el uso se mide solo sobre el tiempo disponible",
                       ["Réplica", "Elemento", "Tipo", "Disponible", "Fuera de turno", "En falla", "Fallas", "Uso"],
                       [(i, f["nombre"], f["tipo"], *(f"{100*f[k]:.2f} %" for k in ("disponible", "turno", "falla")), f["fallas"],
                         "—" if f["uso"] is None else f"{100*f['uso']:.2f} %")
                        for i, r in enumerate(rows, 1) for f in r["paros"]])
        if job.project.redes:
            data = [(i, n, t["tramo"], f"{t['distancia']:g}", t["recorridos"], number(t["ocupacion"]))
                    for i, r in enumerate(rows, 1) for n, red in r["redes"].items() for t in red]
            if data:
                self.table("Redes por réplica · traslados por tramo, sin el calentamiento",
                           ["Réplica", "Red", "Tramo", "Distancia", "Recorridos", "Piezas en promedio"], data)
        if job.project.variables:
            self.table("Variables por réplica · media ponderada por tiempo, sin el calentamiento",
                       ["Réplica", "Variable", "Media", "Mínimo", "Máximo", "Final", "Cambios"],
                       [(i, n, *(f"{v[k]:.6g}" for k in ("media", "minimo", "maximo", "final")), v["cambios"])
                        for i, r in enumerate(rows, 1) for n, v in r["variables"].items()])
        if job.project.arreglos:
            data = [(i, *line) for i, r in enumerate(rows, 1) for line in casillas(r)]
            shown = f" · primeras {MAX_CELLS} casillas; Exportar las guarda todas" if len(data) > MAX_CELLS else ""
            self.table("Arreglos por réplica · valor final"+shown, ["Réplica", "Arreglo", "Casilla", "Valor final"],
                       [(i, n, c, f"{v:.10g}") for i, n, c, v in data[:MAX_CELLS]])
        self.show_jams(rows)
        self.dashboard.arrange()
        self.buttons[2].setEnabled(job.trace is not None)
        if job.trace is not None:
            self.replay.load(job)
        self.switch(0 if job.trace is None or not job.autoplay else 2)
        if job.trace is not None and job.autoplay:
            self.replay.play()

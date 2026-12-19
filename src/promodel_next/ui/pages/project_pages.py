from PySide6.QtCore import Qt, Signal, QEvent, QTimer
from PySide6.QtWidgets import (
    QWidget,
    QLabel,
    QLineEdit,
    QPlainTextEdit,
    QVBoxLayout,
    QHBoxLayout,
    QFormLayout,
    QFrame,
    QScrollArea,
    QLayout,
    QTableWidget,
    QTableWidgetItem,
    QAbstractItemView,
)

from ...models.project import CAMPOS_TABLAS


TITULOS = {
    "entidades": "Entidades",
    "locaciones": "Locaciones",
    "arribos": "Arribos",
    "procesos": "Procesos",
}

COLUMNAS = {
    "nombre": "Nombre",
    "velocidad": "Velocidad",
    "estadisticas": "Estadísticas",
    "costos": "Costos",
    "capacidad": "Capacidad",
    "unidades": "Unidades",
    "reglas": "Reglas",
    "entidad": "Entidad",
    "locacion": "Locación",
    "cantidad": "Cantidad",
    "primera_vez": "Primera vez",
    "ocurrencias": "Ocurrencias",
    "frecuencia": "Frecuencia",
    "logica": "Lógica",
    "operacion": "Operación",
    "bloque": "Bloque",
    "salida": "Salida",
    "destino": "Destino",
    "regla": "Regla",
    "movimiento": "Movimiento",
}


def titulo(texto):
    label = QLabel(texto)
    label.setObjectName("pageTitle")
    font = label.font()
    font.setPointSize(20)
    font.setBold(True)
    label.setFont(font)
    return label


class OverviewPage(QWidget):

    changed = Signal(str, str)

    def __init__(self):
        super().__init__()

        self.project = None

        outer_layout = QVBoxLayout(self)

        outer_layout.setContentsMargins(0, 0, 0, 0)
        outer_layout.setSpacing(0)

        self.scroll_area = QScrollArea(self)

        self.scroll_area.setObjectName("overviewScroll")

        self.scroll_area.setWidgetResizable(True)

        self.scroll_area.setFrameShape(
            QFrame.Shape.NoFrame
        )

        self.scroll_area.setVerticalScrollBarPolicy(
            Qt.ScrollBarPolicy.ScrollBarAsNeeded
        )

        self.scroll_area.setHorizontalScrollBarPolicy(
            Qt.ScrollBarPolicy.ScrollBarAsNeeded
        )

        self.scroll_area.viewport().setObjectName(
            "overviewViewport"
        )

        self.scroll_content = QWidget()

        self.scroll_content.setObjectName(
            "overviewContent"
        )

        layout = QVBoxLayout(self.scroll_content)

        layout.setSizeConstraint(
            QLayout.SizeConstraint.SetMinimumSize
        )

        self.scroll_area.setWidget(
            self.scroll_content
        )

        outer_layout.addWidget(self.scroll_area)
        layout.setContentsMargins(24, 24, 24, 24)
        layout.setSpacing(18)

        layout.addWidget(titulo("Información del modelo"))

        self.subtitle = QLabel("No hay un proyecto abierto.")
        self.subtitle.setObjectName("pageDescription")
        self.subtitle.setWordWrap(True)
        layout.addWidget(self.subtitle)

        cards = QHBoxLayout()
        self.counters = {}

        for key, name in TITULOS.items():

            card = QFrame()
            card.setObjectName("metricCard")
            card.setMinimumHeight(110)
            card.setFrameShape(QFrame.Shape.StyledPanel)

            card_layout = QVBoxLayout(card)
            card_layout.setContentsMargins(18, 14, 18, 14)
            card_layout.setSpacing(8)

            label = QLabel(name)
            value = QLabel("0")
            label.setObjectName("metricLabel")
            value.setObjectName("metricValue")

            font = value.font()
            font.setPointSize(26)
            font.setBold(True)
            value.setFont(font)

            card_layout.addWidget(label)
            card_layout.addWidget(value)

            self.counters[key] = value
            cards.addWidget(card)

        layout.addLayout(cards)

        form = QFormLayout()

        form.setVerticalSpacing(14)
        form.setHorizontalSpacing(18)

        form.setFieldGrowthPolicy(
            QFormLayout.FieldGrowthPolicy.AllNonFixedFieldsGrow
        )

        self.name = QLineEdit()
        self.name.setMinimumHeight(36)
        self.description = QPlainTextEdit()
        self.description.setMinimumHeight(90)
        self.description.setMaximumHeight(130)

        self.time_unit = QLabel("—")
        self.distance_unit = QLabel("—")
        self.duration = QLabel("—")
        self.source = QLabel("—")

        form.addRow("Nombre:", self.name)
        form.addRow("Descripción:", self.description)
        form.addRow("Unidad de tiempo:", self.time_unit)
        form.addRow("Unidad de distancia:", self.distance_unit)
        form.addRow("Duración:", self.duration)
        form.addRow("Procedencia:", self.source)

        layout.addLayout(form)

        self.warning = QLabel(
            "Importación parcial: existen propiedades del "
            "modelo original que todavía no se interpretan."
        )

        self.warning.setWordWrap(True)
        self.warning.setStyleSheet(
            "color: #d97706; font-weight: bold; padding: 10px;"
        )

        self.warning.setStyleSheet("")
        self.warning.setObjectName("importWarning")
        self.warning.hide()

        layout.addWidget(self.warning)
        layout.addStretch()

        self.name.textEdited.connect(self.emit_changes)
        self.description.textChanged.connect(self.emit_changes)

        self.set_project(None)

    def emit_changes(self, *_):

        if self.project is not None:

            self.changed.emit(
                self.name.text(),
                self.description.toPlainText(),
            )

    def set_project(self, project):

        self.project = project

        self.name.blockSignals(True)
        self.description.blockSignals(True)

        try:

            active = project is not None

            self.name.setEnabled(active)
            self.description.setEnabled(active)

            self.name.setText(project.nombre if active else "")

            self.description.setPlainText(
                project.descripcion if active else ""
            )

            self.subtitle.setText(
                "Configuración general del proyecto."
                if active
                else "Crea, abre o importa un proyecto."
            )

            for key, counter in self.counters.items():

                count = len(getattr(project, key)) if active else 0

                counter.setText(str(count))

            self.time_unit.setText(
                project.unidades_tiempo or "No determinada"
                if active else "—"
            )

            self.distance_unit.setText(
                project.unidades_distancia or "No determinada"
                if active else "—"
            )

            if active and project.duracion:

                duration = project.duracion

                if project.unidad_duracion:
                    duration += " " + project.unidad_duracion
                else:
                    duration += " (unidad no determinada)"

                self.duration.setText(duration)

            else:
                self.duration.setText("No configurada" if active else "—")

            self.source.setText(
                project.archivo_origen or project.origen
                if active else "—"
            )

            self.warning.setVisible(
                active and project.importacion_parcial
            )

        finally:

            self.name.blockSignals(False)
            self.description.blockSignals(False)


class TablePage(QWidget):

    def __init__(self, key):
        super().__init__()

        self.key = key
        self.fields = CAMPOS_TABLAS[key]

        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 24, 24, 24)
        layout.setSpacing(12)

        layout.addWidget(titulo(TITULOS[key]))

        self.summary = QLabel("Sin registros")
        self.summary.setObjectName("tableSummary")
        layout.addWidget(self.summary)

        self.table_frame = QFrame()

        self.table_frame.setObjectName("tableCard")

        self.table_frame.setFrameShape(
            QFrame.Shape.NoFrame
        )

        table_layout = QVBoxLayout(self.table_frame)

        table_layout.setContentsMargins(8, 8, 8, 8)
        table_layout.setSpacing(0)

        self.table = QTableWidget()

        self.table.setObjectName("projectTable")

        self._preferred_widths = []
        self._column_resize_pending = False

        self.table.setHorizontalScrollMode(
            QAbstractItemView.ScrollMode.ScrollPerPixel
        )

        self.table.viewport().installEventFilter(self)

        self.table.setFrameShape(
            QFrame.Shape.NoFrame
        )
        self.table.setColumnCount(len(self.fields))

        self.table.setHorizontalHeaderLabels([
            COLUMNAS.get(field, field)
            for field in self.fields
        ])

        self.table.setAlternatingRowColors(True)

        self.table.setSelectionBehavior(
            QAbstractItemView.SelectionBehavior.SelectRows
        )

        self.table.setEditTriggers(
            QAbstractItemView.EditTrigger.NoEditTriggers
        )

        self.table.verticalHeader().setVisible(False)

        self.table.horizontalHeader().setStretchLastSection(False)
        self.table.horizontalHeader().setMinimumSectionSize(100)
        self.table.horizontalHeader().setDefaultAlignment(
            Qt.AlignmentFlag.AlignLeft
            | Qt.AlignmentFlag.AlignVCenter
        )

        self.table.verticalHeader().setDefaultSectionSize(36)

        table_layout.addWidget(self.table)

        layout.addWidget(self.table_frame, 1)

        note = QLabel(
            "Modo de consulta. La edición de registros se "
            "incorporará en una próxima etapa."
        )

        if self.key in ("locaciones", "entidades"):
            note.setText("Haz doble clic en una fila para editarla.")
        note.setWordWrap(True)
        layout.addWidget(note)

    def set_project(self, project):

        rows = getattr(project, self.key) if project else []

        self.table.setSortingEnabled(False)
        self.table.clearContents()
        self.table.setRowCount(len(rows))

        for row_index, record in enumerate(rows):

            for col_index, field in enumerate(self.fields):

                item = QTableWidgetItem(record.get(field, ""))
                item.setTextAlignment(
                    Qt.AlignmentFlag.AlignLeft
                    | Qt.AlignmentFlag.AlignVCenter
                )

                item.setData(Qt.ItemDataRole.UserRole, row_index)
                self.table.setItem(row_index, col_index, item)

        self.summary.setText(f"{len(rows)} registros")

        self.table.resizeColumnsToContents()

        preferred_widths = {
            "nombre": 180,
            "entidad": 140,
            "locacion": 150,
            "capacidad": 110,
            "operacion": 230,
            "frecuencia": 150,
            "movimiento": 200,
            "logica": 180,
            "destino": 150,
            "estadisticas": 150,
            "reglas": 160,
        }

        self._preferred_widths = []

        for index, field in enumerate(self.fields):

            width = max(
                self.table.columnWidth(index),
                preferred_widths.get(field, 110),
            )

            self._preferred_widths.append(
                min(width, 400)
            )
        self.table.setSortingEnabled(True)

        self.schedule_column_resize()

    def schedule_column_resize(self):

        if self._column_resize_pending:
            return

        self._column_resize_pending = True

        QTimer.singleShot(
            0,
            self.fit_columns,
        )

    def fit_columns(self):

        self._column_resize_pending = False

        if not self._preferred_widths:
            return

        available = self.table.viewport().width()

        if available <= 0:
            return

        preferred_total = sum(
            self._preferred_widths
        )

        extra = max(
            0,
            available - preferred_total,
        )

        distributed = 0
        accumulated = 0

        for index, base_width in enumerate(
            self._preferred_widths
        ):

            accumulated += base_width

            next_distributed = (
                extra * accumulated // preferred_total
            )

            additional = (
                next_distributed - distributed
            )

            distributed = next_distributed

            width = base_width + additional

            if self.table.columnWidth(index) != width:

                self.table.setColumnWidth(
                    index,
                    width,
                )

    def eventFilter(self, watched, event):

        if (
            hasattr(self, "table")
            and watched is self.table.viewport()
            and event.type() == QEvent.Type.Resize
        ):

            self.schedule_column_resize()

        return super().eventFilter(watched, event)

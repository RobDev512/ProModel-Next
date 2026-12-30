from PySide6.QtCore import Qt, Signal, QEvent, QTimer
from PySide6.QtWidgets import (
    QWidget,
    QLabel,
    QLineEdit,
    QPushButton,
    QPlainTextEdit,
    QVBoxLayout,
    QHBoxLayout,
    QFormLayout,
    QFrame,
    QScrollArea,
    QLayout,
    QMessageBox,
    QStyledItemDelegate,
    QTableWidget,
    QTableWidgetItem,
    QAbstractItemView,
)

from ..textos import contar
from ...models.project import CAMPOS_TABLAS
from ..widgets.composer import artwork
from ..widgets.gallery import assign, choose, FIGURES, symbol
from ...models.builder import editar, editar_arribo, editar_proceso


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
            "Este modelo viene de ProModel y algunas propiedades "
            "no se importaron. Revísalo para poder simularlo."
        )

        self.warning.setWordWrap(True)
        self.warning.setStyleSheet(
            "color: #d97706; font-weight: bold; padding: 10px;"
        )

        self.warning.setStyleSheet("")
        self.warning.setObjectName("importWarning")
        self.warning.hide()

        layout.addWidget(self.warning)
        self.review = QPushButton("Revisar importación…")
        self.review.hide()
        layout.addWidget(self.review, 0, Qt.AlignmentFlag.AlignLeft)
        layout.addStretch()

        self.name.textEdited.connect(self.emit_changes)
        self.name.editingFinished.connect(self.restore_name)
        self.description.textChanged.connect(self.emit_changes)

        self.set_project(None)

    def emit_changes(self, *_):

        if self.project is not None:

            self.changed.emit(
                self.name.text(),
                self.description.toPlainText(),
            )

    def restore_name(self):
        """Un nombre vacío no se acepta: al salir del campo vuelve el anterior."""
        if self.project is not None and not self.name.text().strip():
            self.name.setText(self.project.nombre)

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
                project.archivo_origen or {"nativo": "Creado en ProModel Next"}.get(project.origen, project.origen)
                if active else "—"
            )

            self.warning.setVisible(
                active and project.importacion_parcial
            )
            self.review.setVisible(active and project.importacion_parcial)

        finally:

            self.name.blockSignals(False)
            self.description.blockSignals(False)


class CatalogDelegate(QStyledItemDelegate):
    """Valida antes de cambiar el valor visible."""

    def __init__(self, page):
        super().__init__(page.table)
        self.page = page

    def createEditor(self, parent, option, index):
        source = index.data(Qt.UserRole)
        if self.page.locked not in (None, source) or self.page.warning is not None:
            return None
        if self.page.multiline(index):
            # F2, doble clic o una tecla: el editor de varias líneas se abre al terminar el evento.
            QTimer.singleShot(0, self.page, lambda: self.page.start_edit(self.page.table.currentIndex()))
            return None
        editor = QLineEdit(parent)
        if self.page.key in ("arribos", "procesos"):
            from PySide6.QtWidgets import QCompleter
            field = self.page.fields[index.column()]
            options = []
            if field in ("entidad","salida"):
                options = [r["nombre"] for r in self.page.project.entidades]
            elif field in ("destino","locacion"):
                options = [r["nombre"] for r in self.page.project.locaciones]
                if field=="destino":
                    options.append("EXIT")
            elif field=="regla":
                options = ["FIRST 1","ALT","PROB 50%","PROB 70%","PROB 30%","TURN","RANDOM","MOST","LU","ELSE","JOIN","LOAD","SEND"]
            if options:
                choices = QCompleter(options,editor)
                choices.setCaseSensitivity(Qt.CaseInsensitive)
                editor.setCompleter(choices)
        editor.textEdited.connect(lambda _: self.page.lock_row(source))
        editor.setMaxLength(max(32767, len(index.data() or "")))
        editor.setStyleSheet("QLineEdit { padding: 0 6px; border: 2px solid #4285eb; border-radius: 4px; }")
        return editor

    def eventFilter(self, editor, event):
        if event.type() == QEvent.KeyPress:
            key = event.key()
            if key in (Qt.Key_Return, Qt.Key_Enter, Qt.Key_Escape):
                self.page.unlock()
            elif key in (Qt.Key_Tab, Qt.Key_Backtab) and self.page.locked is not None:
                # Conservar el registro al ordenar por el campo recién editado.
                table = self.page.table
                source = self.page.locked
                delta = -1 if key == Qt.Key_Backtab or event.modifiers() & Qt.ShiftModifier else 1
                col = (table.currentColumn() + delta) % (table.columnCount() - int("Figura" in self.page.fields))
                self.commitData.emit(editor)
                self.closeEditor.emit(editor)
                if self.page.warning is None:
                    self.page.select_field(source, col)
                return True
        return super().eventFilter(editor, event)

    def setModelData(self, editor, model, index):
        page = self.page
        if not index.isValid() or page.project is None:
            return
        # El orden visible puede diferir del orden de los registros guardados.
        source = index.data(Qt.ItemDataRole.UserRole)
        campo = page.fields[index.column()]
        rows = getattr(page.project, page.key)
        row_index = page.project.indice(page.key, source)
        data = {key: rows[row_index][key] for key in CAMPOS_TABLAS[page.key]}
        if data[campo] == editor.text():
            return
        data[campo] = editor.text()
        try:
            if page.key in ("arribos", "procesos"):
                fn = editar_arribo if page.key == "arribos" else editar_proceso
                changed = fn(page.project, row_index, **data)
            else:
                changed = editar(page.project, page.key, row_index, **data)
        except ValueError as error:
            page.show_warning(source, index.column(), str(error))
            return
        if page.locked is None:
            page.note.setText(page.hint)
        if changed:
            model.setData(index, rows[row_index][campo], Qt.ItemDataRole.EditRole)
            if page.key in ("arribos","procesos"):
                page.cell_changed.emit()
            else:
                page.record_changed.emit()


class TablePage(QWidget):
    cell_changed = Signal()
    record_changed = Signal()
    hint = "Clic o F2 para editar · Enter para confirmar · Tab para avanzar · Esc para cancelar"


    def __init__(self, key):
        super().__init__()

        self.locked = None
        self.warning = None
        self.editing_lines = False
        self.key = key
        self.fields = list(CAMPOS_TABLAS[key])
        if key in ("locaciones", "entidades"):
            self.fields.append("Figura")

        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 24, 24, 24)
        layout.setSpacing(12)

        layout.addWidget(titulo(TITULOS[key]))

        self.summary = QLabel("Sin registros")
        self.summary.setObjectName("tableSummary")
        self.add_button = None
        if key in ("arribos", "procesos"):
            from ..widgets.controls import square_button
            header = QHBoxLayout()
            header.addWidget(self.summary, 1)
            self.add_button = square_button("Nuevo arribo" if key == "arribos" else "Nueva ruta", "catalog_add")
            self.add_button.clicked.connect(lambda: self.open_flow(None))
            self.add_button.setEnabled(False)
            if key == "arribos":
                self.cycles_button = square_button("Ciclos de arribo", "cycle")
                self.cycles_button.clicked.connect(self.open_cycles)
                header.addWidget(self.cycles_button)
            header.addWidget(self.add_button)
            layout.addLayout(header)
        else:
            from ..widgets.controls import square_button
            header = QHBoxLayout()
            header.addWidget(self.summary, 1)
            belt = key == "locaciones"
            self.extra_button = square_button("Transportador" if belt else "Medidas de la entidad", "graph_belt" if belt else "ruler")
            self.extra_button.clicked.connect(self.edit_extra)
            header.addWidget(self.extra_button)
            layout.addLayout(header)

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
            {"entidades": "Costo inicial", "locaciones": "Costo por hora"}[key]
            if field == "costos" else COLUMNAS.get(field, field)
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

        if self.key in ("locaciones", "entidades","arribos","procesos"):
            self.table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectItems)
            triggers = QAbstractItemView.EditTrigger
            self.table.setEditTriggers(triggers.EditKeyPressed | triggers.AnyKeyPressed | triggers.DoubleClicked)
            self.table.setItemDelegate(CatalogDelegate(self))
            if "Figura" in self.fields:
                self.table.horizontalHeader().moveSection(len(self.fields)-1, 0)
            self.table.clicked.connect(self.start_edit)
            self.table.installEventFilter(self)
            note.setText(self.hint)
        if self.key in ("arribos", "procesos"):
            self.hint = "Clic, Doble clic o F2 para editar · Enter confirma · Esc cancela · + agrega · F4 abre la ficha para eliminar"
            note.setText(self.hint)
            from PySide6.QtGui import QShortcut, QKeySequence
            shortcut = QShortcut(QKeySequence("F4"), self.table)
            shortcut.activated.connect(lambda: self.edit_flow(self.table.currentIndex()))
        self.note = note
        self.project = None
        note.setWordWrap(True)
        layout.addWidget(note)

    def edit_extra(self):
        """Transportador de la locación elegida, o medidas de la entidad elegida."""
        from ..widgets.belt_dialog import BeltDialog, MeasuresDialog, MEDIDA
        if self.project is None or self.locked is not None or self.warning is not None:
            return
        item = self.table.item(0 if self.table.rowCount() == 1 else self.table.currentRow(), 0)
        if item is None:
            self.note.setText("Primero elige un registro de la tabla.")
            return
        self.note.setText(self.hint)
        uid, belts = item.data(Qt.UserRole), self.key == "locaciones"
        name = getattr(self.project, self.key)[self.project.indice(self.key, uid)]["nombre"]
        data = self.project.transportadores.get(uid) if belts else self.project.medidas.get(uid)
        dialog = (BeltDialog if belts else MeasuresDialog)(self, self.project, name, data)
        if dialog.exec():
            value = dialog.value()
            if assign(*(self.project.transportadores, uid, value) if belts else (self.project.medidas, uid, value if value != MEDIDA else None)):
                self.record_changed.emit()
        dialog.deleteLater()

    def open_cycles(self):
        if self.project is None or self.locked is not None or self.warning is not None:
            return
        from .cycles import CyclesDialog
        dialog = CyclesDialog(self, self.project)
        dialog.changed.connect(self.record_changed)
        dialog.exec()
        dialog.deleteLater()

    def lock_row(self, source):
        if self.locked is None:
            self.locked = source
            self.table.setFocusPolicy(Qt.TabFocus)
            name = getattr(self.project, self.key)[self.project.indice(self.key, source)].get("nombre", self.key.capitalize())
            self.note.setText(f"Editando «{name}» · Enter para terminar · Esc para cancelar la celda · Tab para avanzar")
            self.table.horizontalHeader().setSectionsClickable(False)

    def unlock(self):
        self.table.setFocusPolicy(Qt.StrongFocus)
        self.locked = None
        self.note.setText(self.hint)
        self.table.horizontalHeader().setSectionsClickable(True)

    def select_field(self, source, col):
        for row in range(self.table.rowCount()):
            item = self.table.item(row, col)
            if item.data(Qt.UserRole) == source:
                self.table.setCurrentItem(item)
                self.table.setFocus()
                self.start_edit(self.table.currentIndex())
                break

    def show_warning(self, source, col, message):
        self.unlock()
        self.note.setText(f"{message} Se conservó el valor anterior.")
        name = getattr(self.project, self.key)[self.project.indice(self.key, source)].get("nombre", self.key.capitalize())
        box = QMessageBox(self)
        self.warning = box
        box.setIcon(QMessageBox.Warning)
        box.setWindowTitle("Valor no válido")
        box.setTextFormat(Qt.PlainText)
        box.setText(f"{name} · {COLUMNAS[self.fields[col]]}")
        box.setInformativeText(f"{message} Se conservó el valor anterior.")
        box.addButton("Aceptar", QMessageBox.AcceptRole)
        box.finished.connect(self.dismiss_warning)
        box.open()

    def dismiss_warning(self):
        box = self.warning
        self.warning = None
        box.deleteLater()
        self.table.setFocus()

    def hideEvent(self, event):
        if self.locked is not None:
            self.unlock()
        super().hideEvent(event)

    def start_edit(self, index):
        if index.isValid() and self.fields[index.column()] == "Figura":
            uid = index.data(Qt.UserRole)
            if self.locked is not None or self.warning is not None:
                return
            value = choose(self, self.project.figuras.get(uid))
            if assign(self.project.figuras, uid, value):
                self.set_project(self.project)
                self.record_changed.emit()
            return
        if self.multiline(index):
            self.edit_lines(index)
            return
        if index.isValid() and self.table.state() != QAbstractItemView.State.EditingState:
            self.table.edit(index)

    def multiline(self, index):
        return (index.isValid() and self.fields[index.column()] in ("operacion", "logica")
                and "\n" in (index.data() or ""))

    def edit_lines(self, index):
        from ..widgets.logic_editor import LogicEditor
        if self.locked is not None or self.warning is not None or self.editing_lines:
            return
        self.editing_lines = True
        dialog = LogicEditor(self, self.project, index.data(), self.key == "arribos")
        try:
            if dialog.exec():
                self.table.itemDelegate().setModelData(dialog, self.table.model(), index)
        finally:
            self.editing_lines = False
            dialog.deleteLater()

    def edit_flow(self, index):
        if index.isValid() and self.project is not None:
            uid = index.data(Qt.ItemDataRole.UserRole)
            self.open_flow(self.project.indice(self.key, uid))

    def open_flow(self, indice):
        from ..widgets.flow_editor import ArrivalDialog, ProcessDialog
        if self.project is None:
            return
        dialog = (ArrivalDialog if self.key == "arribos" else ProcessDialog)(self, self.project, indice)
        if dialog.exec():
            self.record_changed.emit()
        dialog.deleteLater()

    def set_project(self, project):
        self.project = project
        if self.add_button is not None:
            self.add_button.setEnabled(project is not None)
        if self.key in ("locaciones", "entidades","procesos","arribos"):
            self.unlock()

        rows = getattr(project, self.key) if project else []

        self.table.setSortingEnabled(False)
        self.table.clearContents()
        self.table.setRowCount(len(rows))

        for row_index, record in enumerate(rows):

            for col_index, field in enumerate(self.fields):

                item = QTableWidgetItem(record.get(field, ""))
                if field == "nombre" and record["id"] in project.transportadores:
                    from ..icons import make_icon
                    item.setIcon(make_icon("graph_belt"))
                    item.setToolTip("Transportador")
                if field == "Figura":
                    value = project.figuras.get(record["id"])
                    item.setText(FIGURES.get(value, "Elegir…"))
                    item.setIcon(artwork(value, project.graficos.get(record["id"], {})))
                    item.setFlags(item.flags() & ~Qt.ItemIsEditable)
                item.setTextAlignment(
                    Qt.AlignmentFlag.AlignLeft
                    | Qt.AlignmentFlag.AlignVCenter
                )

                item.setData(Qt.ItemDataRole.UserRole, record["id"])
                self.table.setItem(row_index, col_index, item)

        self.summary.setText(contar(len(rows), "registro", "registros"))

        self.table.resizeColumnsToContents()

        preferred_widths = {
            "nombre": 160,
            "entidad": 140,
            "locacion": 150,
            "capacidad": 100,
            "unidades": 100,
            "operacion": 230,
            "frecuencia": 150,
            "movimiento": 200,
            "logica": 180,
            "destino": 150,
            "estadisticas": 115,
            "reglas": 100,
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
        self.table.setSortingEnabled(self.key != "procesos")

        self.schedule_column_resize()

    def schedule_column_resize(self):

        if self._column_resize_pending:
            return

        self._column_resize_pending = True

        QTimer.singleShot(
            0,
            self.table,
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
        if (watched is self.table and event.type()==QEvent.KeyPress and event.key()==Qt.Key_Delete
                and self.project and self.key in ("locaciones","entidades","arribos","procesos")):
            from ..removal import remove_record
            index = self.table.currentIndex()
            if index.isValid() and not event.isAutoRepeat() and self.table.hasFocus():
                uid = index.data(Qt.UserRole)
                if uid and remove_record(self,self.project,self.key,uid):
                    self.unlock()
                    self.record_changed.emit()
            return True
        if self.locked is not None:
            if watched is self.table.viewport() and event.type() in (
                QEvent.MouseButtonPress, QEvent.MouseButtonDblClick, QEvent.MouseButtonRelease
            ):
                target = self.table.indexAt(event.position().toPoint())
                if not target.isValid() or target.data(Qt.UserRole) != self.locked:
                    if event.type() == QEvent.MouseButtonPress:
                        self.note.setText("Termina la fila con Enter o cancela la celda con Esc antes de cambiar de fila.")
                    return True
            if watched is self.table and event.type() == QEvent.KeyPress:
                if event.key() in (Qt.Key_Return, Qt.Key_Enter, Qt.Key_Escape):
                    self.unlock()
                    return True
                if event.key() in (Qt.Key_Up, Qt.Key_Down, Qt.Key_PageUp, Qt.Key_PageDown):
                    return True

        if (
            hasattr(self, "table")
            and watched is self.table.viewport()
            and event.type() == QEvent.Type.Resize
        ):

            self.schedule_column_resize()

        return super().eventFilter(watched, event)

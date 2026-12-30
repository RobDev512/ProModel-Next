"""Arreglos, subrutinas, macros y distribuciones de usuario: una tabla y una ficha para cada uno."""
import math

from PySide6.QtCore import QRectF, Qt, Signal
from PySide6.QtGui import QColor, QPainter, QShortcut
from PySide6.QtWidgets import (QAbstractItemView, QApplication, QDialog, QFormLayout, QHBoxLayout, QHeaderView, QLabel, QLineEdit,
                               QMessageBox, QPlainTextEdit, QPushButton, QTableWidget, QTableWidgetItem, QVBoxLayout, QWidget)

from ...models import logica
from ...models.simbolos import TIPOS, guardar, nombre_nuevo, usos
from ..widgets.controls import square_button
from ..widgets.gallery import Selector
from ..widgets.logic_editor import LogicEditor
from .resources import CellEditor
from .visual_controls import Switch

GOOD, BAD = "#0d9488", "#d97706"


def show_status(label, problem, good):
    label.setText(problem or good)
    label.setStyleSheet(f"color:{BAD if problem else GOOD};")


def number(value):
    return f"{value:.10g}"


class ItemDialog(QDialog):
    """Ficha con nombre, campos propios y revisión mientras se escribe."""
    KIND = ""
    TITLE = ""

    def __init__(self, parent, project, name=None):
        super().__init__(parent)
        self.project, self.original = project, name
        self.setWindowTitle(("Editar " if name else "Nuevo ")+self.TITLE)
        self.setMinimumWidth(470)
        layout = QVBoxLayout(self)
        layout.setSpacing(10)
        self.form = QFormLayout()
        self.form.setVerticalSpacing(8)
        layout.addLayout(self.form)
        self.name = QLineEdit(name or "")
        self.name.setMaxLength(64)
        self.form.addRow("Nombre", self.name)
        self.body = QVBoxLayout()
        layout.addLayout(self.body, 1)
        self.status = QLabel()
        self.status.setWordWrap(True)
        self.status.setTextFormat(Qt.PlainText)
        self.status.setMinimumHeight(2*self.status.fontMetrics().lineSpacing()+4)
        layout.addWidget(self.status)
        buttons = QHBoxLayout()
        buttons.addStretch()
        cancel = QPushButton("Cancelar")
        cancel.setAutoDefault(False)
        cancel.clicked.connect(self.reject)
        self.ok = QPushButton("Guardar" if name else "Crear")
        self.ok.setDefault(True)
        self.ok.clicked.connect(self.save)
        buttons.addWidget(cancel)
        buttons.addWidget(self.ok)
        layout.addLayout(buttons)
        self.build(getattr(project, self.KIND).get(name))
        self.name.textChanged.connect(self.check)
        self.check()
        self.name.setFocus()

    def build(self, data):
        raise NotImplementedError

    def value(self):
        raise NotImplementedError

    def problem(self):
        return check_item(self.project, self.KIND, self.original, self.name.text().strip(), self.value)

    def check(self, *_):
        problem = self.problem() if self.name.text().strip() else "Escribe un nombre sin espacios."
        show_status(self.status, problem, "" if problem else self.good())
        self.ok.setEnabled(not problem)

    def good(self):
        return "Listo para usarse."

    def save(self):
        try:
            guardar(self.project, self.KIND, self.original, self.name.text().strip(), self.value())
        except ValueError as error:
            show_status(self.status, str(error), "")
            return
        self.accept()


def check_item(project, kind, original, name, value):
    """Explica por qué no se puede guardar, o None."""
    try:
        if name != original:
            nombre_nuevo(name)
            if name in getattr(project, kind):
                return f"«{name}» ya existe."
        others = {k: v for k, v in getattr(project, kind).items() if k != original}
        logica.validar(project, **{kind: others | {name: value()}})
    except ValueError as error:
        return str(error)
    return None


class ArrayDialog(ItemDialog):
    KIND, TITLE = "arreglos", "arreglo"

    def build(self, data):
        self.kind = Selector()
        self.kind.addItems(TIPOS)
        self.kind.setCurrentText(data["tipo"] if data else "Real")
        self.kind.currentTextChanged.connect(self.check)
        self.form.addRow("Tipo", self.kind)
        self.size_ = QLineEdit(", ".join(map(str, data["dimensiones"])) if data else "5")
        self.size_.setToolTip("Número de casillas. Una tabla de 3 filas y 4 columnas se escribe 3, 4.")
        self.size_.textChanged.connect(self.check)
        self.form.addRow("Tamaño", self.size_)
        self.values = QPlainTextEdit(self.layout_values(data) if data else "0")
        self.values.setMinimumHeight(110)
        self.values.setToolTip("Un valor para todas las casillas, o uno por casilla en orden. Puedes pegarlos desde Excel.")
        self.values.textChanged.connect(self.check)
        self.body.addWidget(QLabel("Valores iniciales: uno para todas las casillas, o todos en orden"))
        self.body.addWidget(self.values, 1)
        self.name.setPlaceholderText("Por ejemplo Costo_mesa")

    @staticmethod
    def layout_values(data):
        values, width = [number(v) for v in data["inicial"]], data["dimensiones"][-1]
        if len(values) == 1 or len(data["dimensiones"]) == 1:
            return ", ".join(values)
        return "\n".join(", ".join(values[i:i+width]) for i in range(0, len(values), width))

    def value(self):
        return dict(tipo=self.kind.currentText(), dimensiones=logica.leer_dimensiones(self.size_.text()),
                    inicial=logica.leer_numeros(self.values.toPlainText()))

    def good(self):
        dims = self.value()["dimensiones"]
        name = self.name.text().strip()
        return f"{math.prod(dims)} casilla(s), de {name}[{', '.join('1' for _ in dims)}] a {name}[{', '.join(map(str, dims))}]."


class MacroDialog(ItemDialog):
    KIND, TITLE = "macros", "macro"

    def build(self, data):
        self.text = QPlainTextEdit(data or "")
        self.text.setMinimumHeight(120)
        self.text.setPlaceholderText("Por ejemplo N(5, 1) min, o varias instrucciones")
        self.text.textChanged.connect(self.check)
        self.body.addWidget(QLabel("Texto que se copia donde aparezca el nombre"))
        self.body.addWidget(self.text, 1)
        self.name.setPlaceholderText("Por ejemplo Tiempo_ciclo")

    def value(self):
        return self.text.toPlainText().strip()

    def problem(self):
        problem = super().problem()
        if problem or not self.value():
            return problem or "Escribe el texto de la macro."
        try:
            others = {k: v for k, v in self.project.macros.items() if k != self.original}
            logica.expandir_texto(others | {self.name.text().strip(): self.value()}, self.value())
        except ValueError as error:
            return str(error)
        return None


class Preview(QWidget):
    """Barras de una distribución discreta o tramos de una continua."""

    def __init__(self):
        super().__init__()
        self.data = None
        self.setFixedHeight(120)

    def load(self, data):
        self.data = data
        self.update()

    def paintEvent(self, event):
        if not self.data:
            return
        q = QPainter(self)
        q.setRenderHint(QPainter.Antialiasing)
        points = self.data["puntos"]
        shares = [p for p, _ in points]
        if self.data["acumulada"]:
            shares = [b-a for a, b in zip([0, *shares], shares)]
        width, height = self.width()-8, self.height()-36
        text = self.palette().text().color()
        if self.data["tipo"] == "Discreta":
            bars = [(i/len(points), 1/len(points), s, number(v), f"{s:g} %") for i, (s, (_, v)) in enumerate(zip(shares, points))]
        else:
            low, high = points[0][1], points[-1][1]
            # El área de cada tramo es su probabilidad.
            bars = [((a[1]-low)/(high-low), (b[1]-a[1])/(high-low), s/(b[1]-a[1]), f"{number(a[1])} a {number(b[1])}", f"{s:g} %")
                    for a, b, s in zip(points, points[1:], shares[1:])]
        peak = max(b[2] for b in bars) or 1
        for x, w, h, label, share in bars:
            x, w, h = 4+x*width, w*width, height*h/peak
            q.setPen(Qt.NoPen)
            q.setBrush(QColor("#3b82f6"))
            q.drawRoundedRect(QRectF(x+1, 18+height-h, max(1, w-2), h), 3, 3)
            q.setPen(text)
            if w > q.fontMetrics().horizontalAdvance(share):
                q.drawText(QRectF(x, 18+height-h-17, w, 16), Qt.AlignCenter, share)
            if w > q.fontMetrics().horizontalAdvance(label):
                q.drawText(QRectF(x, height+18, w, 17), Qt.AlignCenter, label)
        q.end()


class DistributionDialog(ItemDialog):
    KIND, TITLE = "distribuciones", "distribución"

    def __init__(self, parent, project, name=None):
        super().__init__(parent, project, name)
        self.setWindowTitle(("Editar " if name else "Nueva ")+self.TITLE)

    def build(self, data):
        self.kind = Selector()
        self.kind.addItems(logica.FORMAS)
        self.kind.setCurrentText(data["tipo"] if data else "Discreta")
        self.kind.setToolTip("Discreta: solo sale alguno de los valores. Continua: sale cualquier número entre un valor y el siguiente.")
        self.kind.currentTextChanged.connect(self.switch_kind)
        self.form.addRow("Tipo", self.kind)
        self.total = Switch("Los porcentajes ya están acumulados")
        self.total.setChecked(bool(data and data["acumulada"]))
        self.total.toggled.connect(self.check)
        self.form.addRow("", self.total)
        self.table = QTableWidget(0, 2)
        self.table.setHorizontalHeaderLabels(["Porcentaje", "Valor"])
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.table.verticalHeader().hide()
        self.table.verticalHeader().setDefaultSectionSize(34)
        self.table.setItemDelegate(CellEditor(self.table))
        self.table.setMinimumHeight(170)
        self.body.addWidget(self.table, 1)
        row = QHBoxLayout()
        for label, action in (("Añadir renglón", self.add_row), ("Quitar renglón", self.drop_row), ("Pegar de Excel", self.paste)):
            button = QPushButton(label)
            button.setAutoDefault(False)
            button.clicked.connect(action)
            row.addWidget(button)
        row.addStretch()
        self.body.addLayout(row)
        self.preview = Preview()
        self.body.addWidget(self.preview)
        self.fill(data["puntos"] if data else [[50, 1], [50, 2]])
        self.table.cellChanged.connect(self.check)
        self.name.setPlaceholderText("Por ejemplo Demanda")

    def fill(self, points):
        self.table.blockSignals(True)
        self.table.setRowCount(len(points))
        for i, point in enumerate(points):
            for j, value in enumerate(point):
                self.table.setItem(i, j, QTableWidgetItem(value if isinstance(value, str) else number(value)))
        self.table.blockSignals(False)

    def switch_kind(self, kind):
        # Una continua empieza en su valor mínimo, que no tiene porcentaje.
        first = self.table.item(0, 0)
        if kind == "Continua" and first and first.text().strip() not in ("0", "0.0") and self.original is None:
            self.fill([["0", "0"], *[[self.cell(i, 0), self.cell(i, 1)] for i in range(self.table.rowCount())]])
        self.check()

    def cell(self, i, j):
        item = self.table.item(i, j)
        return item.text().strip() if item else ""

    def add_row(self):
        self.table.setRowCount(self.table.rowCount()+1)
        self.table.setCurrentCell(self.table.rowCount()-1, 0)
        self.check()

    def drop_row(self):
        if self.table.rowCount():
            self.table.removeRow(self.table.currentRow() if self.table.currentRow() >= 0 else self.table.rowCount()-1)
            self.check()

    def paste(self):
        rows = [line.replace(";", "\t").split("\t")[:2] for line in QApplication.clipboard().text().splitlines() if line.strip()]
        if rows and all(len(r) == 2 for r in rows):
            self.fill([[c.strip().rstrip("%").strip() for c in r] for r in rows[:logica.MAX_PUNTOS]])
            self.check()
        else:
            show_status(self.status, "Copia en Excel dos columnas: porcentaje y valor.", "")

    def value(self):
        points = []
        for i in range(self.table.rowCount()):
            row = [self.cell(i, 0).rstrip("%").strip(), self.cell(i, 1)]
            if any(row):
                if not all(row):
                    raise ValueError(f"Completa el renglón {i+1}.")
                points.append([logica.leer_numeros(c)[0] for c in row])
        return dict(tipo=self.kind.currentText(), acumulada=self.total.isChecked(), puntos=points)

    def check(self, *_):
        super().check()
        self.preview.load(self.value() if self.ok.isEnabled() else None)

    def good(self):
        from ...motor.expresiones import tabla_usuario
        data = self.value()
        shares = [p/100 for p, _ in data["puntos"]]
        if data["acumulada"]:
            shares = [b-a for a, b in zip([0, *shares], shares)]
        values = [v for _, v in data["puntos"]]
        centers = values if data["tipo"] == "Discreta" else [0, *((a+b)/2 for a, b in zip(values, values[1:]))]
        tabla_usuario("", data)
        return f"Media {math.fsum(s*c for s, c in zip(shares, centers)):.6g}. Se usa como {self.name.text().strip()}()."


class SubroutineDialog(LogicEditor):
    """El editor de operaciones con nombre y parámetros."""

    def __init__(self, parent, project, name=None):
        self.original = name
        self.data = project.subrutinas.get(name) or dict(parametros=[], texto="")
        super().__init__(parent, project, self.data["texto"])
        self.setWindowTitle("Editar subrutina" if name else "Nueva subrutina")
        self.accept_button.setText("Guardar" if name else "Crear")
        self.name.setFocus()

    def header(self, layout):
        row = QHBoxLayout()
        self.name = QLineEdit(self.original or "")
        self.name.setMaxLength(64)
        self.name.setPlaceholderText("Nombre, por ejemplo Preparar")
        self.name.setAccessibleName("Nombre de la subrutina")
        self.params = QLineEdit(logica.escribir_parametros(self.data["parametros"]))
        self.params.setPlaceholderText("Parámetros, por ejemplo Tiempo, Entera Piezas")
        self.params.setAccessibleName("Parámetros")
        self.params.setToolTip("Nombres separados por comas. Son reales salvo que escribas Entera antes.")
        row.addWidget(self.name, 1)
        row.addWidget(self.params, 2)
        layout.addLayout(row)
        self.name.textChanged.connect(lambda: self.check())
        self.params.textChanged.connect(lambda: self.check())

    def hint(self):
        return "Instrucciones que se usan escribiendo su nombre. Con RETURN y un valor también sirve dentro de una expresión."

    def value(self):
        return dict(parametros=logica.leer_parametros(self.params.text()), texto=self.text())

    def problem(self):
        from ...motor.simulador import revisar_subrutina
        name = self.name.text().strip()
        if not name:
            return "Escribe un nombre sin espacios."
        found = check_item(self.project, "subrutinas", self.original, name, self.value)
        if found or not self.text():
            return found or "Escribe al menos una instrucción."
        copy = self.project
        if self.original and self.original != name:
            from copy import copy as clone
            copy = clone(self.project)
            copy.subrutinas = {k: v for k, v in self.project.subrutinas.items() if k != self.original}
        return revisar_subrutina(copy, name, self.value())

    def check(self):
        problem = self.problem()
        example = f"{self.name.text().strip()}({', '.join('…' for _ in self.data_params())})"
        show_status(self.status, problem, f"Sintaxis correcta. Se usa como {example}.")
        self.accept_button.setEnabled(not problem)

    def data_params(self):
        try:
            return self.value()["parametros"]
        except ValueError:
            return []

    def accept(self):
        try:
            guardar(self.project, "subrutinas", self.original, self.name.text().strip(), self.value())
        except ValueError as error:
            show_status(self.status, str(error), "")
            return
        super().accept()


def first_line(text):
    lines = text.splitlines()
    return (lines[0] if lines else "")+(" …" if len(lines) > 1 else "")


# Catálogo: ficha, columnas, texto de cada fila y explicación.
TABS = {
    "arreglos": (ArrayDialog, "arreglo", ("Tipo", "Tamaño", "Valores iniciales"),
                 lambda d: (d["tipo"], " × ".join(map(str, d["dimensiones"])), ", ".join(map(number, d["inicial"][:12]))+(" …" if len(d["inicial"]) > 12 else "")),
                 "Una lista o tabla de valores con un solo nombre. Se cita con corchetes y se cuenta desde 1: "
                 "<code>Costo[2] = 15</code>, <code>WAIT Tiempo[Tipo, 1] min</code>."),
    "subrutinas": (SubroutineDialog, "subrutina", ("Parámetros", "Instrucciones"),
                   lambda d: (logica.escribir_parametros(d["parametros"]) or "Ninguno", first_line(d["texto"])),
                   "Instrucciones que se repiten en varios procesos. Se escriben una vez y se llaman por su nombre: "
                   "<code>Preparar(5, Peso)</code>. Con <code>RETURN</code> devuelven un valor: <code>Total = Precio(Peso) * 2</code>."),
    "macros": (MacroDialog, "macro", ("Texto",), lambda d: (first_line(d),),
               "Un nombre corto para un texto que usas en varios lugares. Al cambiarlo aquí cambia en todos: "
               "si <code>Ciclo</code> es <code>N(5, 1) min</code>, puedes escribir <code>WAIT Ciclo</code>."),
    "distribuciones": (DistributionDialog, "distribución", ("Tipo", "Tabla"),
                       lambda d: (d["tipo"]+(" acumulada" if d["acumulada"] else ""), "; ".join(f"{p:g} % → {number(v)}" for p, v in d["puntos"][:8])+(" …" if len(d["puntos"]) > 8 else "")),
                       "Tus propios datos en porcentajes, cuando ninguna distribución conocida se parece. "
                       "Se usa con paréntesis: <code>Piezas = Demanda()</code>, <code>WAIT Reparacion() min</code>."),
}
FEMALE = ("subrutina", "macro", "distribución")


class LogicTab(QWidget):
    changed = Signal()

    def __init__(self, kind):
        super().__init__()
        self.kind = kind
        self.dialog, self.word, columns, self.describe, hint = TABS[kind]
        self.project, self.names = None, []
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(10)
        head = QHBoxLayout()
        note = QLabel(hint)
        note.setWordWrap(True)
        head.addWidget(note, 1)
        fem = self.word in FEMALE
        self.add_button = square_button(f"{'Nueva' if fem else 'Nuevo'} {self.word}", "catalog_add")
        self.edit_button = square_button(f"Editar {self.word}", "edit")
        self.remove_button = square_button(f"Eliminar {self.word}", "graph_delete")
        for button, action in ((self.add_button, self.add), (self.edit_button, self.edit), (self.remove_button, self.remove)):
            button.clicked.connect(action)
            head.addWidget(button, 0, Qt.AlignTop)
        layout.addLayout(head)
        self.table = QTableWidget(0, len(columns)+2)
        self.table.setHorizontalHeaderLabels(["Nombre", *columns, "Se usa en"])
        self.table.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self.table.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.table.setSelectionMode(QAbstractItemView.SingleSelection)
        self.table.setAlternatingRowColors(True)
        self.table.verticalHeader().hide()
        self.table.verticalHeader().setDefaultSectionSize(max(40, self.table.fontMetrics().height()+18))
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.table.doubleClicked.connect(self.edit)
        self.table.itemSelectionChanged.connect(self.sync)
        shortcut = QShortcut("Delete", self.table)
        shortcut.setContext(Qt.WidgetShortcut)
        shortcut.setAutoRepeat(False)
        shortcut.activated.connect(self.remove)
        layout.addWidget(self.table, 1)
        self.sync()

    def load(self, project):
        self.project = project
        catalog = getattr(project, self.kind) if project else {}
        kept = self.current()
        self.names = list(catalog)
        self.table.setRowCount(len(self.names))
        for i, (name, data) in enumerate(catalog.items()):
            for j, text in enumerate((name, *self.describe(data), "; ".join(usos(project, name)) or "Sin uso")):
                cell = QTableWidgetItem(text)
                cell.setToolTip(text)
                self.table.setItem(i, j, cell)
        if self.names:
            self.table.selectRow(self.names.index(kept) if kept in self.names else 0)
        self.sync()

    def current(self):
        row = self.table.currentRow()
        return self.names[row] if 0 <= row < len(self.names) else None

    def sync(self):
        on = self.current() is not None
        self.edit_button.setEnabled(on)
        self.remove_button.setEnabled(on)

    def open(self, name):
        dialog = self.dialog(self, self.project, name)
        before = set(self.names)
        if dialog.exec():
            self.changed.emit()
            new = [n for n in self.names if n not in before]
            if new:
                self.table.selectRow(self.names.index(new[0]))
        dialog.deleteLater()

    def add(self):
        if self.project is not None:
            self.open(None)

    def edit(self, *_):
        if self.current():
            self.open(self.current())

    def remove(self):
        from ..removal import confirm
        name = self.current()
        if name is None:
            return
        if usos(self.project, name) or confirm(self, f"«{name}»"):
            try:
                guardar(self.project, self.kind, name, None, None)
            except ValueError as error:
                QMessageBox.warning(self, "Variables y lógica", str(error))
                return
            self.changed.emit()

"""Variables y lógica: variables, atributos, arreglos, subrutinas, macros y distribuciones."""
from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QShortcut
from PySide6.QtWidgets import (QAbstractItemView, QHBoxLayout, QHeaderView, QLabel, QLineEdit, QMessageBox,
    QPushButton, QStackedWidget, QTableWidget, QTableWidgetItem, QVBoxLayout, QWidget)

from ...models.simbolos import TIPOS, actualizar, numero, usos
from ..widgets.gallery import Selector
from .logic_catalogs import TABS, LogicTab
from .resources import CellEditor

HELP = (
    "<b>En Operación:</b> <code>Total = Total + 1; WAIT Peso * 0.5 min</code> &nbsp;·&nbsp; "
    "<b>En Lógica del arribo:</b> <code>Peso = U(2, 5); INC Total</code><br>"
    "<b>Condiciones:</b> <code>IF Peso &gt; 4 THEN WAIT 5 min ELSE WAIT 2 min</code>, con <code>AND OR NOT</code> "
    "y bloques <code>BEGIN ... END</code><br>"
    "También puedes usar <code>INC x</code>, <code>DEC x, 2</code>, <code>+ - * / ^ MOD</code>, "
    "<code>ROUND TRUNC ABS SQRT MIN MAX</code>, <code>CLOCK()</code>, <code>CONTENTS(Locación)</code>, "
    "<code>CAP FREECAP UNITS FREEUNITS RESQTY GETCOST GROUPQTY</code> "
    "y las distribuciones.")


def shown(value):
    return f"{value:.10g}"


class Catalog(QWidget):
    changed = Signal()

    def __init__(self, kind, title, hint, example):
        super().__init__()
        self.kind, self.example = kind, example
        self.project, self.names = None, []
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(8)
        heading = QLabel(title)
        heading.setObjectName("symbolHeading")
        heading.setStyleSheet("QLabel#symbolHeading {font-size:16px;font-weight:600;}")
        layout.addWidget(heading)
        note = QLabel(hint)
        note.setWordWrap(True)
        layout.addWidget(note)
        row = QHBoxLayout()
        row.setSpacing(8)
        self.name = QLineEdit()
        self.name.setPlaceholderText(f"Nombre, por ejemplo {example}")
        self.type = self.selector("Real")
        self.type.setFixedWidth(120)
        self.initial = QLineEdit()
        self.initial.setPlaceholderText("Inicial: 0")
        self.initial.setMaxLength(24)
        self.initial.setFixedWidth(130)
        self.add_button = QPushButton("Añadir")
        self.remove_button = QPushButton("Eliminar")
        row.addWidget(self.name, 1)
        for control in (self.type, self.initial, self.add_button, self.remove_button):
            row.addWidget(control)
        layout.addLayout(row)
        self.table = QTableWidget(0, 4)
        self.table.setHorizontalHeaderLabels(["Nombre", "Tipo", "Valor inicial", "Se usa en"])
        self.table.setItemDelegate(CellEditor(self.table))
        self.table.verticalHeader().setDefaultSectionSize(max(40, self.table.fontMetrics().height()+18))
        self.table.verticalHeader().hide()
        self.table.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.table.setSelectionMode(QAbstractItemView.SingleSelection)
        self.table.setAlternatingRowColors(True)
        header = self.table.horizontalHeader()
        header.setSectionResizeMode(QHeaderView.Stretch)
        header.setSectionResizeMode(1, QHeaderView.Fixed)
        self.table.setColumnWidth(1, 130)
        layout.addWidget(self.table, 1)
        self.add_button.clicked.connect(self.add)
        self.name.returnPressed.connect(self.add)
        self.initial.returnPressed.connect(self.add)
        self.remove_button.clicked.connect(self.remove)
        shortcut = QShortcut("Delete", self.table)
        shortcut.setContext(Qt.WidgetShortcut)
        shortcut.setAutoRepeat(False)
        shortcut.activated.connect(self.remove)
        self.table.cellChanged.connect(self.edit)

    @staticmethod
    def selector(kind):
        box = Selector()
        box.addItems(TIPOS)
        box.setCurrentText(kind)
        return box

    def load(self, project):
        self.project = project
        catalog = getattr(project, self.kind) if project else {}
        self.names = list(catalog)
        self.table.blockSignals(True)
        self.table.setRowCount(len(self.names))
        for i, (name, data) in enumerate(catalog.items()):
            self.table.setItem(i, 0, QTableWidgetItem(name))
            self.table.setItem(i, 1, QTableWidgetItem())
            box = self.selector(data["tipo"])
            box.setAccessibleName(f"Tipo de {name}")
            box.currentTextChanged.connect(lambda kind, n=name: self.retype(n, kind))
            self.table.setCellWidget(i, 1, box)
            self.table.setItem(i, 2, QTableWidgetItem(shown(data["inicial"])))
            places = "; ".join(usos(project, name)) or "Sin uso"
            cell = QTableWidgetItem(places)
            cell.setFlags(cell.flags() & ~Qt.ItemIsEditable)
            cell.setToolTip(places)
            self.table.setItem(i, 3, cell)
        self.table.blockSignals(False)

    def apply(self, old, name, kind="Real", text="0"):
        try:
            actualizar(self.project, self.kind, old, name, kind, 0 if name is None else numero(text, kind))
        except ValueError as error:
            QMessageBox.warning(self, "Variables y lógica", str(error))
            self.load(self.project)
            return False
        self.changed.emit()
        if name in self.names:
            self.table.selectRow(self.names.index(name))
        return True

    def add(self):
        if self.apply(None, self.name.text().strip(), self.type.currentText(), self.initial.text()):
            self.name.clear()
            self.initial.clear()
            self.name.setFocus()

    def edit(self, row, column):
        if column in (0, 2):
            name = self.names[row]
            self.apply(name, self.table.item(row, 0).text().strip(),
                       getattr(self.project, self.kind)[name]["tipo"], self.table.item(row, 2).text())

    def retype(self, name, kind):
        value = getattr(self.project, self.kind)[name]["inicial"]
        # Al pasar a entera se conserva la parte entera, igual que al asignar.
        self.apply(name, name, kind, shown(int(value) if kind == "Entera" else value))

    def remove(self):
        from ..removal import confirm
        row = self.table.currentRow()
        if row < 0:
            return
        # Si está en uso, el aviso va directo, sin pedir antes una confirmación.
        if usos(self.project, self.names[row]) or confirm(self, f"«{self.names[row]}»"):
            self.apply(self.names[row], None)


class SymbolsPage(QWidget):
    changed = Signal()

    def __init__(self, title):
        super().__init__()
        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 24, 24, 24)
        layout.setSpacing(14)
        layout.addWidget(title)
        row = QHBoxLayout()
        row.setSpacing(8)
        self.buttons = []
        for i, label in enumerate(("Variables y atributos", "Arreglos", "Subrutinas", "Macros", "Distribuciones")):
            button = QPushButton(label)
            button.setCheckable(True)
            button.setStyleSheet("QPushButton:checked {background:#245695;color:white;}")
            button.clicked.connect(lambda _, i=i: self.switch(i))
            self.buttons.append(button)
            row.addWidget(button)
        row.addStretch()
        layout.addLayout(row)
        self.views = QStackedWidget()
        layout.addWidget(self.views, 1)
        first = QWidget()
        self.views.addWidget(first)
        layout = QVBoxLayout(first)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(14)
        self.help = QLabel(HELP)
        self.help.setWordWrap(True)
        self.help.setTextInteractionFlags(Qt.TextSelectableByMouse)
        layout.addWidget(self.help)
        self.variables = Catalog("variables", "Variables", "Un solo valor para todo el modelo. "
                                 "Resultados muestra su media en el tiempo, mínimo, máximo y valor final.", "Total_piezas")
        self.attributes = Catalog("atributos", "Atributos", "Un valor propio para cada pieza, "
                                  "que viaja con ella hasta que sale.", "Peso")
        for catalog in (self.variables, self.attributes):
            catalog.changed.connect(self.changed)
            layout.addWidget(catalog, 1)
        self.tabs = {kind: LogicTab(kind) for kind in TABS}
        for tab in self.tabs.values():
            tab.changed.connect(self.changed)
            self.views.addWidget(tab)
        self.switch(0)

    def switch(self, index):
        self.views.setCurrentIndex(index)
        for i, button in enumerate(self.buttons):
            button.setChecked(i == index)

    def set_project(self, project):
        self.setEnabled(project is not None)
        self.variables.load(project)
        self.attributes.load(project)
        for tab in self.tabs.values():
            tab.load(project)

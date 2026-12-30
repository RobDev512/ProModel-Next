"""Catálogo de recursos estáticos."""
import re
from dataclasses import replace
from PySide6.QtCore import Signal, Qt
from PySide6.QtWidgets import QStyledItemDelegate
from PySide6.QtWidgets import (QWidget, QLabel, QLineEdit, QPushButton, QVBoxLayout,
    QHBoxLayout, QTableWidget, QTableWidgetItem, QHeaderView, QMessageBox)
from ..widgets.controls import Stepper
from ...models import cintas, escenarios, moviles
from ...models.simbolos import textos


class CellEditor(QStyledItemDelegate):
    def createEditor(self, parent, option, index):
        editor = QLineEdit(parent)
        editor.setStyleSheet("QLineEdit{padding:0 6px;margin:0;border:2px solid #4285eb;border-radius:4px}")
        return editor

    def updateEditorGeometry(self, editor, option, index):
        editor.setGeometry(option.rect.adjusted(1,1,-1,-1))


def update_resource(project, old, name, units):
    refs = []
    if old:
        pattern = re.compile(r"((?:^|[;\n{]|(?<!\w)(?:then|else|begin|do)(?!\w))\s*(?:use|get|free)\s+(?:\d+\s+)?)"+re.escape(old)+r"(?=[\s;}]|$)", re.I)
        refs = [(row, key) for _, row, key in textos(project) if key != "logica" and pattern.search(row[key])]
    if name is None and (refs or moviles.citas(project, old)):
        raise ValueError("El recurso está asignado. Cambia primero la operación o el movimiento en Procesos.")
    values = dict(project.recursos)
    if old:
        del values[old]
    if name is not None:
        if name in values:
            raise ValueError("Ese nombre ya existe.")
        values[name] = units
    replace(project, recursos=values).validar_recursos()
    if old and name != old:
        if name is not None:
            moviles.renombrar(project, old, name)
            escenarios.renombrar(project, "recursos", old, name)
            escenarios.corregir_textos(project, lambda text: pattern.sub(lambda m: m[1]+name, text))
        project.moviles = {name if k == old else k: v for k, v in project.moviles.items() if k != old or name is not None}
        project.costos_recursos = {name if k == old else k: v for k, v in project.costos_recursos.items() if k != old or name is not None}
        available = project.disponibilidad["recursos"]
        project.disponibilidad["recursos"] = {name if k == old else k: v for k, v in available.items() if k != old or name is not None}
    for row, key in refs:
        row[key] = pattern.sub(lambda m: m[1]+name, row[key])
    if old and name is not None:
        values = {name if k == old else k: units if k == old else v
                  for k, v in project.recursos.items()}
    project.recursos = values
    escenarios.limpiar(project)


class Resources(QWidget):
    changed = Signal()

    def __init__(self):
        super().__init__()
        layout = QVBoxLayout(self)
        layout.setContentsMargins(24,24,24,24)
        title = QLabel("Recursos")
        title.setStyleSheet("font-size:24px;font-weight:700")
        layout.addWidget(title)
        hint = QLabel("En Operación usa USE Operario FOR 5 min o GET 2 Operario para conservar dos unidades hasta FREE 2 Operario. Separa instrucciones con punto y coma. Un recurso móvil va por la pieza y la lleva con MOVE WITH Montacargas THEN FREE.")
        hint.setWordWrap(True)
        layout.addWidget(hint)
        row = QHBoxLayout()
        self.name = QLineEdit()
        self.name.setPlaceholderText("Nombre del recurso")
        self.units = Stepper(1,9999,1,"",1,"Unidades")
        add = QPushButton("Añadir recurso")
        remove = QPushButton("Eliminar")
        for control in (self.name,QLabel("Unidades"),self.units,add,remove):
            row.addWidget(control)
        layout.addLayout(row)
        self.table = QTableWidget(0,5)
        self.table.setItemDelegate(CellEditor(self.table))
        self.table.verticalHeader().setDefaultSectionSize(max(38,self.table.fontMetrics().height()+16))
        self.table.setHorizontalHeaderLabels(["Nombre","Unidades","Movimiento","Costo por hora","Costo por uso"])
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.table.verticalHeader().hide()
        self.table.setAlternatingRowColors(True)
        self.table.setSelectionBehavior(QTableWidget.SelectRows)
        self.table.setSelectionMode(QTableWidget.SingleSelection)
        layout.addWidget(self.table, 1)
        layout.addWidget(QLabel("Doble clic o F2 para editar. Al renombrar se actualizan las operaciones y rutas vinculadas."))
        from .mobile import MobilePanel
        self.panel = MobilePanel()
        self.panel.changed.connect(self.changed)
        self.panel.failed.connect(self.panel_failed)
        layout.addWidget(self.panel)
        self.project = self.current = None
        self.table.currentCellChanged.connect(self.show_panel)
        add.clicked.connect(self.add)
        self.name.returnPressed.connect(self.add)
        remove.clicked.connect(self.remove)
        from PySide6.QtGui import QShortcut
        shortcut = QShortcut("Delete",self.table)
        shortcut.setContext(Qt.WidgetShortcut)
        shortcut.setAutoRepeat(False)
        shortcut.activated.connect(self.remove)
        self.table.cellChanged.connect(self.edit)

    def panel_failed(self, text):
        QMessageBox.warning(self, "Recursos", text)
        self.set_project(self.project)

    def show_panel(self, row, *_):
        self.current = self.names[row] if 0 <= row < len(self.names) else None
        self.panel.load(self.project, self.current)

    def set_project(self, project):
        if project is not self.project:
            self.current = None
        self.project = project
        self.setEnabled(project is not None)
        self.name.clear()
        self.units.setValue(1)
        self.table.blockSignals(True)
        self.names = list(project.recursos) if project else []
        self.table.setRowCount(len(self.names))
        for i, name in enumerate(self.names):
            self.table.setItem(i,0,QTableWidgetItem(name))
            self.table.setItem(i,1,QTableWidgetItem(str(project.recursos[name])))
            m = project.moviles.get(name)
            item = QTableWidgetItem(f"{m['red']} · base {m['base'] or 'sin elegir'}" if m else "Fijo")
            item.setFlags(item.flags() & ~Qt.ItemIsEditable)
            self.table.setItem(i,2,item)
            cost = project.costos_recursos.get(name, {})
            for j, key in ((3, "hora"), (4, "uso")):
                self.table.setItem(i,j,QTableWidgetItem(f"{cost[key]:.10g}" if cost.get(key) else ""))
        row = self.names.index(self.current) if self.current in self.names else 0 if self.names else -1
        if row >= 0:
            self.table.selectRow(row)
        self.table.blockSignals(False)
        self.show_panel(row)

    def apply(self, old, name, units):
        try:
            update_resource(self.project,old,name,units)
        except ValueError as exc:
            QMessageBox.warning(self,"Recursos",str(exc))
            if old:
                self.set_project(self.project)
            return
        self.current = name
        self.changed.emit()

    def add(self):
        self.units.commit_text()
        self.apply(None,self.name.text().strip(),self.units.value())

    def edit_cost(self, i):
        try:
            hour, use = (cintas.costo(self.table.item(i,j).text(), self.names[i]) for j in (3, 4))
        except ValueError as error:
            QMessageBox.warning(self,"Recursos",str(error))
            self.set_project(self.project)
            return
        cintas.guardar_costo(self.project, self.names[i], hour, use)
        self.changed.emit()

    def edit(self, i, col):
        if col in (3, 4):
            self.edit_cost(i)
            return
        raw = self.table.item(i,1).text().strip()
        self.apply(self.names[i],self.table.item(i,0).text().strip(),
                   int(raw) if re.fullmatch(r"[0-9]{1,4}",raw) else 0)

    def remove(self):
        i = self.table.currentRow()
        from ..removal import confirm
        if i >= 0 and confirm(self,f"el recurso «{self.names[i]}»"):
            self.apply(self.names[i],None,0)

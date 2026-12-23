"""Catálogo de recursos estáticos."""
import re
from dataclasses import replace
from PySide6.QtCore import Signal, Qt
from PySide6.QtWidgets import QStyledItemDelegate
from PySide6.QtWidgets import (QWidget, QLabel, QLineEdit, QPushButton, QVBoxLayout,
    QHBoxLayout, QTableWidget, QTableWidgetItem, QHeaderView, QMessageBox)
from ..widgets.controls import Stepper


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
        pattern = re.compile(r"((?:^|[;\n{]|(?<!\w)(?:then|else|begin)(?!\w))\s*(?:use|get|free)\s+(?:\d+\s+)?)"+re.escape(old)+r"(?=[\s;}]|$)", re.I)
        refs = [r for r in project.procesos if pattern.search(r["operacion"])]
    if name is None and refs:
        raise ValueError("El recurso está asignado. Cambia primero la operación en Procesos.")
    values = dict(project.recursos)
    if old:
        del values[old]
    if name is not None:
        if name in values:
            raise ValueError("Ese nombre ya existe.")
        values[name] = units
    replace(project, recursos=values).validar_recursos()
    for row in refs:
        row["operacion"] = pattern.sub(lambda m: m[1]+name, row["operacion"])
    if old and name is not None:
        values = {name if k == old else k: units if k == old else v
                  for k, v in project.recursos.items()}
    project.recursos = values


class Resources(QWidget):
    changed = Signal()

    def __init__(self):
        super().__init__()
        layout = QVBoxLayout(self)
        layout.setContentsMargins(24,24,24,24)
        title = QLabel("Recursos")
        title.setStyleSheet("font-size:24px;font-weight:700")
        layout.addWidget(title)
        hint = QLabel("En Operación usa USE Operario FOR 5 min o GET 2 Operario para conservar dos unidades hasta FREE 2 Operario. Separa instrucciones con punto y coma.")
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
        self.table = QTableWidget(0,2)
        self.table.setItemDelegate(CellEditor(self.table))
        self.table.verticalHeader().setDefaultSectionSize(max(38,self.table.fontMetrics().height()+16))
        self.table.setHorizontalHeaderLabels(["Nombre","Unidades"])
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.table.verticalHeader().hide()
        self.table.setAlternatingRowColors(True)
        layout.addWidget(self.table)
        layout.addWidget(QLabel("Doble clic o F2 para editar. Al renombrar se actualizan las operaciones vinculadas."))
        add.clicked.connect(self.add)
        self.name.returnPressed.connect(self.add)
        remove.clicked.connect(self.remove)
        from PySide6.QtGui import QShortcut
        shortcut = QShortcut("Delete",self.table)
        shortcut.setContext(Qt.WidgetShortcut)
        shortcut.setAutoRepeat(False)
        shortcut.activated.connect(self.remove)
        self.table.cellChanged.connect(self.edit)

    def set_project(self, project):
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
        self.table.blockSignals(False)

    def apply(self, old, name, units):
        try:
            update_resource(self.project,old,name,units)
        except ValueError as exc:
            QMessageBox.warning(self,"Recursos",str(exc))
            if old:
                self.set_project(self.project)
            return
        self.changed.emit()
        if name in self.names:
            self.table.selectRow(self.names.index(name))

    def add(self):
        self.units.commit_text()
        self.apply(None,self.name.text().strip(),self.units.value())

    def edit(self, i, col):
        raw = self.table.item(i,1).text().strip()
        self.apply(self.names[i],self.table.item(i,0).text().strip(),
                   int(raw) if re.fullmatch(r"[0-9]{1,4}",raw) else 0)

    def remove(self):
        i = self.table.currentRow()
        from ..removal import confirm
        if i >= 0 and confirm(self,f"el recurso «{self.names[i]}»"):
            self.apply(self.names[i],None,0)

"""Catálogo compartido de símbolos SVG."""
from pathlib import Path
from unicodedata import normalize

from PySide6.QtCore import QSize, Qt
from PySide6.QtGui import QIcon
from PySide6.QtWidgets import (
    QComboBox, QDialog, QHBoxLayout, QLabel, QLineEdit, QListWidget,
    QListWidgetItem, QPushButton, QVBoxLayout,
)

ROOT = Path(__file__).resolve().parents[1] / "figures"
GROUPS = {
    "Producción": {"press": "Prensa hidráulica", "oven": "Horno industrial",
                   "robot": "Brazo robótico", "inspection": "Inspección"},
    "Logística": {"rack": "Estantería", "belt": "Transportador",
                  "truck": "Camión", "load": "Carga en tarima"},
    "Embalaje": {"box": "Caja", "pallet": "Tarima", "drum": "Tambor",
                 "container": "Contenedor"},
    "Componentes": {"gear": "Engrane", "bearing": "Rodamiento",
                    "chip": "Microchip", "battery": "Batería"},
}
FIGURES = {key: name for group in GROUPS.values() for key, name in group.items()}


def symbol(key):
    return QIcon(str(ROOT / f"{key}.svg")) if key in FIGURES else QIcon()


def fold(text):
    return normalize("NFKD", text.casefold()).encode("ascii", "ignore").decode().strip()


class Gallery(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Biblioteca gráfica")
        self.resize(728, 570)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(18, 16, 18, 16)
        layout.setSpacing(10)
        self.target = QComboBox()
        self.target.setMinimumContentsLength(16)
        self.target.setSizeAdjustPolicy(QComboBox.AdjustToMinimumContentsLengthWithIcon)
        self.target.setAccessibleName("Asignar a")
        layout.addWidget(QLabel("Asignar figura a"))
        layout.addWidget(self.target)
        filters = QHBoxLayout()
        self.search = QLineEdit()
        self.search.setPlaceholderText("Buscar figura…")
        self.search.setClearButtonEnabled(True)
        self.category = QComboBox()
        self.category.addItems(["Todas las categorías", *GROUPS])
        filters.addWidget(self.search, 1)
        filters.addWidget(self.category)
        layout.addLayout(filters)
        self.grid = QListWidget()
        self.grid.setObjectName("figureGrid")
        self.grid.setViewMode(QListWidget.IconMode)
        self.grid.setMovement(QListWidget.Static)
        self.grid.setResizeMode(QListWidget.Adjust)
        self.grid.setIconSize(QSize(78, 78))
        self.grid.setGridSize(QSize(164, 112))
        self.grid.setWrapping(True)
        layout.addWidget(self.grid, 1)
        self.info = QLabel()
        self.info.setTextFormat(Qt.PlainText)
        layout.addWidget(self.info)
        actions = QHBoxLayout()
        self.remove = QPushButton("Quitar figura")
        self.apply = QPushButton("Aplicar")
        cancel = QPushButton("Cancelar")
        actions.addWidget(self.remove)
        actions.addStretch()
        actions.addWidget(self.apply)
        actions.addWidget(cancel)
        layout.addLayout(actions)
        for button in (self.remove, self.apply, cancel):
            button.setAutoDefault(False)
        cancel.clicked.connect(self.reject)
        self.apply.clicked.connect(self.accept)
        self.remove.clicked.connect(self.clear_choice)
        self.target.currentIndexChanged.connect(self.refresh)
        self.search.textChanged.connect(self.refresh)
        self.category.currentIndexChanged.connect(self.refresh)
        self.grid.currentItemChanged.connect(self.update_action)

    def prepare(self, project):
        self.saved = project.figuras.copy()
        self.target.clear()
        for label, rows in (("Locación", project.locaciones), ("Entidad", project.entidades)):
            for row in rows:
                self.target.addItem(f"{label} · {row['nombre']}", row["id"])
        self.target.setCurrentIndex(-1)
        self.target.setPlaceholderText("Selecciona una locación o entidad")
        self.search.clear()
        self.category.setCurrentIndex(0)
        self.refresh()

    def refresh(self):
        self.grid.clear()
        current = self.saved.get(self.target.currentData())
        group = GROUPS.get(self.category.currentText(), FIGURES)
        for key, name in group.items():
            if fold(self.search.text()) in fold(name):
                item = QListWidgetItem(symbol(key), name)
                item.setData(Qt.UserRole, key)
                self.grid.addItem(item)
                if key == current:
                    self.grid.setCurrentItem(item)
        count = self.grid.count()
        status = f"{count} figuras" if count else "Sin coincidencias"
        if self.target.currentData():
            status += "   ·   Figura actual: " + (FIGURES.get(current, "Desconocida") if current else "Ninguna")
        elif not self.target.count():
            status += "   ·   Crea una locación o entidad para asignarle una figura."
        self.info.setText(status)
        self.remove.setEnabled(bool(current))
        self.update_action()

    def update_action(self):
        item = self.grid.currentItem()
        uid = self.target.currentData()
        self.apply.setEnabled(bool(uid and item and item.data(Qt.UserRole) != self.saved.get(uid)))

    def clear_choice(self):
        self.grid.setCurrentItem(None)
        self.accept()

    def commit(self, project):
        uid = self.target.currentData()
        item = self.grid.currentItem()
        if not uid:
            return False
        if item is None:
            return project.figuras.pop(uid, None) is not None
        key = item.data(Qt.UserRole)
        if project.figuras.get(uid) == key:
            return False
        project.figuras[uid] = key
        return True

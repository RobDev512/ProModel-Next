"""Catálogo compartido de símbolos SVG."""
from pathlib import Path
from unicodedata import normalize

from PySide6.QtCore import QSize, Qt
from PySide6.QtGui import QIcon, QDrag, QColor, QPen
from PySide6.QtCore import QMimeData, QPoint
from PySide6.QtWidgets import QListView, QStyledItemDelegate, QStyle, QComboBox, QListWidget

MIME = "application/x-pmnext-figure"


class Options(QStyledItemDelegate):
    def sizeHint(self, option, index):
        return super().sizeHint(option, index).expandedTo(QSize(150, 34))

    def paint(self, painter, option, index):
        chosen = index.row() == self.parent().currentIndex()
        hover = option.state & (QStyle.State_MouseOver | QStyle.State_Selected)
        painter.save()
        painter.setPen(Qt.NoPen)
        painter.setBrush(QColor("#2563eb" if chosen else "#0e7490") if chosen or hover else Qt.NoBrush)
        painter.drawRoundedRect(option.rect.adjusted(2, 1, -2, -1), 5, 5)
        painter.setPen(QColor("white") if chosen or hover else self.parent().palette().text().color())
        rect = option.rect.adjusted(10, 0, -8, 0)
        text = ("✓  " if chosen else "    ") + index.data()
        painter.drawText(rect, Qt.AlignVCenter | Qt.AlignLeft, option.fontMetrics.elidedText(text, Qt.ElideRight, rect.width()))
        painter.restore()


class Selector(QComboBox):
    def __init__(self):
        super().__init__()
        self.setObjectName("selector")
        self.setView(QListView())
        self.view().setMouseTracking(True)
        self.setItemDelegate(Options(self))

    def paintEvent(self, event):
        super().paintEvent(event)
        from PySide6.QtGui import QPainter
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)
        painter.setPen(QPen(QColor("#549bdf"), 2))
        x, y = self.width()-17, self.height()//2
        painter.drawPolyline([QPoint(x-5,y-2), QPoint(x,y+3), QPoint(x+5,y-2)])
        painter.end()


class Symbols(QListWidget):
    def startDrag(self, actions):
        item = self.currentItem()
        if item:
            drag = QDrag(self)
            data = QMimeData()
            data.setData(MIME, item.data(Qt.UserRole).encode())
            drag.setMimeData(data)
            drag.setPixmap(item.icon().pixmap(64, 64))
            drag.exec(Qt.CopyAction)

from PySide6.QtWidgets import (
    QComboBox, QDialog, QHBoxLayout, QLabel, QLineEdit, QListWidget,
    QListWidgetItem, QPushButton, QVBoxLayout,
)

ROOT = Path(__file__).resolve().parents[1] / "figures"
GROUPS = {
    "Planta": {"forklift": "Montacargas", "worker": "Operario", "silo": "Silo",
               "tank": "Depósito", "station": "Banco de trabajo", "cart": "Carrito",
               "bottle": "Botella", "cone": "Cono vial"},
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
        self.target = Selector()
        self.target.setMinimumContentsLength(16)
        self.target.setSizeAdjustPolicy(QComboBox.AdjustToMinimumContentsLengthWithIcon)
        self.target.setAccessibleName("Asignar a")
        self.heading = QLabel("Elige un destino o arrastra una figura al bloque o tarjeta del lienzo")
        self.heading.setWordWrap(True)
        layout.addWidget(self.heading)
        layout.addWidget(self.target)
        filters = QHBoxLayout()
        self.search = QLineEdit()
        self.search.setPlaceholderText("Buscar figura…")
        self.search.setClearButtonEnabled(True)
        self.category = Selector()
        self.category.addItems(["Todas las categorías", *GROUPS])
        filters.addWidget(self.search, 1)
        filters.addWidget(self.category)
        layout.addLayout(filters)
        self.grid = Symbols()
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
        self.grid.setDragDropMode(QListWidget.DragOnly)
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


def choose(parent, current):
    dialog = Gallery(parent)
    dialog.saved = {"fixed": current}
    dialog.heading.setText("Elige una figura")
    dialog.target.hide()
    dialog.target.addItem("Elemento", "fixed")
    dialog.grid.setDragEnabled(False)
    dialog.refresh()
    result = current
    if dialog.exec():
        item = dialog.grid.currentItem()
        result = item.data(Qt.UserRole) if item else None
    dialog.deleteLater()
    return result


def assign(mapping, uid, value):
    if mapping.get(uid) == value:
        return False
    if value:
        mapping[uid] = value
    else:
        mapping.pop(uid, None)
    return True

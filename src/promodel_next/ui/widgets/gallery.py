"""Catálogo compartido de símbolos SVG."""
from pathlib import Path
from unicodedata import normalize

from PySide6.QtCore import QSize, Qt, QEvent
from PySide6.QtWidgets import QApplication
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
        self.popup = QListWidget(self)
        self.popup.setWindowFlags(Qt.Popup | Qt.FramelessWindowHint | Qt.NoDropShadowWindowHint)
        self.popup.setObjectName("categoryPopup")
        self.popup.setItemDelegate(Options(self))
        self.popup.setMouseTracking(True)
        self.popup.itemClicked.connect(self.select_option)
        self.popup.itemActivated.connect(self.select_option)
        self.setView(QListView())
        self.view().setMouseTracking(True)
        self.setItemDelegate(Options(self))

    def select_option(self,item):
        row = self.popup.row(item)
        self.hidePopup()
        if row >= 0:
            self.setCurrentIndex(row)

    def hidePopup(self):
        QApplication.instance().removeEventFilter(self)
        self.popup.hide()
        super().hidePopup()

    def hideEvent(self,event):
        if self.popup.isVisible():
            self.hidePopup()
        super().hideEvent(event)

    def eventFilter(self,obj,event):
        kind = event.type()
        if obj is self.popup and kind == QEvent.Hide:
            QApplication.instance().removeEventFilter(self)
        elif self.popup.isVisible():
            if kind == QEvent.ApplicationDeactivate:
                self.hidePopup()
            elif kind in (QEvent.KeyPress,QEvent.ShortcutOverride) and event.key()==Qt.Key_Escape:
                event.accept()
                if kind == QEvent.KeyPress:
                    self.hidePopup()
                return True
            elif kind == QEvent.KeyPress and event.key() in (Qt.Key_Enter,Qt.Key_Return):
                self.select_option(self.popup.currentItem())
                return True
            elif kind in (QEvent.MouseButtonPress,QEvent.MouseButtonDblClick):
                pos = event.globalPosition().toPoint()
                if not self.popup.frameGeometry().contains(pos):
                    self.hidePopup()
                    return True
        return super().eventFilter(obj,event)

    def showPopup(self):
        from PySide6.QtGui import QPainterPath, QRegion
        pop = self.popup
        pop.clear()
        pop.addItems([self.itemText(i) for i in range(self.count())])
        pop.setCurrentRow(self.currentIndex())
        # En una celda angosta la lista se ensancha; sin barra horizontal que tape opciones.
        pop.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        pop.ensurePolished()
        width = max(self.width(), pop.sizeHintForColumn(0)+28)
        point = self.mapToGlobal(QPoint(0, self.height()+3))
        area = self.screen().availableGeometry()
        space = area.bottom()-point.y()
        visible = min(self.count(),10)
        wanted = max(34*visible, sum(pop.sizeHintForRow(i) for i in range(visible)))+12
        above = point.y()-self.height()-area.top()-6
        if space < wanted and above > space:
            height = min(wanted,above)
            point.setY(point.y()-self.height()-6-height)
        else:
            height = min(wanted,max(46,space))
        pop.setGeometry(min(point.x(), area.right()-width), point.y(), width, height)
        path = QPainterPath()
        path.addRoundedRect(0, 0, width, height, 9, 9)
        pop.setMask(QRegion(path.toFillPolygon().toPolygon()))
        QApplication.instance().installEventFilter(self)
        pop.show()
        pop.scrollToItem(pop.currentItem())
        pop.setFocus()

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
    "Planta": {
        "forklift": "Montacargas", "worker": "Operario", "supervisor": "Supervisor",
        "station": "Banco de trabajo", "silo": "Silo", "tank": "Depósito", "cart": "Carrito",
        "toolbox": "Caja de herramientas", "generator": "Generador", "pump": "Bomba", "valve": "Válvula",
        "fan": "Ventilador", "panel": "Tablero eléctrico", "extinguisher": "Extintor", "cone": "Cono vial",
        "trash": "Contenedor de basura",
    },
    "Producción": {
        "press": "Prensa hidráulica", "oven": "Horno industrial", "robot": "Brazo robótico",
        "inspection": "Inspección", "cnc": "Centro CNC", "lathe": "Torno", "mill": "Fresadora",
        "drill": "Taladro de columna", "saw": "Sierra circular", "grinder": "Esmeril",
        "laser": "Cortadora láser", "welder": "Soldadora", "injection": "Inyectora de plástico",
        "mixer": "Mezcladora", "foundry": "Crisol de fundición", "paint": "Cabina de pintura",
        "printer3d": "Impresora 3D", "compressor": "Compresor",
    },
    "Logística": {
        "rack": "Estantería", "belt": "Transportador", "rollers": "Banda con rodillos",
        "load": "Carga en tarima", "crane": "Grúa pórtico", "scale": "Báscula", "dock": "Puerta de andén",
        "agv": "Vehículo guiado", "pallet_jack": "Transpaleta", "lift": "Mesa elevadora",
        "barcode": "Lector de código",
    },
    "Transporte": {
        "truck": "Camión", "trailer": "Tráiler", "van": "Camioneta de reparto", "car": "Automóvil",
        "bus": "Autobús", "ambulance": "Ambulancia", "train": "Tren", "ship": "Barco de carga",
        "plane": "Avión", "drone": "Dron de reparto",
    },
    "Embalaje": {
        "box": "Caja", "pallet": "Tarima", "drum": "Tambor", "container": "Contenedor", "bottle": "Botella",
        "can": "Lata", "bag": "Costal", "crate": "Huacal", "wrap": "Rollo de película",
    },
    "Componentes": {
        "gear": "Engrane", "bearing": "Rodamiento", "chip": "Microchip", "battery": "Batería",
        "bolt": "Tornillo", "nut": "Tuerca", "spring": "Resorte", "motor": "Motor eléctrico",
        "wheel": "Rueda", "pipe": "Tubos", "coil": "Rollo de lámina", "bulb": "Foco",
    },
    "Edificios": {
        "factory": "Fábrica", "warehouse": "Almacén", "office": "Oficinas", "computer": "Computadora",
        "printer": "Impresora",
    },
    "Servicios": {
        "customer": "Cliente", "nurse": "Personal de salud", "cook": "Cocinero", "waiter": "Mesero",
        "counter": "Mostrador", "register": "Caja registradora", "atm": "Cajero automático",
        "waiting": "Sala de espera", "bed": "Cama de hospital", "wheelchair": "Silla de ruedas",
        "stove": "Estufa", "fridge": "Refrigerador", "table": "Mesa y sillas",
        "shopping": "Carrito de compras", "fuel": "Bomba de gasolina",
    },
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
        self.fixed = False
        self.current = None
        self.heading = QLabel("Arrastra una figura a una locación o a una tarjeta de entidad.")
        self.heading.setWordWrap(True)
        layout.addWidget(self.heading)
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
        self.cancel = cancel = QPushButton("Cerrar")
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
        self.search.textChanged.connect(self.refresh)
        self.category.currentIndexChanged.connect(self.refresh)
        self.grid.currentItemChanged.connect(self.update_action)

    def prepare(self, project=None, *, fixed=False, current=None):
        self.fixed = fixed
        self.current = current
        self.grid.setDragEnabled(not fixed)
        self.remove.setVisible(fixed)
        self.apply.setVisible(fixed)
        self.cancel.setText("Cancelar" if fixed else "Cerrar")
        if fixed:
            self.heading.setText("Elige una figura")
        self.search.clear()
        self.category.setCurrentIndex(0)
        self.refresh()

    def refresh(self):
        self.grid.clear()
        current = self.current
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
        if self.fixed:
            status += "   ·   Figura actual: " + (FIGURES.get(current, "Desconocida") if current else "Ninguna")
        self.info.setText(status)
        self.remove.setEnabled(bool(current))
        self.update_action()

    def update_action(self):
        item = self.grid.currentItem()
        self.apply.setEnabled(bool(self.fixed and item and item.data(Qt.UserRole) != self.current))

    def clear_choice(self):
        self.grid.setCurrentItem(None)
        self.accept()


def choose(parent, current):
    dialog = Gallery(parent)
    dialog.prepare(fixed=True, current=current)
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

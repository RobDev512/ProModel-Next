"""Barra lateral: el nombre de la app, el botón que la contrae y las secciones."""
from PySide6.QtCore import Qt, QSize, Signal
from PySide6.QtGui import QIcon
from PySide6.QtWidgets import QGridLayout, QLabel, QStyle, QStyledItemDelegate, QStyleOptionViewItem, QVBoxLayout, QWidget

from ... import APP_NAME, APP_VERSION
from .controls import square_button
from .window_effects import SmoothNavigationList

ANCHA, ANGOSTA = 235, 64


class SectionDelegate(QStyledItemDelegate):
    """Con la barra contraída dibuja solo el icono, centrado."""

    def __init__(self, sidebar):
        super().__init__(sidebar)
        self.sidebar = sidebar

    def sizeHint(self, option, index):
        size = super().sizeHint(option, index)
        # El ancho del texto oculto dejaría el icono fuera del centro.
        return QSize(1, size.height()) if self.sidebar.collapsed else size

    def paint(self, painter, option, index):
        if not self.sidebar.collapsed:
            super().paint(painter, option, index)
            return
        full = QStyleOptionViewItem(option)
        self.initStyleOption(full, index)
        # Sin quitar también el icono, Qt intenta teñir el de la sección elegida en un espacio de tamaño cero.
        icon, full.icon, full.text = QIcon(full.icon), QIcon(), ""
        full.features &= ~QStyleOptionViewItem.ViewItemFeature.HasDecoration
        style = option.widget.style()
        style.drawControl(QStyle.ControlElement.CE_ItemViewItem, full, painter, option.widget)
        area = QStyle.alignedRect(option.direction, Qt.AlignmentFlag.AlignCenter, option.widget.iconSize(), option.rect)
        enabled = option.state & QStyle.StateFlag.State_Enabled
        icon.paint(painter, area, Qt.AlignmentFlag.AlignCenter, icon.Mode.Normal if enabled else icon.Mode.Disabled)


class Sidebar(QWidget):
    toggled = Signal(bool)

    def __init__(self):
        super().__init__()
        self.setObjectName("sidebar")
        self.collapsed = False
        self.brand = QLabel(APP_NAME)
        self.brand.setObjectName("brand")
        font = self.brand.font()
        font.setPointSize(17)
        font.setBold(True)
        self.brand.setFont(font)
        self.version = QLabel(APP_VERSION)
        self.version.setObjectName("versionLabel")
        self.button = square_button("Contraer la barra lateral (Ctrl+B)", "sidebar")
        self.button.clicked.connect(lambda: self.set_collapsed(not self.collapsed))
        self.head = QGridLayout()
        self.head.setContentsMargins(0, 0, 0, 0)
        self.head.setVerticalSpacing(2)
        self.head.addWidget(self.brand, 0, 0)
        self.head.addWidget(self.version, 1, 0)
        self.head.addWidget(self.button, 0, 1, 2, 1, Qt.AlignmentFlag.AlignVCenter)
        self.head.setColumnStretch(0, 1)
        self.navigation = SmoothNavigationList()
        self.navigation.setObjectName("navigation")
        self.navigation.setIconSize(QSize(20, 20))
        self.navigation.setSpacing(2)
        self.navigation.setItemDelegate(SectionDelegate(self))
        self.box = QVBoxLayout(self)
        self.box.addLayout(self.head)
        self.box.addSpacing(12)
        self.box.addWidget(self.navigation, 1)
        self.apply()

    def set_collapsed(self, on):
        if on != self.collapsed:
            self.collapsed = on
            self.apply()
            self.toggled.emit(on)

    def apply(self):
        on = self.collapsed
        self.setFixedWidth(ANGOSTA if on else ANCHA)
        self.box.setContentsMargins(*((8, 18, 7, 12) if on else (12, 18, 12, 12)))
        self.head.setAlignment(self.button, Qt.AlignmentFlag.AlignCenter if on else Qt.AlignmentFlag.AlignVCenter)
        self.head.setColumnStretch(0, int(not on))
        self.brand.setVisible(not on)
        self.version.setVisible(not on)
        text = ("Expandir" if on else "Contraer")+" la barra lateral (Ctrl+B)"
        self.button.setToolTip(text)
        self.button.setAccessibleName(text)
        # Contraída, la barra de desplazamiento taparía los iconos; la rueda y las flechas siguen funcionando.
        policy = Qt.ScrollBarPolicy
        self.navigation.setVerticalScrollBarPolicy(policy.ScrollBarAlwaysOff if on else policy.ScrollBarAsNeeded)
        self.navigation.setHorizontalScrollBarPolicy(policy.ScrollBarAlwaysOff)
        self.refresh_tips()
        self.navigation.doItemsLayout()
        self.navigation.viewport().update()

    def refresh_tips(self):
        """Contraída, cada icono dice su sección. Sin modelo, además explica por qué no se puede usar."""
        for row in range(self.navigation.count()):
            item = self.navigation.item(row)
            lines = [item.text()] if self.collapsed else []
            if not item.flags() & Qt.ItemFlag.ItemIsEnabled:
                lines.append("Abre o crea un modelo para usar esta sección.")
            item.setToolTip("\n".join(lines))

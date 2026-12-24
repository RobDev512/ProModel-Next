PALETTES = {
    "dark": {
        "background": "#0F172A",
        "sidebar": "#162033",
        "surface": "#1E293B",
        "surface_alt": "#172235",
        "border": "#334155",
        "text": "#E2E8F0",
        "muted": "#94A3B8",
        "accent": "#60A5FA",
        "selection": "#25456D",
        "selected_text": "#F8FAFC",
        "hover": "#26364D",
        "disabled": "#64748B",
        "warning": "#FBBF24",
    },

    "light": {
        "background": "#F8FAFC",
        "sidebar": "#EAF0F7",
        "surface": "#FFFFFF",
        "surface_alt": "#F1F5F9",
        "border": "#CBD5E1",
        "text": "#1E293B",
        "muted": "#64748B",
        "accent": "#2563EB",
        "selection": "#DBEAFE",
        "selected_text": "#1E40AF",
        "hover": "#E2E8F0",
        "disabled": "#94A3B8",
        "warning": "#B45309",
    },
}


STYLE = """
QWidget {
    color: @text@;
    font-family: "Segoe UI";
    font-size: 13px;
}

QMainWindow,
QDialog,
QMessageBox,
QStackedWidget,
QWidget#workspace {
    background-color: @background@;
}

QWidget#sidebar {
    background-color: @sidebar@;
    border-right: 1px solid @border@;
}

QLabel {
    background: transparent;
}

QLabel#brand {
    font-size: 22px;
    font-weight: 700;
    color: @accent@;
}

QLabel#versionLabel {
    font-size: 11px;
    color: @muted@;
}

QLabel#pageTitle {
    font-size: 26px;
    font-weight: 700;
    color: @text@;
}

QLabel#metricLabel {
    color: @muted@;
    font-size: 13px;
    font-weight: 600;
}

QLabel#metricValue {
    color: @accent@;
    font-size: 32px;
    font-weight: 700;
}

QLabel#pageDescription,
QLabel#tableSummary {
    color: @muted@;
    font-size: 13px;
}

QLabel#importWarning {
    color: @warning@;
    font-weight: 600;
    padding: 10px;
    border: 1px solid @border@;
    border-radius: 8px;
}

QFrame#metricCard {
    background-color: @surface@;
    border: 1px solid @border@;
    border-radius: 10px;
}

QMenuBar {
    background-color: @sidebar@;
    padding: 3px;
    border-bottom: 1px solid @border@;
}

QMenuBar::item {
    background: transparent;
    padding: 6px 11px;
    border-radius: 5px;
}

QMenuBar::item:selected {
    background: @hover@;
}

QMenu {
    background: @surface@;
    border: 1px solid @border@;
    padding: 5px;
}

QMenu::item {
    padding: 8px 28px 8px 12px;
    border-radius: 4px;
}

QMenu::item:selected {
    background: @selection@;
    color: @selected_text@;
}

QMenu::item:disabled {
    color: @disabled@;
}

QMenu::separator {
    height: 1px;
    background: @border@;
    margin: 5px;
}

QToolBar {
    background: @sidebar@;
    border: none;
    border-bottom: 1px solid @border@;
    spacing: 5px;
    padding: 7px;
}

QToolBar::separator {
    width: 1px;
    background: @border@;
    margin: 4px;
}

QToolButton {
    background: transparent;
    border: 1px solid transparent;
    border-radius: 6px;
    padding: 8px;
}

QToolBar#mainTools {
    padding: 5px 8px;
}

QToolBar#mainTools QToolButton {
    padding: 0px;
    min-width: 34px;
    max-width: 34px;
    min-height: 34px;
    max-height: 34px;
    background: @surface@;
    border: 1px solid @border@;
    border-radius: 7px;
}

QToolBar#mainTools QToolButton:hover {
    background: @hover@;
    border-color: @accent@;
}

QToolBar#mainTools QToolButton:disabled {
    background: transparent;
}

QListWidget#cycleList {
    background: @surface@;
    border: 1px solid @border@;
    border-radius: 8px;
    padding: 4px;
    outline: none;
}

QListWidget#cycleList::item {
    padding: 7px 8px;
    border-radius: 6px;
}

QListWidget#cycleList::item:selected {
    background: @selection@;
    color: @selected_text@;
}

QToolButton:hover {
    background: @hover@;
    border-color: @border@;
}

QToolButton:pressed {
    background: @selection@;
}

QToolButton:disabled {
    color: @disabled@;
    background: transparent;
    border-color: transparent;
}

QListWidget#navigation {
    background-color: transparent;
    border: none;
    outline: none;
}

QListWidget#navigation::item {
    border: 1px solid transparent;
    border-radius: 7px;
    padding: 6px 10px;
    min-height: 22px;
    margin: 0;
}

QListWidget#navigation::item:hover {
    background: @hover@;
}

QListWidget#navigation::item:disabled {
    color: @disabled@;
    background: transparent;
}

QListWidget#navigation::item:selected {
    background: @selection@;
    border-color: @border@;
    color: @selected_text@;
}

QPushButton {
    background-color: @surface@;
    border: 1px solid @border@;
    border-radius: 7px;
    padding: 9px 16px;
}

QPushButton:hover {
    background-color: @hover@;
    border-color: @accent@;
}

QPushButton:pressed {
    background-color: @selection@;
}

QPushButton:disabled {
    color: @disabled@;
    background-color: @surface_alt@;
    border-color: @border@;
}

QPushButton#homeAction {
    font-size: 14px;
    font-weight: 600;
    text-align: left;
    padding-left: 18px;
}

QLineEdit,
QTextEdit#reviewDetails,
QPlainTextEdit,
QTextEdit,
QComboBox,
QSpinBox {
    background-color: @surface@;
    border: 1px solid @border@;
    border-radius: 6px;
    padding: 8px;
    selection-background-color: @selection@;
    selection-color: @selected_text@;
}

QLineEdit:focus,
QTextEdit#reviewDetails:focus,
QPlainTextEdit:focus,
QTextEdit:focus,
QComboBox:focus {
    border-color: @accent@;
}

QLineEdit:disabled,
QTextEdit#reviewDetails:disabled,
QPlainTextEdit:disabled {
    color: @disabled@;
}

QTableWidget {
    background-color: @background@;
    alternate-background-color: @surface_alt@;
    border: 1px solid @border@;
    border-radius: 7px;
    gridline-color: @border@;
    selection-background-color: @selection@;
    selection-color: @selected_text@;
}

QTableWidget::item {
    padding: 6px;
}

QTableWidget::item:selected {
    background-color: @selection@;
    color: @selected_text@;
}

QHeaderView {
    background-color: @surface@;
}

QHeaderView::section {
    background-color: @surface@;
    color: @muted@;
    border: none;
    border-right: 1px solid @border@;
    border-bottom: 1px solid @border@;
    padding: 9px;
    font-weight: 600;
}

QTableCornerButton::section {
    background-color: @surface@;
    border: none;
}

QStatusBar {
    background-color: @sidebar@;
    color: @muted@;
    border-top: 1px solid @border@;
    padding: 4px;
}

QStatusBar::item {
    border: none;
}

QToolTip {
    background-color: @surface@;
    color: @text@;
    border: 1px solid @border@;
    padding: 6px;
}

QScrollBar:vertical {
    background: @background@;
    width: 11px;
    margin: 0;
}

QScrollBar:horizontal {
    background: @background@;
    height: 11px;
    margin: 0;
}

QScrollBar::handle {
    background: @border@;
    border-radius: 5px;
    min-height: 24px;
    min-width: 24px;
}

QScrollBar::handle:hover {
    background: @muted@;
}

QScrollBar::add-line,
QScrollBar::sub-line {
    width: 0;
    height: 0;
}

QScrollBar::add-page,
QScrollBar::sub-page {
    background: transparent;
}
"""


def get_theme(mode="dark"):

    palette = PALETTES.get(
        mode,
        PALETTES["dark"],
    )

    stylesheet = STYLE

    for key, value in palette.items():
        stylesheet = stylesheet.replace(
            f"@{key}@",
            value,
        )

    return stylesheet

# ==================================================
# BARRA DE TITULO PERSONALIZADA
# ==================================================

STYLE += """
QWidget#windowHeader {
    background-color: @sidebar@;
}

QWidget#customTitleBar {
    background-color: @sidebar@;
}

QLabel#titleBarBrand {
    color: @text@;
    font-size: 13px;
    font-weight: 600;
}

QLabel#titleBarText {
    color: @muted@;
    font-size: 12px;
}

QMenuBar#appMenuBar {
    background-color: transparent;
    border: none;
    padding: 0px 0px 0px 14px;
}

QToolButton#windowControlButton,
QToolButton#windowCloseButton {
    background-color: transparent;
    color: @text@;
    border: none;
    border-radius: 4px;
    padding: 0px;
    font-size: 21px;
    font-weight: 400;
}

QToolButton#windowControlButton:hover {
    background-color: @hover@;
}

QToolButton#windowControlButton:pressed {
    background-color: @selection@;
}

QToolButton#windowCloseButton:hover {
    background-color: #DC2626;
    color: #FFFFFF;
}

QToolButton#windowCloseButton:pressed {
    background-color: #B91C1C;
    color: #FFFFFF;
}
"""


# ==================================================
# CONTENEDORES DE TABLAS
# ==================================================

STYLE += """
QFrame#tableCard {
    background-color: @background@;
    border: 1px solid @border@;
    border-radius: 12px;
}

QTableWidget#projectTable {
    background-color: @background@;
    border: none;
    border-radius: 0px;
    padding: 0px;
}

QTableWidget#projectTable QHeaderView {
    background-color: @background@;
    border: none;
}

QTableWidget#projectTable QHeaderView::section:first {
    border-top-left-radius: 5px;
}

QTableWidget#projectTable QHeaderView::section:last {
    border-top-right-radius: 5px;
}

QTableWidget#projectTable QScrollBar:vertical {
    background: @background@;
    margin: 3px 0px 3px 0px;
}

QTableWidget#projectTable QScrollBar:horizontal {
    background: @background@;
    margin: 0px 3px 0px 3px;
}

QTableWidget#projectTable QScrollBar::handle {
    border-radius: 5px;
}
"""


# ==================================================
# INFORMACION DEL MODELO RESPONSIVA
# ==================================================

STYLE += """
QScrollArea#overviewScroll {
    background-color: @background@;
    border: none;
}

QWidget#overviewViewport,
QWidget#overviewContent {
    background-color: @background@;
}

QScrollArea#overviewScroll QScrollBar:vertical {
    background-color: @background@;
    width: 11px;
    margin: 4px 0px;
}

QScrollArea#overviewScroll QScrollBar::handle:vertical {
    background-color: @border@;
    border-radius: 5px;
    min-height: 32px;
}

QScrollArea#overviewScroll QScrollBar::handle:vertical:hover {
    background-color: @muted@;
}
"""


# ==================================================
# MODEL WORKSPACE
# ==================================================

STYLE += """
QGraphicsView#modelWorkspace {
    background-color: @background@;
    border: 1px solid @border@;
    border-radius: 0px;
}
"""

STYLE += """
QListWidget#figureGrid {background: @background@; border: 1px solid @border@;}
QListWidget#figureGrid::item {border-radius: 6px; padding: 3px;}
QListWidget#figureGrid::item:hover {background: @hover@;}
QListWidget#figureGrid::item:selected {background: @selection@; color: @selected_text@;}
"""

STYLE += """
QComboBox#selector {padding-right: 32px; border-radius: 7px; background: @surface@;}
QComboBox#selector::drop-down {border: none; width: 30px;}
QComboBox#selector::down-arrow {image: none; width: 0; height: 0;}
QComboBox#selector QAbstractItemView {background: @surface@; color: @text@; padding: 4px; border: 1px solid @border@; outline: none;}
QListWidget#figureGrid::item:hover {background: #0e7490; color:white;}
QListWidget#figureGrid::item:selected {background: #2563eb; color:white;}
"""

STYLE += """
QFrame#speedPanel {background: @surface@; border: 1px solid @border@; border-radius: 12px;}
QLabel#speedValue {color: @text@; font-size: 20px; font-weight: 600; background: transparent;}
QPushButton#speedButton {padding: 0px 8px; font-weight: 600;}
QPushButton#speedPreset {padding: 0px; border-radius: 8px;}
QPushButton#speedPreset:checked {background: @selection@; color: @selected_text@; border: 1px solid @accent@; font-weight: 600;}
QListWidget#categoryPopup {background: @surface@; color: @text@; padding: 4px; border: 1px solid @border@; border-radius:9px; outline:none;}
"""
STYLE += """
QListWidget#componentTools {background: @surface@; color: @text@; border:1px solid @border@; border-radius:8px; outline:none;}
QListWidget#componentTools::item {padding:5px;}
QListWidget#componentTools::item:hover {background:#0e7490;color:white;}
QListWidget#componentTools::item:selected {background:#2563eb;color:white;}
"""

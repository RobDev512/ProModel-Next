from PySide6.QtCore import Qt, QEvent, QRect, QRectF, QPointF
from PySide6.QtGui import QCursor, QPainter, QPen, QColor
from PySide6.QtWidgets import (
    QApplication,
    QMainWindow,
    QWidget,
    QLabel,
    QToolButton,
    QHBoxLayout,
    QVBoxLayout,
    QMenuBar,
    QSizePolicy,
)

from ..icons import make_icon
from ..brand import brand_icon, brand_pixmap
from .window_effects import AnimatedWindow


class ResizeHandle(QWidget):

    def __init__(self, window, edges, cursor):
        super().__init__(window)

        self.window = window
        self.edges = edges

        self.setCursor(QCursor(cursor))
        self.setMouseTracking(True)

        self.start_position = None
        self.start_geometry = None

    def mousePressEvent(self, event):

        if event.button() != Qt.MouseButton.LeftButton:
            return

        if self.window.isMaximized():
            return

        handle = self.window.windowHandle()

        if handle and handle.startSystemResize(self.edges):
            event.accept()
            return

        self.start_position = (
            event.globalPosition().toPoint()
        )

        self.start_geometry = QRect(
            self.window.geometry()
        )

        event.accept()

    def mouseMoveEvent(self, event):

        if self.start_position is None:
            return

        if not event.buttons() & Qt.MouseButton.LeftButton:
            return

        delta = (
            event.globalPosition().toPoint()
            - self.start_position
        )

        geometry = QRect(self.start_geometry)

        minimum_width = self.window.minimumWidth()
        minimum_height = self.window.minimumHeight()

        if self.edges & Qt.Edge.LeftEdge:

            geometry.setLeft(
                min(
                    geometry.left() + delta.x(),
                    geometry.right() - minimum_width + 1,
                )
            )

        if self.edges & Qt.Edge.RightEdge:

            geometry.setRight(
                max(
                    geometry.right() + delta.x(),
                    geometry.left() + minimum_width - 1,
                )
            )

        if self.edges & Qt.Edge.TopEdge:

            geometry.setTop(
                min(
                    geometry.top() + delta.y(),
                    geometry.bottom() - minimum_height + 1,
                )
            )

        if self.edges & Qt.Edge.BottomEdge:

            geometry.setBottom(
                max(
                    geometry.bottom() + delta.y(),
                    geometry.top() + minimum_height - 1,
                )
            )

        self.window.setGeometry(geometry)

        event.accept()

    def mouseReleaseEvent(self, event):

        self.start_position = None
        self.start_geometry = None

        event.accept()


class FramelessMainWindow(AnimatedWindow):

    BORDER_SIZE = 6
    CORNER_SIZE = 12

    def __init__(self):

        super().__init__()

        self.setWindowFlag(
            Qt.WindowType.FramelessWindowHint,
            True,
        )

        left = Qt.Edge.LeftEdge
        right = Qt.Edge.RightEdge
        top = Qt.Edge.TopEdge
        bottom = Qt.Edge.BottomEdge

        self.resize_handles = {
            "left": ResizeHandle(
                self, left,
                Qt.CursorShape.SizeHorCursor
            ),

            "right": ResizeHandle(
                self, right,
                Qt.CursorShape.SizeHorCursor
            ),

            "top": ResizeHandle(
                self, top,
                Qt.CursorShape.SizeVerCursor
            ),

            "bottom": ResizeHandle(
                self, bottom,
                Qt.CursorShape.SizeVerCursor
            ),

            "top_left": ResizeHandle(
                self, top | left,
                Qt.CursorShape.SizeFDiagCursor
            ),

            "top_right": ResizeHandle(
                self, top | right,
                Qt.CursorShape.SizeBDiagCursor
            ),

            "bottom_left": ResizeHandle(
                self, bottom | left,
                Qt.CursorShape.SizeBDiagCursor
            ),

            "bottom_right": ResizeHandle(
                self, bottom | right,
                Qt.CursorShape.SizeFDiagCursor
            ),
        }

    def update_resize_handles(self):

        if not hasattr(self, "resize_handles"):
            return

        width = self.width()
        height = self.height()

        border = self.BORDER_SIZE
        corner = self.CORNER_SIZE

        positions = {
            "left": (
                0, corner,
                border,
                max(0, height - 2 * corner)
            ),

            "right": (
                width - border, corner,
                border,
                max(0, height - 2 * corner)
            ),

            "top": (
                corner, 0,
                max(0, width - 2 * corner),
                border
            ),

            "bottom": (
                corner, height - border,
                max(0, width - 2 * corner),
                border
            ),

            "top_left": (
                0, 0,
                corner, corner
            ),

            "top_right": (
                width - corner, 0,
                corner, corner
            ),

            "bottom_left": (
                0, height - corner,
                corner, corner
            ),

            "bottom_right": (
                width - corner,
                height - corner,
                corner, corner
            ),
        }

        visible = not (
            self.isMaximized() or self.isFullScreen()
        )

        for name, widget in self.resize_handles.items():

            widget.setGeometry(*positions[name])
            widget.setVisible(visible)
            widget.raise_()

    def resizeEvent(self, event):

        super().resizeEvent(event)
        self.update_resize_handles()

    def showEvent(self, event):

        super().showEvent(event)
        self.update_resize_handles()

    def changeEvent(self, event):

        super().changeEvent(event)

        if event.type() == QEvent.Type.WindowStateChange:

            self.update_resize_handles()


class WindowControlButton(QToolButton):

    def __init__(self, symbol):

        super().__init__()

        self.symbol = symbol

    def set_symbol(self, symbol):

        self.symbol = symbol
        self.update()

    def paintEvent(self, event):

        # Dibujar primero el fondo y los estados del boton.
        super().paintEvent(event)

        painter = QPainter(self)

        painter.setRenderHint(
            QPainter.RenderHint.Antialiasing,
            True,
        )

        theme = getattr(
            self.window(),
            "theme_mode",
            "dark",
        )

        color = (
            "#E2E8F0"
            if theme == "dark"
            else "#1E293B"
        )

        if (
            self.symbol == "close"
            and (self.underMouse() or self.isDown())
        ):
            color = "#FFFFFF"

        pen = QPen(QColor(color))
        pen.setWidthF(1.35)

        pen.setCapStyle(
            Qt.PenCapStyle.RoundCap
        )

        pen.setJoinStyle(
            Qt.PenJoinStyle.RoundJoin
        )

        painter.setPen(pen)
        painter.setBrush(Qt.BrushStyle.NoBrush)

        # Centro geometrico del boton.
        cx = self.width() / 2.0
        cy = self.height() / 2.0

        def line(x1, y1, x2, y2):

            painter.drawLine(
                QPointF(cx + x1, cy + y1),
                QPointF(cx + x2, cy + y2),
            )

        if self.symbol == "minimize":

            line(-5, 0, 5, 0)

        elif self.symbol == "maximize":

            painter.drawRect(
                QRectF(cx - 5, cy - 5, 10, 10)
            )

        elif self.symbol == "restore":

            painter.drawRect(
                QRectF(cx - 6, cy - 2, 8, 8)
            )

            line(-2, -2, -2, -6)
            line(-2, -6, 6, -6)
            line(6, -6, 6, 2)
            line(6, 2, 2, 2)

        elif self.symbol == "close":

            line(-5, -5, 5, 5)
            line(-5, 5, 5, -5)

        painter.end()


class TitleBar(QWidget):

    def __init__(self, window):

        super().__init__(window)

        self.window = window

        self.drag_position = None

        self.setObjectName("customTitleBar")
        self.setFixedHeight(42)

        layout = QHBoxLayout(self)

        layout.setContentsMargins(12, 0, 0, 0)
        layout.setSpacing(10)

        self.logo = QLabel()

        self.refresh_brand()

        self.logo.setAttribute(
            Qt.WidgetAttribute.WA_TransparentForMouseEvents
        )

        layout.addWidget(self.logo)

        self.brand = QLabel("ProModel Next")
        self.brand.setObjectName("titleBarBrand")

        self.brand.setAttribute(
            Qt.WidgetAttribute.WA_TransparentForMouseEvents
        )

        layout.addWidget(self.brand)

        self.title = QLabel()

        self.title.setObjectName("titleBarText")

        self.title.setAlignment(
            Qt.AlignmentFlag.AlignCenter
        )

        self.title.setSizePolicy(
            QSizePolicy.Policy.Ignored,
            QSizePolicy.Policy.Preferred,
        )

        self.title.setAttribute(
            Qt.WidgetAttribute.WA_TransparentForMouseEvents
        )

        layout.addWidget(self.title, 1)

        self.minimize_button = self.create_button(
            "−",
            "Minimizar",
            self.window.animate_minimize,
        )

        self.maximize_button = self.create_button(
            "□",
            "Maximizar",
            self.toggle_maximize,
        )

        self.close_button = self.create_button(
            "×",
            "Cerrar",
            self.window.close,
        )

        self.close_button.setObjectName("windowCloseButton")

        layout.addWidget(
            self.minimize_button,
            0,
            Qt.AlignmentFlag.AlignVCenter,
        )
        layout.addWidget(
            self.maximize_button,
            0,
            Qt.AlignmentFlag.AlignVCenter,
        )
        layout.addWidget(
            self.close_button,
            0,
            Qt.AlignmentFlag.AlignVCenter,
        )

        self.window.windowTitleChanged.connect(
            self.update_title
        )

        self.window.installEventFilter(self)

        self.update_title(self.window.windowTitle())

    def create_button(self, text, tooltip, callback):

        symbols = {
            "Minimizar": "minimize",
            "Maximizar": "maximize",
            "Cerrar": "close",
        }

        button = WindowControlButton(
            symbols[tooltip]
        )

        button.setObjectName("windowControlButton")
        button.setText("")
        button.setToolTip(tooltip)
        button.setAccessibleName(tooltip)

        button.setFixedSize(46, 36)

        button.clicked.connect(callback)

        return button

    def refresh_brand(self):

        mode = getattr(
            self.window,
            "theme_mode",
            "dark",
        )

        self.logo.setPixmap(
            brand_pixmap(
                25,
                mode,
                self.devicePixelRatioF(),
            )
        )

        icon = brand_icon(mode)
        self.window.setWindowIcon(icon)
        # Las demás ventanas, como la del manual, usan el icono de la aplicación.
        QApplication.setWindowIcon(icon)

    def update_title(self, title):

        prefix = "ProModel Next — "

        if title.startswith(prefix):
            title = title[len(prefix):]

        self.full_title = title
        self.title.setToolTip(title)
        self.fit_title()

    def fit_title(self):

        # Con el menú en la barra, el título se recorta si no cabe completo.
        title = getattr(self, "full_title", "")
        width = self.title.width()
        metrics = self.title.fontMetrics()
        self.title.setText(
            metrics.elidedText(title, Qt.TextElideMode.ElideRight, width)
            if width > metrics.horizontalAdvance("…") * 4 else ""
        )

    def resizeEvent(self, event):

        super().resizeEvent(event)
        self.fit_title()

    def update_maximize_button(self):

        if self.window.isMaximized():

            self.maximize_button.set_symbol("restore")
            self.maximize_button.setToolTip("Restaurar")
            self.maximize_button.setAccessibleName("Restaurar")

        else:

            self.maximize_button.set_symbol("maximize")
            self.maximize_button.setToolTip("Maximizar")
            self.maximize_button.setAccessibleName("Maximizar")

    def toggle_maximize(self):

        self.window.animate_toggle_maximize()

    def eventFilter(self, watched, event):

        if watched is self.window:

            if event.type() == QEvent.Type.WindowStateChange:

                self.update_maximize_button()

        return super().eventFilter(watched, event)

    def mousePressEvent(self, event):

        if event.button() != Qt.MouseButton.LeftButton:
            return

        handle = self.window.windowHandle()

        if handle and handle.startSystemMove():

            event.accept()
            return

        if not self.window.isMaximized():

            self.drag_position = (
                event.globalPosition().toPoint()
                - self.window.frameGeometry().topLeft()
            )

        event.accept()

    def mouseMoveEvent(self, event):

        if (
            self.drag_position is not None
            and event.buttons() & Qt.MouseButton.LeftButton
        ):

            self.window.move(
                event.globalPosition().toPoint()
                - self.drag_position
            )

        event.accept()

    def mouseReleaseEvent(self, event):

        self.drag_position = None

        event.accept()

    def mouseDoubleClickEvent(self, event):

        if event.button() == Qt.MouseButton.LeftButton:

            self.toggle_maximize()

        event.accept()


class WindowHeader(QWidget):

    def __init__(self, window):

        super().__init__(window)

        self.setObjectName("windowHeader")

        layout = QVBoxLayout(self)

        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)

        self.title_bar = TitleBar(window)

        self.menu_bar = QMenuBar(self)
        self.menu_bar.setNativeMenuBar(False)
        self.menu_bar.setObjectName("appMenuBar")

        # El menú comparte la barra de título, junto al nombre de la aplicación.
        self.menu_bar.setSizePolicy(
            QSizePolicy.Policy.Maximum,
            QSizePolicy.Policy.Preferred,
        )
        title_layout = self.title_bar.layout()
        title_layout.insertWidget(
            title_layout.indexOf(self.title_bar.brand) + 1,
            self.menu_bar,
            0,
            Qt.AlignmentFlag.AlignVCenter,
        )

        layout.addWidget(self.title_bar)

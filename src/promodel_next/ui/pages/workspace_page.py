import math

from PySide6.QtCore import (
    Qt,
    QPointF,
    QRectF,
    QTimer,
    Signal,
)

from PySide6.QtGui import (
    QColor,
    QPainter,
    QPainterPath,
    QPen,
    QFont,
    QCursor, QFontMetrics, QDrag,
)

from PySide6.QtWidgets import (
    QScrollArea, QColorDialog, QInputDialog, QFrame, QWidget, QListWidget, QListWidgetItem, QListView,
    QLabel,
    QPushButton,
    QHBoxLayout,
    QVBoxLayout,
    QGraphicsView,
    QGraphicsScene,
    QGraphicsObject,
    QGraphicsItem,
    QGraphicsPathItem,
)

from ..widgets.composer import artwork, render
from ..widgets.gallery import Symbols, Gallery, symbol, MIME, FIGURES, assign
from PySide6.QtCore import QEvent, QSize, QMimeData
from ...models.graphics import TOOLS
from copy import deepcopy
from ..icons import make_icon
from ..theme import PALETTES
from .project_pages import titulo


# ==================================================
# CONFIGURACION DEL LIENZO
# ==================================================

GRID_SIZE = 24

NODE_WIDTH = 244
NODE_HEIGHT = 94

ZOOM_MIN = 0.08
ZOOM_MAX = 3.0
ZOOM_FACTOR = 1.15


# ==================================================
# BLOQUES VISUALES
# ==================================================

class ModelNode(QGraphicsObject):

    def __init__(
        self,
        name,
        detail,
        kind,
        colors,
        callback,
    ):

        super().__init__()

        self.name = name
        self.detail = detail
        self.kind = kind
        self.colors = colors
        self.callback = callback

        self.body = QRectF(
            0, 0,
            NODE_WIDTH,
            NODE_HEIGHT,
        )

        flags = QGraphicsItem.GraphicsItemFlag

        self.setFlags(
            flags.ItemIsMovable
            | flags.ItemIsSelectable
            | flags.ItemSendsGeometryChanges
        )

        self.setCursor(
            Qt.CursorShape.OpenHandCursor
        )

        self.setZValue(1)

        self.setToolTip(
            f"{name}\n{detail}"
        )

    def boundingRect(self):

        return self.body.adjusted(
            -12, -16, 12, 12
        )

    def paint(self, painter, option, widget=None):

        painter.setRenderHint(
            QPainter.RenderHint.Antialiasing
        )

        palette = self.colors

        accent = palette["accent"]

        if self.kind == "exit":
            accent = "#10B981"

        elif self.kind == "arrival":
            accent = "#818CF8"

        border = (
            accent
            if self.isSelected()
            else palette["border"]
        )

        pen = QPen(QColor(border))

        pen.setWidthF(
            2.0 if self.isSelected() else 1.3
        )

        painter.setPen(pen)

        painter.setBrush(
            QColor(palette["surface"])
        )

        painter.drawRoundedRect(
            self.body,
            10,
            10,
        )

        # Indicador de color.

        painter.setPen(
            Qt.PenStyle.NoPen
        )

        painter.setBrush(
            QColor(accent)
        )

        painter.drawRoundedRect(
            QRectF(12, 14, 5, 64),
            2.5,
            2.5,
        )

        # Tipo de bloque.

        categories = {
            "location": "LOCACIÓN",
            "arrival": "ARRIBO",
            "exit": "SALIDA",
        }

        font = QFont("Segoe UI")
        font.setPixelSize(10)
        font.setBold(True)

        painter.setFont(font)
        painter.setPen(QColor(accent))

        painter.drawText(
            QRectF(27, 11, 143, 18),
            Qt.AlignmentFlag.AlignLeft
            | Qt.AlignmentFlag.AlignVCenter,
            categories[self.kind],
        )

        if self.kind == "location":
            painter.save()
            painter.translate(150, 1)
            painter.scale(.92,.92)
            render(painter, getattr(self, "figure", None), getattr(self, "spec", {}), getattr(self, "component_selected", -1))
            painter.restore()
            if getattr(self, "editing", False):
                painter.setPen(QPen(QColor("#3388ff"), 1.5))
                painter.setBrush(QColor("#ffffff"))
                for point in self.handles().values():
                    painter.drawRect(QRectF(point.x()-3, point.y()-3, 6, 6))

        # Nombre principal.

        font.setPixelSize(16)
        font.setBold(True)
        if getattr(self, "figure", None):
            while font.pixelSize() > 12 and QFontMetrics(font).horizontalAdvance(self.name) > 124:
                font.setPixelSize(font.pixelSize()-1)

        painter.setFont(font)
        painter.setPen(
            QColor(palette["text"])
        )

        name = QFontMetrics(font).elidedText(
            self.name,
            Qt.TextElideMode.ElideRight,
            124 if getattr(self, "figure", None) else 140,
        )

        painter.drawText(
            QRectF(27, 32, 143, 26),
            Qt.AlignmentFlag.AlignLeft
            | Qt.AlignmentFlag.AlignVCenter,
            name,
        )

        # Informacion secundaria.

        font.setPixelSize(12)
        font.setBold(False)

        painter.setFont(font)

        painter.setPen(
            QColor(palette["muted"])
        )

        detail = QFontMetrics(font).elidedText(
            self.detail,
            Qt.TextElideMode.ElideRight,
            140,
        )

        painter.drawText(
            QRectF(27, 60, 143, 20),
            Qt.AlignmentFlag.AlignLeft
            | Qt.AlignmentFlag.AlignVCenter,
            detail,
        )

    def handles(self):
        w = self.spec.get("width",100)*.92
        h = self.spec.get("height",100)*.92
        return { (a,b): QPointF(196+a*w/2,47+b*h/2)
                 for a,b in ((-1,-1),(0,-1),(1,-1),(-1,0),(1,0),(-1,1),(0,1),(1,1)) } | {"rotate": QPointF(196, 47-h/2-9)}

    def itemChange(self, change, value):

        result = super().itemChange(
            change,
            value,
        )

        if (
            change
            == QGraphicsItem.GraphicsItemChange.ItemPositionHasChanged
        ):

            if getattr(self, "callback", None):
                self.callback()

        return result


# ==================================================
# CONEXIONES ENTRE BLOQUES
# ==================================================

class ModelConnection(QGraphicsPathItem):

    def __init__(
        self,
        source,
        target,
        label,
        colors,
        arrival=False,
    ):

        super().__init__()

        self.source = source
        self.target = target
        self.arrival = arrival

        self.setToolTip(label)

        self.setZValue(0)

        self.setAcceptedMouseButtons(
            Qt.MouseButton.NoButton
        )

        self.set_colors(colors)
        self.update_path()

    def set_colors(self, colors):

        color = (
            "#818CF8"
            if self.arrival
            else colors["accent"]
        )

        pen = QPen(QColor(color))
        pen.setWidthF(1.8)

        pen.setCapStyle(
            Qt.PenCapStyle.RoundCap
        )

        pen.setJoinStyle(
            Qt.PenJoinStyle.RoundJoin
        )

        if self.arrival:
            pen.setStyle(
                Qt.PenStyle.DashLine
            )

        self.setPen(pen)

    def anchor(self, rect, toward):

        center = rect.center()

        dx = toward.x() - center.x()
        dy = toward.y() - center.y()

        if abs(dx) + abs(dy) < 0.001:
            return center

        factor = 1.0 / max(
            abs(dx) / (rect.width() / 2),
            abs(dy) / (rect.height() / 2),
        )

        return QPointF(
            center.x() + dx * factor,
            center.y() + dy * factor,
        )

    def update_path(self):

        source_rect = self.source.mapRectToScene(
            self.source.body
        )

        target_rect = self.target.mapRectToScene(
            self.target.body
        )

        path = QPainterPath()

        # Ruta de regreso a la misma locacion.

        if self.source is self.target:

            start = QPointF(
                source_rect.right(),
                source_rect.center().y(),
            )

            end = QPointF(
                source_rect.center().x(),
                source_rect.top(),
            )

            path.moveTo(start)

            path.cubicTo(
                QPointF(
                    start.x() + 80,
                    start.y(),
                ),
                QPointF(
                    end.x() + 80,
                    end.y() - 65,
                ),
                end,
            )

        else:

            start = self.anchor(
                source_rect,
                target_rect.center(),
            )

            end = self.anchor(
                target_rect,
                source_rect.center(),
            )

            path.moveTo(start)
            path.lineTo(end)

        # Cabeza de flecha.

        previous = path.pointAtPercent(0.97)

        dx = end.x() - previous.x()
        dy = end.y() - previous.y()

        length = math.hypot(dx, dy)

        if length > 0.001:

            ux = dx / length
            uy = dy / length

            arrow_size = 10

            left = QPointF(
                end.x() - arrow_size * ux + 5 * uy,
                end.y() - arrow_size * uy - 5 * ux,
            )

            right = QPointF(
                end.x() - arrow_size * ux - 5 * uy,
                end.y() - arrow_size * uy + 5 * ux,
            )

            path.moveTo(left)
            path.lineTo(end)
            path.lineTo(right)

        self.setPath(path)


# ==================================================
# VISTA INTERACTIVA
# ==================================================

class WorkspaceView(QGraphicsView):

    zoom_changed = Signal(float)
    edit_location = Signal(str)

    def mousePressEvent(self, event):
        self.motion.stop()
        self.stop_pan()
        page = getattr(self, "editor", None)
        if page and self.isInteractive() and event.button() == Qt.LeftButton:
            if page.graph_press(event):
                event.accept()
                return
        super().mousePressEvent(event)

    def mouseMoveEvent(self, event):
        if getattr(self, "editor", None) and self.editor.graph_move(event):
            event.accept()
            return
        super().mouseMoveEvent(event)

    def mouseReleaseEvent(self, event):
        if getattr(self, "editor", None) and self.editor.graph_drag:
            self.editor.graph_drag = None
            self.editor.positions_changed.emit()
            event.accept()
            return
        super().mouseReleaseEvent(event)

    def mouseDoubleClickEvent(self, event):
        if not self.isInteractive():
            event.accept()
            return
        if getattr(self, "editor", None) and self.editor.graph_tool:
            self.mousePressEvent(event)
            return
        item = self.itemAt(event.position().toPoint())
        page = getattr(self, "editor", None)
        if (page and page.project and not page.graph_active and item is None
                and event.button() == Qt.LeftButton):
            event.accept()
            page.open_catalog("locaciones", position=self.mapToScene(event.position().toPoint()))
            return
        if (self.isInteractive() and event.button() == Qt.LeftButton
                and isinstance(item, ModelNode) and item.kind == "location"):
            event.accept()
            self.edit_location.emit(item.position_key.split(":")[1])
            return
        super().mouseDoubleClickEvent(event)


    def __init__(self, scene):

        super().__init__(scene)
        self.motion = QTimer(self)
        self.motion.setTimerType(Qt.PreciseTimer)
        self.motion.setInterval(15)
        self.motion.timeout.connect(self.zoom_frame)
        self.remainder = QPointF()

        self.colors = PALETTES["dark"]

        self.setRenderHints(
            QPainter.RenderHint.Antialiasing
            | QPainter.RenderHint.TextAntialiasing
        )

        self.setTransformationAnchor(
            QGraphicsView.ViewportAnchor.NoAnchor
        )

        self.setResizeAnchor(
            QGraphicsView.ViewportAnchor.AnchorViewCenter
        )

        self.setDragMode(
            QGraphicsView.DragMode.RubberBandDrag
        )

    def drawBackground(self, painter, rect):

        painter.fillRect(
            rect,
            QColor(self.colors["background"]),
        )

        pen = QPen(
            QColor(self.colors["border"])
        )

        pen.setCosmetic(True)
        pen.setWidth(1)

        painter.setPen(pen)

        step = GRID_SIZE

        if self.transform().m11() < 0.4:
            step *= 4

        left = math.floor(
            rect.left() / step
        ) * step

        top = math.floor(
            rect.top() / step
        ) * step

        for x in range(
            left,
            math.ceil(rect.right()),
            step,
        ):

            painter.drawLine(
                QPointF(x, rect.top()),
                QPointF(x, rect.bottom()),
            )

        for y in range(
            top,
            math.ceil(rect.bottom()),
            step,
        ):

            painter.drawLine(
                QPointF(rect.left(), y),
                QPointF(rect.right(), y),
            )

    def zoom_by(self, factor, point=None):
        current = self.transform().m11()
        self.stop_pan()
        base = self.zoom_target if self.motion.isActive() else current
        self.anchor_pixel = point if point is not None else self.viewport().rect().center()
        self.anchor_scene = self.mapToScene(self.anchor_pixel)
        self.zoom_target = min(ZOOM_MAX, max(ZOOM_MIN, base * factor))
        if not self.motion.isActive():
            self.motion.start()

    def zoom_frame(self):
        current = self.transform().m11()
        gap = self.zoom_target - current
        value = current + gap * 0.32
        if abs(gap) < 0.001:
            self.motion.stop()
            value = self.zoom_target
        self.ensure_room(value)
        ratio = value / self.transform().m11()
        self.scale(ratio, ratio)
        self.horizontalScrollBar().setValue(round(self.anchor_scene.x()*value-self.anchor_pixel.x()))
        self.verticalScrollBar().setValue(round(self.anchor_scene.y()*value-self.anchor_pixel.y()))
        self.zoom_changed.emit(value)

    def wheelEvent(self, event):
        if event.modifiers() & Qt.ControlModifier:
            delta = event.angleDelta().y() or event.pixelDelta().y()
            if delta:
                self.zoom_by(ZOOM_FACTOR ** (delta / 120), event.position().toPoint())
        else:
            pixels = event.pixelDelta()
            delta = QPointF(pixels) if not pixels.isNull() else QPointF(event.angleDelta()) * 0.5
            if not delta.isNull():
                self.motion.stop()
                self.pan_now(delta)
        event.accept()

    def ensure_room(self, scale):
        # Leave room for diagonal movement even when the model fits the screen.
        center = self.mapToScene(self.viewport().rect()).boundingRect().center()
        dx, dy = self.width()/scale, self.height()/scale
        rect = self.sceneRect()
        if not rect.contains(QRectF(center.x()-dx, center.y()-dy, 2*dx, 2*dy)):
            origin = self.mapToScene(0, 0)
            extra = QRectF(center.x()-2*dx, center.y()-2*dy, 4*dx, 4*dy)
            self.scene().setSceneRect(rect.united(extra))
            self.horizontalScrollBar().setValue(round(origin.x()*self.transform().m11()))
            self.verticalScrollBar().setValue(round(origin.y()*self.transform().m11()))

    def stop_pan(self):
        self.remainder = QPointF()

    def pan_now(self, delta):
        self.ensure_room(self.transform().m11())
        delta += self.remainder
        step = delta.toPoint()
        self.remainder = delta - QPointF(step)
        for bar, amount in ((self.horizontalScrollBar(), step.x()),
                            (self.verticalScrollBar(), step.y())):
            bar.setValue(bar.value() - amount)

    def viewportEvent(self, event):
        if event.type() == QEvent.NativeGesture and event.gestureType() == Qt.ZoomNativeGesture:
            self.zoom_by(max(0.1, 1 + event.value()), event.position().toPoint())
            event.accept()
            return True
        if event.type() == QEvent.Gesture:
            pinch = event.gesture(Qt.PinchGesture)
            if pinch:
                if pinch.changeFlags() & pinch.ChangeFlag.ScaleFactorChanged:
                    self.zoom_by(pinch.scaleFactor(), pinch.centerPoint().toPoint())
                event.accept(pinch)
                return True
        return super().viewportEvent(event)

    def select_mode(self):

        self.setInteractive(True)

        self.setDragMode(
            QGraphicsView.DragMode.RubberBandDrag
        )

    def pan_mode(self):

        self.ensure_room(self.transform().m11())
        self.setInteractive(False)

        self.setDragMode(
            QGraphicsView.DragMode.ScrollHandDrag
        )

    def reset_zoom(self):

        self.motion.stop()
        self.stop_pan()
        self.resetTransform()

        self.zoom_changed.emit(1.0)

    def fit_model(self):
        self.motion.stop()

        bounds = self.scene().itemsBoundingRect()

        if bounds.isEmpty():

            self.reset_zoom()
            return

        bounds = bounds.adjusted(
            -45, -45, 45, 45
        )

        self.fitInView(
            bounds,
            Qt.AspectRatioMode.KeepAspectRatio,
        )

        current = self.transform().m11()

        if current > 1.5:

            ratio = 1.5 / current

            self.scale(ratio, ratio)

        self.centerOn(bounds.center())

        self.zoom_changed.emit(
            self.transform().m11()
        )


# ==================================================
# PAGINA PRINCIPAL DEL LIENZO
# ==================================================

class QuickFigures(Symbols):
    picked = Signal(object)
    pressed_item = None

    def mousePressEvent(self, event):
        self.pressed_item = self.itemAt(event.position().toPoint()) if event.button() == Qt.LeftButton else None
        super().mousePressEvent(event)

    def mouseDoubleClickEvent(self, event):
        self.mousePressEvent(event)

    def mouseReleaseEvent(self, event):
        item, self.pressed_item = self.pressed_item, None
        super().mouseReleaseEvent(event)
        if item and item is self.itemAt(event.position().toPoint()):
            self.picked.emit(item)

    def startDrag(self, actions):
        self.pressed_item = None
        super().startDrag(actions)
        self.clearSelection()
        # Recover the active stamp after a one-off drag.
        self.drag_finished.emit()

    drag_finished = Signal()

    def keyPressEvent(self, event):
        if event.key() in (Qt.Key_Return, Qt.Key_Enter, Qt.Key_Space) and self.currentItem():
            self.picked.emit(self.currentItem())
            return
        super().keyPressEvent(event)


class GraphTool(QPushButton):
    def __init__(self,label,kind):
        super().__init__()
        self.setToolTip(label)
        self.setAccessibleName(label)
        self.kind = kind
        self.start = None
    def mousePressEvent(self,event):
        self.start = event.position().toPoint()
        super().mousePressEvent(event)
    def mouseMoveEvent(self,event):
        if self.kind and self.start is not None and event.buttons() & Qt.LeftButton and (event.position().toPoint()-self.start).manhattanLength()>8:
            mime = QMimeData()
            mime.setData("application/x-pmnext-component",self.kind.encode("utf-8"))
            drag = QDrag(self)
            drag.setMimeData(mime)
            self.setDown(False)
            self.start = None
            drag.exec(Qt.CopyAction)
            return
        super().mouseMoveEvent(event)


class WorkspacePage(QWidget):

    positions_changed = Signal()
    catalog_changed = Signal()

    def __init__(self):

        super().__init__()

        self.project = None
        self.colors = PALETTES["dark"]

        self.nodes = {}
        self.connections = []

        self._needs_fit = False

        layout = QVBoxLayout(self)

        layout.setContentsMargins(
            24, 24, 24, 24
        )

        layout.setSpacing(12)

        layout.addWidget(
            titulo("Lienzo gráfico")
        )

        self.summary = QLabel(
            "Abre o importa un modelo."
        )

        self.summary.setWordWrap(True)

        self.summary.setObjectName(
            "pageDescription"
        )

        header = QHBoxLayout()
        header.addWidget(self.summary, 1)
        layout.addLayout(header)

        # Herramientas.

        self.gallery = Gallery(self)
        self.gallery_button = QPushButton(make_icon("gallery"), "Biblioteca")
        self.gallery_button.setToolTip("Biblioteca gráfica")
        self.gallery_button.clicked.connect(self.open_gallery)
        self.gallery_button.setFixedSize(138, 32)
        self.gallery_button.setStyleSheet("padding: 0px 4px;")
        self.gallery_button.setEnabled(False)
        select, fit = QPushButton(), QPushButton()
        self.configure_graph_button(select, "Seleccionar")
        self.configure_graph_button(fit, "Ajustar")
        self.select_button = select
        select.setCheckable(True)
        select.setChecked(True)
        minus, plus = QPushButton("−"), QPushButton("+")
        self.zoom_label = QLabel("100%")
        self.zoom_label.setAlignment(Qt.AlignCenter)
        zoom = QWidget()
        zoom.setFixedSize(138, 32)
        toolbar = QHBoxLayout(zoom)
        toolbar.setContentsMargins(0,0,0,0)
        toolbar.setSpacing(2)
        for button, title in ((minus, "Alejar"), (plus, "Acercar")):
            button.setFixedSize(34,32)
            button.setStyleSheet("padding: 0px;")
            button.setToolTip(title)
        toolbar.addWidget(minus)
        toolbar.addWidget(self.zoom_label, 1)
        toolbar.addWidget(plus)
        self.fit_button = fit
        header.addWidget(fit)
        header.addWidget(zoom)

        # Escena grafica.

        self.scene = QGraphicsScene(self)

        self.scene.setSceneRect(
            -400, -300, 1600, 1100
        )

        self.view = WorkspaceView(
            self.scene
        )

        self.view.setObjectName(
            "modelWorkspace"
        )

        self.view.edit_location.connect(lambda uid: self.open_catalog("locaciones", self.project.indice("locaciones", uid)))
        canvas = QHBoxLayout()
        canvas.setSpacing(6)
        layout.addLayout(canvas, 1)
        self.tool_strip = QScrollArea()
        self.tool_strip.setFixedWidth(54)
        self.tool_strip.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.tool_strip.setAlignment(Qt.AlignHCenter | Qt.AlignTop)
        canvas.addWidget(self.tool_strip)
        canvas.addWidget(self.view, 1)
        self.quick_figures = QuickFigures()
        grid = self.quick_figures
        grid.setAccessibleName("Figuras para arrastrar al lienzo o a entidades")
        grid.setViewMode(QListView.IconMode)
        grid.setMovement(QListView.Static)
        grid.setResizeMode(QListView.Adjust)
        grid.setFixedWidth(138)
        grid.setGridSize(QSize(62, 62))
        grid.setIconSize(QSize(50, 50))
        grid.setDragEnabled(True)
        grid.setAcceptDrops(False)
        grid.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        grid.setVerticalScrollMode(QListView.ScrollPerPixel)
        for key, name in FIGURES.items():
            item = QListWidgetItem(symbol(key), "")
            item.setData(Qt.UserRole, key)
            item.setData(Qt.AccessibleTextRole, name)
            item.setToolTip(name)
            grid.addItem(item)
        grid.picked.connect(self.pick_quick)
        grid.drag_finished.connect(self.restore_stamp)
        side = QVBoxLayout()
        side.setSpacing(5)
        side.addWidget(self.gallery_button)
        side.addWidget(grid, 1)
        canvas.addLayout(side)
        self.new_location = QPushButton(make_icon("catalog_add"), "Nueva locación", self.view)
        self.new_location.setStyleSheet("padding: 4px 10px;")
        self.new_location.setFixedSize(150, 34)
        self.new_location.move(12, 12)
        self.new_location.clicked.connect(self.create_location)
        self.new_location.hide()
        self.graph_buttons = {}
        self.view.editor = self
        self.view.viewport().grabGesture(Qt.PinchGesture)
        self.custom_drag = False
        self.graph_active = False
        self.graph_node = None
        self.graph_index = -1
        self.graph_drag = None
        self.graph_tool = None
        self.graph_panel = QFrame()
        self.graph_panel.setObjectName("graphPanel")
        panel = QVBoxLayout(self.graph_panel)
        panel.setContentsMargins(5,5,5,5)
        panel.setSpacing(3)
        hand = QPushButton()
        self.configure_graph_button(hand, "Mover lienzo")
        hand.setCheckable(True)
        hand.clicked.connect(lambda: self.choose_graph_tool("Mover lienzo"))
        self.graph_buttons["Mover lienzo"] = hand
        panel.addWidget(select)
        panel.addWidget(hand)
        for label, kind in [("Editar gráfico", None), *[(t,t) for t in TOOLS]]:
            button = GraphTool(label, kind)
            button.setCheckable(True)
            self.graph_buttons[kind] = button
            button.clicked.connect(lambda checked=False,k=kind: self.choose_graph_tool(k))
            self.configure_graph_button(button, label)
            panel.addWidget(button)
        for label in ("Color", "Borrar componente", "Original"):
            button = QPushButton()
            button.setCheckable(True)
            self.graph_buttons[label] = button
            self.configure_graph_button(button, label)
            button.clicked.connect(lambda checked=False, k=label: self.choose_graph_tool(k))
            panel.addWidget(button)
        self.graph_panel.setFixedSize(48, 13 * 36 + 12 * 3 + 12)
        self.tool_strip.setWidget(self.graph_panel)
        self.tool_strip.hide()
        grid.hide()

        # Los tipos de entidad no son estaciones del recorrido.
        self.entity_cards = QListWidget()
        self.entity_cards.setObjectName("entityCards")
        self.entity_cards.setFlow(QListView.LeftToRight)
        self.entity_cards.setWrapping(False)
        self.entity_cards.setSpacing(3)
        self.entity_cards.setFixedHeight(66)
        self.entity_cards.setHorizontalScrollMode(QListView.ScrollPerPixel)
        self.entity_cards.setAccessibleName("Entidades del modelo")
        self.entity_cards.itemDoubleClicked.connect(
            lambda item: self.open_catalog("entidades", self.project.indice("entidades", item.data(Qt.UserRole))) if item.data(Qt.UserRole) else None)
        self.entity_cards.setIconSize(QSize(36, 36))
        for target in (self.entity_cards, self.view):
            target.setAcceptDrops(True)
            target.viewport().setAcceptDrops(True)
            target.viewport().installEventFilter(self)
        self.entity_cards.hide()
        layout.addWidget(self.entity_cards)

        self.note = QLabel(
            "Arrastra los bloques para organizar el modelo. "
            "Usa Ctrl + rueda o pellizca para cambiar el zoom."
        )

        self.note.setWordWrap(True)

        layout.addWidget(self.note)

        select.clicked.connect(
            lambda: (self.graph_exit(), self.view.select_mode())
        )

        fit.clicked.connect(
            self.view.fit_model
        )

        minus.clicked.connect(
            lambda: self.view.zoom_by(
                1 / ZOOM_FACTOR
            )
        )

        plus.clicked.connect(
            lambda: self.view.zoom_by(
                ZOOM_FACTOR
            )
        )

        self.view.zoom_changed.connect(
            self.update_zoom
        )

    def configure_graph_button(self, button, label):
        names = {"Editar gráfico":"graph_edit", "Punto de entidad":"graph_point",
                 "Contador":"graph_count", "Medidor":"results", "Correa / fila":"graph_belt",
                 "Etiqueta":"graph_label", "Estado":"graph_state", "Región":"graph_region",
                 "Color":"bucket", "Original":"graph_reset", "Borrar componente":"eraser",
                 "Mover lienzo":"pan_cross", "Seleccionar":"hand", "Ajustar":"fit_view", "Biblioteca gráfica":"gallery"}
        button.setObjectName("graphButton")
        button.setText("")
        button.setToolTip(label)
        button.setAccessibleName(label)
        button.setIcon(make_icon(names[label]))
        button.setIconSize(QSize(22,22))
        button.setFixedSize(36,36)
        button.setStyleSheet("""
            QPushButton#graphButton { padding: 0; margin: 0; border: 2px solid transparent; min-width: 32px; min-height: 32px; max-width: 32px; max-height: 32px; }
            QPushButton#graphButton:hover { background: #135968; }
            QPushButton#graphButton:checked { background: #193f78; border: 2px solid #60a5fa; }
            QPushButton#graphButton:pressed { background: #265595; }
        """)

    def update_zoom(self, zoom):

        self.zoom_label.setText(
            f"{round(zoom * 100)}%"
        )

    def set_theme(self, mode):

        self.colors = PALETTES.get(
            mode,
            PALETTES["dark"],
        )

        self.entity_cards.setStyleSheet("""
            QListWidget#entityCards { background: transparent; border: 1px dashed %s; border-radius: 8px; }
            QListWidget#entityCards::item {
                background: %s; border: 1px solid %s; border-radius: 7px; padding: 7px 14px;
            }
            QListWidget#entityCards::item:hover { background: %s; }
            QListWidget#entityCards::item:selected { background: %s; color: %s; }
        """ % tuple(self.colors[k] for k in ("border", "surface", "border", "hover", "selection", "selected_text")))
        rail = """
            QScrollBar:vertical { width: 4px; background: transparent; margin: 0; }
            QScrollBar::handle:vertical { background: #627995; min-height: 28px; border-radius: 2px; }
            QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical { height: 0; }
            QScrollBar::add-page:vertical, QScrollBar::sub-page:vertical { background: transparent; }
        """
        self.tool_strip.setStyleSheet("QScrollArea {border: none; background: transparent;}" + rail)
        self.quick_figures.setStyleSheet("""
            QListWidget { padding: 2px; background: %s; border: 1px solid %s; border-radius: 8px; }
            QListWidget::item { padding: 3px; border-radius: 6px; }
            QListWidget::item:hover { background: #135968; }
            QListWidget::item:selected { background: #193f78; }
        """ % (self.colors["surface"], self.colors["border"]) + rail)
        self.view.colors = self.colors
        self.graph_panel.setStyleSheet("QFrame#graphPanel { background: %s; border: 1px solid %s; border-radius: 9px; }" % (self.colors["surface"], self.colors["border"]))

        for node in self.nodes.values():

            node.colors = self.colors
            node.update()

        for connection in self.connections:

            connection.set_colors(
                self.colors
            )

        self.view.viewport().update()

    def add_node(
        self,
        key,
        name,
        detail,
        kind,
        x,
        y,
    ):

        node = ModelNode(
            name,
            detail,
            kind,
            self.colors,
            None,
        )

        position_key = self.project.clave_grafica(*key)

        node.position_key = position_key
        if node.kind != "location":
            node.body.setWidth(180)
        saved = self.project.posiciones_graficas.get(
            position_key
        )

        if saved is not None:

            x, y = saved

        # Los bloques nuevos evitan incluso posiciones reservadas para nodos posteriores.
        if saved is None:
            occupied = [(n.x(), n.y()) for n in self.nodes.values()]
            occupied.extend(self.project.posiciones_graficas.values())
            while any(abs(x - px) < NODE_WIDTH + 12 and abs(y - py) < NODE_HEIGHT + 12
                      for px, py in occupied):
                y += 160
        node.setPos(x, y)

        self.scene.addItem(node)

        self.nodes[key] = node

        node.callback = (
            lambda key=key: self.node_moved(key)
        )

        return node

    def add_connection(
        self,
        source,
        target,
        label,
        arrival=False,
    ):

        connection = ModelConnection(
            source,
            target,
            label,
            self.colors,
            arrival,
        )

        self.scene.addItem(connection)

        self.connections.append(
            connection
        )

    def node_moved(self, key):

        if self.project is None:
            return

        node = self.nodes.get(key)

        if node is None:
            return

        self.update_connections()

        position_key = node.position_key

        position = [
            float(node.pos().x()),
            float(node.pos().y()),
        ]

        previous = self.project.posiciones_graficas.get(
            position_key
        )

        if previous == position:
            return

        self.project.posiciones_graficas[
            position_key
        ] = position

        # Ampliar el espacio disponible cuando sea
        # necesario, sin reducirlo mientras se arrastra.

        expanded = node.sceneBoundingRect().adjusted(
            -200, -200, 200, 200
        )

        if not self.scene.sceneRect().contains(expanded):

            self.scene.setSceneRect(
                self.scene.sceneRect().united(expanded)
            )

        self.positions_changed.emit()

    def update_connections(self):

        for connection in self.connections:

            connection.update_path()

    def open_gallery(self):
        if self.project is None:
            return
        self.gallery.prepare(self.project)
        self.gallery.show()
        self.gallery.raise_()
        self.gallery.activateWindow()

    def keyPressEvent(self, event):
        if event.key() == Qt.Key_Escape and self.graph_active and not event.isAutoRepeat():
            self.graph_exit()
            event.accept()
            return
        super().keyPressEvent(event)

    def restore_stamp(self):
        if self.graph_tool in FIGURES:
            self.quick_figures.item(list(FIGURES).index(self.graph_tool)).setSelected(True)

    def pick_quick(self, item):
        key = item.data(Qt.UserRole)
        if self.graph_tool == key:
            self.graph_exit()
        else:
            self.quick_figures.setCurrentItem(item)
            item.setSelected(True)
            self.choose_graph_tool(key)

    def update_cursor(self):
        icon = {"Color": "bucket", "Borrar componente": "eraser"}.get(self.graph_tool)
        if icon:
            cursor = QCursor(make_icon(icon, "#40bfff").pixmap(26, 26), 12, 12)
        elif self.graph_tool in FIGURES or self.graph_tool == "Original":
            cursor = QCursor(Qt.CrossCursor)
        else:
            cursor = None
        for target in (self.view.viewport(), self.entity_cards.viewport()):
            if cursor:
                target.setCursor(cursor)
            else:
                target.unsetCursor()
        for node in self.nodes.values():
            node.setCursor(cursor or QCursor(Qt.OpenHandCursor))

    def create_location(self):
        figure = self.graph_tool if self.graph_tool in FIGURES else None
        self.open_catalog("locaciones", figure=figure)

    def choose_graph_tool(self, kind):
        self.select_button.setChecked(False)
        self.graph_drag = None
        if kind not in FIGURES:
            self.quick_figures.clearSelection()
        if kind not in TOOLS and kind is not None:
            self.graph_select(None)
        for key, button in self.graph_buttons.items():
            button.setChecked(key == kind)
        self.graph_tool = kind
        self.graph_active = True
        if kind == "Mover lienzo":
            self.update_cursor()
            self.view.pan_mode()
            self.note.setText("Arrastra para desplazar el lienzo. Esc o Seleccionar para volver a mover locaciones.")
            return
        self.view.select_mode()
        self.update_cursor()
        if kind in FIGURES:
            self.note.setText(f"{FIGURES[kind]} · Espacio libre del lienzo → locación · Barra inferior → entidad · Sobre un elemento → reemplazar")
            return
        if kind == "Región":
            self.note.setText("Región · Marca un área visual con un rectángulo punteado. Para quitarlo, pulsa su borde con Original.")
            return
        if kind == "Original":
            self.note.setText("Original · Pulsa el borde punteado para quitar una región o la figura para restaurar su color. Esc para salir.")
            return
        if kind in ("Color", "Borrar componente"):
            self.note.setText(kind + (" · Haz clic en cada componente para borrarlo." if kind == "Borrar componente" else " · Haz clic en una figura del lienzo o de la fila de entidades.") + " Esc para salir.")
            return
        self.note.setText(f"{kind} · Haz clic sobre la figura para colocar cada elemento. Usa Seleccionar para terminar." if kind else "Selecciona una locación para editar sus componentes, tamaño y giro.")

    def graph_exit(self):
        self.select_button.setChecked(True)
        self.view.select_mode()
        self.note.setText("Doble clic en el fondo para crear una locación sin figura. Arrastra una figura para asignarla.")
        for button in self.graph_buttons.values():
            button.setChecked(False)
        self.graph_active = False
        self.graph_drag = None
        self.graph_tool = None
        self.quick_figures.clearSelection()
        self.update_cursor()
        self.graph_select(None)

    def graph_select(self, node):
        if self.graph_node is not None:
            self.graph_node.component_selected = -1
            self.graph_node.editing = False
            self.graph_node.update()
        self.graph_node = node
        self.graph_index = -1
        if node is not None:
            node.editing = True
            node.update()

    def graph_save(self, node):
        uid = node.position_key.split(":")[1]
        self.project.graficos[uid] = node.spec
        node.figure = artwork(self.project.figuras.get(uid), node.spec)
        node.update()
        self.positions_changed.emit()

    def graph_add(self, node, kind, pos):
        text = ""
        if kind == "Etiqueta":
            text, ok = QInputDialog.getText(self,"Etiqueta","Texto")
            if not ok or not text.strip():
                return
        self.graph_select(node)
        x,y = self.graph_coords(pos)
        node.spec.setdefault("items", []).append([kind,x,y,text.strip()[:40]])
        self.graph_index = len(node.spec["items"])-1
        node.component_selected = self.graph_index
        self.graph_save(node)

    @staticmethod
    def graph_coords(pos):
        return [max(0,min(100,round(v))) for v in ((pos.x()-150)/.92,(pos.y()-1)/.92)]

    def graph_press(self,event):
        if not getattr(self,"graph_active",False):
            return False
        point = event.position().toPoint()
        if self.graph_tool in FIGURES or self.graph_tool in ("Color", "Original", "Borrar componente"):
            self.apply_at(point, self.graph_tool)
            return True
        scene_pos = self.view.mapToScene(point)
        node = self.graph_node
        if node is not None and not self.graph_tool:
            pos = node.mapFromScene(scene_pos)
            for handle, point in node.handles().items():
                if (point-pos).manhattanLength() < 9:
                    self.graph_drag = (handle,node)
                    return True
        node = self.view.itemAt(event.position().toPoint())
        if not isinstance(node,ModelNode) or node.kind != "location":
            self.graph_select(None)
            return False
        if node is not self.graph_node:
            self.graph_select(node)
        pos = node.mapFromScene(scene_pos)
        if self.graph_tool:
            self.graph_add(node,self.graph_tool,pos)
            return True
        x,y = self.graph_coords(pos)
        for i,item in reversed(list(enumerate(node.spec.get("items",[])))):
            if abs(item[1]-x)<=8 and abs(item[2]-y)<=8:
                self.graph_index = i
                node.component_selected = i
                node.update()
                self.graph_drag = ("item",node)
                return True
        self.graph_index = -1
        node.component_selected = -1
        node.update()
        return True

    def graph_move(self,event):
        if not self.graph_drag:
            return False
        handle,node = self.graph_drag
        pos = node.mapFromScene(self.view.mapToScene(event.position().toPoint()))
        if handle == "item":
            node.spec["items"][self.graph_index][1:3] = self.graph_coords(pos)
        elif handle == "rotate":
            node.spec["angle"] = round(math.degrees(math.atan2(pos.y()-47,pos.x()-196))+90)%360
        else:
            a,b = handle
            w = max(20,min(100,round(abs(pos.x()-196)*2/.92)))
            h = max(20,min(100,round(abs(pos.y()-47)*2/.92)))
            if a and b:
                ratio = node.spec.get("width",100)/node.spec.get("height",100)
                h = max(20,min(100,round(min(h,w/ratio))))
                w = max(20,min(100,round(h*ratio)))
            if a: node.spec["width"] = w
            if b: node.spec["height"] = h
        self.graph_save(node)
        return True

    def apply_at(self, point, tool):
        node = self.view.itemAt(point)
        scene_point = self.view.mapToScene(point)
        if node is None and tool in FIGURES:
            self.open_catalog("locaciones", figure=tool, position=scene_point)
        elif isinstance(node, ModelNode) and node.kind == "location":
            if tool == "Original" and self.remove_region(node, node.mapFromScene(scene_point)):
                return
            if tool == "Borrar componente":
                self.erase_at(node, node.mapFromScene(scene_point))
            else:
                self.apply_figure(node.position_key.split(":")[1], tool)

    def remove_region(self, node, pos):
        x, y = (pos.x()-150)/.92, (pos.y()-1)/.92
        items = node.spec.get("items", [])
        for i in reversed(range(len(items))):
            kind, cx, cy, _ = items[i]
            if kind == "Región" and abs(max(abs(x-cx)-18, abs(y-cy)-13)) <= 3:
                items.pop(i)
                self.graph_save(node)
                return True
        return False

    def erase_at(self, node, pos):
        x, y = (pos.x()-150)/.92, (pos.y()-1)/.92
        items = node.spec.get("items", [])
        for i in reversed(range(len(items))):
            kind, cx, cy, text = items[i]
            w, h = {"Región": (18,13), "Correa / fila": (20,5),
                    "Medidor": (5,11), "Contador": (10,7)}.get(kind, (6,6))
            if kind == "Etiqueta":
                font = QFont("Segoe UI")
                font.setPixelSize(10)
                font.setBold(True)
                w = min(96, QFontMetrics(font).horizontalAdvance(text)+6)/2
            if abs(x-cx) <= w+2 and abs(y-cy) <= h+2:
                items.pop(i)
                self.graph_save(node)
                if not any(n.spec.get("items") for n in self.nodes.values() if n.kind == "location"):
                    self.graph_exit()
                break

    def apply_figure(self, uid, tool):
        if tool in FIGURES:
            if assign(self.project.figuras, uid, tool):
                self.catalog_changed.emit()
            return
        if tool not in ("Color", "Original") or not self.project.figuras.get(uid):
            return
        spec = deepcopy(self.project.graficos.get(uid, {}))
        if tool == "Color":
            color = QColorDialog.getColor(QColor(spec.get("color", "#369cf4")), self)
            if not color.isValid():
                return
            spec["color"] = color.name()
        else:
            spec.pop("color", None)
        if assign(self.project.graficos, uid, spec or None):
            self.catalog_changed.emit()

    def eventFilter(self, obj, event):
        if obj is self.entity_cards.viewport() and event.type() in (QEvent.MouseButtonPress, QEvent.MouseButtonDblClick):
            if event.button() == Qt.LeftButton:
                item = self.entity_cards.itemAt(event.position().toPoint())
                uid = item.data(Qt.UserRole) if item else None
                tool = self.graph_tool
                if tool in FIGURES or tool in ("Color", "Original"):
                    if uid:
                        self.apply_figure(uid, tool)
                    elif tool in FIGURES and event.type() == QEvent.MouseButtonPress:
                        self.open_catalog("entidades", figure=tool)
                    return True
                if item and not uid and event.type() == QEvent.MouseButtonPress:
                    self.open_catalog("entidades")
                    return True
        if event.type() == QEvent.DragLeave and self.custom_drag:
            self.custom_drag = False
            event.accept()
            return True
        if event.type() == QEvent.Drop:
            self.custom_drag = False
        if event.type() not in (QEvent.DragEnter, QEvent.DragMove, QEvent.Drop):
            return super().eventFilter(obj, event)
        if self.project and obj is self.view.viewport() and event.mimeData().hasFormat("application/x-pmnext-component"):
            kind = bytes(event.mimeData().data("application/x-pmnext-component")).decode("utf-8")
            node = self.view.itemAt(event.position().toPoint())
            if kind in TOOLS and (event.type() == QEvent.DragEnter or isinstance(node,ModelNode) and node.kind == "location"):
                self.custom_drag = event.type() != QEvent.Drop
                event.acceptProposedAction()
                if event.type() == QEvent.Drop:
                    self.choose_graph_tool(kind)
                    self.graph_add(node,kind,node.mapFromScene(self.view.mapToScene(event.position().toPoint())))
            else:
                event.ignore()
            return True
        if not self.project or event.source() not in (self.gallery.grid, self.quick_figures) or not event.mimeData().hasFormat(MIME):
            return False
        key = bytes(event.mimeData().data(MIME)).decode("ascii", "ignore")
        pos = event.position().toPoint()
        uid = None
        if obj is self.view.viewport():
            node = self.view.itemAt(pos)
            if isinstance(node, ModelNode) and node.kind == "location":
                uid = node.position_key.split(":")[1]
        else:
            item = self.entity_cards.itemAt(pos)
            if item:
                uid = item.data(Qt.UserRole)
        empty = obj is self.entity_cards.viewport() or self.view.itemAt(pos) is None
        if key not in FIGURES or (not uid and not empty and event.type() != QEvent.DragEnter):
            event.ignore()
            return True
        self.custom_drag = event.type() != QEvent.Drop
        event.setDropAction(Qt.CopyAction)
        event.accept()
        if event.type() == QEvent.Drop:
            self.gallery.reject()
            if uid:
                self.apply_figure(uid, key)
            else:
                location = obj is self.view.viewport()
                table = "locaciones" if location else "entidades"
                position = self.view.mapToScene(pos) if location else None
                project = self.project
                def create_after_drop():
                    if self.project is project:
                        self.open_catalog(table, figure=key, position=position)
                QTimer.singleShot(0, self, create_after_drop)
        return True

    def open_catalog(self, tabla, index=None, figure=None, position=None):
        from ..widgets.catalog_editor import CatalogEditor

        if self.project is None:
            return
        dialog = CatalogEditor(self, tabla, index)
        if figure:
            dialog.figure = figure
            dialog.update_figure()
            dialog.inicial = dialog.snapshot()
        if dialog.exec():
            if position is not None and tabla == "locaciones":
                key = self.project.clave_grafica("location", len(self.project.locaciones)-1)
                self.project.posiciones_graficas[key] = [position.x()-122, position.y()-47]
            self.catalog_changed.emit()
        dialog.deleteLater()

    def set_project(self, project):
        self.view.motion.stop()
        self.view.stop_pan()
        same = project is not None and self.project is project
        center = self.view.mapToScene(self.view.viewport().rect().center())
        active = self.graph_active
        restore = active and project is not None and self.project is project
        tool = self.graph_tool
        self.graph_exit()
        self.tool_strip.setVisible(project is not None)
        self.quick_figures.setVisible(project is not None)

        self.gallery.hide()
        self.gallery_button.setEnabled(project is not None)
        self.new_location.setVisible(project is not None)
        self.new_location.raise_()

        self.project = project
        self.entity_cards.clear()
        for row in project.entidades if project else ():
            icon = artwork(project.figuras.get(row["id"]), project.graficos.get(row["id"], {}))
            card = QListWidgetItem(make_icon("entities") if icon.isNull() else icon, row["nombre"])
            card.setData(Qt.UserRole, row["id"])
            card.setToolTip("Doble clic para editar la entidad")
            self.entity_cards.addItem(card)
        if project is not None:
            slot = QListWidgetItem(make_icon("catalog_add"), "Nueva entidad")
            slot.setToolTip("Haz clic o suelta aquí una figura para crear una entidad")
            self.entity_cards.addItem(slot)
        self.entity_cards.setVisible(project is not None)

        self.connections.clear()
        self.nodes.clear()

        self.scene.clear()

        if not same:
            self.view.reset_zoom()

        if project is None:

            self.summary.setText(
                "Abre o importa un modelo."
            )

            self.note.setText(
                "No hay un proyecto abierto."
            )

            return

        locations = {}

        omitted = 0

        # ==========================================
        # LOCACIONES
        # ==========================================

        for index, location in enumerate(
            project.locaciones
        ):

            name = location["nombre"]

            capacity = (
                location["capacidad"]
                or "No determinada"
            )

            x = 250 + (index % 3) * 260
            y = 100 + (index // 3) * 160

            node = self.add_node(
                ("location", index),
                name,
                f"Capacidad: {capacity}",
                "location",
                x,
                y,
            )

            node.spec = deepcopy(project.graficos.get(location["id"], {}))
            icon = artwork(project.figuras.get(location["id"]), node.spec)
            node.figure = None if icon.isNull() else icon

            locations[name] = node

        # ==========================================
        # SALIDA
        # ==========================================

        exit_node = None

        if any(
            process["destino"].upper() == "EXIT"
            for process in project.procesos
        ):

            index = len(project.locaciones)

            exit_node = self.add_node(
                ("exit", 0),
                "EXIT",
                "Fin del recorrido",
                "exit",
                250 + (index % 3) * 260,
                100 + (index // 3) * 160,
            )

        # ==========================================
        # ARRIBOS
        # ==========================================

        for index, arrival in enumerate(
            project.arribos
        ):

            node = self.add_node(
                ("arrival", index),
                arrival["entidad"],
                arrival["frecuencia"]
                or "Frecuencia no determinada",
                "arrival",
                0,
                100 + index * 140,
            )

            target = locations.get(
                arrival["locacion"]
            )

            if target is None:

                omitted += 1
                continue

            self.add_connection(
                node,
                target,
                (
                    f'Arribo: {arrival["entidad"]}\n'
                    f'Cantidad: {arrival["cantidad"]}\n'
                    f'Frecuencia: {arrival["frecuencia"]}'
                ),
                arrival=True,
            )

        # ==========================================
        # PROCESOS Y ENRUTAMIENTOS
        # ==========================================

        routes = {}

        for process in project.procesos:

            source = locations.get(
                process["locacion"]
            )

            destination = process["destino"]

            target = (
                exit_node
                if destination.upper() == "EXIT"
                else locations.get(destination)
            )

            if source is None or target is None:

                omitted += 1
                continue

            key = (source, target)

            routes.setdefault(
                key,
                [],
            )

            routes[key].append(
                (
                    f'Entidad: {process["entidad"]}\n'
                    f'Operacion: {process["operacion"] or "-"}\n'
                    f'Destino: {destination}'
                )
            )

        # Las rutas que comparten origen y destino
        # se agrupan visualmente.

        for (source, target), labels in routes.items():

            self.add_connection(
                source,
                target,
                "\n\n".join(labels),
            )

        # ==========================================
        # AJUSTAR ESPACIO DE TRABAJO
        # ==========================================

        bounds = self.scene.itemsBoundingRect()

        if bounds.isEmpty():

            self.scene.setSceneRect(
                -400, -300, 1600, 1100
            )

        else:

            self.scene.setSceneRect(
                bounds.adjusted(
                    -500, -400, 500, 400
                )
            )

        self.summary.setText(
            f"{len(project.locaciones)} locaciones | "
            f"{len(project.arribos)} arribos | "
            f"{len(routes)} conexiones de proceso"
        )

        note = (
            "Doble clic en el fondo para crear una locación sin figura. Doble clic en una locación o entidad para editarla."
        )

        if omitted:

            note += (
                f" Referencias sin representar: {omitted}."
            )

        if restore:
            if tool in FIGURES:
                self.quick_figures.setCurrentRow(list(FIGURES).index(tool))
            self.choose_graph_tool(tool)
        else:
            self.note.setText(note)
        if same and not self._needs_fit:
            self.view.centerOn(center)
            return

        self._needs_fit = True

        if self.isVisible():

            QTimer.singleShot(
                0,
                self.initial_fit,
            )

    def initial_fit(self):

        if self.isVisible() and self._needs_fit:

            self._needs_fit = False

            self.view.fit_model()
            self.view.ensure_room(self.view.transform().m11())

    def showEvent(self, event):

        super().showEvent(event)

        QTimer.singleShot(
            0,
            self.initial_fit,
        )

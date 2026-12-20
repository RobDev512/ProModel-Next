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
    QFontMetrics,
)

from PySide6.QtWidgets import (
    QWidget, QListWidget, QListWidgetItem, QListView,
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

from ..widgets.gallery import Gallery, symbol, MIME, FIGURES, assign
from PySide6.QtCore import QEvent, QSize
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
            -3, -3, 3, 3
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

        if getattr(self, "figure", None) and not self.figure.isNull():
            painter.drawPixmap(150, 1, 92, 92, self.figure.pixmap(256, 256))
        if getattr(self, "marker", None):
            x = {"izquierda": 22, "centro": 114, "derecha": 207}[self.marker]
            painter.save()
            painter.fillRect(x, 0, 16, 16, QColor("#dc2626"))
            painter.setPen(QPen(QColor("white"), 2))
            painter.drawLine(x+3, 3, x+13, 13)
            painter.drawLine(x+3, 13, x+13, 3)
            painter.restore()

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

    def mouseDoubleClickEvent(self, event):
        item = self.itemAt(event.position().toPoint())
        if (self.isInteractive() and event.button() == Qt.LeftButton
                and isinstance(item, ModelNode) and item.kind == "location"):
            event.accept()
            self.edit_location.emit(item.position_key.split(":")[1])
            return
        super().mouseDoubleClickEvent(event)


    def __init__(self, scene):

        super().__init__(scene)

        self.colors = PALETTES["dark"]

        self.setRenderHints(
            QPainter.RenderHint.Antialiasing
            | QPainter.RenderHint.TextAntialiasing
        )

        self.setTransformationAnchor(
            QGraphicsView.ViewportAnchor.AnchorUnderMouse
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

    def zoom_by(self, factor):

        current = self.transform().m11()

        target = max(
            ZOOM_MIN,
            min(
                ZOOM_MAX,
                current * factor,
            ),
        )

        if current > 0:

            ratio = target / current

            self.scale(ratio, ratio)

        self.zoom_changed.emit(
            self.transform().m11()
        )

    def wheelEvent(self, event):

        delta = event.angleDelta().y()

        if delta:

            factor = ZOOM_FACTOR ** (
                delta / 120
            )

            self.zoom_by(factor)

            event.accept()

        else:

            super().wheelEvent(event)

    def select_mode(self):

        self.setInteractive(True)

        self.setDragMode(
            QGraphicsView.DragMode.RubberBandDrag
        )

    def pan_mode(self):

        self.setInteractive(False)

        self.setDragMode(
            QGraphicsView.DragMode.ScrollHandDrag
        )

    def reset_zoom(self):

        self.resetTransform()

        self.zoom_changed.emit(1.0)

    def fit_model(self):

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

        layout.addWidget(self.summary)

        # Herramientas.

        self.catalog = QWidget()
        tools = QHBoxLayout(self.catalog)
        tools.setContentsMargins(0, 0, 0, 0)
        for title, table in (("Locaciones", "locaciones"), ("Entidades", "entidades")):
            button = QPushButton(make_icon("catalog_add"), title)
            button.setToolTip("Crear locación" if table == "locaciones" else "Crear entidad")
            button.clicked.connect(lambda checked=False, key=table: self.open_catalog(key))
            tools.addWidget(button)
        gallery = QPushButton("Biblioteca gráfica")
        self.gallery = Gallery(self)
        self.gallery.accepted.connect(self.apply_gallery)
        gallery.clicked.connect(self.open_gallery)
        tools.addWidget(gallery)
        tools.addStretch()
        self.catalog.setEnabled(False)
        layout.addWidget(self.catalog)
        toolbar = QHBoxLayout()

        select = QPushButton("Seleccionar")
        pan = QPushButton("Mover lienzo")
        fit = QPushButton("Ajustar")
        minus = QPushButton("−")
        plus = QPushButton("+")

        self.zoom_label = QLabel("100%")

        self.zoom_label.setMinimumWidth(55)

        self.zoom_label.setAlignment(
            Qt.AlignmentFlag.AlignCenter
        )

        toolbar.addWidget(select)
        toolbar.addWidget(pan)
        toolbar.addWidget(fit)

        toolbar.addStretch()

        toolbar.addWidget(minus)
        toolbar.addWidget(self.zoom_label)
        toolbar.addWidget(plus)

        layout.addLayout(toolbar)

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
        layout.addWidget(self.view, 1)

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
            lambda item: self.open_catalog("entidades", self.project.indice("entidades", item.data(Qt.UserRole))))
        self.entity_cards.setIconSize(QSize(36, 36))
        for target in (self.entity_cards, self.view):
            target.setAcceptDrops(True)
            target.viewport().setAcceptDrops(True)
            target.viewport().installEventFilter(self)
        self.entity_cards.hide()
        layout.addWidget(self.entity_cards)

        self.note = QLabel(
            "Arrastra los bloques para organizar el modelo. "
            "Usa la rueda del ratón para acercar o alejar."
        )

        self.note.setWordWrap(True)

        layout.addWidget(self.note)

        select.clicked.connect(
            self.view.select_mode
        )

        pan.clicked.connect(
            self.view.pan_mode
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
            QListWidget#entityCards { background: transparent; border: none; }
            QListWidget#entityCards::item {
                background: %s; border: 1px solid %s; border-radius: 7px; padding: 7px 14px;
            }
            QListWidget#entityCards::item:hover { background: %s; }
            QListWidget#entityCards::item:selected { background: %s; color: %s; }
        """ % tuple(self.colors[k] for k in ("surface", "border", "hover", "selection", "selected_text")))
        self.view.colors = self.colors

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

    def apply_gallery(self):
        if self.project and self.gallery.commit(self.project):
            self.catalog_changed.emit()

    def eventFilter(self, obj, event):
        if event.type() not in (QEvent.DragEnter, QEvent.DragMove, QEvent.Drop):
            return super().eventFilter(obj, event)
        if not self.project or event.source() is not self.gallery.grid or not event.mimeData().hasFormat(MIME):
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
        if key not in FIGURES or (not uid and event.type() != QEvent.DragEnter):
            event.ignore()
            return True
        event.setDropAction(Qt.CopyAction)
        event.accept()
        if event.type() == QEvent.Drop and assign(self.project.figuras, uid, key):
            self.gallery.reject()
            self.catalog_changed.emit()
        return True

    def open_catalog(self, tabla, index=None):
        from ..widgets.catalog_editor import CatalogEditor

        if self.project is None:
            return
        dialog = CatalogEditor(self, tabla, index)
        if dialog.exec():
            self.catalog_changed.emit()
        dialog.deleteLater()

    def set_project(self, project):
        self.gallery.hide()
        self.catalog.setEnabled(project is not None)

        self.project = project
        self.entity_cards.clear()
        for row in project.entidades if project else ():
            icon = symbol(project.figuras.get(row["id"]))
            card = QListWidgetItem(make_icon("entities") if icon.isNull() else icon, row["nombre"])
            card.setData(Qt.UserRole, row["id"])
            card.setToolTip("Doble clic para editar la entidad")
            self.entity_cards.addItem(card)
        self.entity_cards.setVisible(bool(self.entity_cards.count()))

        self.connections.clear()
        self.nodes.clear()

        self.scene.clear()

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

            node.marker = project.marcadores.get(location["id"])
            icon = symbol(project.figuras.get(location["id"]))
            node.figure = None if icon.isNull() else icon
            if not node.figure:
                node.body.setWidth(180)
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
            "Arrastra las locaciones para moverlas. Haz doble clic en una locación o entidad para editarla."
        )

        if omitted:

            note += (
                f" Referencias sin representar: {omitted}."
            )

        self.note.setText(note)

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

    def showEvent(self, event):

        super().showEvent(event)

        QTimer.singleShot(
            0,
            self.initial_fit,
        )

from copy import deepcopy
from math import sin, cos, radians
from PySide6.QtCore import Qt, QRectF, QPointF
from PySide6.QtGui import QPainter, QPainterPath, QPen, QColor, QPixmap, QIcon, QFont, QFontMetrics
from PySide6.QtWidgets import (QWidget, QDialog, QVBoxLayout, QHBoxLayout, QGridLayout,
    QLabel, QColorDialog, QInputDialog, QFormLayout)
from .controls import square_button, Stepper
from .gallery import symbol
from ...models.graphics import (TOOLS, CARD_WIDTH, CARD_HEIGHT, FIGURE_ORIGIN, FIGURE_SCALE,
    FIGURE_BOX, GLYPH_SCALE, LABEL_TEXT_LIMIT, label_box_width, item_to_card, item_at, place,
    item_extent, glyph_extent, resize_handle, resize, card_size, figure_box, text_offset, text_width,
    resized_card, CARD_MIN, CARD_MAX, hit_box, on_region_border)


def artwork(key, spec):
    icon = symbol(key)
    if icon.isNull():
        return icon
    pic = QPixmap(320, 320)
    pic.fill(Qt.transparent)
    q = QPainter(pic)
    q.setRenderHint(QPainter.SmoothPixmapTransform)
    q.translate(160, 160)
    angle = spec.get("angle", 0)
    q.rotate(angle)
    w, h = (spec.get(k, 100)*3.2 for k in ("width", "height"))
    c, s = abs(cos(radians(angle))), abs(sin(radians(angle)))
    scale = min(1, 320/max(w*c+h*s, h*c+w*s))
    q.scale(scale, scale)
    source = icon.pixmap(320, 320)
    q.drawPixmap(QRectF(-w/2, -h/2, w, h), source, QRectF(source.rect()))
    q.resetTransform()
    if spec.get("color"):
        q.setCompositionMode(QPainter.CompositionMode_SourceAtop)
        tint = QColor(spec["color"])
        tint.setAlpha(155)
        q.fillRect(pic.rect(), tint)
    q.end()
    return QIcon(pic)


def component_font():
    font = QFont("Segoe UI")
    font.setPixelSize(10)
    font.setBold(True)
    return font


def label_width(kind, text):
    """Ancho de dibujo de los componentes con texto, en unidades de dibujo."""
    if kind not in ("Etiqueta", "Contador"):
        return None
    if kind == "Contador":
        text = "00"
    return label_box_width(QFontMetrics(component_font()).horizontalAdvance(text))


def draw_glyph(q, kind, text, half=None):
    """Dibuja un componente centrado en el origen, en unidades de dibujo.

    half es la semiextensión (ancho, alto) de los componentes con tamaño propio.
    """
    q.setPen(QPen(QColor("white"), 1))
    q.setBrush(QColor("#142438"))
    if kind == "Punto de entidad":
        q.fillRect(-6,-6,12,12,QColor("#dc2626"))
        q.setPen(QPen(QColor("white"),2))
        q.drawLine(-5,-5,5,5)
        q.drawLine(-5,5,5,-5)
    elif kind == "Estado":
        q.setBrush(QColor("#3585ff"))
        q.drawEllipse(-6,-6,12,12)
    elif kind == "Región":
        w, h = half or (18, 13)
        q.setBrush(Qt.NoBrush)
        q.setPen(QPen(QColor("#39cfe8"),1.5,Qt.DashLine))
        q.drawRect(QRectF(-w,-h,2*w,2*h))
    elif kind == "Medidor":
        w, h = half or (5, 11)
        q.drawRoundedRect(QRectF(-w,-h,2*w,2*h),min(w,h),min(w,h))
        q.setPen(Qt.NoPen)
        q.setBrush(QColor("#2dd4bf"))
        q.drawRoundedRect(QRectF(-w+1,0,2*w-2,h-1),w-1,w-1)
    elif kind == "Correa / fila":
        w, h = half or (20, 5)
        q.drawRect(QRectF(-w,-h,2*w,2*h))
        n = -w + 4
        while n < w:
            q.drawLine(QPointF(n,-h),QPointF(n,h))
            n += 4
    else:
        label = text if kind == "Etiqueta" else "00"
        width = label_box_width(q.fontMetrics().horizontalAdvance(label))
        box = QRectF(-width/2,-7,width,14)
        q.drawRoundedRect(box,2,2)
        q.drawText(box,Qt.AlignCenter,q.fontMetrics().elidedText(label,Qt.ElideRight,width-3))


def render_figure(q, icon):
    """Figura en el recuadro 0–100 del sistema actual de coordenadas."""
    if icon and not icon.isNull():
        q.drawPixmap(0, 0, FIGURE_BOX, FIGURE_BOX, icon.pixmap(320, 320))


def render_card(q, icon, spec, selected=-1, surface=(CARD_WIDTH, CARD_HEIGHT)):
    """Figura y componentes en coordenadas de la tarjeta (244 × 94)."""
    q.save()
    q.setRenderHint(QPainter.Antialiasing)
    q.setRenderHint(QPainter.SmoothPixmapTransform)
    q.save()
    fx, fy, side = figure_box(surface)
    q.translate(fx, fy)
    q.scale(side / FIGURE_BOX, side / FIGURE_BOX)
    render_figure(q, icon)
    q.restore()
    q.setFont(component_font())
    for i, item in enumerate(spec.get("items", [])):
        kind, text = item[0], item[3]
        q.save()
        q.translate(*item_to_card(item, surface))
        q.scale(GLYPH_SCALE, GLYPH_SCALE)
        draw_glyph(q, kind, text, glyph_extent(item, surface) if len(item) == 6 else None)
        if i == selected:
            q.setPen(QPen(QColor("#ffbe44"),1))
            q.setBrush(Qt.NoBrush)
            q.drawEllipse(-9,-9,18,18)
        q.restore()
        if i == selected and resize_handle(item, surface):
            draw_resize_handle(q, *resize_handle(item, surface))
    q.restore()


RESIZE_HANDLE = 3.5


def draw_resize_handle(q, x, y):
    """Asa cuadrada para cambiar el tamaño del componente seleccionado."""
    q.save()
    q.setPen(QPen(QColor("#ffbe44"), 1))
    q.setBrush(QColor("#142438"))
    q.drawRect(QRectF(x-RESIZE_HANDLE, y-RESIZE_HANDLE, 2*RESIZE_HANDLE, 2*RESIZE_HANDLE))
    q.restore()


def on_resize_handle(item, px, py, tolerance=6, surface=(CARD_WIDTH, CARD_HEIGHT)):
    """Indica si el punto de la tarjeta está sobre el asa de tamaño del componente."""
    handle = resize_handle(item, surface)
    return bool(handle) and abs(handle[0]-px) <= tolerance and abs(handle[1]-py) <= tolerance


def draw_text(painter, rect, flags, text, color, halo=None):
    """Texto con contorno del color de la tarjeta para leerse sobre componentes.

    El contorno solo rodea las letras: lo que hay debajo sigue viéndose entre ellas.
    """
    if not halo:
        painter.setPen(QColor(color))
        painter.drawText(rect, flags, text)
        return
    metrics = QFontMetrics(painter.font())
    x = rect.left()
    if flags & Qt.AlignmentFlag.AlignRight:
        x = rect.right() - metrics.horizontalAdvance(text)
    elif flags & Qt.AlignmentFlag.AlignHCenter:
        x = rect.center().x() - metrics.horizontalAdvance(text) / 2
    baseline = rect.center().y() + (metrics.ascent() - metrics.descent()) / 2
    path = QPainterPath()
    path.addText(x, baseline, painter.font(), text)
    outline = QColor(halo)
    outline.setAlpha(235)
    painter.save()
    painter.setRenderHint(QPainter.Antialiasing)
    painter.setBrush(Qt.NoBrush)
    painter.setPen(QPen(outline, 2.6, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
    painter.drawPath(path)
    painter.setPen(Qt.NoPen)
    painter.setBrush(QColor(color))
    painter.drawPath(path)
    painter.restore()


def paint_card_texts(painter, category, name, detail, accent, text_color, muted,
                     has_figure, halo=None, surface=(CARD_WIDTH, CARD_HEIGHT)):
    """Categoría, nombre y detalle de una tarjeta, iguales en lienzo y editor.

    En tarjetas más grandes los textos se centran en vertical y ganan ancho.
    """
    left = Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter
    dy = text_offset(surface)
    name_width = text_width(surface, has_figure)
    box = max(143, name_width + 19 if has_figure else surface[0] - 101)
    font = QFont("Segoe UI")
    font.setPixelSize(10)
    font.setBold(True)
    painter.setFont(font)
    draw_text(painter, QRectF(27, 11 + dy, box, 18), left, category, accent, halo)

    font.setPixelSize(16)
    font.setBold(True)
    if has_figure:
        while font.pixelSize() > 12 and QFontMetrics(font).horizontalAdvance(name) > name_width:
            font.setPixelSize(font.pixelSize()-1)
    painter.setFont(font)
    shown = QFontMetrics(font).elidedText(name, Qt.TextElideMode.ElideRight, name_width)
    draw_text(painter, QRectF(27, 32 + dy, box, 26), left, shown, text_color, halo)

    font.setPixelSize(12)
    font.setBold(False)
    painter.setFont(font)
    shown = QFontMetrics(font).elidedText(detail, Qt.TextElideMode.ElideRight, text_width(surface, False))
    draw_text(painter, QRectF(27, 60 + dy, box, 20), left, shown, muted, halo)


class Board(QWidget):
    """Superficie del editor. En locaciones muestra la tarjeta completa."""

    CARD_SCALE = 2.5
    CARD_PAD = 20
    FIGURE_PIXELS = 360

    MAX_BOARD = (610, 300)

    def __init__(self, owner):
        super().__init__()
        self.owner = owner
        if owner.location:
            self.refit()
        else:
            self.setFixedSize(self.FIGURE_PIXELS, self.FIGURE_PIXELS)
        self.index = -1
        self.drag = False

    def refit(self):
        """La tarjeta completa, con su tamaño propio, cabe siempre en el tablero."""
        self.surface = card_size(self.owner.spec)
        w, h = self.surface
        self.CARD_SCALE = min(Board.CARD_SCALE, self.MAX_BOARD[0] / w, self.MAX_BOARD[1] / h)
        self.setFixedSize(round(w*self.CARD_SCALE + 2*self.CARD_PAD),
                          round(h*self.CARD_SCALE + 2*self.CARD_PAD))
        self.update()

    def paintEvent(self, event):
        q = QPainter(self)
        q.setRenderHint(QPainter.Antialiasing)
        q.fillRect(self.rect(), QColor("#0d1727"))
        if not self.owner.location:
            q.scale(self.FIGURE_PIXELS/FIGURE_BOX, self.FIGURE_PIXELS/FIGURE_BOX)
            render_figure(q, self.owner.icon)
            q.end()
            return
        q.translate(self.CARD_PAD, self.CARD_PAD)
        q.scale(self.CARD_SCALE, self.CARD_SCALE)
        q.setPen(QPen(QColor("#2b3d5a"), 1.2))
        q.setBrush(QColor("#162339"))
        w, h = self.surface
        q.drawRoundedRect(QRectF(0, 0, w, h), 10, 10)
        q.setPen(Qt.NoPen)
        q.setBrush(QColor("#369cf4"))
        q.drawRoundedRect(QRectF(12, 14, 5, h - 30), 2.5, 2.5)
        q.setPen(QPen(QColor("#2b3d5a"), .6, Qt.DotLine))
        q.setBrush(Qt.NoBrush)
        fx, fy, side = figure_box(self.surface)
        q.drawRect(QRectF(fx, fy, side, side))
        render_card(q, self.owner.icon, self.owner.spec, self.index, self.surface)
        items = self.owner.spec.get("items")
        paint_card_texts(q, "LOCACIÓN", self.owner.title or "Nombre de la locación",
                         "Capacidad", "#369cf4", "#f1f5f9", "#94a3b8",
                         bool(self.owner.icon and not self.owner.icon.isNull()),
                         "#162339" if items else None, self.surface)
        q.end()

    def card_point(self, event):
        p = event.position()
        return ((p.x()-self.CARD_PAD)/self.CARD_SCALE, (p.y()-self.CARD_PAD)/self.CARD_SCALE)

    def mousePressEvent(self, event):
        """Cada herramienta queda activa hasta elegir otra, como en el lienzo."""
        if not self.owner.location:
            return
        px, py = self.card_point(event)
        items = self.owner.spec["items"]
        tool = self.owner.current_tool
        self.drag = self.sizing = False
        if event.button() == Qt.RightButton:
            self.index = item_at(items, px, py, 6, self.surface)
        elif tool == "Seleccionar":
            self.sizing = (0 <= self.index < len(items)
                           and on_resize_handle(items[self.index], px, py, 4, self.surface))
            if not self.sizing:
                self.index = item_at(items, px, py, 6, self.surface)
            self.drag = self.index >= 0
        elif tool in TOOLS:
            text = ""
            if tool == "Etiqueta":
                text, ok = QInputDialog.getText(self, "Etiqueta", f"Texto (hasta {LABEL_TEXT_LIMIT} caracteres)")
                if not ok or not text.strip():
                    return
                text = text.strip()[:LABEL_TEXT_LIMIT]
            items.append([tool, *place(tool, px, py, label_width(tool, text), self.surface), text])
            self.index = len(items) - 1
            self.drag = True
        elif tool == "Borrar":
            for i in reversed(range(len(items))):
                width = label_width(items[i][0], items[i][3]) if items[i][0] == "Etiqueta" else None
                if hit_box(items[i], px, py, width, surface=self.surface):
                    items.pop(i)
                    self.index = -1
                    break
        elif tool == "Original":
            region = next((i for i in reversed(range(len(items)))
                           if on_region_border(items[i], px, py, surface=self.surface)), None)
            if region is not None:
                items.pop(region)
                self.index = -1
            elif self.on_figure(px, py):
                self.owner.reset_color()
        elif tool == "Color" and self.on_figure(px, py):
            self.owner.color()
        self.update()

    def on_figure(self, px, py):
        fx, fy, side = figure_box(self.surface)
        return fx <= px <= fx + side and fy <= py <= fy + side

    def mouseMoveEvent(self, event):
        if self.drag and self.index >= 0:
            item = self.owner.spec["items"][self.index]
            if getattr(self, "sizing", False):
                resize(item, *self.card_point(event), self.surface)
            else:
                item[1:3] = place(item[0], *self.card_point(event), label_width(item[0], item[3]),
                                  self.surface, item_extent(item, surface=self.surface) if len(item) == 6 else None)
            self.update()

    def mouseReleaseEvent(self, event):
        self.drag = False
        self.sizing = False


COMPONENT_ICONS = {
    "Punto de entidad": "graph_point", "Contador": "graph_count", "Medidor": "results",
    "Correa / fila": "graph_belt", "Etiqueta": "graph_label", "Estado": "graph_state",
    "Región": "graph_region",
}


class Composer(QDialog):
    """Editor gráfico de una figura. Usa los mismos botones cuadrados que el lienzo."""

    def __init__(self, parent, key, spec, location, title=""):
        super().__init__(parent)
        self.setWindowTitle("Editar gráfico")
        self.key, self.location, self.title = key, location, title.strip()
        self.spec = deepcopy(spec)
        if location:
            self.spec.setdefault("items", [])
        root = QVBoxLayout(self)
        root.setSpacing(10)
        row = QHBoxLayout()
        row.setSpacing(18)
        root.addLayout(row)
        controls = QVBoxLayout()
        controls.setSpacing(8)
        row.addLayout(controls)
        self.board = Board(self)
        self.tool_buttons = {}
        self.current_tool = "Seleccionar"
        if location:
            # Herramientas persistentes con los mismos iconos que la barra del lienzo.
            controls.addWidget(self.section("Herramientas"))
            grid = QGridLayout()
            grid.setSpacing(3)
            tools = [("Seleccionar", "graph_edit")] + [(k, COMPONENT_ICONS[k]) for k in TOOLS]
            tools += [("Color", "bucket"), ("Borrar", "eraser"), ("Original", "graph_reset")]
            for i, (kind, icon) in enumerate(tools):
                label = {"Seleccionar": "Seleccionar, mover y cambiar tamaño",
                         "Color": "Color: clic en la figura",
                         "Borrar": "Borrar: clic en cada componente",
                         "Original": "Original: borde de una región o figura sin color"}.get(kind, kind)
                button = square_button(label, icon, checkable=True)
                button.clicked.connect(lambda checked=False, k=kind: self.choose_tool(k))
                self.tool_buttons[kind] = button
                grid.addWidget(button, i // 4, i % 4)
            controls.addLayout(grid)
            self.choose_tool("Seleccionar")
        form = QFormLayout()
        form.setHorizontalSpacing(12)
        form.setVerticalSpacing(6)
        self.card_spins = {}
        if location:
            controls.addWidget(self.section("Tarjeta"))
            for axis, label in ((0, "Ancho"), (1, "Alto")):
                spin = Stepper(CARD_MIN[axis], CARD_MAX[axis], card_size(self.spec)[axis],
                               "", 10, f"{label.lower()} de la tarjeta")
                spin.valueChanged.connect(self.change_card)
                self.card_spins[axis] = spin
                form.addRow(label, spin)
            controls.addLayout(form)
            form = QFormLayout()
            form.setHorizontalSpacing(12)
            form.setVerticalSpacing(6)
        controls.addWidget(self.section("Figura"))
        for key, label in (("width","Ancho"), ("height","Alto"), ("angle","Giro")):
            angle = key == "angle"
            spin = Stepper(0 if angle else 20, 359 if angle else 100,
                           spec.get(key, 0 if angle else 100), "°" if angle else " %",
                           15 if angle else 5, f"{label.lower()} de la figura", wrapping=angle)
            spin.valueChanged.connect(lambda v,k=key: self.change(k,v))
            form.addRow(label, spin)
        controls.addLayout(form)
        controls.addStretch()
        row.addWidget(self.board, 0, Qt.AlignmentFlag.AlignCenter)
        if location:
            hint = QLabel("La herramienta elegida queda activa hasta elegir otra · "
                          "Seleccionar mueve y cambia tamaño con el asa cuadrada · Clic derecho selecciona")
            hint.setObjectName("pageDescription")
            root.addWidget(hint)
        actions = QHBoxLayout()
        actions.setSpacing(6)
        root.addLayout(actions)
        self.action_buttons = {}
        entries = [("Ver", "Ver vista previa", "eye", self.preview)]
        if not location:
            # Las entidades no tienen componentes: color y original se aplican al pulsar.
            entries = [("Color", "Color", "bucket", self.color),
                       ("Original", "Original: quitar el color", "graph_reset", self.reset_color)] + entries
        for key, label, icon, slot in entries:
            button = square_button(label, icon)
            button.clicked.connect(slot)
            actions.addWidget(button)
            self.action_buttons[key] = button
        actions.addStretch()
        cancel = square_button("Cancelar", "close")
        cancel.clicked.connect(self.reject)
        accept = square_button("Aceptar", "check", accent=True)
        accept.clicked.connect(self.accept)
        actions.addWidget(cancel)
        actions.addWidget(accept)
        self.action_buttons["Cancelar"] = cancel
        self.action_buttons["Aceptar"] = accept
        self.refresh()

    @staticmethod
    def section(text):
        label = QLabel(text.upper())
        label.setStyleSheet("font-size: 10px; font-weight: 700; letter-spacing: 1px; color: #60a5fa;")
        return label

    def choose_tool(self, kind):
        self.current_tool = kind
        for key, button in self.tool_buttons.items():
            button.setChecked(key == kind)
        cursor = (Qt.CursorShape.CrossCursor if kind in TOOLS else
                  Qt.CursorShape.ArrowCursor if kind == "Seleccionar" else Qt.CursorShape.PointingHandCursor)
        self.board.setCursor(cursor)

    def refresh(self):
        self.icon = artwork(self.key,self.spec)
        self.board.update()

    def change_card(self, *_):
        width, height = (self.card_spins[a].value() for a in (0, 1))
        self.spec = resized_card(self.spec, width, height)
        self.board.index = -1
        self.board.refit()
        self.adjustSize()

    def change(self,key,value):
        self.spec[key] = value
        self.refresh()

    def color(self):
        color = QColorDialog.getColor(QColor(self.spec.get("color") or "#369cf4"), self)
        if color.isValid():
            self.change("color",color.name())

    def reset_color(self):
        self.spec.pop("color",None)
        self.refresh()

    def remove(self):
        if self.board.index >= 0:
            self.spec["items"].pop(self.board.index)
            self.board.index = -1
            self.board.update()

    def preview(self):
        dialog = QDialog(self)
        dialog.setWindowTitle("Vista previa")
        panel = QVBoxLayout(dialog)
        view = Board(self)
        view.setAttribute(Qt.WA_TransparentForMouseEvents)
        panel.addWidget(view)
        dialog.exec()
        dialog.deleteLater()

from copy import deepcopy
from math import sin, cos, radians
from PySide6.QtCore import Qt, QRectF, QPointF
from PySide6.QtGui import QPainter, QPainterPath, QPen, QColor, QPixmap, QIcon, QFont, QFontMetrics
from PySide6.QtWidgets import (QWidget, QDialog, QVBoxLayout, QHBoxLayout, QPushButton,
    QListWidget, QLabel, QSpinBox, QColorDialog, QInputDialog, QFormLayout)
from .gallery import symbol
from ...models.graphics import (TOOLS, CARD_WIDTH, CARD_HEIGHT, FIGURE_ORIGIN, FIGURE_SCALE,
    FIGURE_BOX, GLYPH_SCALE, LABEL_TEXT_LIMIT, label_box_width, item_to_card, item_at, place,
    item_extent, glyph_extent, resize_handle, resize)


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
        q.drawRect(QRectF(-w,-h,2*w,2*h))
        q.fillRect(QRectF(-w+1,0,2*w-2,h-1),QColor("#2dd4bf"))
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
    q.translate(*FIGURE_ORIGIN)
    q.scale(FIGURE_SCALE, FIGURE_SCALE)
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


def on_resize_handle(item, px, py, tolerance=6):
    """Indica si el punto de la tarjeta está sobre el asa de tamaño del componente."""
    handle = resize_handle(item)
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
                     has_figure, halo=None):
    """Categoría, nombre y detalle de una tarjeta, iguales en lienzo y editor."""
    left = Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter
    font = QFont("Segoe UI")
    font.setPixelSize(10)
    font.setBold(True)
    painter.setFont(font)
    draw_text(painter, QRectF(27, 11, 143, 18), left, category, accent, halo)

    font.setPixelSize(16)
    font.setBold(True)
    if has_figure:
        while font.pixelSize() > 12 and QFontMetrics(font).horizontalAdvance(name) > 124:
            font.setPixelSize(font.pixelSize()-1)
    painter.setFont(font)
    shown = QFontMetrics(font).elidedText(name, Qt.TextElideMode.ElideRight, 124 if has_figure else 140)
    draw_text(painter, QRectF(27, 32, 143, 26), left, shown, text_color, halo)

    font.setPixelSize(12)
    font.setBold(False)
    painter.setFont(font)
    shown = QFontMetrics(font).elidedText(detail, Qt.TextElideMode.ElideRight, 140)
    draw_text(painter, QRectF(27, 60, 143, 20), left, shown, muted, halo)


class Board(QWidget):
    """Superficie del editor. En locaciones muestra la tarjeta completa."""

    CARD_SCALE = 2.5
    CARD_PAD = 20
    FIGURE_PIXELS = 360

    def __init__(self, owner):
        super().__init__()
        self.owner = owner
        if owner.location:
            self.setFixedSize(round(CARD_WIDTH*self.CARD_SCALE + 2*self.CARD_PAD),
                              round(CARD_HEIGHT*self.CARD_SCALE + 2*self.CARD_PAD))
        else:
            self.setFixedSize(self.FIGURE_PIXELS, self.FIGURE_PIXELS)
        self.index = -1
        self.drag = False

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
        q.drawRoundedRect(QRectF(0, 0, CARD_WIDTH, CARD_HEIGHT), 10, 10)
        q.setPen(Qt.NoPen)
        q.setBrush(QColor("#369cf4"))
        q.drawRoundedRect(QRectF(12, 14, 5, 64), 2.5, 2.5)
        q.setPen(QPen(QColor("#2b3d5a"), .6, Qt.DotLine))
        q.setBrush(Qt.NoBrush)
        q.drawRect(QRectF(*FIGURE_ORIGIN, FIGURE_BOX*FIGURE_SCALE, FIGURE_BOX*FIGURE_SCALE))
        render_card(q, self.owner.icon, self.owner.spec, self.index)
        items = self.owner.spec.get("items")
        paint_card_texts(q, "LOCACIÓN", self.owner.title or "Nombre de la locación",
                         "Capacidad", "#369cf4", "#f1f5f9", "#94a3b8",
                         bool(self.owner.icon and not self.owner.icon.isNull()),
                         "#162339" if items else None)
        q.end()

    def card_point(self, event):
        p = event.position()
        return ((p.x()-self.CARD_PAD)/self.CARD_SCALE, (p.y()-self.CARD_PAD)/self.CARD_SCALE)

    def mousePressEvent(self, event):
        if not self.owner.location:
            return
        px, py = self.card_point(event)
        items = self.owner.spec["items"]
        self.sizing = (0 <= self.index < len(items) and event.button() == Qt.LeftButton
                       and on_resize_handle(items[self.index], px, py, tolerance=4))
        if self.sizing:
            self.drag = True
            return
        self.index = item_at(items, px, py, tolerance=6)
        if self.index < 0 and event.button() == Qt.LeftButton:
            kind = TOOLS[self.owner.tools.currentRow()]
            text = ""
            if kind == "Etiqueta":
                text, ok = QInputDialog.getText(self, "Etiqueta", f"Texto (hasta {LABEL_TEXT_LIMIT} caracteres)")
                if not ok or not text.strip():
                    return
                text = text.strip()[:LABEL_TEXT_LIMIT]
            items.append([kind, *place(kind, px, py, label_width(kind, text)), text])
            self.index = len(items)-1
        self.drag = self.index >= 0 and event.button() == Qt.LeftButton
        self.update()

    def mouseMoveEvent(self, event):
        if self.drag and self.index >= 0:
            item = self.owner.spec["items"][self.index]
            if getattr(self, "sizing", False):
                resize(item, *self.card_point(event))
            else:
                item[1:3] = place(item[0], *self.card_point(event), label_width(item[0], item[3]),
                                  half=item_extent(item) if len(item) == 6 else None)
            self.update()

    def mouseReleaseEvent(self, event):
        self.drag = False
        self.sizing = False


class Composer(QDialog):
    def __init__(self, parent, key, spec, location, title=""):
        super().__init__(parent)
        self.setWindowTitle("Editar gráfico")
        self.key, self.location, self.title = key, location, title.strip()
        self.spec = deepcopy(spec)
        if location:
            self.spec.setdefault("items", [])
        root = QVBoxLayout(self)
        row = QHBoxLayout()
        root.addLayout(row)
        controls = QVBoxLayout()
        row.addLayout(controls)
        self.board = Board(self)
        row.addWidget(self.board)
        if location:
            self.tools = QListWidget()
            self.tools.setObjectName("componentTools")
            self.tools.addItems(TOOLS)
            self.tools.setCurrentRow(0)
            self.tools.setFixedWidth(210)
            controls.addWidget(self.tools)
            root.addWidget(QLabel("Clic para colocar en cualquier parte de la tarjeta · Arrastra para mover · Clic derecho para seleccionar · Región, correa y medidor: arrastra el asa cuadrada para cambiar su tamaño"))
            root.addWidget(QLabel("El nombre se mantiene legible sobre los componentes. Los indicadores son muestras estáticas. Ancho y alto se expresan en % del recuadro de la figura."))
        form = QFormLayout()
        controls.addLayout(form)
        for key, label in (("width","Ancho"), ("height","Alto"), ("angle","Giro")):
            spin = QSpinBox()
            spin.setMinimumHeight(38)
            spin.setMinimumWidth(110)
            spin.setStyleSheet("QSpinBox { padding: 3px 8px; }")
            angle = key == "angle"
            spin.setRange(0 if angle else 20,359 if angle else 100)
            spin.setSuffix("°" if angle else " %")
            spin.setValue(spec.get(key,0 if angle else 100))
            spin.valueChanged.connect(lambda v,k=key: self.change(k,v))
            form.addRow(label,spin)
        actions = QHBoxLayout()
        root.addLayout(actions)
        for label, slot in (("Color",self.color),("Original",self.reset_color),
                            ("Borrar punto/objeto",self.remove),("Ver",self.preview),
                            ("Aceptar",self.accept),("Cancelar",self.reject)):
            if label.startswith("Borrar") and not location:
                continue
            btn = QPushButton(label)
            btn.setAutoDefault(False)
            btn.clicked.connect(slot)
            actions.addWidget(btn)
        self.refresh()

    def refresh(self):
        self.icon = artwork(self.key,self.spec)
        self.board.update()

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

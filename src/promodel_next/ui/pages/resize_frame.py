"""Ocho puntos para cambiar el tamaño del elemento seleccionado en el lienzo."""
from copy import deepcopy

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QPen
from PySide6.QtWidgets import QGraphicsItem

from ...models.graphics import card_size, resized_card
from . import decor

LADOS = ((-1, -1), (0, -1), (1, -1), (-1, 0), (1, 0), (-1, 1), (0, 1), (1, 1))
CURSORES = {(-1, -1): Qt.CursorShape.SizeFDiagCursor, (1, 1): Qt.CursorShape.SizeFDiagCursor,
            (1, -1): Qt.CursorShape.SizeBDiagCursor, (-1, 1): Qt.CursorShape.SizeBDiagCursor,
            (0, -1): Qt.CursorShape.SizeVerCursor, (0, 1): Qt.CursorShape.SizeVerCursor,
            (-1, 0): Qt.CursorShape.SizeHorCursor, (1, 0): Qt.CursorShape.SizeHorCursor}


def limit(value, low, high):
    return max(low, min(high, value))


def new_rect(rect, side, point, ratio=None):
    """Rectángulo al llevar un lado o esquina hasta `point`, con el lado opuesto fijo.

    Con `ratio` (ancho entre alto) las esquinas conservan la proporción.
    """
    a, b = side
    width = (point.x()-rect.left()) if a > 0 else (rect.right()-point.x()) if a else rect.width()
    height = (point.y()-rect.top()) if b > 0 else (rect.bottom()-point.y()) if b else rect.height()
    if ratio and a and b:
        width = max(width, height*ratio)
        height = width/ratio
    return width, height


def anchored(rect, side, width, height):
    """Esquina superior izquierda para que el lado opuesto no se mueva."""
    a, b = side
    return QPointF(rect.right()-width if a < 0 else rect.left(), rect.bottom()-height if b < 0 else rect.top())


class Dot(QGraphicsItem):
    """Un punto del mismo tamaño en pantalla con cualquier zoom."""
    RADIUS, REACH = 5, 9

    def __init__(self, frame, side):
        super().__init__()
        self.frame, self.side = frame, side
        self.setFlag(self.GraphicsItemFlag.ItemIgnoresTransformations)
        self.setAcceptedMouseButtons(Qt.MouseButton.LeftButton)
        self.setCursor(CURSORES[side])
        self.setZValue(20)

    def boundingRect(self):
        return QRectF(-self.REACH, -self.REACH, 2*self.REACH, 2*self.REACH)

    def paint(self, painter, option, widget=None):
        painter.setRenderHint(painter.RenderHint.Antialiasing)
        painter.setPen(QPen(QColor("#3388ff"), 1.6))
        painter.setBrush(QColor("#ffffff"))
        painter.drawEllipse(QPointF(0, 0), self.RADIUS, self.RADIUS)

    def mousePressEvent(self, event):
        self.frame.start(event.scenePos(), self)
        event.accept()

    def mouseMoveEvent(self, event):
        self.frame.move(event.scenePos(), bool(event.modifiers() & Qt.KeyboardModifier.ShiftModifier))

    def mouseReleaseEvent(self, event):
        self.frame.finish()


class ResizeFrame:
    """Muestra los puntos alrededor de una locación o una decoración y aplica el tamaño nuevo."""

    def __init__(self, page):
        self.page, self.target, self.dots, self.drag = page, None, [], None

    def forget(self):
        """La escena se va a vaciar: ella elimina los puntos."""
        self.target, self.dots, self.drag = None, [], None

    def show(self, target):
        if target is self.target:
            self.place()
            return
        for dot in self.dots:
            dot.scene().removeItem(dot)
        self.target, self.dots, self.drag = target, [], None
        if target is not None:
            self.dots = [Dot(self, side) for side in LADOS]
            for dot in self.dots:
                self.page.scene.addItem(dot)
            self.place()

    def rect(self):
        t = self.target
        w, h = (t.d["w"], t.d["h"]) if isinstance(t, decor.LayerItem) else t.surface()
        return QRectF(t.x(), t.y(), w, h)

    def place(self):
        if self.target is None:
            return
        r = self.rect()
        for dot in self.dots:
            a, b = dot.side
            dot.setPos(r.center().x()+a*r.width()/2, r.center().y()+b*r.height()/2)

    # ==================== ARRASTRE ====================

    def start(self, point, dot):
        t = self.target
        # Se parte siempre del estado inicial para no acumular redondeos.
        base = dict(t.d) if isinstance(t, decor.LayerItem) else deepcopy(t.spec)
        self.drag = dict(side=dot.side, rect=self.rect(), base=base, grip=dot.pos()-point)

    def move(self, point, proportional=False):
        if self.drag is None or self.target is None:
            return
        side, rect, base = (self.drag[k] for k in ("side", "rect", "base"))
        width, height = new_rect(rect, side, point+self.drag["grip"], rect.width()/rect.height() if proportional else None)
        if isinstance(self.target, decor.LayerItem):
            self.decoration(side, rect, base, width, height)
        else:
            self.location(side, rect, base, width, height)
        self.place()

    def location(self, side, rect, base, width, height):
        page, node = self.page, self.target
        node.spec = resized_card(base, width, height)
        size = card_size(node.spec)
        node.set_size(*size)
        node.setPos(anchored(rect, side, *size))
        page.graph_save(node)
        page.update_connections()
        for layer in page.road_layers:
            layer.refresh()
        page.note.setText(f"{node.name} · {size[0]} × {size[1]}")

    def decoration(self, side, rect, base, width, height):
        item = self.target
        w, h = limit(round(width), 24, 2400), limit(round(height), 24, 2400)
        corner = anchored(rect, side, w, h)
        item.prepareGeometryChange()
        item.d.update(w=w, h=h, x=limit(round(corner.x()), -100000, 100000), y=limit(round(corner.y()), -100000, 100000))
        if base["kind"] in ("Texto", "Variable") and all(side):
            # Desde una esquina la letra acompaña al recuadro; desde un lado solo cambia el espacio.
            item.d["size"] = limit(round(base["size"]*min(w/base["w"], h/base["h"])), 9, 96)
        item.setPos(item.d["x"], item.d["y"])
        item.update()
        self.page.note.setText(f"{base['kind']} · {w} × {h}")

    def finish(self):
        if self.drag is not None:
            self.drag = None
            self.page.positions_changed.emit()

"""Dibujo de redes de caminos y recorrido animado sobre sus tramos."""
from math import atan2, cos, hypot, sin

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QPainterPath, QPen, QPolygonF
from PySide6.QtWidgets import QGraphicsItem

DARK = {"road": "#3b5470", "lane": "#8fb3d9", "node": "#facc15", "edge": "#0c1627", "access": "#facc15", "text": "#dbeafe"}
LIGHT = {"road": "#b9c8da", "lane": "#486a92", "node": "#ca8a04", "edge": "#ffffff", "access": "#a16207", "text": "#1e293b"}


def tones(background):
    return DARK if QColor(background).lightnessF() < .5 else LIGHT


def border(rect, point):
    """Punto del borde de la tarjeta en dirección a point."""
    v = point-rect.center()
    k = max(abs(v.x())*2/max(rect.width(), 1), abs(v.y())*2/max(rect.height(), 1))
    return point if k <= 1 else rect.center()+v/k


def draw_network(q, red, places, tone, *, labels=False, node=None, segment=None, faded=False):
    """places: identidad de locación a QRectF. node y segment son la selección."""
    points = {n: QPointF(*p) for n, p in red["nodos"].items()}
    q.save()
    if faded:
        q.setOpacity(q.opacity()*.35)
    q.setBrush(Qt.NoBrush)
    q.setPen(QPen(QColor(tone["access"]), 1.6, Qt.DotLine))
    for uid, name in red["accesos"].items():
        if uid in places:
            edge = border(places[uid], points[name])
            if hypot(edge.x()-points[name].x(), edge.y()-points[name].y()) > 7:
                q.drawLine(edge, points[name])
    for width, color, style in ((9, "road", Qt.SolidLine), (1.4, "lane", Qt.DashLine)):
        for i, t in enumerate(red["tramos"]):
            chosen = i == segment
            q.setPen(QPen(QColor("#3b82f6" if chosen and color == "road" else tone[color]), width, style, Qt.RoundCap))
            q.drawLine(points[t["desde"]], points[t["hasta"]])
    q.setPen(Qt.NoPen)
    q.setBrush(QColor(tone["lane"]))
    for t in red["tramos"]:
        if t["doble"]:
            continue
        a, b = points[t["desde"]], points[t["hasta"]]
        angle, tip = atan2(b.y()-a.y(), b.x()-a.x()), a+(b-a)*.56
        q.drawPolygon(QPolygonF([tip+QPointF(9*cos(angle), 9*sin(angle))] +
                                [tip+QPointF(8*cos(angle+s*2.4), 8*sin(angle+s*2.4)) for s in (1, -1)]))
    for name, point in points.items():
        chosen = name == node
        q.setPen(QPen(QColor("#3b82f6" if chosen else tone["edge"]), 3 if chosen else 1.6))
        q.setBrush(QColor(tone["node"]))
        q.drawEllipse(point, 6.5, 6.5)
    if labels:
        font = q.font()
        font.setPixelSize(11)
        q.setFont(font)
        q.setPen(QColor(tone["text"]))
        for name, point in points.items():
            q.drawText(QRectF(point.x()-69, point.y()-21, 60, 15), Qt.AlignRight | Qt.AlignVCenter, name)
        for t in red["tramos"]:
            a, b = points[t["desde"]], points[t["hasta"]]
            angle = atan2(b.y()-a.y(), b.x()-a.x())
            # A un lado del tramo: arriba, o a la derecha si es vertical.
            nx, ny = -sin(angle), cos(angle)
            if ny > .1 or (abs(ny) <= .1 and nx < 0):
                nx, ny = -nx, -ny
            middle = (a+b)/2+QPointF(16*nx, 14*ny)
            q.drawText(QRectF(middle.x()-40, middle.y()-8, 80, 16), Qt.AlignCenter, f"{t['distancia']:g}")
    q.restore()


def extent(red):
    box = QRectF()
    for x, y in red["nodos"].values():
        box = box.united(QRectF(x-34, y-26, 48, 40))
    return box


class NetworkPath:
    """Recorrido por varios tramos; cada uno avanza según su propia duración."""

    def __init__(self, start, points, times, end):
        # Las puntas entre la locación y su nodo se recorren dentro del primer y último tramo.
        points = [QPointF(p) for p in points]
        paths = []
        for i in range(max(1, len(points)-1)):
            path = QPainterPath(points[i] if i else start)
            for point in points[i:i+2]:
                path.lineTo(point)
            paths.append(path)
        paths[-1].lineTo(end)
        total = sum(times) or 1
        self.legs, passed = [], 0
        for path, time in zip(paths, times or [1]):
            share = time/total if times else 1
            self.legs.append((passed, share, path))
            passed += share

    def at(self, portion):
        portion = min(1., max(0., portion))
        for start, share, path in self.legs:
            if portion <= start+share or path is self.legs[-1][2]:
                local = min(1., (portion-start)/share) if share else 1.
                return path.pointAtPercent(path.percentAtLength(path.length()*local)) if path.length() else path.currentPosition()


class NetworkLayer(QGraphicsItem):
    """Red en el lienzo gráfico. Solo se muestra; se edita en Redes de caminos."""

    def __init__(self, page, red):
        super().__init__()
        self.page, self.red = page, red
        self.setZValue(-1)
        self.setAcceptedMouseButtons(Qt.NoButton)
        self.box = self.measure()

    def places(self):
        return {loc["id"]: QRectF(node.pos().x(), node.pos().y(), node.body.width(), node.body.height())
                for i, loc in enumerate(self.page.project.locaciones if self.page.project else ())
                if (node := self.page.nodes.get(("location", i))) is not None}

    def measure(self):
        box, places = extent(self.red), self.places()
        for uid in self.red["accesos"]:
            if uid in places:
                box = box.united(places[uid])
        return box

    def refresh(self):
        self.prepareGeometryChange()
        self.box = self.measure()
        self.update()

    def boundingRect(self):
        return self.box

    def shape(self):
        return QPainterPath()  # los clics llegan al lienzo

    def paint(self, q, *args):
        draw_network(q, self.red, self.places(), tones(self.page.view.colors["background"]))

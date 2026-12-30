"""Dibujo de los transportadores y posición de cada pieza sobre la banda durante la animación."""
from array import array
from bisect import bisect_right

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QPen

GAP = 11  # distancia entre rodillos


def belt_rect(size):
    """Franja de la banda dentro de la tarjeta de su locación."""
    w, h = size
    return QRectF(12, h-36, w-24, 24)


def draw_belt(q, size, dark=True, phase=0.0, stopped=False):
    rect = belt_rect(size)
    q.save()
    q.setPen(QPen(QColor("#5b7698" if dark else "#8aa0ba"), 1.4))
    q.setBrush(QColor("#22364f" if dark else "#dbe5f0"))
    q.drawRoundedRect(rect, 7, 7)
    q.setClipRect(rect.adjusted(4, 1, -4, -1))
    q.setPen(QPen(QColor("#b45309" if stopped else "#3f5d80" if dark else "#a9bdd3"), 2))
    x = rect.left()+phase % GAP
    while x < rect.right():
        q.drawLine(QPointF(x, rect.top()+3), QPointF(x, rect.bottom()-3))
        x += GAP
    q.restore()


class Track:
    """Lo que el motor avisa de una banda: cuándo empieza a avanzar cada pieza y cuándo se detiene la banda."""

    def __init__(self):
        self.starts = {}
        self.times, self.on, self.done = array("d"), array("b"), array("d")

    def switch(self, t, on):
        self.done.append(self.running(t))
        self.times.append(t)
        self.on.append(on)

    def start(self, t, uid):
        self.starts.setdefault(uid, array("d")).append(t)

    def running(self, t):
        """Minutos que la banda lleva en marcha hasta t."""
        i = bisect_right(self.times, t)-1
        return t if i < 0 else self.done[i]+(t-self.times[i] if self.on[i] else 0)

    def is_on(self, t):
        i = bisect_right(self.times, t)-1
        return i < 0 or bool(self.on[i])

    def started(self, uid, since, t):
        times = self.starts.get(uid, ())
        i = bisect_right(times, t)-1
        return times[i] if i >= 0 and times[i] >= since-1e-9 else None


class Belt:
    """Una banda en la animación."""

    def __init__(self, data, lengths):
        self.length, self.speed, self.accumulates = float(data["largo"]), float(data["velocidad"]), data["acumula"]
        self.lengths = lengths
        self.reset()

    def reset(self):
        self.entered = {}
        self.last_exit = None  # instante y largo de la última que salió

    def leave(self, t, uid, entity):
        if self.entered.pop(uid, None) is not None:
            self.last_exit = t, self.lengths[entity]

    def positions(self, contents, track, t):
        """Frente de cada pieza, de la primera a la última."""
        now, limit, ahead = track.running(t), self.length, 0.0
        for uid, entity in contents.items():
            size = self.lengths[entity]
            begin = track.started(uid, self.entered.get(uid, 0.0), t)
            front = size if begin is None else size+self.speed*(now-track.running(begin))
            if self.accumulates and self.last_exit and begin is not None and self.last_exit[0] >= begin:
                # Al salir una, las que estaban pegadas avanzan hasta ocupar su lugar.
                front = min(front, self.length-ahead-self.last_exit[1]+self.speed*(now-track.running(self.last_exit[0])))
            front = max(size, min(front, limit))
            yield uid, entity, front, size
            limit, ahead = front-size, ahead+size

    def point(self, size, front, length):
        """Centro de la pieza sobre la tarjeta."""
        rect = belt_rect(size)
        return QPointF(rect.left()+rect.width()*(front-length/2)/self.length, rect.center().y()-4)

    def ends(self, size):
        rect = belt_rect(size)
        return QPointF(rect.left()+8, rect.center().y()-4), QPointF(rect.right()-8, rect.center().y()-4)

    def phase(self, size, track, t):
        return belt_rect(size).width()*self.speed*track.running(t)/self.length


def caption(data, unit):
    """Resumen de un transportador para la tarjeta."""
    return f"{data['largo']:g} {unit.lower()} a {data['velocidad']:g} por min"+("" if data["acumula"] else " · sin acumular")

"""Reproducción de movimientos registrados y gráficas de resultados."""
from itertools import islice
from bisect import bisect_right
from array import array
from .resource_strip import ResourceStrip
from .display_mode import selector, symbol_view
from time import perf_counter

FRAME_MS = 16
REPLICA_SECONDS = 60.0


def next_time(now, horizon, dt, speed):
    return min(horizon, now + horizon * dt * speed / REPLICA_SECONDS)



class FrameClock:
    """Integra tiempo real sin acumular pausas ni saltos tras minimizar."""
    def __init__(self):
        self.last = None

    def start(self):
        self.last = perf_counter()

    def seconds(self):
        if self.last is None:
            return FRAME_MS / 1000
        now = perf_counter()
        delta = now-self.last
        self.last = now
        return min(.1,max(0.,delta))

from math import inf

from PySide6.QtCore import Qt, QTimer, QRectF, QPointF, QSize
from PySide6.QtGui import QColor, QPainter, QPen, QPainterPath
from .visual_controls import Timeline
from .speed import Speed
from .movements import Movements, Departures
from ..widgets.gallery import Selector
from PySide6.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout,
                               QLabel, QSlider, QScrollArea)

from ...models.redes import recorrido
from ...models.cintas import espacios, por_nombre
from ...models.moviles import acompanante
from ...models.turnos import fecha
from .belt import Belt, Track, draw_belt
from .road import DARK, NetworkPath, draw_network
from ...models.graphics import figure_box, card_size, item_extent, item_to_card
from ..widgets.composer import artwork, render_card


class Activity:
    """Intervalo visual de una réplica. Los resultados conservan el horizonte."""
    def __init__(self, job, index):
        moves = job.traces[index].moves
        self.auto = getattr(job, "adaptive", False)
        self.start, self.end, self.seconds = 0., job.minutes, REPLICA_SECONDS
        self.empty = not len(moves)
        if self.auto:
            self.start = moves[0][0] if len(moves) else 0.
            self.end = moves[-1][0] if len(moves) else 0.
            if job.rows[index].get("recursos"):
                self.end = max([self.end]+[a[0][-1] for a in job.traces[index].states.values()])
                if any(g["ocupadas"] for g in job.rows[index]["recursos"].values()):
                    self.end = job.minutes
            self.end = max([self.end]+[times[-1] for times, _ in job.traces[index].values.values()])
            if job.rows[index]["en_transito"]:
                self.end = job.minutes
            self.seconds = min(60., max(2., len(moves)*.45))

    def ratio(self, t):
        if self.end <= self.start:
            return 1.
        return min(1., max(0., (t-self.start)/(self.end-self.start)))

    def advance(self, t, dt, speed):
        return min(self.end, t+(self.end-self.start)*dt*speed/self.seconds)

    def label(self, scale, unit, precision):
        if not self.auto:
            return ""
        if self.empty:
            return "Sin movimientos · "
        return f"Actividad {self.start/scale:.{precision}f}–{self.end/scale:.{precision}f} {unit} · "


class Trace:
    def __init__(self, limit=None):
        self.limit = limit
        self.moves = Movements()
        self.departures = Departures(self.moves)
        self.truncated = False
        self.live = False
        self.states = {}
        self.stops = {}  # (clase, nombre): tiempos y estado, ver motor/paros.py
        self.units = {}  # (recurso, unidad): tiempos, x, y, pieza + 1 que lleva desde ese instante
        self.belts = {}  # transportador: ver Track
        self.values = {}  # variable del lienzo: tiempos y valores

    def cinta(self, t, nombre, uid, estado):
        """Una pieza empezó a avanzar, o la banda se detuvo o siguió."""
        track = self.belts.setdefault(nombre, Track())
        if uid is None:
            track.switch(t, estado)
        else:
            track.start(t, uid)

    def paro(self, t, clase, nombre, estado):
        """Locación: 0 trabaja, 1 fuera de turno, 2 en falla. Recurso: unidades fuera."""
        times, values = self.stops.setdefault((clase, nombre), (array("d"), array("I")))
        times.append(t)
        values.append(estado)

    def detenido(self, clase, nombre, t):
        times, values = self.stops.get((clase, nombre), ((), ()))
        i = bisect_right(times, t)-1
        return values[i] if i >= 0 else 0

    def variable(self, t, nombre, valor):
        times, values = self.values.setdefault(nombre, (array("d"), array("d")))
        if times and times[-1] == t:
            values[-1] = valor
        else:
            times.append(t)
            values.append(valor)

    def valor(self, nombre, t, inicial):
        times, values = self.values.get(nombre, ((), ()))
        i = bisect_right(times, t)-1
        return values[i] if i >= 0 else inicial

    def movil(self, nombre, unidad, t, x, y, pieza):
        times, xs, ys, load = self.units.setdefault((nombre, unidad), (array("d"), array("d"), array("d"), array("Q")))
        times.append(t)
        xs.append(x)
        ys.append(y)
        load.append(0 if pieza is None else pieza+1)

    def movil_corte(self, nombre, unidad, t):
        """El regreso se interrumpió: se borra lo que ya no recorrerá."""
        columns = self.units[nombre, unidad]
        while len(columns[0]) > 1 and columns[0][-1] > t:
            for column in columns:
                column.pop()

    def ubicacion(self, clave, t):
        """Posición de una unidad en t y pieza que lleva, o None."""
        times, xs, ys, load = self.units[clave]
        i = max(0, bisect_right(times, t)-1)
        x, y = xs[i], ys[i]
        if i+1 < len(times) and times[i+1] > times[i]:
            k = max(0, (t-times[i])/(times[i+1]-times[i]))
            x, y = x+(xs[i+1]-x)*k, y+(ys[i+1]-y)*k
        return x, y, load[i]-1 if load[i] else None

    def recurso(self, t, nombre, usadas, cola):
        if nombre not in self.states:
            self.states[nombre] = array("d"), array("I"), array("I")
        times, used, waiting = self.states[nombre]
        if times and times[-1] == t:
            used[-1], waiting[-1] = usadas, cola
        else:
            times.append(t)
            used.append(usadas)
            waiting.append(cola)

    def estado(self, nombre, t):
        if nombre not in self.states:
            return 0,0
        times, used, waiting = self.states[nombre]
        i = bisect_right(times,t)-1
        return (used[i],waiting[i]) if i>=0 else (0,0)

    def partida(self, t, uid, src, dst, entity, end):
        self(t,uid,src,dst,entity,end=end)

    def __call__(self, *move, end=-1):
        if self.limit is not None and len(self.moves)>=self.limit:
            self.truncated = True
            return
        self.moves.append(move,end)
        if end>=0:
            self.departures.count += 1


def slots_for(spec, size, has_icon):
    """Conserva los puntos manuales y deja margen para toda la miniatura."""
    w, h = size
    points = []
    for item in spec.get("items", []):
        if item[0] == "Punto de entidad":
            x, y = item_to_card(item, size)
            points.append(QPointF(max(14, min(w-14, x)), max(14, min(h-14, y))))
    if points:
        return points
    right = figure_box(size)[0] if has_icon else w
    return [QPointF(x, h/2) for x in range(20, int(right)-13, 26)]


class Stage(QWidget):
    def __init__(self):
        super().__init__()
        self.transitions = {}
        self.pulse = QTimer(self)
        self.pulse.setTimerType(Qt.PreciseTimer)
        self.pulse.setInterval(16)
        self.pulse.timeout.connect(self.update_lights)
        self.setMinimumHeight(100)
        self.trace = None
        self.belts = {}

    def load(self, job):
        p = job.project
        self.trace = job.trace
        self.display_mode = getattr(job,"display_mode","Híbrido")
        self.horizon = job.minutes
        self.cards, self.paths, self.icons = {}, set(), {}
        for e in p.entidades:
            self.icons[e["nombre"]] = artwork(p.figuras.get(e["id"]), p.graficos.get(e["id"], {}))
        for i, loc in enumerate(p.locaciones):
            uid = loc["id"]
            spec = p.graficos.get(uid, {})
            x, y = job.coords["location", i]
            cap = inf if loc["capacidad"].upper() == "INF" else int(loc["capacidad"])
            self.cards[loc["nombre"]] = (QRectF(x, y, *card_size(spec)), spec, cap,
                                         artwork(p.figuras.get(uid), spec))
        for i, a in enumerate(p.arribos):
            x, y = job.coords["arrival", i]
            self.cards[i] = (QRectF(x, y, 180, 80), {}, inf, None)
            self.paths.add((i, a["locacion"]))
        if ("exit", 0) in job.coords:
            x, y = job.coords["exit", 0]
            self.cards["EXIT"] = (QRectF(x, y, 150, 80), {}, inf, None)
        self.paths.update((r["locacion"], r["destino"]) for r in p.procesos if r["destino"])
        self.belts = {n: Belt(t, espacios(p, t)) for n, t in por_nombre(p).items()}
        self.slots = {key: slots_for(spec, (r.width(), r.height()), bool(icon and not icon.isNull()))
                      for key, (r, spec, _, icon) in self.cards.items()}
        self.bounds = QRectF()
        for rect, *_ in self.cards.values():
            self.bounds = self.bounds.united(rect)
        from .decor import bounds
        self.decorations = p.decoraciones
        self.initial = {n: d["inicial"] for n, d in p.variables.items()}
        for d in self.decorations:
            self.bounds = self.bounds.united(bounds(d))
        from .road import extent
        self.networks = p.redes
        self.vehicles = {n: (artwork(m["figura"] or None, {}), p.recursos[n]) for n, m in p.moviles.items()}
        self.places = {loc["id"]: self.cards[loc["nombre"]][0] for loc in p.locaciones}
        for red in self.networks.values():
            self.bounds = self.bounds.united(extent(red))
        # Recorridos por red, y pares de locaciones que ya no necesitan la línea directa.
        self.roads, self.carried, direct = {}, set(), set()
        for row in p.procesos:
            if not row["destino"]:
                continue
            pair = row["locacion"], row["destino"]
            with_ = acompanante(row["movimiento"])
            if with_ and not with_[1]:
                self.carried.add(pair)
                continue
            found = recorrido(p, row)
            if found is None:
                direct.add(pair)
                continue
            red, steps = p.redes[found[0]], found[1]
            uid = next(l["id"] for l in p.locaciones if l["nombre"] == pair[0])
            nodes = [red["accesos"][uid], *(step[2] for step in steps)]
            self.roads.setdefault((row["salida"] or row["entidad"], *pair),
                                  ([red["nodos"][n] for n in nodes], [step[3] for step in steps]))
        self.hidden = ({key[1:] for key in self.roads} | self.carried)-direct
        self.links = {}
        for a,b in self.paths:
            ra,rb = self.cards[a][0],self.cards[b][0]
            if a == b:
                pts = [ra.topLeft()+QPointF(32,0), ra.topLeft()+QPointF(32,-32),
                       ra.topRight()+QPointF(-32,-32),ra.topRight()+QPointF(-32,0)]
                self.bounds = self.bounds.united(ra.adjusted(0,-36,0,0))
            else:
                def border(rect,to):
                    v = to-rect.center()
                    return rect.center()+v/max(abs(v.x())*2/rect.width(),abs(v.y())*2/rect.height(),1e-9)
                # En una banda se entra por el principio y se sale por el final.
                ends = [self.belts[n].ends((r.width(),r.height()))[i]+r.topLeft() if n in self.belts else None
                        for n,r,i in ((a,ra,1),(b,rb,0))]
                pts = [ends[0] or border(ra,ends[1] or rb.center()), ends[1] or border(rb,ends[0] or ra.center())]
            self.links[a,b] = pts
        self.rewind()

    def route(self,src,dst,uid,inside=True,entity=None):
        if inside and (entity,src,dst) in self.roads:
            points, times = self.roads[entity,src,dst]
            return NetworkPath(self.anchor(src,uid),[QPointF(*p) for p in points],times,self.anchor(dst,uid,True))
        pts=self.links[src,dst]
        path=QPainterPath(self.anchor(src,uid) if inside else pts[0])
        for point in pts:
            path.lineTo(point)
        if inside:
            path.lineTo(self.anchor(dst,uid,True))
        return path

    @staticmethod
    def along(path,portion):
        if isinstance(path,NetworkPath):
            return path.at(portion)
        return path.pointAtPercent(path.percentAtLength(path.length()*portion))

    def snap_indicators(self):
        self.transitions.clear()
        self.pulse.stop()
        self.update()

    def update_lights(self):
        now = perf_counter()
        for k, (start, _, _) in list(self.transitions.items()):
            if now-start >= .16:
                del self.transitions[k]
        if not self.transitions:
            self.pulse.stop()
        self.update()

    @staticmethod
    def signal_values(n,cap):
        c = QColor("#fbbf24" if n >= cap else "#2dd4bf" if n else "#6585a8")
        return (min(1,n/cap),float(n>0),c.redF(),c.greenF(),c.blueF())

    def indicator(self,key,now):
        if key not in self.transitions:
            return self.signal_values(len(self.contents[key]),self.cards[key][2])
        start,old,new = self.transitions[key]
        t = min(1,max(0,(now-start)/.16))
        f = t*t*(3-2*t)
        return tuple(a+(b-a)*f for a,b in zip(old,new))

    def rewind(self):
        self.snap_indicators()
        self.instrumented = [key for key,(_,spec,_,_) in self.cards.items()
            if any(x[0] in ("Estado","Medidor") for x in spec.get("items",[]))]
        self.timed_arrivals = set()
        self.display_time = None
        self.travel = {}
        self.contents = {key: {} for key in self.cards}
        for belt in self.belts.values():
            belt.reset()
        self.index = self.exits = 0
        self.fraction = 0

    def at_time(self, target):
        moves = self.trace.moves
        if self.index and moves[self.index-1][0] > target:
            self.rewind()
        end = self.index
        while end < len(moves) and moves[end][0] <= target:
            end += 1
        self.seek(end)
        self.display_time = target
        self.fraction = 0

    def flashes(self):
        # Los movimientos instantáneos ya ocurrieron. Su rastro es solo visual.
        if self.display_time is None or self.display_time >= getattr(self,"visual_end",self.horizon):
            return {}
        span = getattr(self, "flash_span", self.horizon * .24 / REPLICA_SECONDS)
        paths = {}
        moves = self.trace.moves
        # Sobre una banda la pieza se dibuja en su posición real, sin rastro de cómo llegó.
        riding = {uid for name in self.belts for uid in self.contents[name]}
        for i in range(self.index-1, max(-1, self.index-129), -1):
            t, uid, src, dst, entity = moves[i]
            age = self.display_time-t
            if age >= span:
                break
            if uid in self.travel or uid in riding or i in self.trace.departures:
                continue
            if i in self.timed_arrivals or src == "" or dst == "":
                continue
            if uid in paths and paths[uid][0][0] != age/span:
                continue
            paths.setdefault(uid, []).append((age/span,src,dst,entity))
        return paths

    def seek(self, index):
        self.display_time = None
        if index < self.index:
            self.rewind()
        before = {k:len(self.contents[k]) for k in self.instrumented} if index!=self.index else {}
        for i in range(self.index, index):
            t, uid, src, dst, entity = self.trace.moves[i]
            if src in self.belts:
                self.belts[src].leave(t, uid, self.contents[src].get(uid, entity))
            if i in self.trace.departures:
                self.travel[uid] = (t, self.trace.departures[i], self.route(src,dst,uid,entity=entity),entity)
                self.contents[src].pop(uid, None)
                continue
            if self.travel.pop(uid, None) is not None:
                self.timed_arrivals.add(i)
            self.timed_arrivals.discard(i-128)
            # Un lugar vacío es ninguna parte: la pieza apareció o se unió a otra sin moverse.
            if src != "":
                self.contents[src].pop(uid, None)
            if dst == "EXIT":
                self.exits += 1
            elif dst != "":
                self.contents[dst][uid] = entity
                if dst in self.belts:
                    self.belts[dst].entered.setdefault(uid, t)
        self.index = index
        now = perf_counter()
        for key,n in before.items():
            count = len(self.contents[key])
            if n != count:
                cap = self.cards[key][2]
                old = self.indicator(key,now) if key in self.transitions else self.signal_values(n,cap)
                self.transitions[key] = (now,old,self.signal_values(count,cap))
                if not self.pulse.isActive():
                    self.pulse.start()
        self.update()

    def clock(self):
        if self.display_time is not None:
            return self.display_time
        t = self.trace.moves[self.index-1][0] if self.index else 0
        if self.index == len(self.trace.moves):
            return t if self.trace.truncated else self.horizon
        return t + self.fraction*(self.trace.moves[self.index][0]-t)

    @staticmethod
    def stamp(q, icon, rect):
        """Dibuja el icono al tamaño real en pantalla; reducir uno grande lo pixela."""
        side = max(1, round(rect.width()*q.deviceTransform().m11()))
        pix = icon.pixmap(QSize(side, side), 1.0)
        q.setRenderHint(QPainter.SmoothPixmapTransform)
        q.drawPixmap(rect, pix, QRectF(pix.rect()))

    def vehicle(self, q, pos, icon):
        if self.display_mode == "Esquemático" or icon is None or icon.isNull():
            q.setPen(QPen(QColor("#3b2506"), 2))
            q.setBrush(QColor("#fb923c"))
            q.drawRoundedRect(QRectF(pos.x()-10, pos.y()-8, 20, 16), 4, 4)
        else:
            self.stamp(q, icon, QRectF(pos.x()-24, pos.y()-28, 48, 48))

    @staticmethod
    def stopped(q, rect, state):
        """Oscurece la locación detenida y dice por qué."""
        q.save()
        q.setPen(QPen(QColor("#f87171" if state == 2 else "#a78bfa"), 2))
        q.setBrush(QColor(12, 22, 39, 120))
        q.drawRoundedRect(rect, 9, 9)
        text = "En falla" if state == 2 else "Fuera de turno"
        width = q.fontMetrics().horizontalAdvance(text)+18
        tag = QRectF(rect.center().x()-width/2, rect.top()-11, width, 21)
        q.setBrush(QColor("#7f1d1d" if state == 2 else "#4c3591"))
        q.drawRoundedRect(tag, 7, 7)
        q.setPen(QColor("white"))
        q.drawText(tag, Qt.AlignCenter, text)
        q.restore()

    def token(self, q, pos, entity):
        icon = self.icons[entity]
        if self.display_mode=="Esquemático" or icon.isNull():
            q.setPen(QPen(QColor("#072838"), 2))
            q.setBrush(QColor("#39e2cd"))
            q.drawEllipse(pos, 10, 10)
        else:
            self.stamp(q, icon, QRectF(pos.x()-12, pos.y()-12, 24, 24))

    def paint_belt(self, q, key, size, flashes, moving):
        belt, now = self.belts[key], self.clock()
        track = self.trace.belts.get(key) or Track()
        draw_belt(q, size, True, belt.phase(size, track, now), not track.is_on(now))
        for uid, entity, front, length in belt.positions(self.contents[key], track, now):
            if uid not in flashes and (not moving or moving[1] != uid or self.index in self.trace.departures):
                self.token(q, belt.point(size, front, length), entity)

    def anchor(self, key, uid, arriving=False):
        rect = self.cards[key][0]
        if isinstance(key, int) or key == "EXIT":
            return rect.center()
        if key in self.belts:
            return rect.topLeft()+self.belts[key].ends((rect.width(), rect.height()))[0 if arriving else 1]
        points = self.slots[key]
        index = len(self.contents[key]) if arriving else next(
            (i for i, k in enumerate(islice(self.contents[key], len(points))) if k == uid),
            len(points))
        return rect.topLeft() + points[min(index, len(points)-1)]

    def paintEvent(self, event):
        q = QPainter(self)
        q.fillRect(self.rect(), QColor("#0c1627"))
        if self.trace is None:
            q.end()
            return
        q.setRenderHint(QPainter.Antialiasing)
        factor = min((self.width()-20)/max(1,self.bounds.width()), (self.height()-20)/max(1,self.bounds.height()))
        q.translate(self.width()/2, self.height()/2)
        q.scale(max(0.01, factor), max(0.01, factor))
        q.translate(-self.bounds.center())
        if self.display_mode != "Esquemático":
            from .decor import draw, text_background
            for d in self.decorations:
                q.save()
                q.translate(d["x"],d["y"])
                value = self.trace.valor(d["text"], self.clock(), self.initial[d["text"]]) if d["kind"] == "Variable" else None
                draw(q,d,background=text_background(d,self.decorations,"#0c1627"),value=value)
                q.restore()
        for red in self.networks.values():
            draw_network(q, red, self.places, DARK)
        q.setPen(QPen(QColor("#5481b7"), 2, Qt.DashLine))
        for src, dst in self.paths-self.hidden:
            q.drawPath(self.route(src,dst,None,False))
        flashes = self.flashes()
        moving = self.trace.moves[self.index] if self.fraction and self.index < len(self.trace.moves) else None
        if moving and "" in moving[2:4]:
            moving = None
        for key, (rect, spec, cap, icon) in self.cards.items():
            q.save()
            q.translate(rect.topLeft())
            w, h = size = (rect.width(), rect.height())
            n = len(self.contents[key])
            color = QColor("#fbbf24" if n >= cap else "#2dd4bf" if n else "#6585a8")
            if self.display_mode=="Esquemático":
                icon, spec = None, {}
            if self.display_mode=="Gráfico" and not isinstance(key,int) and key!="EXIT":
                static = [a for a in spec.get("items",[]) if a[0] in ("Etiqueta","Correa / fila","Región")]
                symbol_view(q,size,icon,{"items":static},key,color, bool(n),
                            f"{n} / {int(cap) if cap != inf else 'INF'}")
            else:
                q.setPen(QPen(color, 2))
                q.setBrush(QColor("#1b2b43"))
                q.drawRoundedRect(QRectF(0, 0, w, h), 9, 9)
                static = [a for a in spec.get("items", []) if a[0] in ("Etiqueta","Correa / fila","Región")]
                render_card(q, icon, {"items": static}, surface=size)
                q.setPen(QColor("#edf6ff"))
                label = f"Arribo {key+1}" if isinstance(key, int) else key
                title_width = figure_box(size)[0]-16 if icon and not icon.isNull() else w-20
                q.drawText(QRectF(10, 5, title_width, 22), Qt.AlignVCenter,
                           q.fontMetrics().elidedText(label, Qt.ElideRight, int(title_width)))
                detail = f"{n} / {int(cap) if cap != inf else 'INF'}"
                if key == "EXIT":
                    detail = f"{self.exits} salidas"
                elif isinstance(key, int):
                    detail = "Entrada"
                q.setPen(color)
                if key in self.belts:
                    q.drawText(QRectF(10, 28, w-20, 20), Qt.AlignVCenter, detail)
                else:
                    q.drawText(QRectF(10, h-26, w-20, 22), Qt.AlignVCenter, detail)
            if key in self.belts:
                self.paint_belt(q, key, size, flashes, moving)
                q.restore()
                continue
            points = self.slots[key]
            level,brightness,r,g,blue = self.indicator(key,perf_counter())
            tint = QColor.fromRgbF(r,g,blue)
            for item in spec.get("items", []):
                x, y = item_to_card(item, size)
                if item[0] == "Estado":
                    q.save()
                    q.setPen(Qt.NoPen)
                    glow = QColor(tint)
                    for radius,opacity in ((11,.10),(8,.23)):
                        glow.setAlphaF(brightness*opacity)
                        q.setBrush(glow)
                        q.drawEllipse(QPointF(x,y),radius,radius)
                    q.setBrush(tint)
                    q.drawEllipse(QPointF(x,y),5+brightness,5+brightness)
                    q.restore()
                elif item[0] == "Contador":
                    q.fillRect(QRectF(x-20,y-9,40,18), QColor("#0c1627"))
                    q.drawText(QRectF(x-20,y-9,40,18), Qt.AlignCenter, str(n))
                elif item[0] == "Medidor":
                    a,b = item_extent(item, surface=size)
                    q.save()
                    q.setPen(Qt.NoPen)
                    q.setBrush(QColor("#0c1627"))
                    track = QRectF(x-a,y-b,2*a,2*b)
                    q.drawRoundedRect(track,min(a,b),min(a,b))
                    if cap == inf:
                        q.setPen(QColor("#edf6ff"))
                        q.drawText(track,Qt.AlignCenter,"∞")
                    elif level > 0:
                        fill = 2*b*level
                        radius = min(a,fill/2)
                        q.setBrush(tint)
                        q.drawRoundedRect(QRectF(x-a,y+b-fill,2*a,fill),radius,radius)
                    q.restore()
            for pos, (uid, entity) in zip(points, islice(self.contents[key].items(), len(points))):
                if uid not in flashes and (not moving or moving[1] != uid or self.index in self.trace.departures):
                    self.token(q, pos, entity)
            q.restore()
        for clase, key in self.trace.stops:
            state = self.trace.detenido("L", key, self.clock()) if clase == "L" else 0
            if state:
                self.stopped(q, self.cards[key][0], state)
        for uid, legs in flashes.items():
            legs.reverse()
            progress = legs[0][0]*len(legs)
            k = min(int(progress),len(legs)-1)
            _, src, dst, entity = legs[k]
            self.token(q, self.along(self.route(src,dst,uid,entity=entity),progress-k),entity)
        now = self.clock()
        loads = {}
        for (name, unit), _ in sorted(self.trace.units.items()):
            x, y, piece = self.trace.ubicacion((name, unit), now)
            icon, total = self.vehicles[name]
            # Las unidades que coinciden en un nodo se separan un poco.
            pos = QPointF(x+(unit-(total-1)/2)*min(16, 60/total), y)
            if piece is not None and piece in self.travel:
                loads[piece] = pos
            self.vehicle(q, pos, icon)
        for uid, pos in loads.items():
            self.token(q, pos+QPointF(0, -25), self.travel[uid][3])
        for uid, (start, end, path, kind) in self.travel.items():
            if uid in loads:
                continue
            ratio = min(1, max(0, (now-start)/(end-start))) if end > start else 1
            self.token(q, self.along(path,ratio), kind)
        if moving and moving[1] not in self.travel and self.index not in self.trace.departures:
            _, uid, src, dst, entity = moving
            self.token(q, self.along(self.route(src,dst,uid,entity=entity),self.fraction), entity)
        q.end()


from ..icons import make_icon
from ..widgets.controls import square_button


def play_state(button, running):
    text = "Pausa" if running else "Reproducir"
    button.setAccessibleName(text)
    button.setToolTip(text)
    button.setIcon(make_icon("pause" if running else "play", "#ffffff"))


def day_time(project, t):
    """Día y hora junto al reloj, solo en modelos con turnos."""
    return f"  ({fecha(project, t)})" if project.turnos else ""


class Replay(QWidget):
    def __init__(self):
        super().__init__()
        layout = QVBoxLayout(self)
        self.resources = ResourceStrip()
        layout.addWidget(self.resources)
        self.stage = Stage()
        layout.addWidget(self.stage, 1)
        self.info = QLabel()
        self.info.setWordWrap(True)
        layout.addWidget(self.info)
        self.slider = Timeline()
        self.slider.sliderPressed.connect(self.pause)
        self.slider.valueChanged.connect(self.scrub)
        layout.addWidget(self.slider)
        line = QHBoxLayout()
        self.toggle = square_button("Reproducir","play",accent=True)
        self.toggle.clicked.connect(lambda: self.pause() if self.timer.isActive() else self.play())
        line.addWidget(self.toggle)
        for name, fn in (("Reiniciar", lambda: self.jump(0)), ("Paso", self.step)):
            button = square_button(name,"step" if name=="Paso" else "graph_reset")
            button.clicked.connect(fn)
            line.addWidget(button)
        self.replica = Selector()
        self.replica.setMinimumWidth(196)
        self.replica.setAccessibleName("Réplica de la animación")
        self.replica.currentIndexChanged.connect(self.select_replica)
        self.traces = []
        self.speed = Speed()
        line.addSpacing(8)
        line.addWidget(self.speed)
        line.addStretch()
        self.display = selector()
        self.display.currentTextChanged.connect(self.set_display)
        line.addWidget(self.display)
        line.addWidget(self.replica)
        layout.addLayout(line)
        self.timer = QTimer(self)
        self.frames = FrameClock()
        self.timer.setTimerType(Qt.PreciseTimer)
        self.timer.setInterval(FRAME_MS)
        self.timer.timeout.connect(self.tick)

    def reset(self):
        self.pause()
        for trace in self.traces:
            trace.moves.close()
        self.traces = []
        self.stage.travel = {}
        self.stage.trace = None
        self.stage.icons = {}
        self.stage.cards = {}
        self.stage.contents = {}

    def load(self, job):
        self.resources.load(job.project.recursos, job.project.disponibilidad["recursos"])
        self.project = job.project
        self.stage.load(job)
        self.display.setCurrentText(self.stage.display_mode)
        self.precision = job.precision
        self.minutes = job.minutes
        self.scale, self.unit = job.scale, job.unit
        self.windows = [Activity(job,i) for i in range(len(job.traces))]
        self.traces = job.traces
        self.replica.blockSignals(True)
        self.replica.clear()
        for i in range(len(self.traces)):
            self.replica.addItem(f"Réplica {i+1}  ·  Semilla {job.seed+i}")
        self.replica.blockSignals(False)
        self.select_replica(0)

    def set_display(self, mode):
        self.stage.display_mode = mode
        self.stage.update()

    def select_replica(self,i):
        if not 0<=i<len(self.traces):
            return
        self.pause()
        self.window_time = w = self.windows[i]
        self.stage.visual_end = w.end
        self.stage.flash_span = (w.end-w.start)*.24/w.seconds
        self.stage.trace = self.traces[i]
        self.stage.rewind()
        self.slider.blockSignals(True)
        self.slider.setRange(0, 100000)
        self.slider.blockSignals(False)
        self.jump(0)

    def hideEvent(self, event):
        self.pause()
        super().hideEvent(event)

    def pause(self):
        self.timer.stop()
        play_state(self.toggle,False)

    def play(self):
        if self.stage.trace is None:
            return
        if self.stage.clock() >= self.window_time.end:
            self.jump(0)
        play_state(self.toggle,True)
        self.frames.start()
        self.timer.start()

    def step(self):
        if self.stage.index < len(self.stage.trace.moves):
            self.jump(self.stage.index+1)
        else:
            self.scrub(self.slider.maximum())

    def jump(self, index):
        self.pause()
        moves = self.stage.trace.moves
        self.stage.fraction = 0
        self.stage.seek(index)
        self.stage.snap_indicators()
        self.instant_done = bool(index)
        self.stage.display_time = moves[index-1][0] if index else self.window_time.start
        self.refresh()

    def scrub(self, value):
        self.pause()
        w = self.window_time
        target = w.end if value == self.slider.maximum() else w.start+(w.end-w.start)*value/self.slider.maximum()
        if value == 0:
            self.jump(0)
            return
        self.stage.at_time(target)
        self.stage.snap_indicators()
        self.refresh()

    def tick(self):
        stage = self.stage
        if stage.trace is None:
            self.pause()
            return
        if self.window_time.start == self.window_time.end and not self.instant_done:
            stage.at_time(self.window_time.end)
            self.instant_done = True
            self.refresh()
            return
        if stage.clock() >= self.window_time.end:
            if self.replica.currentIndex()+1 < len(self.traces):
                self.replica.setCurrentIndex(self.replica.currentIndex()+1)
                self.play()
            else:
                self.pause()
            return
        stage.at_time(self.window_time.advance(stage.clock(),self.frames.seconds(),self.speed.currentData()))
        self.refresh()
        if stage.clock() >= self.window_time.end and self.replica.currentIndex()+1 == len(self.traces):
            self.pause()

    def refresh(self):
        i, trace = self.stage.index, self.stage.trace
        t = self.stage.clock()
        w = self.window_time
        ratio = w.ratio(t) if w.start != w.end or self.instant_done else 0.
        self.resources.show_state(self.stage)
        self.slider.set_progress(ratio)
        end = " · Registro parcial" if trace.truncated else ""
        self.info.setText(f"Réplica {self.replica.currentIndex()+1} de {len(self.traces)}   ·   {w.label(self.scale,self.unit,self.precision)}Reloj {t/self.scale:.{self.precision}f} / {self.minutes/self.scale:g} {self.unit}{day_time(self.project, t)}   ·   Movimiento {i} de {len(trace.moves)}"
                          f"   ·   Salidas {self.stage.exits}{end}   ·   {int(100*ratio)} %")

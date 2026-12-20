"""Reproducción de movimientos registrados y gráficas de resultados."""
from itertools import islice
from statistics import mean
from math import inf

from PySide6.QtCore import Qt, QTimer, QRectF, QPointF, QPropertyAnimation, QEasingCurve
from PySide6.QtGui import QColor, QPainter, QPen
from PySide6.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, QFrame,
                               QPushButton, QLabel, QSlider, QScrollArea)

from ...models.graphics import figure_box, card_size, item_extent, item_to_card
from ..widgets.composer import artwork, render_card


class Trace:
    def __init__(self, limit=50000):
        self.limit = limit
        self.moves = []
        self.truncated = False

    def __call__(self, *move):
        if len(self.moves) < self.limit:
            self.moves.append(move)
        else:
            self.truncated = True


class Series(QWidget):
    def __init__(self):
        super().__init__()
        self.data = []
        self.percent = False

    def paintEvent(self, event):
        q = QPainter(self)
        q.setRenderHint(QPainter.Antialiasing)
        q.fillRect(self.rect(), QColor("#111e32"))
        q.setPen(QColor("#c9def5"))
        if not self.data:
            q.drawText(self.rect(), Qt.AlignCenter, "Sin datos para esta métrica")
            q.end()
            return
        left = min(145, self.width() // 3)
        span = max(10, self.width()-left-104)
        top = 32
        maximum = 100 if self.percent else max(1, max(v or 0 for _, v in self.data))
        for i in range(3):
            x = left + span*i/2
            q.setPen(QColor("#91aac5"))
            q.drawText(QRectF(x-44, 3, 88, 24), Qt.AlignCenter, f"{maximum*i/2:,.2f}")
            q.setPen(QColor("#263954"))
            q.drawLine(QPointF(x, top), QPointF(x, self.height()-14))
        for i, (label, value) in enumerate(self.data):
            y = top + i*34
            q.setPen(QColor("#dbeafe"))
            q.drawText(QRectF(12, y, left-20, 34), Qt.AlignVCenter,
                       q.fontMetrics().elidedText(label, Qt.ElideRight, left-20))
            width = span*(value or 0)/maximum
            q.setPen(Qt.NoPen)
            q.setBrush(QColor("#2dd4bf" if self.percent else "#60a5fa"))
            q.drawRoundedRect(QRectF(left, y+6, width, 22), 4, 4)
            q.setPen(QColor("#e2efff"))
            text = "—" if value is None else f"{value:,.2f}" + (" %" if self.percent else "")
            q.drawText(QRectF(left+width+7, y, 96, 34), Qt.AlignVCenter, text)
        q.end()


class Speed(QWidget):
    """Velocidades siempre visibles, con una única selección."""
    def __init__(self):
        super().__init__()
        from PySide6.QtWidgets import QButtonGroup
        self.group = QButtonGroup(self)
        self.values = (0.5, 1, 2, 5, 10)
        self.setFixedSize(248, 38)
        self.track = QFrame(self)
        self.track.setGeometry(self.rect())
        self.track.setStyleSheet("background:#101c30;border:1px solid #354960;border-radius:10px")
        self.marker = QFrame(self.track)
        self.marker.setStyleSheet("background:#23548c;border:1px solid #62acff;border-radius:7px")
        self.slide = QPropertyAnimation(self.marker, b"pos", self)
        self.slide.setEasingCurve(QEasingCurve.OutCubic)
        self.slide.setDuration(180)
        layout = QHBoxLayout(self.track)
        layout.setContentsMargins(4, 4, 4, 4)
        layout.setSpacing(0)
        for i, value in enumerate(self.values):
            button = QPushButton(f"{value:g}×")
            button.setAccessibleName(f"Velocidad {value:g} por movimiento")
            button.setToolTip(button.accessibleName())
            button.setCheckable(True)
            button.setFixedSize(48, 30)
            button.setCursor(Qt.PointingHandCursor)
            button.setStyleSheet("""
                QPushButton {background:transparent;color:#bcd2eb;padding:0;border:0;border-radius:7px;}
                QPushButton:hover:!checked {background:#135968;color:white;}
                QPushButton:checked {color:white;font-weight:600;}
                QPushButton:focus {border:1px solid #8adfe8;}
            """)
            self.group.addButton(button, i)
            button.setChecked(i == 1)
            layout.addWidget(button)
        layout.activate()
        self.marker.setGeometry(self.group.checkedButton().geometry())
        self.group.buttonToggled.connect(self.select)

    def select(self, button, checked):
        if checked:
            self.slide.stop()
            self.slide.setStartValue(self.marker.pos())
            self.slide.setEndValue(button.pos())
            self.slide.start()

    def showEvent(self, event):
        super().showEvent(event)
        self.slide.stop()
        self.marker.setGeometry(self.group.checkedButton().geometry())

    def currentData(self):
        return self.values[self.group.checkedId()]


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
        self.setMinimumHeight(100)
        self.trace = None

    def load(self, job):
        p = job.project
        self.trace = job.trace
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
        self.paths.update((r["locacion"], r["destino"]) for r in p.procesos)
        self.slots = {key: slots_for(spec, (r.width(), r.height()), bool(icon and not icon.isNull()))
                      for key, (r, spec, _, icon) in self.cards.items()}
        self.bounds = QRectF()
        for rect, *_ in self.cards.values():
            self.bounds = self.bounds.united(rect)
        self.rewind()

    def rewind(self):
        self.contents = {key: {} for key in self.cards}
        self.index = self.exits = 0
        self.fraction = 0

    def seek(self, index):
        if index < self.index:
            self.rewind()
        for i in range(self.index, index):
            _, uid, src, dst, entity = self.trace.moves[i]
            self.contents[src].pop(uid, None)
            if dst == "EXIT":
                self.exits += 1
            else:
                self.contents[dst][uid] = entity
        self.index = index
        self.update()

    def token(self, q, pos, entity):
        icon = self.icons[entity]
        if icon.isNull():
            q.setPen(QPen(QColor("#072838"), 2))
            q.setBrush(QColor("#39e2cd"))
            q.drawEllipse(pos, 10, 10)
        else:
            pix = icon.pixmap(64, 64)
            q.setRenderHint(QPainter.SmoothPixmapTransform)
            q.drawPixmap(QRectF(pos.x()-12,pos.y()-12,24,24), pix, QRectF(pix.rect()))

    def anchor(self, key, uid, arriving=False):
        rect = self.cards[key][0]
        if isinstance(key, int) or key == "EXIT":
            return rect.center()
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
        q.setPen(QPen(QColor("#5481b7"), 2, Qt.DashLine))
        for src, dst in self.paths:
            q.drawLine(self.cards[src][0].center(), self.cards[dst][0].center())
        moving = self.trace.moves[self.index] if self.fraction and self.index < len(self.trace.moves) else None
        for key, (rect, spec, cap, icon) in self.cards.items():
            q.save()
            q.translate(rect.topLeft())
            w, h = size = (rect.width(), rect.height())
            n = len(self.contents[key])
            color = QColor("#fbbf24" if n >= cap else "#2dd4bf" if n else "#6585a8")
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
            q.drawText(QRectF(10, h-26, w-20, 22), Qt.AlignVCenter, detail)
            points = self.slots[key]
            for item in spec.get("items", []):
                x, y = item_to_card(item, size)
                if item[0] == "Estado":
                    q.setBrush(color)
                    q.drawEllipse(QPointF(x,y), 6, 6)
                elif item[0] == "Contador":
                    q.fillRect(QRectF(x-20,y-9,40,18), QColor("#0c1627"))
                    q.drawText(QRectF(x-20,y-9,40,18), Qt.AlignCenter, str(n))
                elif item[0] == "Medidor":
                    a,b = item_extent(item, surface=size)
                    q.fillRect(QRectF(x-a,y-b,2*a,2*b), QColor("#0c1627"))
                    if cap == inf:
                        q.drawText(QRectF(x-a,y-b,2*a,2*b), Qt.AlignCenter, "∞")
                    else:
                        fill = 2*b*n/cap
                        q.fillRect(QRectF(x-a,y+b-fill,2*a,fill), color)
            for pos, (uid, entity) in zip(points, islice(self.contents[key].items(), len(points))):
                if not moving or moving[1] != uid:
                    self.token(q, pos, entity)
            q.restore()
        if moving:
            _, uid, src, dst, entity = moving
            a, b = self.anchor(src, uid), self.anchor(dst, uid, True)
            self.token(q, a+(b-a)*self.fraction, entity)
        q.end()


class Replay(QWidget):
    def __init__(self):
        super().__init__()
        layout = QVBoxLayout(self)
        self.stage = Stage()
        layout.addWidget(self.stage, 1)
        self.info = QLabel()
        self.info.setWordWrap(True)
        layout.addWidget(self.info)
        self.slider = QSlider(Qt.Horizontal)
        self.slider.valueChanged.connect(self.jump)
        layout.addWidget(self.slider)
        line = QHBoxLayout()
        self.toggle = QPushButton("Reproducir")
        self.toggle.clicked.connect(lambda: self.pause() if self.timer.isActive() else self.play())
        line.addWidget(self.toggle)
        for name, fn in (("Reiniciar", lambda: self.jump(0)), ("Paso", self.step)):
            button = QPushButton(name)
            button.clicked.connect(fn)
            line.addWidget(button)
        self.speed = Speed()
        line.addSpacing(8)
        line.addWidget(self.speed)
        line.addStretch()
        layout.addLayout(line)
        self.timer = QTimer(self)
        self.timer.setInterval(25)
        self.timer.timeout.connect(self.tick)

    def reset(self):
        self.pause()
        self.stage.trace = None
        self.stage.icons = {}
        self.stage.cards = {}
        self.stage.contents = {}

    def load(self, job):
        self.stage.load(job)
        self.precision = job.precision
        self.minutes = job.minutes
        self.slider.setRange(0, len(job.trace.moves))
        self.jump(0)

    def hideEvent(self, event):
        self.pause()
        super().hideEvent(event)

    def pause(self):
        self.timer.stop()
        self.toggle.setText("Reproducir")

    def play(self):
        if not self.stage.trace or not self.stage.trace.moves:
            return
        if self.stage.index == self.slider.maximum():
            self.jump(0)
        self.toggle.setText("Pausa")
        self.timer.start()

    def step(self):
        self.jump(min(self.slider.maximum(), self.stage.index+1))

    def jump(self, index):
        self.pause()
        self.stage.fraction = 0
        self.stage.seek(index)
        self.refresh()

    def tick(self):
        stage = self.stage
        if stage.trace is None or stage.index >= len(stage.trace.moves):
            self.pause()
            return
        stage.fraction += self.speed.currentData()/20
        if stage.fraction >= 1:
            stage.fraction = 0
            stage.seek(stage.index+1)
            self.refresh()
            if stage.index == self.slider.maximum():
                self.pause()
        stage.update()

    def refresh(self):
        i, trace = self.stage.index, self.stage.trace
        self.slider.blockSignals(True)
        self.slider.setValue(i)
        self.slider.blockSignals(False)
        t = trace.moves[i-1][0] if i else 0
        if i == len(trace.moves) and not trace.truncated:
            t = self.minutes
        end = " · Registro parcial" if trace.truncated else ""
        self.info.setText(f"Réplica 1   ·   Reloj {t:.{self.precision}f} min   ·   Movimiento {i} de {len(trace.moves)}"
                          f"   ·   Salidas {self.stage.exits}{end}   ·   Velocidad por movimiento")

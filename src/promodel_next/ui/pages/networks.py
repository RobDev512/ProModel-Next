"""Página Redes de caminos: trazo, tramos, accesos y uso en las rutas."""
from math import hypot
import re

from PySide6.QtCore import QPointF, QRectF, QSize, Qt, Signal
from PySide6.QtGui import QColor, QPainter, QPen
from PySide6.QtWidgets import (QAbstractItemView, QButtonGroup, QHBoxLayout, QHeaderView, QLabel, QLineEdit,
    QMessageBox, QPushButton, QTableWidget, QTableWidgetItem, QVBoxLayout, QWidget)

from ...models import redes
from ...models.moviles import limpiar_bases
from ..theme import PALETTES
from ..widgets.gallery import Selector
from .resources import CellEditor
from .road import border, draw_network, extent, tones

SNAP = redes.CUADRO/2
HINTS = {
    "Dibujar": "Haz clic en una locación o en el plano para poner nodos; cada clic une el nodo con el anterior. "
               "Clic derecho o Esc termina el trazo.",
    "Mover": "Arrastra un nodo para moverlo o el fondo para desplazar el plano. Supr elimina lo seleccionado.",
    "Borrar": "Haz clic en un nodo o en un tramo para eliminarlo.",
}


class Plan(QWidget):
    """Plano con las locaciones de fondo. Los cambios se avisan al terminar cada gesto."""
    changed = Signal()
    selected = Signal()

    def __init__(self):
        super().__init__()
        self.setMouseTracking(True)
        self.setFocusPolicy(Qt.StrongFocus)
        self.setMinimumSize(260, 220)
        self.setAccessibleName("Plano de la red")
        self.colors = PALETTES["dark"]
        self.red, self.others, self.places = None, [], []
        self.mode = "Dibujar"
        self.node = self.segment = self.active = None
        self.cursor = self.drag = None
        self.moved = False
        self.scale, self.origin = 1., QPointF(20, 20)
        self.pending_fit = True

    # -------------------------------------------------------- vista

    def load(self, red, others, places):
        self.red, self.others, self.places = red, others, places
        nodes = red["nodos"] if red else {}
        self.node = self.node if self.node in nodes else None
        self.active = self.active if self.active in nodes else None
        self.segment = self.segment if red and self.segment is not None and self.segment < len(red["tramos"]) else None
        self.update()

    def forget(self):
        self.node = self.segment = self.active = self.drag = None

    def scene(self, pos):
        return (QPointF(pos)-self.origin)/self.scale

    def fit(self):
        box = QRectF()
        for _, _, rect in self.places:
            box = box.united(rect)
        for red in [*self.others, *([self.red] if self.red else [])]:
            box = box.united(extent(red))
        if box.isEmpty():
            box = QRectF(0, 0, 600, 400)
        box = box.adjusted(-50, -50, 50, 50)
        self.scale = min(1.5, max(.1, min(self.width()/box.width(), self.height()/box.height())))
        self.origin = QPointF(self.width()/2, self.height()/2)-box.center()*self.scale
        self.pending_fit = False
        self.update()

    def showEvent(self, event):
        super().showEvent(event)
        if self.pending_fit:
            self.fit()

    def resizeEvent(self, event):
        super().resizeEvent(event)
        if event.oldSize().width() > 0:
            grown = event.size()-event.oldSize()
            self.origin += QPointF(grown.width()/2, grown.height()/2)
        if self.isVisible() and self.pending_fit:
            self.fit()

    def wheelEvent(self, event):
        steps = event.angleDelta().y()/120
        if steps:
            pos, fixed = event.position(), self.scene(event.position())
            self.scale = min(4., max(.1, self.scale*1.15**steps))
            self.origin = pos-fixed*self.scale
            self.update()
        event.accept()

    # -------------------------------------------------------- búsqueda

    def node_at(self, p):
        near = [(hypot(x-p.x(), y-p.y()), n) for n, (x, y) in self.red["nodos"].items()]
        distance, name = min(near, default=(1e9, None))
        return name if distance <= max(10, 9/self.scale) else None

    def segment_at(self, p):
        best = max(8, 7/self.scale), None
        for i, t in enumerate(self.red["tramos"]):
            a, b = (QPointF(*self.red["nodos"][t[k]]) for k in ("desde", "hasta"))
            v, w = b-a, p-a
            length = QPointF.dotProduct(v, v) or 1
            gap = w-v*min(1., max(0., QPointF.dotProduct(w, v)/length))
            distance = hypot(gap.x(), gap.y())
            if distance < best[0]:
                best = distance, i
        return best[1]

    def place_at(self, p):
        return next(((uid, rect) for uid, _, rect in reversed(self.places) if rect.contains(p)), None)

    # -------------------------------------------------------- ratón y teclado

    def target(self, p):
        """Nodo sobre el que cae el clic; lo crea en el fondo, en una locación o partiendo un tramo."""
        name = self.node_at(p)
        if name:
            return name
        place = self.place_at(p)
        if place:
            uid, rect = place
            if uid in self.red["accesos"]:
                return self.red["accesos"][uid]
            # En el borde más cercano al clic, para que la red rodee la tarjeta.
            sides = ((p.x()-rect.left(), QPointF(rect.left(), p.y())), (rect.right()-p.x(), QPointF(rect.right(), p.y())),
                     (p.y()-rect.top(), QPointF(p.x(), rect.top())), (rect.bottom()-p.y(), QPointF(p.x(), rect.bottom())))
            edge = min(sides, key=lambda s: s[0])[1]
            return redes.agregar_nodo(self.red, edge.x(), edge.y(), uid)
        segment = self.segment_at(p)
        if segment is not None:
            return redes.partir(self.red, segment, p.x(), p.y())
        return redes.agregar_nodo(self.red, round(p.x()/SNAP)*SNAP, round(p.y()/SNAP)*SNAP)

    def mousePressEvent(self, event):
        self.setFocus()
        p = self.scene(event.position())
        if self.red is None:
            return
        if event.button() == Qt.MiddleButton:
            self.drag = "vista", event.position()
            return
        if event.button() == Qt.RightButton:
            self.finish()
            return
        if event.button() != Qt.LeftButton:
            return
        if self.mode == "Dibujar":
            if len(self.red["nodos"]) >= redes.MAX_NODOS or len(self.red["tramos"]) >= redes.MAX_TRAMOS:
                return
            before = (len(self.red["nodos"]), len(self.red["tramos"]))
            name = self.target(p)
            if self.active:
                redes.unir(self.red, self.active, name)
            self.active = self.node = name
            self.segment = None
            self.selected.emit()
            if before != (len(self.red["nodos"]), len(self.red["tramos"])):
                self.changed.emit()
            self.update()
            return
        self.node = self.node_at(p)
        self.segment = None if self.node else self.segment_at(p)
        self.selected.emit()
        if self.mode == "Borrar":
            self.remove()
        else:
            self.drag = ("nodo", self.node) if self.node else ("vista", event.position())
            self.moved = False
        self.update()

    def mouseMoveEvent(self, event):
        self.cursor = event.position()
        if self.drag and self.drag[0] == "vista":
            self.origin += event.position()-self.drag[1]
            self.drag = "vista", event.position()
        elif self.drag and self.red:
            p = self.scene(event.position())
            place = [round(p.x()/SNAP)*SNAP, round(p.y()/SNAP)*SNAP]
            if self.red["nodos"][self.drag[1]] != place:
                self.red["nodos"][self.drag[1]] = place
                redes.remedir(self.red)
                self.moved = True
        self.update()

    def mouseReleaseEvent(self, event):
        self.drag = None
        if self.moved:
            self.moved = False
            self.changed.emit()

    def leaveEvent(self, event):
        self.cursor = None
        self.update()

    def keyPressEvent(self, event):
        if event.key() == Qt.Key_Escape and self.active:
            self.finish()
        elif event.key() in (Qt.Key_Delete, Qt.Key_Backspace) and (self.node or self.segment is not None):
            self.remove()
        else:
            super().keyPressEvent(event)

    def finish(self):
        self.active = None
        self.update()

    def remove(self):
        if self.node:
            redes.quitar_nodo(self.red, self.node)
        elif self.segment is not None:
            del self.red["tramos"][self.segment]
        else:
            return
        self.forget()
        self.selected.emit()
        self.changed.emit()
        self.update()

    # -------------------------------------------------------- dibujo

    def paintEvent(self, event):
        q = QPainter(self)
        q.setRenderHint(QPainter.Antialiasing)
        q.fillRect(self.rect(), QColor(self.colors["background"]))
        q.translate(self.origin)
        q.scale(self.scale, self.scale)
        area = QRectF(self.scene(QPointF(0, 0)), self.scene(QPointF(self.width(), self.height())))
        step = redes.CUADRO*(1 if self.scale > .4 else 4)
        pen = QPen(QColor(self.colors["border"]), 1)
        pen.setCosmetic(True)
        q.setPen(pen)
        q.setOpacity(.55)
        x = area.left()//step*step
        while x < area.right():
            q.drawLine(QPointF(x, area.top()), QPointF(x, area.bottom()))
            x += step
        y = area.top()//step*step
        while y < area.bottom():
            q.drawLine(QPointF(area.left(), y), QPointF(area.right(), y))
            y += step
        q.setOpacity(1)
        boxes = {uid: rect for uid, _, rect in self.places}
        tone = tones(self.colors["background"])
        for uid, name, rect in self.places:
            linked = self.red and uid in self.red["accesos"]
            q.setPen(QPen(QColor(tone["access"] if linked else self.colors["border"]), 1.6))
            q.setBrush(QColor(self.colors["surface"]))
            q.drawRoundedRect(rect, 9, 9)
            q.setPen(QColor(self.colors["text"]))
            q.drawText(rect.adjusted(10, 6, -10, -6), Qt.AlignCenter | Qt.TextWordWrap, name)
        for red in self.others:
            draw_network(q, red, boxes, tone, faded=True)
        if self.red:
            draw_network(q, self.red, boxes, tone, labels=True, node=self.node, segment=self.segment)
            if self.mode == "Dibujar" and self.active and self.cursor is not None:
                q.setPen(QPen(QColor(self.colors["accent"]), 2, Qt.DashLine))
                q.drawLine(QPointF(*self.red["nodos"][self.active]), self.scene(self.cursor))
        q.resetTransform()
        q.setPen(QPen(QColor(self.colors["border"]), 1))
        q.setBrush(Qt.NoBrush)
        q.drawRect(self.rect().adjusted(0, 0, -1, -1))
        q.end()


def number(text, label, top=1_000_000_000):
    text = text.strip().replace("%", "").replace(",", ".")
    if not re.fullmatch(r"\d+(?:\.\d+)?", text) or not 0 < float(text) <= top:
        raise ValueError(f"{label}: escribe un número mayor que cero, hasta {top:,}.")
    return float(text)


class NetworksPage(QWidget):
    changed = Signal()

    def __init__(self, title, locate):
        super().__init__()
        self.locate = locate  # posiciones de las locaciones en el lienzo gráfico
        self.project = self.current = None
        self.loading = False
        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 20, 24, 14)
        layout.setSpacing(9)
        layout.addWidget(title)
        bar = QHBoxLayout()
        bar.setSpacing(8)
        self.picker = Selector()
        self.picker.setMinimumWidth(130)
        self.picker.setAccessibleName("Red de caminos")
        self.picker.currentIndexChanged.connect(self.pick)
        self.add_button = QPushButton("Nueva red")
        self.add_button.clicked.connect(self.add)
        self.name = QLineEdit()
        self.name.setAccessibleName("Nombre de la red")
        self.name.setToolTip("Escribe otro nombre y pulsa Enter. Las rutas que usan la red se actualizan.")
        self.name.editingFinished.connect(self.rename)
        self.scale = QLineEdit()
        self.scale.setFixedWidth(64)
        self.scale.setAccessibleName("Distancia por cuadro")
        self.scale.setToolTip("Distancia real de un cuadro del plano. Al cambiarla se miden otra vez los tramos automáticos.")
        self.scale.editingFinished.connect(self.rescale)
        self.unit = QLabel()
        self.remove_button = QPushButton("Eliminar red")
        self.remove_button.clicked.connect(self.remove)
        bar.addWidget(self.picker)
        bar.addWidget(self.add_button)
        bar.addWidget(QLabel("Nombre"))
        bar.addWidget(self.name, 1)
        bar.addWidget(QLabel("Un cuadro ="))
        bar.addWidget(self.scale)
        bar.addWidget(self.unit)
        bar.addWidget(self.remove_button)
        layout.addLayout(bar)

        tools = QHBoxLayout()
        tools.setSpacing(6)
        self.tools = QButtonGroup(self)
        self.modes = {}
        for text in HINTS:
            button = QPushButton(text)
            button.setCheckable(True)
            button.setObjectName("roadTool")
            button.setStyleSheet("QPushButton#roadTool:checked {background:#245695;color:white;}")
            button.setToolTip(HINTS[text])
            button.clicked.connect(lambda _=False, t=text: self.set_mode(t))
            self.tools.addButton(button)
            self.modes[text] = button
            tools.addWidget(button)
        fit = QPushButton("Ajustar vista")
        fit.clicked.connect(lambda: self.plan.fit())
        tools.addWidget(fit)
        tools.addStretch()
        self.apply_button = QPushButton()
        self.apply_button.setToolTip("Escribe MOVE ON en las rutas sin movimiento cuyas dos locaciones están conectadas a esta red.")
        self.apply_button.clicked.connect(self.apply_routes)
        tools.addWidget(self.apply_button)
        layout.addLayout(tools)

        body = QHBoxLayout()
        body.setSpacing(12)
        self.plan = Plan()
        self.plan.changed.connect(self.edited)
        self.plan.selected.connect(self.show_selection)
        body.addWidget(self.plan, 1)
        side = QVBoxLayout()
        side.setSpacing(6)
        self.segments = self.table(("Tramo", "Distancia", "Vel. %", "Sentido"))
        self.segments.setItemDelegate(CellEditor(self.segments))
        self.segments.setEditTriggers(QAbstractItemView.DoubleClicked | QAbstractItemView.EditKeyPressed
                                      | QAbstractItemView.AnyKeyPressed)
        self.segments.itemChanged.connect(self.edit_segment)
        self.segments.cellClicked.connect(self.click_segment)
        self.segments.horizontalHeaderItem(1).setToolTip("Doble clic para escribirla. Vacía vuelve a medirse del plano.")
        self.segments.horizontalHeaderItem(2).setToolTip("Porcentaje de la velocidad de la entidad en ese tramo.")
        self.segments.horizontalHeaderItem(3).setToolTip("Haz clic para cambiar el sentido.")
        self.accesses = self.table(("Locación", "Nodo de acceso"))
        self.accesses.setEditTriggers(QAbstractItemView.NoEditTriggers)
        for text, table, stretch in (("Tramos", self.segments, 3), ("Accesos", self.accesses, 2)):
            heading = QLabel(text)
            heading.setObjectName("roadHeading")
            heading.setStyleSheet("QLabel#roadHeading {font-size:15px;font-weight:600;}")
            side.addWidget(heading)
            side.addWidget(table, stretch)
        panel = QWidget()
        panel.setFixedWidth(326)
        side.setContentsMargins(0, 0, 0, 0)
        panel.setLayout(side)
        body.addWidget(panel)
        layout.addLayout(body, 1)
        self.status = QLabel()
        self.status.setObjectName("roadStatus")
        self.status.setWordWrap(True)
        self.status.setTextFormat(Qt.PlainText)
        self.status.setMinimumHeight(3*self.status.fontMetrics().lineSpacing()+2)
        layout.addWidget(self.status)
        self.set_mode("Dibujar")
        self.set_project(None)

    def table(self, headers):
        table = QTableWidget(0, len(headers))
        table.setHorizontalHeaderLabels(headers)
        table.verticalHeader().hide()
        table.verticalHeader().setDefaultSectionSize(34)
        table.setAlternatingRowColors(True)
        table.setSelectionBehavior(QAbstractItemView.SelectRows)
        table.setSelectionMode(QAbstractItemView.SingleSelection)
        header = table.horizontalHeader()
        header.setMinimumSectionSize(50)
        header.setSectionResizeMode(QHeaderView.Stretch)
        return table

    # -------------------------------------------------------- carga

    @property
    def red(self):
        return self.project.redes.get(self.current) if self.project else None

    def set_theme(self, mode):
        self.plan.colors = PALETTES.get(mode, PALETTES["dark"])
        self.plan.update()

    def set_project(self, project):
        if project is not self.project:
            self.current = None
            self.plan.forget()
            self.plan.pending_fit = True
        self.project = project
        names = list(project.redes) if project else []
        if self.current not in names:
            self.current = names[0] if names else None
            self.plan.forget()
        self.refresh()

    def refresh(self):
        self.loading = True
        try:
            project, red = self.project, self.red
            names = list(project.redes) if project else []
            self.picker.clear()
            self.picker.addItems(names or ["Sin redes"])
            self.picker.setCurrentIndex(names.index(self.current) if red else 0)
            self.add_button.setEnabled(project is not None)
            for control in (self.picker, self.name, self.scale, self.remove_button, self.segments, self.accesses,
                            *self.modes.values()):
                control.setEnabled(red is not None)
            self.name.setText(self.current or "")
            self.scale.setText(f"{red['escala']:g}" if red else "")
            self.unit.setText(project.unidades_distancia.lower() if project else "")
            tramos = red["tramos"] if red else []
            self.segments.setRowCount(len(tramos))
            for i, t in enumerate(tramos):
                cells = (f"{t['desde']} – {t['hasta']}", f"{t['distancia']:g}", f"{t['factor']*100:g}",
                         "↔ Doble" if t["doble"] else f"→ {t['hasta']}")
                for j, text in enumerate(cells):
                    item = QTableWidgetItem(text)
                    if j in (0, 3):
                        item.setFlags(item.flags() & ~Qt.ItemIsEditable)
                    if j == 1:
                        item.setToolTip("Medida del plano" if t["auto"] else "Escrita a mano. Bórrala para medirla del plano.")
                        if not t["auto"]:
                            font = item.font()
                            font.setBold(True)
                            item.setFont(font)
                    self.segments.setItem(i, j, item)
            places = project.locaciones if red else []
            self.accesses.setRowCount(len(places))
            for i, loc in enumerate(places):
                self.accesses.setItem(i, 0, QTableWidgetItem(loc["nombre"]))
                self.accesses.item(i, 0).setToolTip(loc["nombre"])
                choice = Selector()
                choice.setStyleSheet("QComboBox#selector {padding:0px 0px 0px 9px;min-height:0px;} QComboBox#selector::drop-down {width:24px;border:none;}")
                nodes = list(red["nodos"])
                choice.addItems(["Sin acceso", *nodes])
                node = red["accesos"].get(loc["id"])
                choice.setCurrentIndex(nodes.index(node)+1 if node else 0)
                choice.currentIndexChanged.connect(lambda k, uid=loc["id"], names=nodes: self.set_access(uid, names[k-1] if k else None))
                self.accesses.setCellWidget(i, 1, choice)
        finally:
            self.loading = False
        self.place()
        self.show_selection()
        self.check()

    def place(self):
        """Toma las locaciones del lienzo gráfico, que pudieron moverse."""
        spots = self.locate() if self.project else {}
        self.plan.load(self.red, [r for n, r in self.project.redes.items() if n != self.current] if self.project else [],
                       [(l["id"], l["nombre"], spots[l["id"]]) for l in self.project.locaciones if l["id"] in spots]
                       if self.project else [])

    def showEvent(self, event):
        self.place()
        super().showEvent(event)

    def show_selection(self):
        self.segments.blockSignals(True)
        self.segments.clearSelection()
        if self.plan.segment is not None and self.plan.segment < self.segments.rowCount():
            self.segments.selectRow(self.plan.segment)
        self.segments.blockSignals(False)

    # -------------------------------------------------------- estado

    def candidates(self):
        """Rutas sin movimiento cuyas dos locaciones tienen acceso a la red."""
        if not self.red:
            return []
        ids = {l["nombre"]: l["id"] for l in self.project.locaciones}
        linked = lambda name: ids.get(name) in self.red["accesos"]
        return [f for f in self.project.procesos if not f["movimiento"].strip() and f["locacion"] != f["destino"]
                and linked(f["locacion"]) and linked(f["destino"])]

    def check(self):
        found = self.candidates()
        self.apply_button.setText(f"Usar en rutas ({len(found)})")
        self.apply_button.setEnabled(bool(found))
        color, text = "#64748b", ""
        if self.project is None:
            text = "Abre o crea un modelo para dibujar redes."
        elif self.red is None:
            text = "Crea una red para que las piezas viajen por pasillos con distancia y velocidad."
        else:
            used = redes.citas(self.project, self.current)
            for fila in used:
                try:
                    redes.recorrido(self.project, fila)
                except ValueError as error:
                    color, text = "#d97706", f"Así no se podrá simular. {error}"
                    break
            else:
                text = (f"{len(used)} ruta(s) usan esta red con MOVE ON {self.current}." if used else
                        f"Ninguna ruta usa esta red. Conecta dos locaciones y pulsa «Usar en rutas», o escribe MOVE ON {self.current} en Movimiento.")
        # La ayuda va aquí y no en un globo, que taparía el plano al dibujar.
        self.status.setText(f"{text}\n{HINTS[self.plan.mode]}" if self.red else text)
        self.status.setStyleSheet(f"QLabel#roadStatus {{color:{color};}}")

    def set_mode(self, mode):
        self.plan.mode = mode
        self.plan.finish()
        self.modes[mode].setChecked(True)
        self.plan.setCursor(Qt.CrossCursor if mode == "Dibujar" else Qt.ArrowCursor if mode == "Mover" else Qt.PointingHandCursor)
        self.check()

    # -------------------------------------------------------- cambios

    def edited(self):
        limpiar_bases(self.project)
        self.changed.emit()

    def attempt(self, action):
        try:
            action()
        except ValueError as error:
            QMessageBox.warning(self, "Redes de caminos", str(error))
            self.refresh()
            return False
        self.edited()
        return True

    def pick(self, index):
        if not self.loading and self.project and 0 <= index < len(self.project.redes):
            self.current = list(self.project.redes)[index]
            self.plan.forget()
            self.refresh()

    def add(self):
        n = 1
        while any(name.casefold() == f"red_{n}" for name in (*self.project.redes, *self.project.recursos,
                                                            *self.project.variables, *self.project.atributos)):
            n += 1
        name = f"Red_{n}"
        previous, self.current = self.current, name
        self.plan.forget()
        if self.attempt(lambda: redes.crear(self.project, name)):
            self.set_mode("Dibujar")
            self.plan.setFocus()
        else:
            self.current = previous

    def rename(self):
        text = self.name.text().strip()
        if self.loading or not self.red or text == self.current:
            return
        old = self.current

        def action():
            redes.crear(self.project, text, old)
            self.current = text
        self.name.blockSignals(True)  # el aviso quita el foco y repetiría la señal
        self.attempt(action)
        self.name.blockSignals(False)

    def remove(self):
        self.attempt(lambda: redes.eliminar(self.project, self.current))

    def rescale(self):
        if self.loading or not self.red or self.scale.text().strip() == f"{self.red['escala']:g}":
            return

        def action():
            self.red["escala"] = number(self.scale.text(), "Un cuadro", 10_000)
            redes.remedir(self.red)
        self.scale.blockSignals(True)
        self.attempt(action)
        self.scale.blockSignals(False)

    def edit_segment(self, item):
        if self.loading:
            return
        t = self.red["tramos"][item.row()]

        def action():
            text = item.text().strip()
            if item.column() == 1:
                t["auto"] = not text
                if not text:
                    t["distancia"] = redes.medir(self.red, t)
                else:
                    try:
                        t["distancia"] = number(text, "Distancia")
                    except ValueError:
                        t["auto"] = before["auto"]
                        raise
            else:
                percent = number(text or "100", "Velocidad", 10_000)
                if percent > 1000:
                    raise ValueError("Velocidad: usa hasta 1000 %.")
                t["factor"] = percent/100
        before = dict(t)
        self.attempt(action)

    def click_segment(self, row, column):
        self.plan.node, self.plan.segment = None, row
        self.plan.update()
        if column == 3:
            t = self.red["tramos"][row]
            if t["doble"]:
                t["doble"] = False
            elif t.get("desde") in self.red["nodos"] and self.first_way(t):
                t["desde"], t["hasta"] = t["hasta"], t["desde"]
            else:
                t["doble"] = True
            self.edited()

    def first_way(self, t):
        """Doble → un sentido → sentido contrario → doble."""
        order = list(self.red["nodos"])
        return order.index(t["desde"]) < order.index(t["hasta"])

    def set_access(self, uid, node):
        if self.loading:
            return
        if node:
            self.red["accesos"][uid] = node
        else:
            self.red["accesos"].pop(uid, None)
        self.edited()

    def apply_routes(self):
        for fila in self.candidates():
            fila["movimiento"] = f"MOVE ON {self.current}"
        self.edited()

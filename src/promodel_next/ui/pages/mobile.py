"""Panel de Recursos para convertir un recurso en móvil y darle red, base y velocidades."""
import math
import re

from PySide6.QtCore import QSize, Qt, Signal
from PySide6.QtWidgets import QFrame, QGridLayout, QHBoxLayout, QLabel, QLineEdit, QPushButton, QVBoxLayout

from ...models import moviles, redes
from ...models.movimientos import cambiar
from ..widgets.gallery import FIGURES, Selector, choose, symbol
from .simulation import Switch

FIELDS = (("cargado", "Velocidad con carga", False), ("vacio", "Velocidad sin carga", False),
          ("recoger", "Recoger (min)", True), ("dejar", "Dejar (min)", True))


class MobilePanel(QFrame):
    changed = Signal()
    failed = Signal(str)

    def __init__(self):
        super().__init__()
        self.setObjectName("mobileCard")
        self.setStyleSheet("QFrame#mobileCard {border:1px solid #334760;border-radius:10px;}")
        self.project = self.name = None
        self.loading = False
        layout = QVBoxLayout(self)
        layout.setContentsMargins(16, 12, 16, 12)
        layout.setSpacing(9)
        top = QHBoxLayout()
        self.title = QLabel()
        self.title.setObjectName("mobileTitle")
        self.title.setStyleSheet("QLabel#mobileTitle {font-size:15px;font-weight:600;}")
        top.addWidget(self.title, 1)
        self.enable = Switch("Se mueve por una red")
        self.enable.toggled.connect(self.toggle)
        top.addWidget(self.enable)
        layout.addLayout(top)
        grid = QGridLayout()
        grid.setHorizontalSpacing(10)
        grid.setVerticalSpacing(6)
        self.network, self.base = Selector(), Selector()
        self.network.setAccessibleName("Red del recurso")
        self.base.setAccessibleName("Nodo base")
        self.base.setToolTip("Nodo donde empieza y descansa el recurso.")
        self.network.currentIndexChanged.connect(self.pick_network)
        self.base.currentIndexChanged.connect(self.pick_base)
        self.figure = QPushButton()
        self.figure.setIconSize(QSize(24, 24))
        self.figure.clicked.connect(self.pick_figure)
        self.fields = {}
        for column, (text, control) in enumerate((("Red", self.network), ("Base", self.base), ("Figura", self.figure))):
            grid.addWidget(QLabel(text), 0, column)
            grid.addWidget(control, 1, column)
        for column, (key, text, _) in enumerate(FIELDS):
            field = QLineEdit()
            field.setAccessibleName(text)
            field.editingFinished.connect(lambda k=key: self.edit(k))
            self.fields[key] = field
            grid.addWidget(QLabel(text), 2, column)
            grid.addWidget(field, 3, column)
        for column in range(4):
            grid.setColumnStretch(column, 1)
        self.home = Switch("Regresa a su base al quedar libre")
        self.home.toggled.connect(self.set_home)
        grid.addWidget(self.home, 1, 3)
        layout.addLayout(grid)
        bottom = QHBoxLayout()
        self.status = QLabel()
        self.status.setObjectName("mobileStatus")
        self.status.setWordWrap(True)
        self.status.setTextFormat(Qt.PlainText)
        bottom.addWidget(self.status, 1)
        self.use = QPushButton()
        self.use.setToolTip("Escribe MOVE WITH … THEN FREE en las rutas sin movimiento, o con MOVE ON de esta red, cuyas dos locaciones están conectadas.")
        self.use.clicked.connect(self.apply_routes)
        bottom.addWidget(self.use)
        layout.addLayout(bottom)

    @property
    def data(self):
        return self.project.moviles.get(self.name) if self.project and self.name else None

    def load(self, project, name):
        self.loading = True
        try:
            self.project, self.name = project, name
            data = self.data
            names = list(project.redes) if project else []
            ready = [n for n in names if project.redes[n]["nodos"]]
            self.setVisible(bool(name))
            self.title.setText(f"Movimiento de {name}" if name else "")
            self.enable.setChecked(data is not None)
            self.enable.setEnabled(bool(data or ready))
            self.network.clear()
            self.network.addItems(names)
            self.base.clear()
            if data:
                self.network.setCurrentIndex(names.index(data["red"]))
                nodes = list(project.redes[data["red"]]["nodos"])
                self.base.addItems(["Elegir…", *nodes])
                self.base.setCurrentIndex(nodes.index(data["base"])+1 if data["base"] else 0)
                self.home.setChecked(data["regresa"])
            for key, field in self.fields.items():
                field.setText(f"{data[key]:g}" if data else "")
            self.figure.setText(FIGURES.get(data["figura"], "Sin figura") if data else "")
            self.figure.setIcon(symbol(data["figura"] if data else ""))
            for control in (self.network, self.base, self.figure, self.home, *self.fields.values()):
                control.setEnabled(data is not None)
        finally:
            self.loading = False
        self.check(bool(ready))

    def candidates(self):
        """Rutas que este recurso podría atender y que nadie más atiende."""
        if not self.data:
            return []
        access = self.project.redes[self.data["red"]]["accesos"]
        ids = {l["nombre"]: l["id"] for l in self.project.locaciones}
        return [f for f in self.project.procesos if f["locacion"] != f["destino"]
                and all(ids.get(f[k]) in access for k in ("locacion", "destino"))
                and (not f["movimiento"].strip() or (redes.red_citada(f["movimiento"]) or "").casefold() == self.data["red"].casefold())]

    def check(self, ready):
        found = self.candidates()
        self.use.setText(f"Usar en rutas ({len(found)})")
        self.use.setEnabled(bool(found))
        data, color = self.data, "#64748b"
        if data is None:
            text = ("Fijo: está disponible al instante en cualquier locación." if ready else
                    "Fijo. Para que se mueva, dibuja antes una red en Redes de caminos.")
        elif not data["base"]:
            color, text = "#d97706", "Elige su nodo base para poder simular."
        else:
            used = len(moviles.citas(self.project, self.name))
            text = (f"{used} ruta(s) usan MOVE WITH {self.name}." if used else
                    f"Escribe MOVE WITH {self.name} THEN FREE en Movimiento, o pulsa «Usar en rutas».")
            text += f" Velocidad en {self.project.unidades_distancia.lower()} por minuto."
        self.status.setText(text)
        self.status.setStyleSheet(f"QLabel#mobileStatus {{color:{color};}}")

    # ------------------------------------------------------------ cambios

    def toggle(self, on):
        if self.loading:
            return
        if on:
            network = next(n for n, r in self.project.redes.items() if r["nodos"])
            self.project.moviles[self.name] = moviles.nuevo(network, next(iter(self.project.redes[network]["nodos"])))
        else:
            routes = [f for f in moviles.citas(self.project, self.name) if not moviles.acompanante(f["movimiento"])[1]]
            if routes:
                self.failed.emit(f"{self.name} transporta piezas de {routes[0]['locacion']} a {routes[0]['destino']}. "
                                 "Cambia primero ese movimiento en Procesos.")
                return
            del self.project.moviles[self.name]
        self.changed.emit()

    def pick_network(self, index):
        if not self.loading and self.data:
            name = list(self.project.redes)[index]
            if name != self.data["red"]:
                self.data.update(red=name, base=next(iter(self.project.redes[name]["nodos"]), ""))
                self.changed.emit()

    def pick_base(self, index):
        if not self.loading and self.data:
            self.data["base"] = self.base.itemText(index) if index else ""
            self.changed.emit()

    def pick_figure(self):
        value = choose(self, self.data["figura"] or None) or ""
        if value != self.data["figura"]:
            self.data["figura"] = value
            self.changed.emit()

    def set_home(self, on):
        if not self.loading and self.data:
            self.data["regresa"] = on
            self.changed.emit()

    def edit(self, key):
        if self.loading or not self.data:
            return
        text = self.fields[key].text().strip().replace(",", ".")
        if text == f"{self.data[key]:g}":
            return
        _, label, zero = next(f for f in FIELDS if f[0] == key)
        value = float(text) if re.fullmatch(r"\d+(?:\.\d+)?", text) else -1
        if not math.isfinite(value) or value < 0 or value > 1e9 or (not value and not zero):
            self.fields[key].blockSignals(True)  # el aviso quita el foco y repetiría la señal
            self.fields[key].setText(f"{self.data[key]:g}")
            self.failed.emit(f"{label}: escribe un número {'desde cero' if zero else 'mayor que cero'}.")
            self.fields[key].blockSignals(False)
            return
        self.data[key] = value
        self.changed.emit()

    def apply_routes(self):
        for fila in self.candidates():
            fila["movimiento"] = cambiar(fila["movimiento"], f"MOVE WITH {self.name} THEN FREE")
        self.changed.emit()

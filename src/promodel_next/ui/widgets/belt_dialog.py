"""Convertir una locación en transportador y dar medidas a una entidad."""
from PySide6.QtCore import Qt
from PySide6.QtWidgets import QDialog, QFormLayout, QHBoxLayout, QLabel, QLineEdit, QPushButton, QVBoxLayout

from ...models.cintas import MEDIDA, espacios, numero, nuevo
from .gallery import Selector


class SmallDialog(QDialog):
    """Formulario corto con aviso y botones."""

    def __init__(self, parent, title):
        super().__init__(parent)
        self.setWindowTitle(title)
        self.setMinimumWidth(430)
        layout = QVBoxLayout(self)
        layout.setSpacing(10)
        self.hint = QLabel()
        self.hint.setWordWrap(True)
        layout.addWidget(self.hint)
        self.form = QFormLayout()
        self.form.setVerticalSpacing(8)
        layout.addLayout(self.form)
        self.status = QLabel()
        self.status.setTextFormat(Qt.PlainText)
        self.status.setWordWrap(True)
        self.status.setMinimumHeight(2*self.status.fontMetrics().lineSpacing()+4)
        layout.addWidget(self.status)
        row = QHBoxLayout()
        row.addStretch()
        cancel = QPushButton("Cancelar")
        cancel.setAutoDefault(False)
        cancel.clicked.connect(self.reject)
        self.ok = QPushButton("Aplicar")
        self.ok.setDefault(True)
        self.ok.clicked.connect(self.accept)
        row.addWidget(cancel)
        row.addWidget(self.ok)
        layout.addLayout(row)

    def show_status(self, problem, good):
        self.status.setText(problem or good)
        self.status.setStyleSheet(f"color:{'#d97706' if problem else '#0d9488'};")
        self.ok.setEnabled(not problem)


class BeltDialog(SmallDialog):
    """`value()` da los datos del transportador, o None si es una locación normal."""

    def __init__(self, parent, project, name, data=None):
        super().__init__(parent, f"Transportador · {name}" if name else "Transportador")
        from ..pages.visual_controls import Switch
        self.project = project
        self.hint.setText("Una banda lleva las piezas en orden, de principio a fin. Su largo, su velocidad y el tamaño de cada pieza "
                          "deciden cuánto tardan y cuántas caben.")
        start = data or nuevo()
        self.on = Switch("Esta locación es un transportador")
        self.on.setChecked(True)
        unit = project.unidades_distancia.lower() or "distancia"
        self.length, self.speed = QLineEdit(f"{start['largo']:g}"), QLineEdit(f"{start['velocidad']:g}")
        self.accumulate = Switch("Acumula piezas")
        self.accumulate.setChecked(start["acumula"])
        self.accumulate.setToolTip("Si la primera pieza no puede salir, las demás siguen avanzando hasta juntarse. Sin acumular, se detiene toda la banda.")
        self.side = Selector()
        self.side.addItems(["A lo largo", "A lo ancho"])
        self.side.setCurrentIndex(int(start["orientacion"] == "ancho"))
        self.form.addRow("", self.on)
        self.form.addRow(f"Largo ({unit})", self.length)
        self.form.addRow(f"Velocidad ({unit} por min)", self.speed)
        self.form.addRow("", self.accumulate)
        self.form.addRow("Las piezas van", self.side)
        for signal in (self.length.textChanged, self.speed.textChanged, self.on.toggled, self.accumulate.toggled, self.side.currentIndexChanged):
            signal.connect(self.check)
        self.check()
        self.length.setFocus()

    def value(self):
        if not self.on.isChecked():
            return None
        return dict(largo=numero(self.length.text(), "Largo"), velocidad=numero(self.speed.text(), "Velocidad"),
                    acumula=self.accumulate.isChecked(), orientacion="ancho" if self.side.currentIndex() else "largo")

    def check(self, *_):
        for field in (self.length, self.speed, self.accumulate, self.side):
            field.setEnabled(self.on.isChecked())
        try:
            data = self.value()
        except ValueError as error:
            self.show_status(str(error), "")
            return
        if data is None:
            self.show_status(None, "Será una locación normal.")
            return
        sizes = espacios(self.project, data)
        name, size = next(iter(sizes.items()), ("Una pieza", MEDIDA[0]))
        big = next((n for n, s in sizes.items() if s > data["largo"]), None)
        good = f"{name} mide {size:g}: tarda {max(0, data['largo']-size)/data['velocidad']:.4g} min en recorrerla y caben {int(data['largo']//size)}."
        # No impide guardar: esa entidad puede no pasar por aquí.
        self.show_status(None, good+(f" {big} es más larga que la banda." if big else ""))


class MeasuresDialog(SmallDialog):
    def __init__(self, parent, project, name, size=None):
        super().__init__(parent, f"Medidas · {name}" if name else "Medidas")
        unit = project.unidades_distancia.lower() or "distancia"
        self.hint.setText("El espacio que ocupa la entidad sobre un transportador. Fuera de él no influye.")
        self.fields = [QLineEdit(f"{v:g}") for v in size or MEDIDA]
        for label, field in zip(("Largo", "Ancho"), self.fields):
            self.form.addRow(f"{label} ({unit})", field)
            field.textChanged.connect(self.check)
        self.check()

    def value(self):
        return [numero(f.text(), label) for f, label in zip(self.fields, ("Largo", "Ancho"))]

    def check(self, *_):
        try:
            self.value()
        except ValueError as error:
            self.show_status(str(error), "")
        else:
            self.show_status(None, "")

from copy import deepcopy

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QDialog, QFormLayout, QHBoxLayout, QLabel, QLineEdit,
    QMessageBox, QPushButton, QVBoxLayout,
)
from .gallery import Selector, FIGURES, symbol, choose, assign
from ...models.builder import editar, eliminar
from ...models.cintas import MEDIDA
from ...models.project import CAMPOS_TABLAS
from ..pages.belt import caption
from .belt_dialog import BeltDialog, MeasuresDialog


class CatalogEditor(QDialog):
    """El registro de destino queda fijado al abrir el formulario."""

    def __init__(self, parent, tabla, indice=None):
        super().__init__(parent)
        self.tabla = tabla
        self.project = parent.project
        self.indice = indice
        nuevo = indice is None
        tipo = "locación" if tabla == "locaciones" else "entidad"
        self.setWindowTitle(("Crear " if nuevo else "Editar ") + tipo)
        self.setMinimumWidth(410)
        layout = QVBoxLayout(self)
        form = QFormLayout()
        layout.addLayout(form)
        row = {} if nuevo else getattr(self.project, tabla)[indice]
        self.original = row.get("nombre", "")
        self.inputs = {}
        for key in CAMPOS_TABLAS[tabla]:
            value = row.get(key, "1" if key in ("capacidad", "unidades") else "")
            field = QLineEdit(value)
            field.setMaxLength(max(32767, len(value)))
            label = ("Estadísticas" if key == "estadisticas" else
                     ("Costo por hora" if tabla == "locaciones" else "Costo inicial") if key == "costos" else key.capitalize())
            form.addRow(label, field)
            self.inputs[key] = field
        self.nombre = self.inputs["nombre"]
        self.capacidad = self.inputs.get("capacidad")
        if self.capacidad:
            self.capacidad.setPlaceholderText("Entero positivo o INF")
        self.figure = self.project.figuras.get(row.get("id"))
        self.pick = QPushButton()
        self.pick.setAutoDefault(False)
        self.pick.clicked.connect(self.choose_figure)
        form.addRow("Figura", self.pick)
        self.spec = self.project.graficos.get(row.get("id"), {})
        self.update_figure()
        edit = QPushButton("Editar gráfico…")
        edit.setAutoDefault(False)
        edit.clicked.connect(self.compose)
        form.addRow("Diseño", edit)
        self.belt = deepcopy(self.project.transportadores.get(row.get("id")))
        self.measures = list(self.project.medidas.get(row.get("id"), MEDIDA))
        self.extra = QPushButton()
        self.extra.setAutoDefault(False)
        self.extra.clicked.connect(self.edit_extra)
        form.addRow("Transportador" if tabla == "locaciones" else "Medidas", self.extra)
        self.update_extra()
        self.inicial = self.snapshot()
        if not nuevo:
            aviso = QLabel("Al cambiar el nombre, revisa las expresiones de lógica. Solo se actualizan las referencias directas.")
            aviso.setWordWrap(True)
            layout.addWidget(aviso)
        buttons = QHBoxLayout()
        layout.addLayout(buttons)
        self.borrar = QPushButton("Eliminar")
        self.cancelar = QPushButton("Cancelar")
        self.guardar = QPushButton("Crear" if nuevo else "Guardar")
        self.guardar.setStyleSheet("QPushButton{background:#2563eb;color:white;border:none;} QPushButton:hover{background:#1d4ed8;}")
        buttons.addWidget(self.borrar)
        buttons.addStretch()
        buttons.addWidget(self.guardar)
        buttons.addWidget(self.cancelar)
        self.borrar.setVisible(not nuevo)
        self.borrar.setAutoDefault(False)
        self.cancelar.setAutoDefault(False)
        self.guardar.setDefault(True)
        self.borrar.clicked.connect(lambda: self.aplicar(True))
        self.cancelar.clicked.connect(self.reject)
        self.guardar.clicked.connect(lambda: self.aplicar(False))
        self.nombre.setFocus()

    def update_extra(self):
        if self.tabla == "locaciones":
            self.extra.setText(caption(self.belt, self.project.unidades_distancia) if self.belt else "No")
        else:
            self.extra.setText(" × ".join(f"{v:g}" for v in self.measures))

    def edit_extra(self):
        name = self.nombre.text().strip()
        if self.tabla == "locaciones":
            dialog = BeltDialog(self, self.project, name, self.belt)
            if dialog.exec():
                self.belt = dialog.value()
        else:
            dialog = MeasuresDialog(self, self.project, name, self.measures)
            if dialog.exec():
                self.measures = dialog.value()
        dialog.deleteLater()
        self.update_extra()

    def compose(self):
        from .composer import Composer
        dialog = Composer(self, self.figure, self.spec, self.tabla == "locaciones", self.nombre.text())
        if dialog.exec():
            if not dialog.spec.get("items"):
                dialog.spec.pop("items", None)
            self.spec = dialog.spec
            self.update_figure()
        dialog.deleteLater()

    def choose_figure(self):
        self.figure = choose(self, self.figure)
        self.update_figure()

    def update_figure(self):
        self.pick.setText(FIGURES.get(self.figure, "Elegir figura…"))
        from .composer import artwork
        self.pick.setIcon(artwork(self.figure, self.spec))

    def snapshot(self):
        return self.valores(), self.figure, self.spec, self.belt, self.measures

    def valores(self):
        return {key: field.text() for key, field in self.inputs.items()}

    def confirmar(self, pregunta, accion):
        box = QMessageBox(self)
        box.setWindowTitle(self.windowTitle())
        box.setTextFormat(Qt.PlainText)
        box.setText(pregunta)
        volver = box.addButton("Seguir editando", QMessageBox.RejectRole)
        confirmar = box.addButton(accion, QMessageBox.DestructiveRole)
        box.setDefaultButton(volver)
        box.setEscapeButton(volver)
        box.exec()
        return box.clickedButton() == confirmar

    def reject(self):
        if self.snapshot() != self.inicial and not self.confirmar(
                "¿Seguro que quieres cancelar? Se perderán los cambios del formulario.", "Descartar cambios"):
            return
        super().reject()

    def aplicar(self, borrar):
        args = self.project, self.tabla, self.indice
        try:
            if borrar:
                if not self.confirmar(f"¿Eliminar «{self.original}»?", "Eliminar"):
                    return
                eliminar(*args)
            else:
                values = self.valores()
                changed = editar(*args, **values)
                uid = getattr(self.project, self.tabla)[-1 if self.indice is None else self.indice]["id"]
                changed |= assign(self.project.figuras, uid, self.figure)
                changed |= assign(self.project.graficos, uid, self.spec or None)
                if self.tabla == "locaciones":
                    changed |= assign(self.project.transportadores, uid, self.belt)
                else:
                    changed |= assign(self.project.medidas, uid, self.measures if self.measures != MEDIDA else None)
                if not changed:
                    super().reject()
                    return
        except ValueError as error:
            QMessageBox.warning(self, "Revisa el elemento", str(error))
            return
        self.accept()

"""Formularios de arribos y rutas de proceso (VB19).

Ambos usan los botones cuadrados del lienzo. Los errores de validación se
muestran dentro del formulario, sin ventanas adicionales.
"""
from PySide6.QtCore import Qt
from PySide6.QtWidgets import (QComboBox, QDialog, QFormLayout, QHBoxLayout, QLabel,
    QLineEdit, QVBoxLayout)

from ...models.builder import (REGLA_PREDETERMINADA, editar_arribo, editar_proceso,
    eliminar_arribo, eliminar_proceso)
from .controls import Stepper, square_button


def entidad_sugerida(project, locacion):
    """Entidad que llega a una locación por arribo o por otra ruta; si no, la primera."""
    for row in project.arribos:
        if row["locacion"] == locacion:
            return row["entidad"]
    for row in project.procesos:
        if row["destino"] == locacion:
            return row["salida"] or row["entidad"]
    return project.entidades[0]["nombre"] if project.entidades else ""


class FlowDialog(QDialog):
    """Base común: formulario, mensaje de error y botones Eliminar, Cancelar y Aceptar."""

    TITLE = ""
    TABLE = ""

    def __init__(self, parent, project, indice=None):
        super().__init__(parent)
        self.project = project
        self.indice = indice
        nuevo = indice is None
        self.setWindowTitle(("Nuevo " if nuevo else "Editar ") + self.TITLE)
        self.setMinimumWidth(430)
        root = QVBoxLayout(self)
        root.setSpacing(10)
        self.form = QFormLayout()
        self.form.setVerticalSpacing(6)
        root.addLayout(self.form)
        self.error = QLabel()
        self.error.setWordWrap(True)
        self.error.setStyleSheet("color: #f87171;")
        self.error.hide()
        root.addWidget(self.error)
        buttons = QHBoxLayout()
        buttons.setSpacing(6)
        root.addLayout(buttons)
        self.borrar = square_button(f"Eliminar {self.TITLE}", "graph_delete")
        self.borrar.clicked.connect(lambda: self.aplicar(True))
        self.borrar.setVisible(not nuevo)
        buttons.addWidget(self.borrar)
        buttons.addStretch()
        self.cancelar = square_button("Cancelar", "close")
        self.cancelar.clicked.connect(self.reject)
        self.guardar = square_button("Crear" if nuevo else "Guardar", "check", accent=True)
        self.guardar.clicked.connect(lambda: self.aplicar(False))
        buttons.addWidget(self.cancelar)
        buttons.addWidget(self.guardar)
        ready = bool(project.entidades and project.locaciones)
        if not ready:
            self.show_error("Primero crea al menos una entidad y una locación.")
        self.guardar.setEnabled(ready)

    def combo(self, label, names, value=""):
        box = QComboBox()
        box.addItems(names)
        box.setMinimumHeight(36)
        if value in names:
            box.setCurrentText(value)
        self.form.addRow(label, box)
        return box

    def line(self, label, value="", placeholder=""):
        field = QLineEdit(value)
        field.setPlaceholderText(placeholder)
        self.form.addRow(label, field)
        return field

    def show_error(self, message):
        self.error.setText(message)
        self.error.show()

    def aplicar(self, borrar):
        try:
            if borrar:
                self.eliminar()
            elif not self.guardar_registro():
                super().reject()
                return
        except ValueError as error:
            self.show_error(str(error))
            return
        self.accept()

    def names(self, tabla):
        return [row["nombre"] for row in getattr(self.project, tabla)]


class ArrivalDialog(FlowDialog):
    TITLE = "arribo"
    TABLE = "arribos"

    def __init__(self, parent, project, indice=None, locacion=None, entidad=None):
        super().__init__(parent, project, indice)
        row = project.arribos[indice] if indice is not None else {}
        locacion = row.get("locacion") or locacion or (project.locaciones[0]["nombre"] if project.locaciones else "")
        entidad = row.get("entidad") or entidad or (project.entidades[0]["nombre"] if project.entidades else "")
        self.entidad = self.combo("Entidad", self.names("entidades"), entidad)
        self.locacion = self.combo("Locación", self.names("locaciones"), locacion)
        cantidad = row.get("cantidad", "1")
        self.cantidad = Stepper(1, 9999, int(cantidad) if cantidad.isdigit() else 1, "", 1, "cantidad por arribo")
        self.form.addRow("Cantidad", self.cantidad)
        self.primera_vez = self.line("Primera vez", row.get("primera_vez", "0"), "0")
        self.ocurrencias = self.line("Ocurrencias", row.get("ocurrencias", "INF"), "INF o entero positivo")
        self.frecuencia = self.line("Frecuencia", row.get("frecuencia", ""), "Por ejemplo e(5)min")
        self.logica = self.line("Lógica", row.get("logica", ""))
        self.frecuencia.setFocus()

    def guardar_registro(self):
        return editar_arribo(
            self.project, self.indice, self.entidad.currentText(), self.locacion.currentText(),
            str(self.cantidad.value()), self.primera_vez.text(), self.ocurrencias.text(),
            self.frecuencia.text(), self.logica.text())

    def eliminar(self):
        eliminar_arribo(self.project, self.indice)


class ProcessDialog(FlowDialog):
    TITLE = "ruta"
    TABLE = "procesos"

    def __init__(self, parent, project, indice=None, locacion=None, destino=None, entidad=None):
        super().__init__(parent, project, indice)
        row = project.procesos[indice] if indice is not None else {}
        locaciones = self.names("locaciones")
        locacion = row.get("locacion") or locacion or (locaciones[0] if locaciones else "")
        entidad = row.get("entidad") or entidad or entidad_sugerida(project, locacion)
        self.entidad = self.combo("Entidad", self.names("entidades"), entidad)
        self.locacion = self.combo("Desde", locaciones, locacion)
        self.operacion = self.line("Operación", row.get("operacion", ""), "Por ejemplo wait e(4)min")
        self.destino = self.combo("Hacia", locaciones + ["EXIT"], row.get("destino") or destino or "EXIT")
        self.salida = self.combo("Sale como", self.names("entidades"), row.get("salida") or entidad)
        self.regla = self.line("Regla", row.get("regla", REGLA_PREDETERMINADA), REGLA_PREDETERMINADA)
        self.movimiento = self.line("Movimiento", row.get("movimiento", ""))
        self.bloque = row.get("bloque", "1")
        self.entidad.currentTextChanged.connect(self.follow_entity)
        self.operacion.setFocus()

    def follow_entity(self, name):
        # La salida sigue a la entidad elegida; después se puede cambiar.
        if self.salida.currentText() != name:
            self.salida.setCurrentText(name)

    def guardar_registro(self):
        return editar_proceso(
            self.project, self.indice, self.entidad.currentText(), self.locacion.currentText(),
            self.destino.currentText(), self.operacion.text(), self.regla.text(),
            self.salida.currentText(), self.movimiento.text(), self.bloque)

    def eliminar(self):
        eliminar_proceso(self.project, self.indice)

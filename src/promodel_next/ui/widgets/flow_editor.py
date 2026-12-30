"""Formularios de arribos y rutas de proceso (VB19).

Ambos usan los botones cuadrados del lienzo. Los errores de validación se
muestran dentro del formulario, sin ventanas adicionales.
"""
import re
from PySide6.QtCore import Qt
from PySide6.QtWidgets import (QDialog, QFormLayout, QHBoxLayout, QLabel,
    QLineEdit, QVBoxLayout)

from ...models.builder import (REGLA_PREDETERMINADA, editar_arribo, editar_proceso,
    eliminar_arribo, eliminar_proceso)
from .gallery import Selector
from .controls import Stepper, square_button

# Separación entre un campo de tiempo y su botón ƒx (Motor 12.1).
FX_GAP = 7
NO_EXIT = "Sin salida"  # La operación junta, divide o cambia de nombre a la pieza.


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
        root.setSizeConstraint(QVBoxLayout.SetNoConstraint)  # fit fija el alto
        self.form = QFormLayout()
        self.form.setVerticalSpacing(6)
        root.addLayout(self.form)
        self.error = QLabel()
        self.error.setWordWrap(True)
        self.error.setStyleSheet("color: #f87171;")
        self.error.hide()
        root.addWidget(self.error)
        # Aviso de sintaxis: no impide guardar un texto en construcción o importado.
        self.syntax = QLabel()
        self.syntax.setObjectName("syntaxHint")
        self.syntax.setTextFormat(Qt.TextFormat.PlainText)
        self.syntax.setWordWrap(True)
        self.syntax.setStyleSheet("QLabel#syntaxHint {color:#d97706;}")
        self.syntax.hide()
        root.addWidget(self.syntax)
        buttons = QHBoxLayout()
        buttons.setSpacing(6)
        root.addLayout(buttons)
        self.borrar = square_button(f"Eliminar {self.TITLE}", "graph_delete")
        from ..removal import confirm
        self.borrar.clicked.connect(lambda: confirm(self,"este registro") and self.aplicar(True))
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
        box = Selector()
        box.addItems(names)
        box.setMinimumHeight(36)
        if value in names:
            box.setCurrentText(value)
        self.form.addRow(label, box)
        return box

    def line(self, label, value="", placeholder=""):
        field = QLineEdit(value)
        field.setPlaceholderText(placeholder)
        role = {"Frecuencia":"frecuencia","Operación":"operacion","Movimiento":"movimiento"}.get(label)
        if role:
            from PySide6.QtWidgets import QPushButton
            from .time_editor import assist
            row = QHBoxLayout()
            row.setContentsMargins(0,0,0,0)
            row.setSpacing(FX_GAP)
            button = QPushButton("ƒx")
            button.setObjectName("fxButton")
            button.setToolTip("Configurar distribución de tiempo")
            button.setAccessibleName("Distribución de "+label)
            button.setAutoDefault(False)
            button.clicked.connect(lambda: assist(self,field,role))
            row.addWidget(field,1)
            row.addWidget(button)
            if role=="operacion":
                row.addWidget(self.expander(field,label))
            self.form.addRow(label,row)
        elif label=="Lógica":
            row = QHBoxLayout()
            row.setContentsMargins(0,0,0,0)
            row.setSpacing(FX_GAP)
            row.addWidget(field,1)
            row.addWidget(self.expander(field,label))
            self.form.addRow(label,row)
        else:
            self.form.addRow(label, field)
        return field

    def expander(self, field, label):
        """Botón que abre el editor de varias líneas."""
        from .logic_editor import open_editor
        button = square_button("Abrir editor amplio", "fit_view")
        button.setObjectName("expandLogic")
        button.setAccessibleName(f"Editor amplio de {label}")
        button.setAutoDefault(False)
        button.clicked.connect(lambda: open_editor(self, self.project, field, label=="Lógica"))
        return button

    def fit(self):
        """Ajusta el alto en un solo paso al mostrar u ocultar avisos."""
        layout = self.layout()
        layout.invalidate()
        layout.activate()
        self.setMinimumWidth(max(430, layout.totalMinimumSize().width()))
        height = layout.totalHeightForWidth(self.width()) if layout.hasHeightForWidth() else layout.totalSizeHint().height()
        if height != self.height():
            self.setFixedHeight(height)

    def showEvent(self, event):
        self.fit()
        super().showEvent(event)
        # Al recibir el foco, el campo selecciona todo y muestra el final; un bloque se lee desde el principio.
        from PySide6.QtCore import QTimer
        QTimer.singleShot(0, self, self.show_start)

    def show_start(self):
        for name in ("operacion", "logica"):
            field = getattr(self, name, None)
            if field is not None and "\n" in field.text():
                field.setCursorPosition(0)

    def watch(self, **fields):
        """Revisa la sintaxis mientras se escribe."""
        from ...motor.simulador import revisar_textos

        def check():
            problem = revisar_textos(self.project, **{k: f.text() for k, f in fields.items()})
            self.syntax.setText(f"Así no se podrá simular. {problem}" if problem else "")
            if self.syntax.isHidden() == bool(problem):
                self.syntax.setVisible(bool(problem))
            if self.isVisible():
                self.fit()
        for field in fields.values():
            field.textChanged.connect(check)
        check()

    def show_error(self, message):
        self.error.setText(message)
        self.error.show()
        if self.isVisible():
            self.fit()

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
        if cantidad.isdigit():
            self.cantidad = Stepper(1, 9999, int(cantidad), "", 1, "cantidad por arribo")
            self.form.addRow("Cantidad", self.cantidad)
        else:  # Una expresión, casi siempre de un modelo importado.
            self.cantidad = self.line("Cantidad", cantidad, "Por ejemplo 1 o U(2, 5)")
        self.primera_vez = self.line("Primera vez", row.get("primera_vez", "0"), "0")
        self.ocurrencias = self.line("Ocurrencias", row.get("ocurrencias", "INF"), "INF o entero positivo")
        self.frecuencia = self.line("Frecuencia", row.get("frecuencia", ""), "Por ejemplo e(5)min")
        self.logica = self.line("Lógica", row.get("logica", ""), "Peso = U(2, 5); INC Total")
        self.logica.setToolTip("Asignaciones que se ejecutan al llegar cada pieza. Declara los nombres en Variables y lógica.")
        self.frecuencia.setToolTip('Tiempo entre arribos, o CICLO "Nombre" para seguir un ciclo de arribo.')
        self.watch(frecuencia=self.frecuencia, logica=self.logica)
        self.frecuencia.setFocus()

    def guardar_registro(self):
        return editar_arribo(
            self.project, self.indice, self.entidad.currentText(), self.locacion.currentText(),
            str(self.cantidad.value()) if isinstance(self.cantidad, Stepper) else self.cantidad.text(), self.primera_vez.text(), self.ocurrencias.text(),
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
        self.operacion = self.line("Operación", row.get("operacion", ""), "WAIT e(4)min o USE Operario FOR 5 min")
        if project.recursos:
            self.recurso = self.combo("Recurso", ["Sin recurso", *project.recursos])
            self.sync_resource(self.operacion.text())
            self.recurso.currentIndexChanged.connect(self.use_resource)
            self.operacion.textChanged.connect(self.sync_resource)
        self.destino = self.combo("Hacia", [*locaciones, "EXIT", NO_EXIT], NO_EXIT if row and not row["destino"] else row.get("destino") or destino or "EXIT")
        self.destino.setToolTip("Sin salida: la operación junta, divide o cambia de nombre a la pieza, por ejemplo GROUP 4 AS Caja. Sigue el proceso de la nueva entidad.")
        self.salida = self.combo("Sale como", self.names("entidades"), row.get("salida") or entidad)
        self.regla = self.line("Regla", row.get("regla", REGLA_PREDETERMINADA), REGLA_PREDETERMINADA)
        shortcuts = QHBoxLayout()
        from PySide6.QtWidgets import QPushButton, QInputDialog
        for text in ("FIRST 1","ALT","PROB","TURN","IF","ELSE","JOIN"):
            btn = QPushButton(text)
            btn.setAutoDefault(False)
            btn.clicked.connect(lambda _, t=text: self.set_rule(t))
            shortcuts.addWidget(btn)
        self.form.addRow("",shortcuts)
        self.movimiento = self.line("Movimiento", row.get("movimiento", ""), "MOVE FOR 2 min")
        self.regla.setToolTip("FIRST 1 y luego ALT por disponibilidad, o PROB 70% y PROB 30%.\nTURN reparte por turnos; RANDOM, al azar; MOST, al que tenga más lugar; LU, al que lleva más tiempo vacío.\nIF Peso > 4 elige con una condición y ELSE cierra el grupo.\nJOIN, LOAD y SEND esperan aquí hasta que otra pieza las pida con esa instrucción.")
        self.movimiento.setToolTip("Reserva el destino mientras viaja. Ejemplos: 30 seg, MOVE FOR e(2)min, MOVE DIST 150 (velocidad por minuto), MOVE ON Pasillo (red de caminos), MOVE WITH Montacargas THEN FREE (recurso móvil).\nAdmite asignaciones antes o después: INC Total; MOVE FOR 2 min.")
        self.bloque = row.get("bloque", "1")
        self.entidad.currentTextChanged.connect(self.follow_entity)
        self.operacion.setToolTip("Ejemplos: GET 2 Operario; WAIT 5 min; FREE 2 Operario\nTotal = Total + 1; WAIT Peso * 0.5 min\nIF Peso > 4 THEN WAIT 5 min ELSE WAIT 2 min")
        self.watch(operacion=self.operacion, movimiento=self.movimiento)
        self.operacion.setFocus()

    def sync_resource(self, text):
        match = re.match(r"\s*(?:use|get|free)\s+(?:\d+\s+)?(\w+)\b", text, re.I)
        key = match[1].casefold() if match else ""
        self.recurso.blockSignals(True)
        self.recurso.setCurrentIndex(next((i for i in range(1,self.recurso.count())
            if self.recurso.itemText(i).casefold()==key),0))
        self.recurso.blockSignals(False)

    def use_resource(self, index):
        op = self.operacion.text().strip()
        match = re.fullmatch(r"(?:wait|use\s+\w+\s+for)\s+(.+)", op, re.I)
        if ";" in op or "\n" in op or re.match(r"if\b",op,re.I) or re.match(r"(?:get|free|use\s+\d+)\s",op,re.I):
            self.sync_resource(op)
            self.show_error("Edita las instrucciones directamente en Operación para conservar cantidades y orden.")
            return
        if op and not match:
            self.sync_resource(op)
            self.show_error("Revisa la operación antes de asignar un recurso.")
            return
        duration = match[1] if match else "1 min"
        prefix = f"USE {self.recurso.currentText()} FOR " if index else "WAIT "
        self.operacion.setText(prefix + duration)
        self.operacion.setSelection(len(prefix), len(duration))
        self.operacion.setFocus()

    def set_rule(self, name):
        if name == "PROB":
            from PySide6.QtWidgets import QInputDialog
            value, ok = QInputDialog.getDouble(self,"Probabilidad","Porcentaje",50,0.01,100,2)
            if not ok:
                return
            name = f"PROB {value:g}%"
        if name == "IF":  # Falta la condición: se deja el cursor donde va.
            current = self.regla.text().strip()
            self.regla.setText(current if current.upper().startswith("IF ") else "IF ")
            self.regla.setFocus()
            return
        self.regla.setText(name)

    def follow_entity(self, name):
        # La salida sigue a la entidad elegida; después se puede cambiar.
        if self.salida.currentText() != name:
            self.salida.setCurrentText(name)

    def guardar_registro(self):
        return editar_proceso(
            self.project, self.indice, self.entidad.currentText(), self.locacion.currentText(),
            "" if self.destino.currentText() == NO_EXIT else self.destino.currentText(), self.operacion.text(), self.regla.text(),
            self.salida.currentText(), self.movimiento.text(), self.bloque)

    def eliminar(self):
        eliminar_proceso(self.project, self.indice)

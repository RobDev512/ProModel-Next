"""Revisión de un modelo importado: qué se convirtió, qué falta y permiso para simular."""
import html

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QDialog, QDialogButtonBox, QFormLayout, QLabel, QTextEdit, QVBoxLayout

from ...io.importers.revision import UNIDADES, requiere_unidad, revisar
from ..widgets.gallery import Selector

ELIGE = "Elige una…"


class ImportReview(QDialog):
    def __init__(self, parent, project):
        super().__init__(parent)
        self.project = project
        self.setWindowTitle("Revisar importación")
        self.resize(680, 560)
        layout = QVBoxLayout(self)
        layout.setSpacing(10)
        intro = QLabel(f"«{project.archivo_origen or project.nombre}» viene de ProModel. Antes de simularlo, revisa lo que se "
                       "convirtió y compara las tablas con tu modelo original. El archivo de ProModel no se modifica.")
        intro.setWordWrap(True)
        intro.setTextFormat(Qt.TextFormat.PlainText)
        layout.addWidget(intro)
        form = QFormLayout()
        self.unit = self.duration = self.details = None
        if not project.unidades_tiempo and requiere_unidad(project):
            self.unit = self.chooser()
            form.addRow("Unidad de tiempo del modelo", self.unit)
        if project.duracion and project.duracion.isdecimal() and not project.unidad_duracion:
            self.duration = self.chooser()
            self.duration.setCurrentText("Horas")
            form.addRow(f"Unidad de la duración, {project.duracion}", self.duration)
        layout.addLayout(form)
        self.details = QTextEdit()
        self.details.setReadOnly(True)
        self.details.setObjectName("reviewDetails")
        self.details.setAccessibleName("Cambios y avisos de la importación")
        layout.addWidget(self.details, 1)
        self.state = QLabel()
        self.state.setObjectName("importWarning")
        self.state.setWordWrap(True)
        self.state.setTextFormat(Qt.TextFormat.PlainText)
        layout.addWidget(self.state)
        buttons = QDialogButtonBox()
        self.allow = buttons.addButton("Ya lo revisé, permitir simular", QDialogButtonBox.ButtonRole.AcceptRole)
        later = buttons.addButton("Después", QDialogButtonBox.ButtonRole.RejectRole)
        later.setAutoDefault(False)
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)
        self.check()

    def chooser(self):
        combo = Selector()
        combo.addItems([ELIGE, *UNIDADES])
        combo.currentIndexChanged.connect(self.check)
        return combo

    @staticmethod
    def chosen(combo):
        return combo.currentText() if combo is not None and combo.currentIndex() > 0 else ""

    def check(self, *_):
        if self.details is None:
            return  # Todavía se está armando la ventana.
        self.review = r = revisar(self.project, self.chosen(self.unit), self.chosen(self.duration))
        parts = []
        for title, lines in (("Se convertirá", r.cambios), ("Revisa por tu cuenta", r.avisos)):
            if lines:
                parts.append(f"<p><b>{title}</b></p><ul>"+"".join(f"<li style='margin-bottom:5px'>{html.escape(x)}</li>" for x in lines)+"</ul>")
        if not parts:
            parts.append("<p>No hubo que convertir nada.</p>")
        self.details.setHtml("".join(parts))
        self.allow.setEnabled(r.lista)
        if r.lista:
            text = "El modelo está completo y se puede simular."
        elif (r.problema or "").startswith("Elige la unidad"):
            text = r.problema
        else:
            text = (f"Falta algo antes de simular: {r.problema}\nElige Después, corrige la tabla y vuelve aquí. "
                    "Mientras tanto, los tiempos se siguen leyendo como los escribe ProModel.")
        self.state.setText(text)


def approve(project, review):
    """Aplica la propuesta aceptada al mismo proyecto abierto."""
    vars(project).update(vars(review.proyecto))

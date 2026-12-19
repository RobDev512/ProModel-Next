from PySide6.QtWidgets import (
    QComboBox, QDialog, QFormLayout, QHBoxLayout, QLabel,
    QLineEdit, QMessageBox, QPushButton, QVBoxLayout,
)
from ...models.builder import editar, eliminar


class CatalogEditor(QDialog):
    """Aplica una sola operación al confirmar el formulario."""

    def __init__(self, parent, tabla, indice=None):
        super().__init__(parent)
        self.tabla = tabla
        self.project = parent.project
        self.setWindowTitle("Locaciones" if tabla == "locaciones" else "Entidades")
        self.setMinimumWidth(380)
        layout = QVBoxLayout(self)
        form = QFormLayout()
        layout.addLayout(form)
        self.selector = QComboBox()
        self.selector.addItem("Crear locación" if tabla == "locaciones" else "Crear entidad")
        self.selector.addItems([r["nombre"] for r in getattr(self.project, tabla)])
        form.addRow("Elemento", self.selector)
        self.nombre = QLineEdit()
        form.addRow("Nombre", self.nombre)
        self.capacidad = QLineEdit()
        if tabla == "locaciones":
            form.addRow("Capacidad", self.capacidad)
            self.capacidad.setPlaceholderText("Entero positivo o INF")
        aviso = QLabel("Al cambiar nombres, revisa las expresiones de lógica. Solo se actualizan las referencias directas.")
        aviso.setWordWrap(True)
        layout.addWidget(aviso)
        buttons = QHBoxLayout()
        layout.addLayout(buttons)
        self.borrar = QPushButton("Eliminar")
        cancelar = QPushButton("Cancelar")
        self.guardar = QPushButton()
        buttons.addWidget(self.borrar)
        buttons.addStretch()
        buttons.addWidget(cancelar)
        buttons.addWidget(self.guardar)
        self.guardar.setDefault(True)
        self.borrar.clicked.connect(lambda: self.aplicar(True))
        cancelar.clicked.connect(self.reject)
        self.guardar.clicked.connect(lambda: self.aplicar(False))
        self.selector.currentIndexChanged.connect(self.cargar)
        self.selector.setCurrentIndex(0 if indice is None else indice + 1)
        self.cargar()
        self.nombre.setFocus()

    def cargar(self):
        i = self.selector.currentIndex()
        self.indice = i - 1 if i else None
        row = getattr(self.project, self.tabla)[i - 1] if i else {}
        self.nombre.setText(row.get("nombre", ""))
        self.capacidad.setText(row.get("capacidad", "1"))
        self.guardar.setText("Guardar" if i else "Crear")
        self.borrar.setVisible(bool(i))

    def aplicar(self, borrar):
        args = self.project, self.tabla, self.indice
        try:
            if borrar:
                original = self.selector.currentText()
                if QMessageBox.question(self, "Eliminar", f"¿Eliminar «{original}»?",
                                        QMessageBox.Yes | QMessageBox.No, QMessageBox.No) != QMessageBox.Yes:
                    return
                eliminar(*args)
            elif not editar(*args, self.nombre.text(), self.capacidad.text()):
                self.reject()
                return
        except ValueError as error:
            QMessageBox.warning(self, "Revisa el elemento", str(error))
            return
        self.accept()

"""Vista previa de los símbolos integrados, independiente del proyecto."""
from pathlib import Path

from PySide6.QtCore import Qt
from PySide6.QtSvgWidgets import QSvgWidget
from PySide6.QtWidgets import (
    QDialog, QGridLayout, QLabel, QPushButton, QVBoxLayout, QFrame
)

ROOT = Path(__file__).resolve().parents[1] / "figures"
FIGURES = (
    ("press", "Prensa hidráulica"),
    ("oven", "Horno industrial"),
    ("rack", "Estantería"),
    ("belt", "Transportador"),
    ("box", "Caja"),
    ("gear", "Engrane"),
    ("pallet", "Tarima"),
    ("drum", "Tambor"),
)


class Gallery(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Biblioteca gráfica")
        layout = QVBoxLayout(self)
        layout.setContentsMargins(22, 18, 22, 18)
        layout.setSpacing(12)
        layout.addWidget(QLabel("<h2>Biblioteca gráfica</h2>"))
        for start, title in ((0, "Locaciones"), (4, "Entidades")):
            layout.addWidget(QLabel(f"<b>{title}</b>"))
            grid = QGridLayout()
            grid.setSpacing(10)
            for column, (key, name) in enumerate(FIGURES[start:start + 4]):
                card = QFrame()
                card.setStyleSheet("QFrame#sample {background: rgba(123,155,192,0.11);"
                                   "border: 1px solid rgba(125,157,190,0.35);border-radius: 9px;}")
                card.setObjectName("sample")
                stack = QVBoxLayout(card)
                icon = QSvgWidget(str(ROOT / f"{key}.svg"))
                icon.setFixedSize(96, 96)
                icon.setAccessibleName(name)
                stack.addWidget(icon, 0, Qt.AlignCenter)
                stack.addWidget(QLabel(name), 0, Qt.AlignCenter)
                grid.addWidget(card, 0, column)
                grid.setColumnMinimumWidth(column, 148)
                grid.setColumnStretch(column, 1)
            layout.addLayout(grid)
        layout.addWidget(QLabel("Vista previa · La asignación de figuras aún no está disponible."))
        close = QPushButton("Cerrar")
        close.clicked.connect(self.accept)
        layout.addWidget(close, 0, Qt.AlignRight)

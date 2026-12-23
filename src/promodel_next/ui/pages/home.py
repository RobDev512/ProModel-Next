"""Inicio dinámico: bienvenida sin modelo y portada del modelo abierto."""
from pathlib import Path

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import QFrame, QGridLayout, QHBoxLayout, QLabel, QPushButton, QScrollArea, QVBoxLayout, QWidget

from ..icons import make_icon
from ..widgets.controls import square_button

RECENTS = 5


def clear_layout(layout):
    while layout.count():
        item = layout.takeAt(0)
        if item.widget():
            item.widget().hide()
            item.widget().deleteLater()


class HomePage(QScrollArea):
    open_recent = Signal(str)
    forget_recent = Signal(str)
    clear_recents = Signal()
    go_to = Signal(int)

    def __init__(self, title, new, open_, import_, run, close):
        super().__init__()
        self.setWidgetResizable(True)
        self.setFrameShape(QFrame.Shape.NoFrame)
        self.state = None
        page = QWidget()
        page.setObjectName("homeBody")
        self.setObjectName("homeScroll")
        self.setStyleSheet("QScrollArea#homeScroll, QWidget#homeBody {background:transparent;border:0;}")
        self.setWidget(page)
        self.viewport().setAutoFillBackground(False)
        layout = QVBoxLayout(page)
        layout.setContentsMargins(32, 32, 32, 32)
        layout.setSpacing(12)
        self.title = title
        layout.addWidget(title)
        self.subtitle = QLabel()
        self.subtitle.setWordWrap(True)
        self.subtitle.setTextFormat(Qt.TextFormat.PlainText)
        layout.addWidget(self.subtitle)

        # Portada del modelo abierto
        self.current = QWidget()
        card = QVBoxLayout(self.current)
        card.setContentsMargins(0, 8, 0, 8)
        card.setSpacing(12)
        self.facts = QLabel()
        self.facts.setWordWrap(True)
        card.addWidget(self.facts)
        row = QHBoxLayout()
        row.setSpacing(8)
        self.resume = self.button("Continuar en el lienzo", "processes")
        self.resume.clicked.connect(lambda: self.go_to.emit(2))
        self.run = self.button("Ejecutar simulación", "play")
        self.run.clicked.connect(run.trigger)
        self.run_action = run
        self.close_model = self.button("Cerrar modelo")
        self.close_model.clicked.connect(close.trigger)
        for button in (self.resume, self.run, self.close_model):
            row.addWidget(button)
        row.addStretch()
        card.addLayout(row)
        layout.addWidget(self.current)

        # Acciones comunes a los dos estados
        self.actions_title = self.heading("Cambiar de modelo")
        layout.addWidget(self.actions_title)
        grid = QGridLayout()
        grid.setHorizontalSpacing(16)
        grid.setVerticalSpacing(10)
        self.hints = []
        for i, (action, text, icon, hint) in enumerate((
                (new, "Nuevo modelo", "new", "Comienza un modelo de simulación desde cero."),
                (open_, "Abrir modelo", "open", "Abre un proyecto nativo con extensión PMNEXT."),
                (import_, "Importar ProModel", "import", "Importa modelos MOD o exportaciones TXT de ProModel."))):
            button = self.button(text, icon)
            button.setMinimumWidth(230)
            button.clicked.connect(action.trigger)
            label = QLabel(hint)
            label.setWordWrap(True)
            grid.addWidget(button, i, 0)
            grid.addWidget(label, i, 1)
        grid.setColumnStretch(1, 1)
        layout.addLayout(grid)

        self.recent_title = QWidget()
        header = QHBoxLayout(self.recent_title)
        header.setContentsMargins(0, 0, 0, 0)
        header.addWidget(self.heading("Recientes"))
        header.addStretch()
        self.clear_button = QPushButton("Limpiar lista")
        self.clear_button.setToolTip("Quita todos los modelos de la lista. Los archivos no se borran.")
        self.clear_button.clicked.connect(self.clear_recents)
        header.addWidget(self.clear_button)
        layout.addWidget(self.recent_title)
        self.recents = QVBoxLayout()
        self.recents.setSpacing(6)
        layout.addLayout(self.recents)
        layout.addStretch()

    @staticmethod
    def heading(text):
        label = QLabel(text)
        label.setObjectName("homeHeading")
        label.setIndent(0)
        label.setStyleSheet("QLabel#homeHeading {font-size:15px;font-weight:600;padding-top:10px;}")
        return label

    @staticmethod
    def button(text, icon=None):
        button = QPushButton(text)
        button.setObjectName("homeAction")
        if icon:
            button.setIcon(make_icon(icon))
        return button

    def load(self, project, path, dirty, recent):
        """Refleja el modelo abierto. No reconstruye nada si no hubo cambios."""
        counts = None if project is None else tuple(
            len(getattr(project, key)) for key in ("entidades", "locaciones", "arribos", "procesos"))
        path = str(path) if path else None
        files = [p for p in recent if p != path and Path(p).is_file()][:RECENTS]
        state = (project and project.nombre, path, dirty, counts, project and project.importacion_parcial, tuple(files))
        self.run.setEnabled(self.run_action.isEnabled())
        if state == self.state:
            return
        self.state = state
        active = project is not None
        self.current.setVisible(active)
        self.actions_title.setVisible(active)
        if active:
            self.title.setText(project.nombre or "Modelo sin título")
            saved = ("Importación parcial, la simulación no está disponible" if project.importacion_parcial
                     else "Cambios sin guardar" if dirty else "Guardado")
            self.subtitle.setText(f"{saved}  ·  {path or 'Todavía no tiene archivo'}")
            names = (("entidad", "entidades"), ("locación", "locaciones"), ("arribo", "arribos"), ("proceso", "procesos"))
            self.facts.setText(("&nbsp;"*6).join(f"<b style='font-size:17px;color:#3b82f6'>{n}</b> {names[i][n != 1]}"
                                            for i, n in enumerate(counts)))
        else:
            self.title.setText("Bienvenido a ProModel Next")
            self.subtitle.setText("Diseña, administra y simula modelos de eventos discretos.")
        clear_layout(self.recents)
        self.recent_title.setVisible(bool(files))
        for file in files:
            button = QPushButton(f"{Path(file).stem.replace('&', '&&')}   ·   {Path(file).parent.name.replace('&', '&&')}")
            button.setObjectName("recentModel")
            button.setStyleSheet("QPushButton#recentModel {text-align:left;padding:8px 12px;}")
            button.setToolTip(file)
            button.clicked.connect(lambda _=False, p=file: self.open_recent.emit(p))
            forget = square_button("Quitar de recientes", "close")
            forget.setObjectName("forgetRecent")
            forget.clicked.connect(lambda _=False, p=file: self.forget_recent.emit(p))
            line = QWidget()
            row = QHBoxLayout(line)
            row.setContentsMargins(0, 0, 0, 0)
            row.setSpacing(6)
            row.addWidget(button, 1)
            row.addWidget(forget)
            self.recents.addWidget(line)

"""Informe adaptable de la corrida. Una sola superficie para tablas y gráficas."""
from statistics import mean

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QScrollArea, QWidget, QVBoxLayout, QGridLayout, QLabel, QFrame

from .playback import Series


class Dashboard(QScrollArea):
    def __init__(self):
        super().__init__()
        self.setWidgetResizable(True)
        self.setFrameShape(QFrame.NoFrame)
        self.setStyleSheet("QScrollArea {background:transparent;border:0;}")
        self.body = QWidget()
        self.setWidget(self.body)
        self.viewport().setAutoFillBackground(False)
        self.body.setAutoFillBackground(False)
        self.grid = QGridLayout(self.body)
        self.grid.setContentsMargins(0, 0, 8, 0)
        self.grid.setSpacing(12)
        self.grid.setAlignment(Qt.AlignTop)
        self.blocks = []
        self.tables = []
        self.plots = []
        self.filter = 0
        self.layout_key = None

    def clear(self):
        for card in self.blocks:
            self.grid.removeWidget(card)
            card.hide()
            card.deleteLater()
        self.blocks.clear()
        self.tables.clear()
        self.plots.clear()
        self.layout_key = None

    def card(self, title, child):
        wrapper = QFrame(self.body)
        wrapper.setObjectName("reportCard")
        wrapper.setStyleSheet("""
            QFrame#reportCard {background:#111e32;border:1px solid #334760;border-radius:10px;}
            QLabel#reportTitle {font-weight:600;color:#b8d9ff;font-size:14px;background:transparent;}
        """)
        layout = QVBoxLayout(wrapper)
        layout.setContentsMargins(10, 9, 10, 9)
        label = QLabel(title)
        label.setObjectName("reportTitle")
        label.setWordWrap(True)
        layout.addWidget(label)
        layout.addWidget(child)
        self.blocks.append(wrapper)

    def add_table(self, table, title):
        self.tables.append(table)
        self.card(title, table)

    def load(self, rows):
        data = [[(loc, mean(row[key][loc] for row in rows)*scale) for loc in rows[0][key]]
                for key, scale in (("ocupacion_media", 1), ("utilizacion", 100))]
        for key in ("salidas", "tiempo_medio"):
            data.append([(f"Réplica {i+1}", r[key]) for i, r in enumerate(rows)])
        data.append([(name, sum(r["entidades"][name]["salidas"] for r in rows))
                     for name in rows[0]["entidades"]])
        titles = ("Ocupación media por locación · entidades", "Utilización media · capacidad finita",
                  "Salidas por réplica", "Tiempo medio por réplica · min", "Salidas por entidad")
        for i, (title, values) in enumerate(zip(titles, data)):
            plot = Series()
            plot.data = values
            plot.percent = i == 1
            plot.setMinimumHeight(40+34*max(1,len(values)))
            plot.setToolTip("\n".join(f"{k} · {v:,.2f}" if v is not None else f"{k} · —"
                                        for k,v in values[:12]))
            self.plots.append(plot)
            area = QScrollArea()
            area.setFrameShape(QFrame.NoFrame)
            area.setWidgetResizable(True)
            area.setWidget(plot)
            area.setFixedHeight(min(250, plot.minimumHeight()))
            self.card(title, area)
        self.mode(0)

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self.arrange()

    def mode(self, index):
        self.filter = index
        self.arrange()
        self.verticalScrollBar().setValue(0)

    def arrange(self):
        if len(self.blocks) != 8:
            return
        width = self.viewport().width()
        cols = 1
        if self.filter == 0 and width >= 1100:
            cols = 2
        elif self.filter == 1:
            cols = 3 if width >= 1300 else 2 if width >= 840 else 1
        elif self.filter == 3 and width >= 1300:
            cols = 2
        if self.layout_key == (cols, self.filter):
            return
        self.layout_key = cols, self.filter
        for card in self.blocks:
            self.grid.removeWidget(card)
            card.hide()
        for i in range(3):
            self.grid.setColumnStretch(i, int(i < cols))
        if self.filter == 0 and cols == 2:
            self.grid.setColumnStretch(0, 6)
            self.grid.setColumnStretch(1, 5)
        order = {0:[0,3,1,7,2,5,4,6], 1:[3,4,7,5,6], 3:[0,1,2]}[self.filter]
        for i, index in enumerate(order):
            row, col = divmod(i, cols)
            span = cols if self.filter == 3 and index == 2 else 1
            self.grid.addWidget(self.blocks[index], row, col, 1, span, Qt.AlignTop)
            self.blocks[index].show()

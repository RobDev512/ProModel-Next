"""Indicadores compactos de capacidad y estado de recursos."""
from PySide6.QtCore import Qt
from PySide6.QtWidgets import QScrollArea, QWidget, QHBoxLayout, QLabel, QProgressBar
from ..icons import make_icon


class ResourceStrip(QScrollArea):
    def __init__(self):
        super().__init__()
        self.setWidgetResizable(True)
        self.setVerticalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.setFixedHeight(62)
        self.setStyleSheet("QScrollArea{border:1px solid #805a34;background:#211f20;border-radius:10px}")
        self.viewport().setAutoFillBackground(False)
        self.bars = {}
        self.hide()

    def load(self, resources, stops=()):
        body = QWidget()
        row = QHBoxLayout(body)
        row.setContentsMargins(10,2,10,2)
        self.bars.clear()
        for name, total in resources.items():
            icon = QLabel()
            icon.setPixmap(make_icon("resources","#70baff").pixmap(22,22))
            row.addWidget(icon)
            bar = QProgressBar()
            bar.setStyleSheet("QProgressBar{background:#192940;border:1px solid #39506a;"
                              "border-radius:7px;color:#ebf4ff;text-align:center;min-height:32px}"
                              "QProgressBar::chunk{background:#126675;border-radius:6px}")
            bar.setRange(0,total)
            bar.setValue(0)
            bar.setFormat(f"{name}   ·   {total} unidades")
            bar.setMinimumWidth(max(250,bar.fontMetrics().horizontalAdvance(name)+(300 if name in stops else 225)))
            bar.setAccessibleName(name)
            row.addWidget(bar)
            self.bars[name] = bar
        row.addStretch()
        self.setWidget(body)
        body.setAutoFillBackground(False)
        self.viewport().setAutoFillBackground(False)
        self.setVisible(bool(resources))

    def show_state(self, stage):
        if stage.trace is None:
            return
        for name,bar in self.bars.items():
            used, waiting = stage.trace.estado(name,stage.clock()) if stage.index else (0,0)
            bar.setValue(used)
            text = f"{name}   ·   {used}/{bar.maximum()} en uso   ·   Cola {waiting}"
            out = stage.trace.detenido("R",name,stage.clock())
            if out:
                text += f"   ·   {out} fuera"
            if bar.format()!=text:
                bar.setFormat(text)

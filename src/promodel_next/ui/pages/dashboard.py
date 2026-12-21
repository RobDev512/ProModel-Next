"""Informe adaptable de la corrida. Una sola superficie para tablas y gráficas."""


from PySide6.QtCore import Qt
from PySide6.QtWidgets import QScrollArea, QWidget, QVBoxLayout, QGridLayout, QLabel, QFrame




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
        self.layout_key = None

    def clear(self):
        for card in self.blocks:
            self.grid.removeWidget(card)
            card.hide()
            card.deleteLater()
        self.blocks.clear()
        self.tables.clear()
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

    def resizeEvent(self,event):
        super().resizeEvent(event)
        self.arrange()

    def arrange(self):
        cols = 2 if self.viewport().width()>=1300 else 1
        key = (cols,len(self.blocks))
        if self.layout_key == key:
            return
        self.layout_key = key
        self.grid.setColumnStretch(0,1)
        self.grid.setColumnStretch(1,int(cols==2))
        for i,card in enumerate(self.blocks):
            self.grid.removeWidget(card)
            row,col = (i,0) if cols==1 else (0,i) if i<2 else (i-1,0)
            self.grid.addWidget(card,row,col,1,cols if i>=2 else 1,Qt.AlignTop)
            card.show()

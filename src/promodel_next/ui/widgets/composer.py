from copy import deepcopy
from math import sin, cos, radians
from PySide6.QtCore import Qt, QRectF, QPointF
from PySide6.QtGui import QPainter, QPen, QColor, QPixmap, QIcon, QFont
from PySide6.QtWidgets import (QWidget, QDialog, QVBoxLayout, QHBoxLayout, QPushButton,
    QListWidget, QLabel, QSpinBox, QColorDialog, QInputDialog, QFormLayout)
from .gallery import symbol
from ...models.graphics import TOOLS


def artwork(key, spec):
    icon = symbol(key)
    if icon.isNull():
        return icon
    pic = QPixmap(320, 320)
    pic.fill(Qt.transparent)
    q = QPainter(pic)
    q.setRenderHint(QPainter.SmoothPixmapTransform)
    q.translate(160, 160)
    angle = spec.get("angle", 0)
    q.rotate(angle)
    w, h = (spec.get(k, 100)*3.2 for k in ("width", "height"))
    c, s = abs(cos(radians(angle))), abs(sin(radians(angle)))
    scale = min(1, 320/max(w*c+h*s, h*c+w*s))
    q.scale(scale, scale)
    source = icon.pixmap(320, 320)
    q.drawPixmap(QRectF(-w/2, -h/2, w, h), source, QRectF(source.rect()))
    q.resetTransform()
    if spec.get("color"):
        q.setCompositionMode(QPainter.CompositionMode_SourceAtop)
        tint = QColor(spec["color"])
        tint.setAlpha(155)
        q.fillRect(pic.rect(), tint)
    q.end()
    return QIcon(pic)


def render(q, icon, spec, selected=-1):
    q.save()
    q.setRenderHint(QPainter.Antialiasing)
    q.setRenderHint(QPainter.SmoothPixmapTransform)
    if icon and not icon.isNull():
        q.drawPixmap(0, 0, 100, 100, icon.pixmap(320, 320))
    font = QFont("Segoe UI")
    font.setPixelSize(10)
    font.setBold(True)
    for i, (kind, x, y, text) in enumerate(spec.get("items", [])):
        q.save()
        q.translate(x, y)
        q.setFont(font)
        q.setPen(QPen(QColor("white"), 1))
        q.setBrush(QColor("#142438"))
        if kind == "Punto de entidad":
            q.fillRect(-6,-6,12,12,QColor("#dc2626"))
            q.setPen(QPen(QColor("white"),2))
            q.drawLine(-5,-5,5,5)
            q.drawLine(-5,5,5,-5)
        elif kind == "Estado":
            q.setBrush(QColor("#3585ff"))
            q.drawEllipse(-6,-6,12,12)
        elif kind == "Región":
            q.setBrush(Qt.NoBrush)
            q.setPen(QPen(QColor("#39cfe8"),1.5,Qt.DashLine))
            q.drawRect(-18,-13,36,26)
        elif kind == "Medidor":
            q.drawRect(-5,-11,10,22)
            q.fillRect(-4,0,8,10,QColor("#2dd4bf"))
        elif kind == "Correa / fila":
            q.drawRect(-20,-5,40,10)
            for n in range(-16,20,4):
                q.drawLine(n,-5,n,5)
        else:
            label = text if kind == "Etiqueta" else "00"
            width = min(96,q.fontMetrics().horizontalAdvance(label)+6)
            box = QRectF(-width/2,-7,width,14)
            q.drawRoundedRect(box,2,2)
            q.drawText(box,Qt.AlignCenter,q.fontMetrics().elidedText(label,Qt.ElideRight,width-3))
        if i == selected:
            q.setPen(QPen(QColor("#ffbe44"),1))
            q.setBrush(Qt.NoBrush)
            q.drawEllipse(-9,-9,18,18)
        q.restore()
    q.restore()


class Board(QWidget):
    def __init__(self, owner):
        super().__init__()
        self.owner = owner
        self.setFixedSize(360,360)
        self.index = -1
        self.drag = False

    def paintEvent(self, event):
        q = QPainter(self)
        q.fillRect(self.rect(), QColor("#162339"))
        q.scale(3.6,3.6)
        render(q, self.owner.icon, self.owner.spec, self.index)
        q.end()

    def coords(self, event):
        return [max(6,min(94,round(v/3.6))) for v in (event.position().x(),event.position().y())]

    def mousePressEvent(self, event):
        if not self.owner.location:
            return
        x,y = self.coords(event)
        items = self.owner.spec["items"]
        self.index = next((i for i in reversed(range(len(items)))
                           if abs(items[i][1]-x)<=6 and abs(items[i][2]-y)<=6), -1)
        if self.index < 0 and event.button() == Qt.LeftButton:
            kind = TOOLS[self.owner.tools.currentRow()]
            text = ""
            if kind == "Etiqueta":
                text, ok = QInputDialog.getText(self, "Etiqueta", "Texto (hasta 40 caracteres)")
                if not ok or not text.strip():
                    return
                text = text.strip()[:40]
            items.append([kind,x,y,text])
            self.index = len(items)-1
        self.drag = self.index >= 0 and event.button() == Qt.LeftButton
        self.update()

    def mouseMoveEvent(self, event):
        if self.drag and self.index >= 0:
            self.owner.spec["items"][self.index][1:3] = self.coords(event)
            self.update()

    def mouseReleaseEvent(self, event):
        self.drag = False


class Composer(QDialog):
    def __init__(self, parent, key, spec, location):
        super().__init__(parent)
        self.setWindowTitle("Editar gráfico")
        self.key, self.location = key, location
        self.spec = deepcopy(spec)
        if location:
            self.spec.setdefault("items", [])
        root = QVBoxLayout(self)
        row = QHBoxLayout()
        root.addLayout(row)
        controls = QVBoxLayout()
        row.addLayout(controls)
        self.board = Board(self)
        row.addWidget(self.board)
        if location:
            self.tools = QListWidget()
            self.tools.setObjectName("componentTools")
            self.tools.addItems(TOOLS)
            self.tools.setCurrentRow(0)
            self.tools.setFixedWidth(210)
            controls.addWidget(self.tools)
            root.addWidget(QLabel("Clic para colocar · Arrastra para mover · Clic derecho para seleccionar"))
            root.addWidget(QLabel("Los indicadores son muestras estáticas. Las dimensiones se expresan en % del recuadro."))
        form = QFormLayout()
        controls.addLayout(form)
        for key, label in (("width","Ancho"), ("height","Alto"), ("angle","Giro")):
            spin = QSpinBox()
            spin.setMinimumHeight(38)
            spin.setMinimumWidth(110)
            spin.setStyleSheet("QSpinBox { padding: 3px 8px; }")
            angle = key == "angle"
            spin.setRange(0 if angle else 20,359 if angle else 100)
            spin.setSuffix("°" if angle else " %")
            spin.setValue(spec.get(key,0 if angle else 100))
            spin.valueChanged.connect(lambda v,k=key: self.change(k,v))
            form.addRow(label,spin)
        actions = QHBoxLayout()
        root.addLayout(actions)
        for label, slot in (("Color",self.color),("Original",self.reset_color),
                            ("Borrar punto/objeto",self.remove),("Ver",self.preview),
                            ("Aceptar",self.accept),("Cancelar",self.reject)):
            if label.startswith("Borrar") and not location:
                continue
            btn = QPushButton(label)
            btn.setAutoDefault(False)
            btn.clicked.connect(slot)
            actions.addWidget(btn)
        self.refresh()

    def refresh(self):
        self.icon = artwork(self.key,self.spec)
        self.board.update()

    def change(self,key,value):
        self.spec[key] = value
        self.refresh()

    def color(self):
        color = QColorDialog.getColor(QColor(self.spec.get("color") or "#369cf4"), self)
        if color.isValid():
            self.change("color",color.name())

    def reset_color(self):
        self.spec.pop("color",None)
        self.refresh()

    def remove(self):
        if self.board.index >= 0:
            self.spec["items"].pop(self.board.index)
            self.board.index = -1
            self.board.update()

    def preview(self):
        dialog = QDialog(self)
        dialog.setWindowTitle("Vista previa")
        panel = QVBoxLayout(dialog)
        view = Board(self)
        view.setAttribute(Qt.WA_TransparentForMouseEvents)
        panel.addWidget(view)
        dialog.exec()
        dialog.deleteLater()

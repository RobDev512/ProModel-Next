"""Capa visual compartida por el lienzo y Stage."""
from base64 import b64encode, b64decode
from functools import lru_cache
from PySide6.QtCore import Qt, QRectF, QBuffer, QIODevice, QSize
from PySide6.QtGui import QColor, QImage, QImageReader, QPen
from PySide6.QtWidgets import (QDialog, QFormLayout, QLineEdit, QToolButton, QButtonGroup, QLabel, QHBoxLayout, QVBoxLayout, QListWidget, QListWidgetItem, QListView,
    QFileDialog, QMessageBox, QPushButton, QColorDialog, QGraphicsItem, QDialogButtonBox)
from ..carpetas import en_carpeta
from ...models.decoration import KINDS, validate, valor
from PySide6.QtGui import QPixmap, QPainter, QIcon, QPolygonF
from PySide6.QtCore import QPointF
from ..widgets.controls import Stepper
from ..widgets.gallery import Selector


def encode(path):
    reader = QImageReader(str(path))
    reader.setAutoTransform(True)
    size = reader.size()
    if (reader.format().data().lower() not in (b'png', b'jpeg', b'jpg')
            or size.isEmpty() or size.width()*size.height() > 16000000):
        raise ValueError("Elige una imagen PNG o JPEG de hasta 16 megapíxeles.")
    if max(size.width(),size.height()) > 1024:
        reader.setScaledSize(size.scaled(QSize(1024,1024),Qt.KeepAspectRatio))
    image = reader.read()
    buffer = QBuffer()
    buffer.open(QIODevice.WriteOnly)
    if image.isNull() or not image.save(buffer,"PNG"):
        raise ValueError("No se pudo leer la imagen.")
    return b64encode(buffer.data().data()).decode("ascii")


@lru_cache(maxsize=12)
def picture(data):
    return QImage.fromData(b64decode(data),"PNG")


def bounds(d):
    return QRectF(d["x"],d["y"],d["w"],d["h"])


def contrast(a,b):
    """Contraste entre dos colores, de 1 a 21 (WCAG)."""
    def light(c):
        parts = [v/12.92 if v <= .04045 else ((v+.055)/1.055)**2.4 for v in (c.redF(),c.greenF(),c.blueF())]
        return .2126*parts[0]+.7152*parts[1]+.0722*parts[2]
    x,y = sorted((light(QColor(a)),light(QColor(b))))
    return (y+.05)/(x+.05)


@lru_cache(maxsize=256)
def readable(color,background,wanted=4.5):
    """Mismo tono, más oscuro o más claro solo lo necesario para leerse sobre el fondo."""
    c = QColor(color)
    if contrast(c,background) >= wanted:
        return color
    h,s,l,_ = c.getHslF()
    step = -.02 if contrast("#000000",background) > contrast("#ffffff",background) else .02
    while 0 < l < 1 and contrast(c,background) < wanted:
        l = max(0.,min(1.,l+step))
        c = QColor.fromHslF(max(h,0.),s,l)
    return c.name() if contrast(c,background) >= wanted else ("#000000" if step < 0 else "#ffffff")


def text_background(d,items,background):
    """Un texto colocado sobre una imagen conserva el color que eligió la persona."""
    if d["kind"] not in ("Texto","Variable") or any(o["kind"] == "Imagen" and bounds(o).intersects(bounds(d)) for o in items):
        return None
    return background


def pixels(q,size,bold=False):
    font = q.font()
    font.setPixelSize(max(1,round(size)))
    font.setBold(bold)
    q.setFont(font)
    return q.fontMetrics()


def draw_variable(q,r,d,ink,text):
    """El nombre arriba y el valor grande. Si no caben los dos, solo el valor."""
    q.drawRoundedRect(r.adjusted(1,1,-1,-1),8,8)
    q.setPen(ink)
    inside = r.adjusted(8,4,-8,-4)
    name = max(9,round(d["size"]*.5))
    if inside.height() >= name*1.4+d["size"]*1.1:
        metrics = pixels(q,name)
        top = QRectF(inside.x(),inside.y(),inside.width(),name*1.4)
        q.drawText(top,Qt.AlignCenter,metrics.elidedText(d["text"],Qt.ElideRight,int(inside.width())))
        inside.setTop(top.bottom())
    size = min(d["size"],inside.height()*.9)
    width = pixels(q,size,True).horizontalAdvance(text)
    if width > inside.width():
        pixels(q,size*inside.width()/width,True)
    q.drawText(inside,Qt.AlignCenter,text)


def draw(q,d,selected=False,background=None,value=None):
    """background es el color del fondo; solo cambia cómo se muestra el texto, no el valor guardado."""
    q.save()
    try:
        r = QRectF(0,0,d["w"],d["h"])
        c = QColor(d["color"])
        q.setPen(QPen(c,2))
        ink = QColor(c)
        ink.setAlpha(38)
        q.setBrush(ink)
        if d["kind"] == "Imagen":
            im = picture(d["png"])
            if im.isNull():
                q.drawText(r,Qt.AlignCenter,"Imagen dañada")
            else:
                target = QRectF()
                target.setSize(im.size().toSizeF().scaled(r.size(),Qt.KeepAspectRatio))
                target.moveCenter(r.center())
                q.drawImage(target,im)
        elif d["kind"] == "Texto":
            font = q.font()
            font.setPixelSize(d["size"])
            q.setFont(font)
            if background:
                q.setPen(QColor(readable(d["color"],background)))
            q.drawText(r,Qt.AlignCenter | Qt.TextWordWrap,d["text"])
        elif d["kind"] == "Variable":
            draw_variable(q,r,d,QColor(readable(d["color"],background)) if background else c,valor(value or 0))
        elif d["kind"] in ("Flecha","Línea"):
            mid = r.height()/2
            q.setPen(QPen(c,3,Qt.SolidLine,Qt.RoundCap,Qt.RoundJoin))
            q.drawLine(QPointF(2,mid),QPointF(r.width()-2,mid))
            if d["kind"] == "Flecha":
                tip = QPointF(r.width()-2,mid)
                a = min(16,mid-3,r.width()/3)
                q.drawPolyline(QPolygonF([tip+QPointF(-a,-a),tip,tip+QPointF(-a,a)]))
        elif d["kind"] in ("Rombo","Triángulo"):
            w,h = r.width(),r.height()
            pts = [(w/2,2),(w-2,h-2),(2,h-2)] if d["kind"]=="Triángulo" else [
                (w/2,2),(w-2,h/2),(w/2,h-2),(2,h/2)]
            q.drawPolygon(QPolygonF([QPointF(x,y) for x,y in pts]))
        elif d["kind"] == "Elipse":
            q.drawEllipse(r.adjusted(1,1,-1,-1))
        else:
            q.drawRoundedRect(r.adjusted(1,1,-1,-1),10,10)
        if selected:
            q.setPen(QPen(QColor("#81c7ff"),1,Qt.DashLine))
            q.setBrush(Qt.NoBrush)
            q.drawRect(r.adjusted(1,1,-1,-1))
    finally:
        q.restore()


class LayerItem(QGraphicsItem):
    def __init__(self,page,d):
        super().__init__()
        self.page,self.d = page,d
        self.setFlags(self.GraphicsItemFlag.ItemIsSelectable | self.GraphicsItemFlag.ItemIsMovable
                      | self.GraphicsItemFlag.ItemSendsGeometryChanges)
        self.setZValue(-2)
        self.setPos(d["x"],d["y"])
        self.setToolTip("Arrastra para mover · Selecciónala y usa los puntos para cambiar el tamaño · Doble clic para editar o eliminar")

    def boundingRect(self):
        return QRectF(0,0,self.d["w"],self.d["h"])

    def paint(self,q,*args):
        project = self.page.project
        data = project.variables.get(self.d["text"]) if project and self.d["kind"] == "Variable" else None
        draw(q,self.d,self.isSelected(),
             text_background(self.d,project.decoraciones if project else (),self.page.view.colors["background"]),
             data["inicial"] if data else None)

    def itemChange(self,change,value):
        result = super().itemChange(change,value)
        if change == self.GraphicsItemChange.ItemPositionHasChanged:
            self.page.resize_frame.place()
        return result

    def mouseReleaseEvent(self,event):
        super().mouseReleaseEvent(event)
        changed = False
        for item in self.scene().items():
            if isinstance(item,LayerItem):
                x,y = [max(-100000,min(100000,round(v))) for v in (item.x(),item.y())]
                item.setPos(x,y)
                if (x,y) != (item.d["x"],item.d["y"]):
                    item.d.update(x=x,y=y)
                    changed = True
        if changed:
            self.page.history_sync()
            self.page.positions_changed.emit()


def thumbnail(d,value=None):
    pix = QPixmap(150,76)
    pix.fill(Qt.transparent)
    q = QPainter(pix)
    try:
        q.setRenderHint(QPainter.Antialiasing)
        q.setRenderHint(QPainter.SmoothPixmapTransform)
        scale = min(132/d["w"],60/d["h"])
        q.translate((150-d["w"]*scale)/2,(76-d["h"]*scale)/2)
        q.scale(scale,scale)
        draw(q,d,value=value)
    finally:
        q.end()
    return QIcon(pix)


def palette(parent,initial,change):
    row = QHBoxLayout()
    row.setSpacing(4)
    group = QButtonGroup(parent)
    for i,k in enumerate(KINDS):
        btn = QToolButton(parent)
        btn.setCheckable(True)
        btn.setText(k)
        btn.setFixedSize(82,72)
        btn.setToolButtonStyle(Qt.ToolButtonTextUnderIcon)
        btn.setStyleSheet("QToolButton{color:#cde3ff;background:#142238;border:1px solid #344861;border-radius:8px;font-size:11px} QToolButton:hover{background:#203c59} QToolButton:checked{background:#214d7b;border-color:#69b4ff}")
        sample = dict(kind=k,w=100,h=52,color="#7dbbff",text="Aa",size=38)
        if k=="Variable":
            sample.update(text="Total",size=24)
        if k=="Imagen":
            from ..icons import make_icon
            btn.setIcon(make_icon("gallery","#7dbbff"))
            if btn.icon().isNull():
                btn.setIcon(parent.style().standardIcon(parent.style().StandardPixmap.SP_FileDialogContentsView))
        else:
            btn.setIcon(thumbnail(sample,12))
        btn.setIconSize(QSize(60,32))
        group.addButton(btn,i)
        btn.setChecked(initial==k)
        row.addWidget(btn)
    group.idClicked.connect(lambda i:change(KINDS[i]))
    return row


def edit(page,index=None,initial="Texto"):
    if page.project is None:
        return
    items = page.project.decoraciones
    center = page.view.mapToScene(page.view.viewport().rect().center())
    d = dict(items[index]) if index is not None else dict(kind=initial,text="Zona de trabajo",
        x=round(center.x())-130,y=round(center.y())-40,w=260,h=80,color="#75baff",size=20,png="")
    dlg = QDialog(page)
    dlg.setWindowTitle("Decoración del lienzo")
    form = QFormLayout(dlg)
    form.setSpacing(10)
    form.addRow(palette(dlg,d["kind"],lambda value:refresh(value)))
    label = QLineEdit(d["text"])
    label.setMaxLength(160)
    form.addRow("Texto",label)
    variable = Selector()
    variable.setAccessibleName("Variable")
    variable.addItems(page.project.variables)
    if d["kind"] == "Variable":
        variable.setCurrentText(d["text"])
    form.addRow("Variable",variable)
    missing = QLabel("Este modelo no tiene variables. Créalas en Variables y lógica.")
    form.addRow(missing)
    spins = {}
    for pair in [(("w","Ancho",24,2400),("h","Alto",24,2400)),
                 (("x","X",-100000,100000),("y","Y",-100000,100000))]:
        line = QHBoxLayout()
        for key,title,lo,hi in pair:
            spin = spins[key] = Stepper(lo,hi,d[key],label=title)
            caption = QLabel(title)
            caption.setFixedWidth(52)
            line.addWidget(caption)
            line.addWidget(spin,1)
        form.addRow(line)
    spins["size"] = Stepper(9,96,d["size"],label="Letra")
    form.addRow("Letra (px)",spins["size"])
    color = QPushButton()
    def swatch(c):
        color.setText("  "+c.name().upper())
        block = QPixmap(54,21)
        block.fill(c)
        color.setIcon(QIcon(block))
        color.setIconSize(block.size())
    swatch(QColor(d["color"]))
    def choose():
        c = QColorDialog.getColor(QColor(color.text().strip()),dlg)
        if c.isValid():
            swatch(c)
    color.clicked.connect(choose)
    form.addRow("Color",color)
    photo = QPushButton("Cambiar imagen" if d["png"] else "Elegir PNG o JPEG")
    def select():
        path,_ = QFileDialog.getOpenFileName(dlg,"Imagen",en_carpeta(),"Imágenes (*.png *.jpg *.jpeg)")
        if path:
            try:
                d["png"] = encode(path)
                photo.setText("Imagen lista · Cambiar")
            except ValueError as error:
                QMessageBox.warning(dlg,"Imagen",str(error))
    photo.clicked.connect(select)
    form.addRow(photo)
    def refresh(value):
        d["kind"] = value
        form.setRowVisible(label,value=="Texto")
        form.setRowVisible(variable,value=="Variable" and variable.count()>0)
        form.setRowVisible(missing,value=="Variable" and not variable.count())
        form.setRowVisible(spins["size"],value in ("Texto","Variable"))
        form.setRowVisible(color,value!="Imagen")
        form.setRowVisible(photo,value=="Imagen")
        dlg.adjustSize()

    buttons = QDialogButtonBox()
    buttons.addButton("Guardar",QDialogButtonBox.ButtonRole.AcceptRole)
    buttons.addButton("Cancelar",QDialogButtonBox.ButtonRole.RejectRole)
    if index is not None:
        remove = buttons.addButton("Eliminar",QDialogButtonBox.ButtonRole.DestructiveRole)
        remove.clicked.connect(lambda: dlg.done(2))
    buttons.rejected.connect(dlg.reject)
    form.addRow(buttons)
    result = items.copy()
    def save():
        for spin in spins.values():
            spin.commit_text()
        text = variable.currentText() if d["kind"]=="Variable" else label.text().strip()
        data = dict(d,kind=d["kind"],color=color.text().strip().lower(),text=text,
                    **{k:s.value() for k,s in spins.items()})
        if data["kind"] != "Imagen":
            data["png"] = ""
        elif not data["png"]:
            QMessageBox.warning(dlg,"Imagen","Selecciona una imagen.")
            return
        result[:] = items
        if index is None:
            result.append(data)
        else:
            result[index] = data
        try:
            validate(result,page.project.variables)
        except ValueError as error:
            QMessageBox.warning(dlg,"Decoración",str(error))
            return
        dlg.accept()
    buttons.accepted.connect(save)
    refresh(d["kind"])
    answer = dlg.exec()
    dlg.deleteLater()
    if not answer:
        return
    if answer == 2:
        result = items.copy()
        del result[index]
    if result != items:
        page.project.decoraciones = result
        if page.display.currentText() == "Esquemático":
            page.display.setCurrentText("Híbrido")
        page.set_project(page.project)
        page.graph_exit()
        page.positions_changed.emit()


def manage(page):
    if not page.project:
        return
    if not page.project.decoraciones:
        return edit(page)
    dlg = QDialog(page)
    dlg.setWindowTitle("Decoración del lienzo")
    layout = QVBoxLayout(dlg)
    layout.addWidget(QLabel("Añadir al lienzo"))
    layout.addLayout(palette(dlg,None,lambda kind: dlg.done(1000+KINDS.index(kind))))
    layout.addWidget(QLabel("En el lienzo   ·   Selecciona una miniatura para editar"))
    grid = QListWidget()
    grid.setObjectName("decorations")
    grid.setStyleSheet("""
        QListWidget {background:#0e182b; color:#d7e7fc; border:1px solid #324761;
                     border-radius:10px; padding:5px; outline:0;}
        QListWidget::item {background:#16253b; margin:3px; border:1px solid #263d59;
                          border-radius:7px; padding:2px;}
        QListWidget::item:hover {background:#203956; border-color:#60a5fa;}
        QListWidget::item:selected {background:#224d78; color:white;}
    """)
    grid.setViewMode(QListView.IconMode)
    grid.setMovement(QListView.Static)
    grid.setResizeMode(QListView.Adjust)
    grid.setIconSize(QSize(150,76))
    grid.setGridSize(QSize(164,112))
    grid.setMinimumHeight(245)
    grid.setWordWrap(False)
    for i,d in enumerate(page.project.decoraciones,1):
        name = d["text"] if d["kind"] in ("Texto","Variable") else d["kind"]
        preview = d
        if d["kind"] == "Texto":
            preview = dict(d,w=145,h=68,size=16,text=d["text"][:35])
        item = QListWidgetItem(thumbnail(preview,page.project.variables.get(d["text"],{}).get("inicial")),f"{i} · {name[:16]}")
        item.setToolTip(f'{name}   ({d["x"]}, {d["y"]})')
        grid.addItem(item)
    layout.addWidget(grid)
    def select(item):
        dlg.done(1+grid.row(item))
    grid.itemClicked.connect(select)
    grid.itemActivated.connect(select)
    answer = dlg.exec()
    dlg.deleteLater()
    if answer>=1000:
        edit(page,initial=KINDS[answer-1000])
    elif answer:
        edit(page,answer-1)

"""Preferencia de visualización compartida por el lienzo y la simulación."""
from PySide6.QtCore import QRectF, Qt
from PySide6.QtGui import QColor, QPen, QPolygonF
from PySide6.QtCore import QPointF
from ..widgets.gallery import Selector
from ..widgets.composer import figure_box, render_card

MODES = ("Híbrido", "Esquemático", "Gráfico")


def selector():
    box = Selector()
    box.addItems(MODES)
    box.setMinimumWidth(156)
    box.setAccessibleName("Vista del modelo")
    box.setToolTip("Híbrido combina fichas y figuras. Sin figuras ni componentes se ve igual que Esquemático. Esquemático muestra los datos. Gráfico destaca los símbolos.")
    return box


def symbol_view(q, size, icon, spec, name, color, selected=False, detail=""):
    """Mantener la figura y los componentes en sus coordenadas de edición."""
    w,h = size
    x,y,side = figure_box(size)
    q.save()
    q.setPen(QPen(QColor(color),2) if selected else QPen(QColor("#39475b"),1))
    q.setBrush(QColor("#1e293b"))
    q.drawRoundedRect(QRectF(0,0,w,h),12,12)
    if not icon or icon.isNull():
        q.save()
        q.translate(x+side*.18,y+side*.18)
        q.scale(side/100,side/100)
        q.setPen(QPen(QColor(color),3))
        q.setBrush(QColor("#203d56"))
        q.drawPolygon(QPolygonF([QPointF(a,b) for a,b in
            [(2,61),(2,22),(22,10),(22,22),(42,10),(42,22),(52,22),(52,2),(62,2),(62,61)]]))
        for a in (10,27,44):
            q.drawRect(QRectF(a,36,9,10))
        q.restore()
    render_card(q,icon,spec,surface=size)
    q.setPen(Qt.NoPen)
    q.setBrush(QColor("#192e47"))
    q.drawRoundedRect(QRectF(8,7,x-13,25),6,6)
    q.setPen(QColor("#e7f3ff"))
    q.drawText(QRectF(14,7,x-24,25),Qt.AlignVCenter,
               q.fontMetrics().elidedText(name,Qt.ElideRight,int(x-24)))
    if detail:
        q.setPen(QColor(color))
        q.drawText(QRectF(12,h-25,x-16,22),Qt.AlignVCenter,detail)
    q.restore()

from PySide6.QtCore import Qt,QRectF,QPointF
from PySide6.QtGui import QPainter,QColor,QPen,QLinearGradient
from PySide6.QtWidgets import QCheckBox,QSlider


class Switch(QCheckBox):
    def __init__(self,text):
        super().__init__(text)
        self.setCursor(Qt.PointingHandCursor)
        self.setStyleSheet("QCheckBox{spacing:10px;} QCheckBox::indicator{width:36px;height:22px;background:transparent;border:0;}")
        self.setMinimumHeight(28)

    def paintEvent(self,event):
        super().paintEvent(event)
        q=QPainter(self)
        q.setRenderHint(QPainter.Antialiasing)
        y=self.height()/2
        q.setOpacity(1 if self.isEnabled() else .45)
        q.setPen(QPen(QColor("#a8dbff" if self.hasFocus() or self.underMouse() else "#496079"),1))
        q.setBrush(QColor("#167c87" if self.isChecked() else "#25374c"))
        q.drawRoundedRect(QRectF(1,y-10,34,20),10,10)
        q.setPen(Qt.NoPen)
        q.setBrush(QColor("#e5fbff" if self.isChecked() else "#95aaca"))
        q.drawEllipse(QPointF(25 if self.isChecked() else 11,y),7,7)
        q.end()


class Timeline(QSlider):
    def __init__(self):
        super().__init__(Qt.Horizontal)
        self.setAccessibleName("Posición de reproducción por tiempo simulado")
        self.setCursor(Qt.PointingHandCursor)
        self.setFixedHeight(32)
        self.progress=0.0

    def set_progress(self,ratio):
        self.blockSignals(True)
        self.setValue(int(ratio*self.maximum()))
        self.blockSignals(False)
        self.progress=ratio
        self.update()

    def paintEvent(self,event):
        q=QPainter(self)
        q.setRenderHint(QPainter.Antialiasing)
        width=max(1,self.width()-20)
        x=10+width*self.progress
        y=self.height()/2
        q.setPen(Qt.NoPen)
        q.setBrush(QColor("#2b415c"))
        q.drawRoundedRect(QRectF(10,y-3,width,6),3,3)
        grad=QLinearGradient(10,y,max(11,x),y)
        grad.setColorAt(0,QColor("#3984ed"))
        grad.setColorAt(1,QColor("#2dd4bf"))
        q.setBrush(grad)
        q.drawRoundedRect(QRectF(10,y-3,x-10,6),3,3)
        active=self.isSliderDown() or self.hasFocus() or self.underMouse()
        q.setPen(QPen(QColor("#67e8f9" if active else "#2aaec0"),3))
        q.setBrush(QColor("#eafaff"))
        q.drawEllipse(QPointF(x,y),8 if active else 7,8 if active else 7)
        q.end()

    def scrub(self,event):
        ratio=(event.position().x()-10)/max(1,self.width()-20)
        self.setValue(round(max(0,min(1,ratio))*self.maximum()))

    def mousePressEvent(self,event):
        if event.button()==Qt.LeftButton:
            self.setSliderDown(True)
            self.scrub(event)
        else:
            super().mousePressEvent(event)

    def mouseMoveEvent(self,event):
        if self.isSliderDown():
            self.scrub(event)

    def mouseReleaseEvent(self,event):
        if event.button()==Qt.LeftButton:
            self.setSliderDown(False)
        else:
            super().mouseReleaseEvent(event)

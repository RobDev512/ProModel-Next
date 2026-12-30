"""Ventana Acerca de, con el logo girando.

El giro se creó en Blender con Empaquetado/logo3d.py. Aquí solo se reproduce.
"""
from pathlib import Path

from PySide6.QtCore import QElapsedTimer, QRectF, QSize, Qt, QTimer
from PySide6.QtGui import QMovie, QPainter
from PySide6.QtWidgets import QDialog, QHBoxLayout, QLabel, QPushButton, QVBoxLayout, QWidget

from .. import APP_NAME, APP_STATUS, APP_VERSION
from ..io.versiones import REPOSITORIO
from .brand import brand_pixmap

LADO = 220
VUELTA = 5000  # Milisegundos.


def animacion(tema):
    return Path(__file__).with_name("figures")/f"logo_{'light' if tema == 'light' else 'dark'}.webp"


class Logo(QWidget):
    """Gira a sesenta cuadros por segundo y se detiene cuando la ventana no se ve.

    El cuadro sale del reloj: si el equipo está ocupado se salta alguno, pero el giro no se frena.
    Si el archivo no se puede leer, muestra el logo plano.
    """

    def __init__(self, tema):
        super().__init__()
        self.setFixedSize(LADO, LADO)
        self.setAccessibleName(f"Logo de {APP_NAME}")
        self.plano = brand_pixmap(LADO, tema, 2)
        self.movie = QMovie(str(animacion(tema)), parent=self)
        self.movie.jumpToFrame(0)
        self.cuadros = self.movie.frameCount()
        self.reloj = QElapsedTimer()
        self.vistos = 0  # Cuadros avanzados desde que se abrió.
        self.pulso = QTimer(self)
        self.pulso.setTimerType(Qt.TimerType.PreciseTimer)
        self.pulso.setInterval(8)
        self.pulso.timeout.connect(self.avanzar)

    def showEvent(self, event):
        super().showEvent(event)
        if self.movie.isValid() and self.cuadros > 1:
            self.reloj.start()
            self.vistos = 0
            self.pulso.start()

    def hideEvent(self, event):
        self.pulso.stop()
        super().hideEvent(event)

    def avanzar(self):
        pendientes = self.reloj.elapsed()*self.cuadros//VUELTA-self.vistos
        if pendientes <= 0:
            return
        self.vistos += pendientes
        # Tras una pausa larga basta con seguir desde donde se quedó.
        for _ in range(min(pendientes, 6)):
            self.movie.jumpToNextFrame()
        self.update()

    def paintEvent(self, event):
        cuadro = self.movie.currentPixmap()
        if cuadro.isNull():
            cuadro = self.plano
        q = QPainter(self)
        q.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
        q.drawPixmap(QRectF(self.rect()), cuadro, QRectF(cuadro.rect()))
        q.end()

    def sizeHint(self):
        return QSize(LADO, LADO)


class About(QDialog):
    def __init__(self, parent, tema):
        super().__init__(parent)
        self.setWindowTitle(f"Acerca de {APP_NAME}")
        layout = QVBoxLayout(self)
        layout.setContentsMargins(36, 22, 36, 22)
        layout.setSpacing(6)
        layout.setSizeConstraint(QVBoxLayout.SizeConstraint.SetFixedSize)
        self.logo = Logo(tema)
        layout.addWidget(self.logo, 0, Qt.AlignmentFlag.AlignHCenter)
        nombre = QLabel(APP_NAME)
        nombre.setObjectName("brand")
        font = nombre.font()
        font.setPointSize(20)
        font.setBold(True)
        nombre.setFont(font)
        version = QLabel(f"Versión {APP_VERSION} · {APP_STATUS}")
        version.setObjectName("pageDescription")
        enlace = "#2563EB" if tema == "light" else "#60A5FA"
        self.text = QLabel(
            "Simulador independiente de eventos discretos.<br>"
            "Proyecto personal desarrollado en Python y PySide6.<br><br>"
            "Copyright © 2026 Robert (RobDev512).<br>"
            "Software libre con licencia GPLv3, sin ninguna garantía.<br>"
            f'Código y licencia: <a style="color:{enlace}" href="https://github.com/{REPOSITORIO}">github.com/{REPOSITORIO}</a>')
        self.text.setOpenExternalLinks(True)
        for label in (nombre, version, self.text):
            label.setAlignment(Qt.AlignmentFlag.AlignCenter)
            layout.addWidget(label)
        layout.addSpacing(10)
        fila = QHBoxLayout()
        cerrar = QPushButton("Aceptar")
        cerrar.setDefault(True)
        cerrar.clicked.connect(self.accept)
        fila.addStretch()
        fila.addWidget(cerrar)
        fila.addStretch()
        layout.addLayout(fila)

"""Actualizaciones: el cuadro de Ayuda, la consulta al abrir la app y su aviso."""
import hashlib
import json
import shutil
import sys
import tempfile
import time
from pathlib import Path

from PySide6.QtCore import QObject, QProcess, Qt, QUrl, Signal
from PySide6.QtGui import QDesktopServices
from PySide6.QtNetwork import QNetworkAccessManager, QNetworkReply, QNetworkRequest
from PySide6.QtWidgets import QDialog, QFrame, QHBoxLayout, QLabel, QProgressBar, QPushButton, QTextBrowser, QVBoxLayout

from .. import APP_VERSION
from ..io import versiones
from .widgets.controls import square_button

LIMITE = 1024**3
ESPERA = 3600  # Segundos entre consultas al abrir la app.


def explain(reply):
    code = reply.attribute(QNetworkRequest.HttpStatusCodeAttribute)
    if code == 404:
        return "Todavía no hay versiones públicas de ProModel Next en GitHub."
    if code in (403, 429):
        return "GitHub limitó las consultas por ahora. Intenta de nuevo en una hora."
    if code:
        return f"GitHub respondió con el error {code}. Intenta más tarde."
    return "No se pudo conectar con GitHub. Revisa tu conexión a internet."


def request(url, api=False):
    r = QNetworkRequest(QUrl(url))
    r.setRawHeader(b"User-Agent", b"ProModelNext")
    r.setRawHeader(b"Accept", b"application/vnd.github+json" if api else b"application/octet-stream")
    r.setAttribute(QNetworkRequest.RedirectPolicyAttribute, QNetworkRequest.NoLessSafeRedirectPolicy)
    r.setTransferTimeout(30000)
    return r


class Lookup(QObject):
    """Consulta silenciosa. Emite found solo si hay una versión más nueva que la persona no omitió.

    Un fallo de red no molesta a nadie: se intenta la próxima vez.
    """
    found = Signal(str)
    finished = Signal()

    def __init__(self, parent, settings, api=versiones.API, current=APP_VERSION, wait=ESPERA):
        super().__init__(parent)
        self.settings, self.api, self.current, self.wait = settings, api, current, wait
        self.reply = None
        self.manager = QNetworkAccessManager(self)

    def start(self):
        # Abrir la app varias veces seguidas no repite la consulta: GitHub las limita por hora.
        elapsed = time.time()-self.settings.value("update_checked", 0.0, type=float)
        if 0 <= elapsed < self.wait:
            self.tell(self.settings.value("update_known", "", type=str))
            return
        self.reply = self.manager.get(request(self.api, True))
        self.reply.finished.connect(self.answered)

    def answered(self):
        reply, self.reply = self.reply, None
        reply.deleteLater()
        version = ""
        try:
            if reply.error() == QNetworkReply.NetworkError.NoError:
                release = versiones.elegir(json.loads(bytes(reply.readAll())), self.current)
                version = release["version"] if release else ""
                self.settings.setValue("update_checked", time.time())
                self.settings.setValue("update_known", version)
        except ValueError:
            pass
        self.tell(version)

    def tell(self, version):
        # Lo recordado puede ser la versión que ya se instaló.
        newer = versiones.clave(version)
        if newer and newer > versiones.clave(self.current) and version != self.settings.value("update_skip", "", type=str):
            self.found.emit(version)
        self.finished.emit()


class UpdateNotice(QFrame):
    """Franja sobre la sección actual. No interrumpe: se puede ignorar, cerrar u omitir esa versión."""
    opened = Signal()
    skipped = Signal(str)

    def __init__(self):
        super().__init__()
        self.version = ""
        self.setObjectName("updateNotice")
        self.setStyleSheet("QFrame#updateNotice {background:#17355f;border:0;border-bottom:1px solid #2f5c97;}"
                           "QFrame#updateNotice QLabel {color:#e6f0ff;}")
        row = QHBoxLayout(self)
        row.setContentsMargins(24, 7, 12, 7)
        self.label = QLabel()
        self.label.setTextFormat(Qt.PlainText)
        self.label.setWordWrap(True)
        self.open_button = QPushButton("Ver y actualizar")
        self.open_button.clicked.connect(self.open)
        self.skip_button = QPushButton("Omitir esta versión")
        self.skip_button.clicked.connect(self.skip)
        self.close_button = square_button("Cerrar el aviso", "close")
        self.close_button.clicked.connect(self.hide)
        row.addWidget(self.label, 1)
        row.addWidget(self.open_button)
        row.addWidget(self.skip_button)
        row.addWidget(self.close_button)
        self.hide()

    def offer(self, version):
        self.version = version
        self.label.setText(f"Hay una versión nueva: {version}")
        self.show()

    def open(self):
        self.hide()
        self.opened.emit()

    def skip(self):
        self.hide()
        self.skipped.emit(self.version)


class UpdateDialog(QDialog):
    def __init__(self, parent=None, current=APP_VERSION, api=versiones.API, installed=None):
        super().__init__(parent)
        self.current, self.api = current, api
        # Desde Python no hay un programa instalado que reemplazar.
        self.installed = getattr(sys, "frozen", False) if installed is None else installed
        self.manager = QNetworkAccessManager(self)
        self.reply = self.found = self.file = None
        self.folder = None
        self.setWindowTitle("Actualizaciones")
        self.setMinimumWidth(520)
        layout = QVBoxLayout(self)
        layout.setSpacing(10)
        self.status = QLabel()
        self.status.setWordWrap(True)
        self.status.setTextFormat(Qt.PlainText)
        layout.addWidget(self.status)
        self.notes = QTextBrowser()
        self.notes.setOpenLinks(False)
        self.notes.setMinimumHeight(220)
        self.notes.hide()
        layout.addWidget(self.notes, 1)
        self.bar = QProgressBar()
        self.bar.hide()
        layout.addWidget(self.bar)
        row = QHBoxLayout()
        self.page = QPushButton("Ver en GitHub")
        self.page.clicked.connect(lambda: QDesktopServices.openUrl(QUrl(self.found["pagina"] if self.found else versiones.PAGINA)))
        self.action = QPushButton("Descargar")
        self.action.clicked.connect(self.next_step)
        self.action.hide()
        self.close_button = QPushButton("Cerrar")
        self.close_button.clicked.connect(self.reject)
        row.addWidget(self.page)
        row.addStretch()
        row.addWidget(self.action)
        row.addWidget(self.close_button)
        layout.addLayout(row)

    def check(self):
        self.status.setText(f"Tienes la versión {self.current}. Buscando una más nueva…")
        self.reply = self.manager.get(request(self.api, True))
        self.reply.finished.connect(self.checked)

    def checked(self):
        reply, self.reply = self.reply, None
        if reply is None:
            return
        reply.deleteLater()
        if reply.error() != QNetworkReply.NetworkError.NoError:
            self.status.setText(explain(reply))
            return
        try:
            self.found = versiones.elegir(json.loads(bytes(reply.readAll())), self.current)
        except ValueError:
            self.status.setText("GitHub respondió algo inesperado. Intenta más tarde.")
            return
        if self.found is None:
            self.status.setText(f"Tienes la versión más reciente: {self.current}.")
            return
        text = f"Hay una versión nueva: {self.found['version']}. Tienes la {self.current}."
        self.notes.setMarkdown(self.found["notas"] or "Sin notas.")
        self.notes.show()
        if not self.installed:
            text += "\n\nEjecutas ProModel Next desde Python, así que se actualiza con git pull."
        elif self.found["instalador"] is None:
            text += "\n\nEsta versión no trae un instalador verificable. Descárgala desde su página."
        else:
            self.action.setText(f"Descargar ({self.found['instalador']['bytes']/1048576:.0f} MB)")
            self.action.show()
        self.status.setText(text)

    def next_step(self):
        if self.file is None:
            self.download()
        else:
            self.install()

    def download(self):
        self.action.setEnabled(False)
        self.folder = Path(tempfile.mkdtemp(prefix="ProModelNext_"))
        self.path = self.folder/self.found["instalador"]["nombre"]
        self.output = self.path.open("wb")
        self.hash, self.size = hashlib.sha256(), 0
        self.bar.setRange(0, 0)
        self.bar.show()
        self.status.setText(f"Descargando {self.found['version']}…")
        self.reply = self.manager.get(request(self.found["instalador"]["url"]))
        self.reply.readyRead.connect(self.receive)
        self.reply.downloadProgress.connect(lambda done, total: (self.bar.setRange(0, 1000), self.bar.setValue(int(1000*done/total))) if total > 0 else None)
        self.reply.finished.connect(self.downloaded)

    def receive(self):
        if self.reply is None:
            return
        data = bytes(self.reply.readAll())
        self.size += len(data)
        if self.size > LIMITE:
            self.reply.abort()
            return
        self.hash.update(data)
        self.output.write(data)

    def downloaded(self):
        reply = self.reply
        if reply is None:
            return
        self.receive()
        self.reply = None
        reply.deleteLater()
        self.output.close()
        self.bar.hide()
        self.action.setEnabled(True)
        if reply.error() != QNetworkReply.NetworkError.NoError:
            self.discard("La descarga no terminó. "+explain(reply))
        elif self.hash.hexdigest() != self.found["instalador"]["sha256"]:
            self.discard("El archivo descargado no coincide con el publicado, así que se borró. Intenta de nuevo.")
        else:
            self.file = self.path
            self.status.setText(f"La versión {self.found['version']} se descargó y su huella es correcta.\n\n"
                                "Al instalar se cerrará ProModel Next. Si tienes cambios sin guardar, te preguntará antes.")
            self.action.setText("Cerrar e instalar")

    def discard(self, text):
        self.remove_folder()
        self.status.setText(text)

    def remove_folder(self):
        shutil.rmtree(self.folder, ignore_errors=True)
        self.folder = None

    def install(self):
        window = self.parent()
        if window is not None and not window.confirm_unsaved():
            return
        command = ("msiexec", ["/i", str(self.file)]) if self.file.suffix.lower() == ".msi" else (str(self.file), [])
        if not QProcess.startDetached(*command)[0]:
            self.status.setText("Windows no abrió el instalador. Intenta de nuevo o descárgalo desde GitHub.")
            return
        # El instalador sigue abierto y necesita su archivo: la carpeta temporal se conserva.
        self.folder = None
        if window is not None:
            window.dirty = False
            window.close()
        self.accept()

    def done(self, result):
        reply, self.reply = self.reply, None
        if reply is not None:
            reply.abort()
            reply.deleteLater()
        if self.folder is not None:
            if not self.output.closed:
                self.output.close()
            self.remove_folder()
        super().done(result)

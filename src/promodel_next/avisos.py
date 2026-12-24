"""Avisos de versiones nuevas con la app cerrada.

Windows ejecuta una vez al día `ProModelNext.exe --avisar`, que pregunta a GitHub, muestra una
notificación si hay algo nuevo y termina. No queda ningún programa abierto. La tarea es de la persona
que instaló la app, sin permisos de administrador, y se quita desde Ayuda o al desinstalar.
"""
import getpass
import os
import subprocess
import sys
import tempfile
from datetime import datetime
from pathlib import Path
from xml.sax.saxutils import escape

TAREA = "ProModel Next - Buscar actualizaciones"
DURACION = 60_000  # Milisegundos que la notificación puede recibir el clic.

XML = """<?xml version="1.0" encoding="UTF-16"?>
<Task version="1.2" xmlns="http://schemas.microsoft.com/windows/2004/02/mit/task">
  <RegistrationInfo>
    <Author>ProModel Next</Author>
    <Description>Una vez al día revisa si hay una versión nueva de ProModel Next y muestra una notificación.</Description>
  </RegistrationInfo>
  <Triggers>
    <CalendarTrigger>
      <StartBoundary>{inicio}</StartBoundary>
      <RandomDelay>PT30M</RandomDelay>
      <ScheduleByDay><DaysInterval>1</DaysInterval></ScheduleByDay>
    </CalendarTrigger>
  </Triggers>
  <Principals>
    <Principal id="Author">
      <UserId>{persona}</UserId>
      <LogonType>InteractiveToken</LogonType>
      <RunLevel>LeastPrivilege</RunLevel>
    </Principal>
  </Principals>
  <Settings>
    <MultipleInstancesPolicy>IgnoreNew</MultipleInstancesPolicy>
    <DisallowStartIfOnBatteries>false</DisallowStartIfOnBatteries>
    <StopIfGoingOnBatteries>false</StopIfGoingOnBatteries>
    <StartWhenAvailable>true</StartWhenAvailable>
    <RunOnlyIfNetworkAvailable>true</RunOnlyIfNetworkAvailable>
    <ExecutionTimeLimit>PT5M</ExecutionTimeLimit>
  </Settings>
  <Actions Context="Author">
    <Exec>
      <Command>{programa}</Command>
      <Arguments>--avisar</Arguments>
    </Exec>
  </Actions>
</Task>
"""


def disponible():
    """Solo el programa instalado en Windows puede registrar la tarea."""
    return sys.platform == "win32" and bool(getattr(sys, "frozen", False))


def texto_tarea(programa, persona, hoy):
    return XML.format(programa=escape(str(programa)), persona=escape(persona), inicio=f"{hoy:%Y-%m-%d}T12:00:00")


def persona_actual():
    dominio, nombre = os.environ.get("USERDOMAIN", ""), getpass.getuser()
    return f"{dominio}\\{nombre}" if dominio else nombre


def schtasks(*partes):
    try:
        r = subprocess.run(["schtasks", *partes], stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                           timeout=30, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    except (OSError, subprocess.TimeoutExpired):
        return False
    return r.returncode == 0


def activar():
    with tempfile.TemporaryDirectory(prefix="ProModelNext_") as carpeta:
        archivo = Path(carpeta)/"tarea.xml"
        archivo.write_text(texto_tarea(sys.executable, persona_actual(), datetime.now()), encoding="utf-16")
        return schtasks("/Create", "/TN", TAREA, "/XML", str(archivo), "/F")


def cambiar(encendido, ajustes):
    """Registra o quita la tarea. Devuelve False si Windows no lo permitió."""
    if encendido:
        listo = activar()
    else:
        # Si ya no existía, el resultado es el mismo que se pidió.
        listo = schtasks("/Delete", "/TN", TAREA, "/F") or not schtasks("/Query", "/TN", TAREA)
    if listo:
        ajustes.setValue("update_task", bool(encendido))
        ajustes.sync()
    return listo


def avisar(app, ajustes, api=None, abrir=None, bandeja=None):
    """Una revisión: busca, notifica cada versión una sola vez y termina."""
    from PySide6.QtCore import QProcess, QTimer
    from PySide6.QtWidgets import QSystemTrayIcon

    from . import APP_NAME
    from .io import versiones
    from .ui.brand import brand_icon
    from .ui.updates import Lookup

    app.setQuitOnLastWindowClosed(False)
    icono = bandeja or QSystemTrayIcon(brand_icon(), app)
    abrir = abrir or (lambda: QProcess.startDetached(sys.executable, ["--actualizar"]))
    mostrada = []

    def nueva(version):
        if version == ajustes.value("update_notified", "", type=str):
            return
        mostrada.append(version)
        ajustes.setValue("update_notified", version)
        icono.setToolTip(f"{APP_NAME} {version} disponible")
        icono.show()
        icono.showMessage(f"{APP_NAME} {version} ya está disponible", "Haz clic para ver las novedades y actualizar.", brand_icon(), DURACION)

    def clic():
        abrir()
        app.quit()

    icono.messageClicked.connect(clic)
    consulta = Lookup(app, ajustes, api or versiones.API, wait=0)
    consulta.found.connect(nueva)
    consulta.finished.connect(lambda: None if mostrada else app.quit())
    QTimer.singleShot(0, consulta.start)
    QTimer.singleShot(DURACION+35_000, app.quit)  # La red puede tardar 30 s.
    app.exec()
    icono.hide()
    ajustes.sync()
    return 0

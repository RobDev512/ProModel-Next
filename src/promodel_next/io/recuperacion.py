"""Copias de recuperación. Nunca tocan el archivo de la persona.

Cada ventana usa su propia copia, con un candado que el sistema suelta si el programa se
cierra de golpe. Una copia sin candado pertenece a una sesión que no terminó bien.
"""
import json
from datetime import datetime
from pathlib import Path
from uuid import uuid4

from PySide6.QtCore import QLockFile, QStandardPaths

from .project_file import load_project, save_project


def carpeta():
    base = QStandardPaths.writableLocation(QStandardPaths.StandardLocation.GenericDataLocation)
    return Path(base)/"ProModelNext"/"recuperacion"


class Copia:
    """Copia de la ventana actual."""

    def __init__(self, donde=None):
        self.donde = Path(donde or carpeta())
        self.clave = uuid4().hex
        self.candado = None

    @property
    def modelo(self):
        return self.donde/f"{self.clave}.pmnext"

    @property
    def datos(self):
        return self.donde/f"{self.clave}.json"

    def guardar(self, proyecto, ruta):
        self.donde.mkdir(parents=True, exist_ok=True)
        if self.candado is None:
            candado = QLockFile(str(self.donde/f"{self.clave}.lock"))
            candado.setStaleLockTime(0)
            if not candado.tryLock(0):
                raise OSError("No se pudo reservar la copia de recuperación.")
            self.candado = candado
        save_project(proyecto, self.modelo)
        datos = dict(nombre=proyecto.nombre, ruta=str(ruta) if ruta else "", fecha=datetime.now().isoformat(timespec="seconds"))
        self.datos.write_text(json.dumps(datos, ensure_ascii=False), encoding="utf-8")

    def borrar(self):
        for ruta in (self.datos, self.modelo):
            ruta.unlink(missing_ok=True)
        if self.candado is not None:
            self.candado.unlock()
            self.candado = None


def pendientes(donde=None):
    """Copias de sesiones que no terminaron bien, de la más reciente a la más antigua."""
    donde, lista = Path(donde or carpeta()), []
    for archivo in donde.glob("*.json") if donde.is_dir() else ():
        candado = QLockFile(str(archivo.with_suffix(".lock")))
        candado.setStaleLockTime(0)
        if not candado.tryLock(0):
            continue  # Otra ventana la está usando.
        candado.unlock()
        try:
            datos = json.loads(archivo.read_text(encoding="utf-8"))
            datos = dict(nombre=str(datos["nombre"]), ruta=str(datos["ruta"]), fecha=datetime.fromisoformat(datos["fecha"]),
                         modelo=archivo.with_suffix(".pmnext"))
        except (ValueError, KeyError, TypeError, OSError):
            continue
        if datos["modelo"].is_file():
            lista.append(datos)
    return sorted(lista, key=lambda d: d["fecha"], reverse=True)


def abrir(copia):
    return load_project(copia["modelo"])


def descartar(copia):
    """Borra una copia. Windows no deja borrar un archivo en uso, por ejemplo desde otra ventana o un antivirus:
    se quita lo que se pueda, y sin el .json la copia ya no se ofrece."""
    for extension in (".json", ".pmnext", ".lock"):
        try:
            copia["modelo"].with_suffix(extension).unlink(missing_ok=True)
        except OSError:
            pass

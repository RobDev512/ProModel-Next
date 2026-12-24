"""Carpeta donde empiezan los cuadros de abrir y guardar: la última usada o Documentos."""
from pathlib import Path

from PySide6.QtCore import QStandardPaths

ultima = None


def en_carpeta(nombre=""):
    """Ruta inicial de un cuadro. Sin ella, Windows propone la carpeta del programa."""
    base = ultima if ultima and Path(ultima).is_dir() else QStandardPaths.writableLocation(
        QStandardPaths.StandardLocation.DocumentsLocation)
    return str(Path(base)/nombre)


def recordar(ruta):
    """Anota la carpeta de un archivo elegido por la persona."""
    global ultima
    ultima = str(Path(ruta).resolve().parent)
    return ultima

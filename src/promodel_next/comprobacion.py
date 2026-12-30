"""Autorrevisión: comprueba que el ejecutable trae todo y simula igual que el código fuente."""
import json
import re
import sys
from pathlib import Path

from PySide6.QtCore import QBuffer, QByteArray, QIODevice, QCoreApplication
from PySide6.QtGui import QImage, QMovie
from PySide6.QtNetwork import QSslSocket

from . import APP_VERSION
from .io import manual
from .io.project_file import load_project
from .motor.simulador import simular
from .ui.about import animacion
from .ui.main_window import MainWindow
from .ui.manual import imagen
from .ui.widgets.gallery import GROUPS, ROOT


def simulacion(ruta):
    try:
        r = simular(load_project(ruta), 480, 42)
    except Exception as error:
        return f"{type(error).__name__}: {error}"
    # repr conserva todos los decimales: una diferencia mínima también cuenta.
    return [r["generadas"], r["salidas"], r["eventos"], repr(r["tiempo_medio"])]


def lee_jpeg():
    datos = QByteArray()
    salida = QBuffer(datos)
    salida.open(QIODevice.OpenModeFlag.WriteOnly)
    imagen = QImage(8, 8, QImage.Format.Format_RGB32)
    imagen.fill(0)
    return imagen.save(salida, "JPG") and not QImage.fromData(datos, "JPG").isNull()


def revisar_manual():
    """Capítulos, imágenes y ejemplos del manual que de verdad se pueden abrir."""
    texto = manual.leer()
    imagenes = re.findall(r"\]\((img/[^)]+)\)", texto)
    ejemplos = sorted(set(re.findall(r"\(ejemplo:(\w+)\)", texto)))
    faltan = [i for i in imagenes if imagen(i, False).isNull() or imagen(i, True).isNull()]
    for nombre in ejemplos:
        try:
            load_project(manual.ejemplo(nombre))
        except Exception:
            faltan.append(nombre)
    return {"capitulos": len(manual.capitulos(texto)), "imagenes": len(imagenes), "ejemplos": len(ejemplos), "faltan": faltan}


def revisar(modelos):
    figuras = [clave for grupo in GROUPS.values() for clave in grupo]
    ventana = MainWindow()
    secciones = ventana.navigation.count()
    ventana.deleteLater()
    return {
        "version": APP_VERSION,
        "empaquetado": bool(getattr(sys, "frozen", False)),
        "figuras": sum((ROOT/f"{clave}.svg").is_file() for clave in figuras),
        "figuras_esperadas": len(figuras),
        "secciones": secciones,
        "manual": revisar_manual(),
        "espanol": QCoreApplication.translate("QPlatformTheme", "Discard") == "Descartar",
        "jpeg": bool(lee_jpeg()),
        "logo": all(QMovie(str(animacion(tema))).frameCount() > 1 for tema in ("dark", "light")),
        "conexion_segura": QSslSocket.supportsSsl(),
        "simulaciones": {Path(m).name: simulacion(m) for m in modelos},
    }


def escribir(destino, modelos):
    """Escribe el informe y devuelve 0. Un error queda en el archivo, porque el ejecutable no tiene consola."""
    try:
        informe, codigo = revisar(modelos), 0
    except Exception as error:
        informe, codigo = {"error": f"{type(error).__name__}: {error}"}, 1
    Path(destino).write_text(json.dumps(informe, ensure_ascii=False, indent=2), encoding="utf-8")
    return codigo

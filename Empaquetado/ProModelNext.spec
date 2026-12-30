# -*- mode: python ; coding: utf-8 -*-
# Se ejecuta con PyInstaller desde la raíz del proyecto. Ver docs/EMPAQUETADO.md.

import re
from pathlib import Path

raiz_proyecto = Path(SPECPATH).resolve().parent
paquete = raiz_proyecto / "src" / "promodel_next"

# Solo los ejemplos que cita el manual, por si la carpeta tiene modelos propios.
manual = (paquete / "ayuda" / "manual.md").read_text(encoding="utf-8")
ejemplos = sorted(set(re.findall(r"\(ejemplo:(\w+)\)", manual)))

datos = [
    (str(paquete / "ayuda" / "manual.md"), "src/promodel_next/ayuda"),
    (str(paquete / "ayuda" / "img" / "*.png"), "src/promodel_next/ayuda/img"),
    *((str(paquete / "ayuda" / "ejemplos" / f"{nombre}.pmnext"), "src/promodel_next/ayuda/ejemplos") for nombre in ejemplos),
    (str(paquete / "ui" / "figures" / "*.svg"), "src/promodel_next/ui/figures"),
    (str(paquete / "ui" / "figures" / "logo_*.webp"), "src/promodel_next/ui/figures"),
    (str(raiz_proyecto / "Empaquetado" / "AvisosTerceros"), "AvisosTerceros"),
]

analisis = Analysis(
    [str(raiz_proyecto / "principal.py")],
    pathex=[str(raiz_proyecto)],
    binaries=[],
    datas=datos,
    hiddenimports=[],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[
        "PySide6.QtPdf",
        "PySide6.QtPdfWidgets",
        "PySide6.QtQml",
        "PySide6.QtQuick",
        "PySide6.QtQuickWidgets",
        "PySide6.QtVirtualKeyboard",
        "PySide6.QtWebEngineCore",
        "pytest",
        "tkinter",
    ],
    noarchive=False,
    optimize=0,
)


# Retirar componentes de Qt que la app no usa.
def componente_qt_excluido(entrada):
    nombre = entrada[0].replace(chr(92), "/").lower()
    base = nombre.rsplit("/", 1)[-1]

    return (
        base.startswith((
            "qt6pdf", "qt6qml", "qt6quick",
            "qt6virtualkeyboard", "qt6webengine",
        ))
        or base in (
            "qpdf.dll",
            "qtvirtualkeyboardplugin.dll",
            "opengl32sw.dll",
        )
        or nombre.startswith("pyside6/qml/")
        # De las traducciones de Qt solo se usa la española.
        or ("/translations/" in nombre and base != "qtbase_es.qm")
    )


analisis.binaries = [e for e in analisis.binaries if not componente_qt_excluido(e)]
analisis.datas = [e for e in analisis.datas if not componente_qt_excluido(e)]

python_empaquetado = PYZ(analisis.pure)

ejecutable = EXE(
    python_empaquetado,
    analisis.scripts,
    [],
    exclude_binaries=True,
    name="ProModelNext",
    debug=False,
    strip=False,
    upx=False,
    console=False,
    icon=str(raiz_proyecto / "Empaquetado" / "ProModelNext.ico"),
    version=str(raiz_proyecto / "Empaquetado" / "version_info.txt"),
)

distribucion = COLLECT(
    ejecutable,
    analisis.binaries,
    analisis.datas,
    strip=False,
    upx=False,
    name="ProModelNext",
)

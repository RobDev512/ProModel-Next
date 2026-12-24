"""Reúne los avisos de los componentes que Qt y Python llevan dentro.

Se repite al cambiar de versión de Qt o de Python:

    python Empaquetado/avisos.py <carpeta>

La carpeta contiene el código fuente publicado de qtbase, qtsvg y qtimageformats,
cada uno en su subcarpeta, y Doc/license.rst de Python como python-license.rst.
"""
import json
import sys
from pathlib import Path

AVISOS = Path(__file__).resolve().parent/"AvisosTerceros"
FUENTES = ("qtbase", "qtsvg", "qtimageformats")
MODULOS = {"qtcore", "qtgui", "qtnetwork", "qtwidgets", "qtsvg", "qtimageformats"}
# Código de otros sistemas: no forma parte de las bibliotecas para Windows.
AJENOS = {"android-native-style", "cocoa-platform-plugin", "forkfd", "pixman", "qeventdispatcher_cf", "xcb-xinput"}
LINEA = "="*70


def lista(valor):
    return valor if isinstance(valor, list) else [valor] if valor else []


def leer(ruta):
    return ruta.read_text(encoding="utf-8", errors="replace").replace("\r", "").strip()


def componentes(carpeta):
    """Datos y textos de licencia de cada componente incluido en las bibliotecas que usa la app."""
    vistos = {}
    for fuente in FUENTES:
        for archivo in sorted((carpeta/fuente).rglob("qt_attribution.json")):
            for d in lista(json.loads(archivo.read_text(encoding="utf-8"), strict=False)):
                if d.get("QDocModule") not in MODULOS or d.get("QtParts") or d["Id"] in AJENOS:
                    continue
                textos = [leer(archivo.parent/n) for n in lista(d.get("LicenseFiles") or d.get("LicenseFile"))]
                vistos[d["Id"]] = {**d, "textos": textos}
    return sorted(vistos.values(), key=lambda d: d["Name"].lower())


def comunes(carpeta, datos):
    """Texto de las licencias que un componente nombra sin traer su propio archivo."""
    faltan = {n for d in datos if not d["textos"] for n in d["LicenseId"].replace(" AND ", " OR ").split(" OR ")}
    faltan.add("FTL")  # El archivo de FreeType solo la menciona.
    return {n: leer(carpeta/"qtbase"/"LICENSES"/f"{n}.txt") for n in sorted(faltan)}


def texto_qt(carpeta):
    datos = componentes(carpeta)
    partes = ["COMPONENTES DE TERCEROS INCLUIDOS EN QT\n\n"
              "Tomado de los archivos qt_attribution.json del código fuente de Qt.\n"
              "Los avisos conservan su idioma y contenido originales."]
    for d in datos:
        ficha = [LINEA, " ".join(x for x in (d["Name"], str(d.get("Version") or "")) if x), LINEA]
        ficha += [f"Licencia: {d.get('License') or d['LicenseId']} ({d['LicenseId']})"]
        if d.get("Homepage"):
            ficha.append(f"Sitio: {d['Homepage']}")
        ficha += ["", *(c.strip() for c in lista(d.get("Copyright")))]
        ficha += ["\n"+t for t in d["textos"]] or [f"\nEl texto de {d['LicenseId']} está al final de este archivo."]
        partes.append("\n".join(ficha))
    for nombre, texto in comunes(carpeta, datos).items():
        partes.append(f"{LINEA}\nTexto de {nombre}\n{LINEA}\n\n{texto}")
    return "\n\n\n".join(partes)+"\n"


def texto_python(carpeta):
    completo = leer(carpeta/"python-license.rst")
    inicio = completo.index("Licenses and Acknowledgements for Incorporated Software")
    return ("COMPONENTES DE TERCEROS INCLUIDOS EN PYTHON\n\n"
            "Tomado de la documentación oficial de Python 3.11.\n"
            "Los avisos conservan su idioma y contenido originales.\n\n\n"+completo[inicio:]+"\n")


def escribir(carpeta):
    for nombre, texto in (("ComponentesQt.txt", texto_qt(carpeta)), ("ComponentesPython.txt", texto_python(carpeta))):
        (AVISOS/nombre).write_text(texto, encoding="utf-8-sig", newline="\r\n")
        print(f"{nombre}: {len(texto)//1024} KB")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    escribir(Path(sys.argv[1]))

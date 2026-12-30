"""Comprueba que el ejecutable se comporte igual que el código fuente.

    python Empaquetado/comprobar.py RUTA_DE_ProModelNext.exe
"""
import json
import subprocess
import sys
import tempfile
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]


def informe(orden, destino, modelos):
    """Ejecuta la autorrevisión y lee lo que encontró."""
    programa = Path(orden[0])
    try:
        corrida = subprocess.run([*orden, "--comprobar", str(destino), *map(str, modelos)], cwd=RAIZ, timeout=300)
    except subprocess.TimeoutExpired:
        sys.exit(f"La autorrevisión no respondió. Si apareció una ventana de error, copia su texto: {programa}")
    except OSError as error:
        sys.exit(f"Windows no abrió {programa}: {error}")
    if not destino.is_file():
        causa = "" if programa.is_file() else ("\nAdemás, el archivo ya no está: revisa el Historial de protección "
                                               "en Seguridad de Windows o en tu antivirus.")
        sys.exit(f"La autorrevisión no terminó (código {corrida.returncode}): {programa}{causa}")
    datos = json.loads(destino.read_text(encoding="utf-8"))
    if "error" in datos:
        sys.exit("La autorrevisión falló: "+datos["error"])
    return datos


def diferencias(fuente, empaquetado):
    """Todo lo que impide dar por bueno el ejecutable."""
    fallas = [f"{clave}: {fuente[clave]} en el código, {empaquetado.get(clave)} en el ejecutable"
              for clave in fuente if clave != "empaquetado" and fuente[clave] != empaquetado.get(clave)]
    if not empaquetado["empaquetado"]:
        fallas.append("la revisión no corrió dentro del ejecutable")
    if empaquetado["figuras"] != empaquetado["figuras_esperadas"]:
        fallas.append("faltan figuras")
    fallas += [f"falta {nombre}" for nombre in ("espanol", "jpeg", "logo", "conexion_segura") if not empaquetado[nombre]]
    if empaquetado["manual"]["faltan"]:
        fallas.append("al manual le falta "+", ".join(empaquetado["manual"]["faltan"]))
    if not empaquetado["simulaciones"]:
        fallas.append("no se simuló ningún modelo")
    return fallas


def main():
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    programa = Path(sys.argv[1]).resolve()
    if not programa.is_file():
        sys.exit(f"No existe {programa}")
    modelos = sorted((RAIZ/"src/promodel_next/ayuda/ejemplos").glob("*.pmnext"))
    with tempfile.TemporaryDirectory(prefix="ProModelNext_") as carpeta:
        fuente = informe([sys.executable, str(RAIZ/"principal.py")], Path(carpeta)/"fuente.json", modelos)
        empaquetado = informe([str(programa)], Path(carpeta)/"ejecutable.json", modelos)
    fallas = diferencias(fuente, empaquetado)
    if fallas:
        sys.exit("El ejecutable no pasó la revisión:\n- "+"\n- ".join(fallas))
    peso = sum(f.stat().st_size for f in programa.parent.rglob("*") if f.is_file())/1048576
    print(f"Listo: {fuente['version']}, {peso:.0f} MB, {len(modelos)} modelos con resultados idénticos.")


if __name__ == "__main__":
    main()

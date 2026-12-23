"""Versiones publicadas en GitHub: comparación y elección del instalador. No usa la red."""
import re
from urllib.parse import urlsplit

REPOSITORIO = "RobDev512/ProModel-Next"
API = f"https://api.github.com/repos/{REPOSITORIO}/releases?per_page=30"
PAGINA = f"https://github.com/{REPOSITORIO}/releases"
ETAPAS = {"alpha": 0, "beta": 1, "rc": 2, "": 3}


def clave(version):
    """Orden de versiones: 1.0.0-alpha.3 < 1.0.0-beta.1 < 1.0.0 < 1.0.1. None si no se entiende."""
    m = re.fullmatch(r"v?(\d+)\.(\d+)\.(\d+)(?:-(alpha|beta|rc)\.(\d+))?", version.strip())
    return (int(m[1]), int(m[2]), int(m[3]), ETAPAS[m[4] or ""], int(m[5] or 0)) if m else None


def enlace_seguro(url):
    partes = urlsplit(url or "")
    return partes.scheme == "https" and partes.hostname == "github.com" and partes.path.startswith(f"/{REPOSITORIO}/")


def instalador(release):
    """Instalador para Windows con huella SHA-256 publicada por GitHub, o None."""
    for a in release.get("assets") or ():
        huella = re.fullmatch(r"sha256:([0-9a-f]{64})", str(a.get("digest") or "").lower())
        nombre = str(a.get("name", ""))
        if huella and re.fullmatch(r"[\w.\- ]+\.(?:exe|msi)", nombre) and a.get("state", "uploaded") == "uploaded" and enlace_seguro(a.get("browser_download_url")):
            return dict(nombre=nombre, url=a["browser_download_url"], bytes=int(a.get("size") or 0), sha256=huella[1])
    return None


def elegir(releases, actual):
    """La versión publicada más nueva que `actual`, o None. Una versión final no ofrece pruebas."""
    mia, mejor = clave(actual), None
    if not isinstance(releases, list) or mia is None:
        raise ValueError("Respuesta de GitHub inesperada.")
    for r in releases:
        k = clave(str(r.get("tag_name", ""))) if isinstance(r, dict) else None
        if k is None or r.get("draft") or k <= mia or (k[3] < 3 and mia[3] == 3):
            continue
        if mejor is None or k > mejor[0]:
            mejor = k, r
    if mejor is None:
        return None
    r = mejor[1]
    pagina = r.get("html_url")
    return dict(version=str(r["tag_name"]).lstrip("v"), notas=str(r.get("body") or ""), pagina=pagina if enlace_seguro(pagina) else PAGINA,
                instalador=instalador(r))

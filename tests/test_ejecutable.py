"""Ejecutable: arranque sin Python, autorrevisión, icono y comparación con el código fuente."""
import importlib.util
import json
import re
import struct
import subprocess
import sys
from pathlib import Path

import pytest
from PySide6.QtGui import QImage

from src.promodel_next import APP_VERSION
from src.promodel_next.__main__ import arguments
from src.promodel_next.comprobacion import escribir
from src.promodel_next.io.versiones import REPOSITORIO, instalador

ROOT = Path(__file__).resolve().parents[1]
MODELO = ROOT/"src/promodel_next/ayuda/ejemplos/Montacargas.pmnext"


def script(name):
    spec = importlib.util.spec_from_file_location(name, ROOT/"Empaquetado"/f"{name}.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_new_window_from_the_program(window, monkeypatch, tmp_path):
    calls, program = [], tmp_path/"ProModel Next.exe"
    monkeypatch.setattr("subprocess.Popen", lambda command, **options: calls.append((command, options)))
    monkeypatch.setattr(sys, "frozen", True, raising=False)
    monkeypatch.setattr(sys, "executable", str(program))
    window.open_window("a b.pmnext")
    command, options = calls[0]
    assert command == [str(program), "--otra-ventana", "a b.pmnext"]
    assert options["cwd"] == tmp_path and options["env"]["PYINSTALLER_RESET_ENVIRONMENT"] == "1"
    assert arguments(command[1:]).modelo == "a b.pmnext"


def test_opening_a_model_keeps_working():
    options = arguments(["C:/Mis modelos/Taller.pmnext"])
    assert options.modelo == "C:/Mis modelos/Taller.pmnext" and options.comprobar is None


def test_self_check(tmp_path):
    report = tmp_path/"informe.json"
    result = subprocess.run([sys.executable, "-m", "src.promodel_next", "--comprobar", str(report), str(MODELO), str(tmp_path/"no.pmnext")],
                            cwd=ROOT, timeout=120)
    data = json.loads(report.read_text(encoding="utf-8"))
    assert result.returncode == 0 and data["empaquetado"] is False
    assert data["figuras"] == data["figuras_esperadas"] == 96 and data["secciones"] == 14
    assert data["espanol"] and data["jpeg"] and data["logo"] and data["conexion_segura"]
    assert data["simulaciones"][MODELO.name][:2] == [80, 68]
    assert data["manual"]["faltan"] == [] and data["manual"]["capitulos"] > 15
    assert "Error" in data["simulaciones"]["no.pmnext"]


def test_self_check_writes_the_error(tmp_path, monkeypatch):
    def broken(_):
        raise RuntimeError("falta algo")
    monkeypatch.setattr("src.promodel_next.comprobacion.revisar", broken)
    assert escribir(tmp_path/"i.json", []) == 1
    assert json.loads((tmp_path/"i.json").read_text(encoding="utf-8")) == {"error": "RuntimeError: falta algo"}


GOOD = dict(version="1", empaquetado=True, figuras=96, figuras_esperadas=96, secciones=14, espanol=True, jpeg=True, logo=True,
            conexion_segura=True, manual={"capitulos": 21, "faltan": []}, simulaciones={"A": [1, 1, 2, "0.5"]})


@pytest.mark.parametrize("change", [dict(figuras=95), dict(empaquetado=False), dict(espanol=False), dict(logo=False), dict(conexion_segura=False),
                                    dict(simulaciones={"A": [1, 1, 2, "0.50000000000000011"]}), dict(simulaciones={}), dict(version="2"),
                                    dict(manual={"capitulos": 21, "faltan": ["img/redes.png"]}), dict(manual={"capitulos": 0, "faltan": []})])
def test_build_rejects_differences(change):
    compare = script("comprobar").diferencias
    source = {**GOOD, "empaquetado": False}
    assert compare(source, GOOD) == []
    assert compare(source, {**GOOD, **change})


def test_icon():
    data = (ROOT/"Empaquetado/ProModelNext.ico").read_bytes()
    kind, count = struct.unpack("<HH", data[2:6])
    sides = []
    for i in range(count):
        size, start = struct.unpack("<II", data[14+16*i:22+16*i])
        image = QImage.fromData(data[start:start+size], "PNG")
        assert image.width() == image.height()
        sides.append(image.width())
    assert kind == 1 and {16, 32, 48, 256} <= set(sides)


def test_packaging_has_the_same_version():
    """Al cambiar la versión hay que cambiarla también en los archivos de empaquetado."""
    version = APP_VERSION
    numbers = ", ".join(re.match(r"(\d+)\.(\d+)\.(\d+)", version).groups())+", 0"
    info = (ROOT/"Empaquetado/version_info.txt").read_text(encoding="utf-8")
    assert info.count(f"u'{version}'") == 2 and info.count(f"vers=({numbers})") == 2
    setup = (ROOT/"Empaquetado/ProModelNext.iss").read_text(encoding="utf-8-sig")
    assert f'#define MyAppVersion "{version}"' in setup
    # Ayuda › Buscar actualizaciones debe reconocer el nombre del instalador.
    name = f"ProModel.Next.{version}.Setup.exe"
    asset = dict(name=name, digest="sha256:"+"a"*64, size=1, browser_download_url=f"https://github.com/{REPOSITORIO}/releases/download/v{version}/{name}")
    assert instalador({"assets": [asset]})["nombre"] == name


def test_license_travels_with_the_program(window, monkeypatch):
    """GPLv3 exige entregar el texto y mostrar el aviso en la app."""
    text = (ROOT/"LICENSE").read_text(encoding="utf-8")
    assert "GNU GENERAL PUBLIC LICENSE" in text and "Version 3, 29 June 2007" in text and "END OF TERMS AND CONDITIONS" in text
    assert 'Source: "..\\LICENSE"' in (ROOT/"Empaquetado/ProModelNext.iss").read_text(encoding="utf-8-sig")
    assert '"AvisosTerceros"' in (ROOT/"Empaquetado/ProModelNext.spec").read_text(encoding="utf-8")
    shown = []
    monkeypatch.setattr("src.promodel_next.ui.about.About.exec", lambda self: shown.append(self.text.text()))
    window.show_about()
    assert "GPLv3" in shown[0] and "sin ninguna garantía" in shown[0] and REPOSITORIO in shown[0]


@pytest.mark.parametrize("theme", ["dark", "light"])
def test_the_logo_turns(window, theme):
    from PySide6.QtTest import QTest
    from src.promodel_next.ui.about import LADO, About
    dialog = About(window, theme)
    movie = dialog.logo.movie
    assert movie.isValid() and movie.frameCount() == 300 and movie.loopCount() == -1
    dialog.show()
    try:
        QTest.qWait(500)
        assert dialog.logo.vistos >= 25 and movie.currentFrameNumber() > 0
        # Al terminar la vuelta sigue desde el principio.
        dialog.logo.pulso.stop()
        faltan = 300-movie.currentFrameNumber()
        assert all(movie.jumpToNextFrame() for _ in range(faltan)) and movie.currentFrameNumber() == 0
        assert abs(dialog.logo.geometry().center().x()-dialog.width()/2) <= 2 and dialog.logo.width() == LADO
        # El fondo es transparente y el logo no toca los bordes.
        image = movie.currentImage()
        assert image.hasAlphaChannel() and image.pixelColor(0, 0).alpha() == 0
    finally:
        dialog.hide()
    assert not dialog.logo.pulso.isActive()
    dialog.deleteLater()


def test_flat_logo_if_the_file_is_missing(window, monkeypatch, tmp_path):
    from src.promodel_next.ui import about
    monkeypatch.setattr(about, "animacion", lambda tema: tmp_path/"no.webp")
    dialog = about.About(window, "dark")
    dialog.show()
    assert not dialog.logo.movie.isValid() and dialog.logo.grab().toImage().pixelColor(72, 40).alpha()
    dialog.close()
    dialog.deleteLater()


def test_third_party_notices():
    folder = ROOT/"Empaquetado/AvisosTerceros"
    read = lambda name: (folder/name).read_text(encoding="utf-8-sig")
    guide = read("LEEME.txt")
    version = re.search(r"PySide6==(\S+)", (ROOT/"requirements.txt").read_text(encoding="utf-8"))[1]
    assert f"Shiboken6 {version}" in guide, "Al cambiar de Qt hay que repetir Empaquetado/avisos.py."
    for name in re.findall(r"[\w.-]+\.txt", guide):
        assert name == "LICENSE.txt" or (folder/name).is_file(), name
    qt = read("ComponentesQt.txt")
    for name in ("HarfBuzz-NG", "PCRE2", "LibPNG", "LibJPEG-turbo", "libtiff", "WebP", "Freetype 2", "Data Compression Library", "Texto de FTL", "Texto de Unicode-3.0"):
        assert name in qt, name
    assert "OpenSSL" in read("ComponentesPython.txt") and "expat" in read("ComponentesPython.txt")


PAGINA = "https://robdev512.github.io/ProModel-Next/"


def test_project_page():
    site = ROOT/"site"
    html = (site/"index.html").read_text(encoding="utf-8")
    config = (site/"project-config.json").read_text(encoding="utf-8")
    page, = json.loads(config)["pages"]
    assert f'data-project-id="{page["id"]}"' in html
    for name in re.findall(r'"\./([^"]+)"', html+config):
        assert (site/name).is_file(), name
    for name in ("ROADMAP.md", "project-roadmap.js", "roadmap-pdf.js"):
        assert (site/name).is_file(), name
    assert "../" not in html+config, "La página se publica sola: no puede salir de site."


def test_readme_links():
    from urllib.parse import unquote
    text = (ROOT/"README.md").read_text(encoding="utf-8")
    for link in re.findall(r"\]\(([^)]+)\)", text):
        assert link == PAGINA or link.startswith(f"https://github.com/{REPOSITORIO}/") or (ROOT/unquote(link)).exists(), link
    assert f"versions/v{APP_VERSION}.md" in text

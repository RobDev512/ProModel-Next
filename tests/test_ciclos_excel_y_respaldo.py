"""v1.0.0-alpha.4: ciclos de arribo, series, Excel, copias de recuperación, actualizaciones y barra de iconos."""
import hashlib
import json
import math
import re
import subprocess
import sys
import threading
from copy import deepcopy
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from random import Random
from xml.etree import ElementTree
from zipfile import ZipFile

import pytest
from PySide6.QtCore import QEventLoop, QTimer
from PySide6.QtWidgets import QApplication, QFileDialog, QMessageBox

from src.promodel_next.io import excel, recuperacion, versiones
from src.promodel_next.io.project_file import load_project
from src.promodel_next.models import ciclos, escenarios
from src.promodel_next.models.project import Project
from src.promodel_next.motor.series import TRAMOS, Serie
from src.promodel_next.motor.simulador import revisar_textos, simular, validar
from src.promodel_next.ui.pages.cycles import CyclesDialog
from src.promodel_next.ui.updates import UpdateDialog

ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture
def example():
    return load_project(ROOT/"src/promodel_next/ayuda/ejemplos/HoraPico.pmnext")


@pytest.fixture
def notices(monkeypatch):
    seen = []
    monkeypatch.setattr(QMessageBox, "warning", lambda *a: seen.append(a[2]))
    monkeypatch.setattr(QMessageBox, "question", lambda *a: QMessageBox.Yes)
    return seen


# Ciclos de arribo -------------------------------------------------------

class Llegadas:
    def __init__(self):
        self.t = []

    def __call__(self, t, uid, src, dst, entidad):
        if isinstance(src, int):
            self.t.append(t)


def test_fixed_cycle_places_every_arrival(example):
    example.ciclos["Comida"] = {"azar": False, "tramos": [[60, 5], [30, 0], [30, 12]]}
    example.arribos[0].update(primera_vez="10", ocurrencias="3")
    ver = Llegadas()
    r = simular(example, 1000, registrar=ver)
    assert r["generadas"] == 3*17 and ver.t == sorted(ver.t)
    for vuelta in range(3):
        inicio = 10+120*vuelta
        cuenta = lambda a, b: sum(inicio+a <= t < inicio+b for t in ver.t)
        assert (cuenta(0, 60), cuenta(60, 90), cuenta(90, 120)) == (5, 0, 12)


def test_random_cycle_is_poisson():
    """Media igual a la escrita y varianza igual a la media en cada tramo."""
    azar, c = Random(7), {"azar": True, "tramos": [[60, 8], [120, 30]]}
    a, b = [], []
    for _ in range(6000):
        t = ciclos.sortear(c, 100, azar)
        assert t == sorted(t) and all(100 <= x < 280 for x in t)
        a.append(sum(x < 160 for x in t))
        b.append(len(t)-a[-1])
    for muestra, media in ((a, 8), (b, 30)):
        m = sum(muestra)/6000
        assert m == pytest.approx(media, rel=.03)
        assert sum((x-m)**2 for x in muestra)/6000 == pytest.approx(media, rel=.08)


def test_flat_random_cycle_matches_exponential(example):
    """Un ciclo parejo al azar equivale a la frecuencia exponencial del mismo ritmo."""
    example.ciclos["Comida"] = {"azar": True, "tramos": [[600, 60]]}
    assert simular(example, 60000)["generadas"] == pytest.approx(6000, rel=.04)


@pytest.mark.parametrize("texto,nombre", [('CICLO "Hora de comida"', "Hora de comida"), ("ciclo Comida", "Comida"), ("e(5)min", None),
                                          ("Ciclo * 2", None), ('CICLO ""', None)])
def test_citation(texto, nombre):
    assert ciclos.citado(texto) == nombre


def test_cycle_references(example):
    example.escenarios = {"parametros": [["arribos", example.arribos[0]["id"], "frecuencia"]], "casos": {"Otro": ["ciclo comida"]}}
    ciclos.guardar(example, "Comida", "Hora pico", deepcopy(example.ciclos["Comida"]))
    assert example.arribos[0]["frecuencia"] == 'CICLO "Hora pico"' == example.escenarios["casos"]["Otro"][0]
    simular(escenarios.aplicar(example, "Otro"), 60)
    with pytest.raises(ValueError, match="se usa en: Cliente en Fila; escenario Otro"):
        ciclos.eliminar(example, "Hora pico")
    example.arribos[0]["frecuencia"] = "CICLO Nada"
    with pytest.raises(ValueError, match="No existe el ciclo «Nada»"):
        validar(example)
    assert "No existe el ciclo" in revisar_textos(example, frecuencia='CICLO "Nada"')
    assert revisar_textos(example, frecuencia='CICLO "hora pico"') is None


@pytest.mark.parametrize("datos", [{"azar": True, "tramos": []}, {"azar": True, "tramos": [[0, 5]]}, {"azar": True, "tramos": [[60, 0]]},
                                   {"azar": 1, "tramos": [[60, 5]]}, {"azar": True, "tramos": [[60, -1]]}, {"azar": True, "tramos": [[60, 2.5]]}])
def test_invalid_cycle(datos):
    with pytest.raises(ValueError):
        ciclos.validar_ciclo("Uno", datos)


def test_schema(example):
    data = example.to_dict()
    assert data["version_esquema"] == 19 and Project.from_dict(data) == example
    data["version_esquema"] = 16
    with pytest.raises(ValueError, match="Ciclos en versión anterior"):
        Project.from_dict(data)
    del data["proyecto"]["ciclos"]
    assert Project.from_dict(data).ciclos == {}


def test_cycles_dialog(window, example, notices):
    window.set_project(example)
    dialog = CyclesDialog(window, example)
    dialog.changed.connect(window.on_catalog_changed)
    assert [dialog.table.item(1, j).text() for j in range(4)] == ["4:00", "6:00", "120", "90"]
    assert "Cliente en Fila" in dialog.used.text() and not dialog.grab().isNull()
    dialog.table.item(1, 3).setText("120")
    assert example.ciclos["Comida"]["tramos"][1] == [120, 120] and window.dirty
    dialog.table.item(1, 2).setText("nada")
    assert "duración mayor que cero" in notices.pop() and dialog.table.item(1, 2).text() == "120"
    dialog.add_span.click()
    assert dialog.table.rowCount() == 4
    dialog.random.setChecked(False)
    assert example.ciclos["Comida"]["azar"] is False
    dialog.name.setText("Hora pico")
    dialog.name.editingFinished.emit()
    assert example.arribos[0]["frecuencia"] == 'CICLO "Hora pico"'
    dialog.remove_button.click()
    assert "se usa en" in notices.pop()
    dialog.add_button.click()
    assert dialog.current == "Ciclo"
    dialog.assign_button.click()
    assert example.arribos[0]["frecuencia"] == 'CICLO "Ciclo"'
    window.workspace_page.undo()
    assert example.arribos[0]["frecuencia"] == 'CICLO "Hora pico"'


# Series -----------------------------------------------------------------

def test_series_against_direct_integration():
    azar, s = Random(4), Serie(1000)
    t, v, cambios = 0., 0, [(0., 0)]
    while t < 1000:
        s.poner(t, v)
        cambios.append((t, v))
        t += azar.expovariate(1/7)
        v = azar.randrange(9)
    curva = s.cerrar(1000)
    ancho = 1000/TRAMOS
    for k in range(TRAMOS):
        a, b, area = k*ancho, (k+1)*ancho, 0
        for (t0, v0), (t1, _) in zip(cambios, [*cambios[1:], (1000, 0)]):
            area += v0*max(0, min(b, t1)-max(a, t0))
        assert curva[k] == pytest.approx(area/ancho)


@pytest.mark.parametrize("nombre", ["Montacargas", "TurnosYFallas", "PiezasConPeso", "HoraPico"])
def test_series_average_equals_statistics(nombre):
    p = load_project(ROOT/f"src/promodel_next/ayuda/ejemplos/{nombre}.pmnext")
    r = simular(p, 900)
    media = lambda n: math.fsum(r["series"][n])/TRAMOS
    for l, v in r["ocupacion_media"].items():
        assert media(f"Contenido · {l}") == pytest.approx(v)
    for n, g in r["recursos"].items():
        assert media(f"En uso · {n}") == pytest.approx(g["utilizacion"]*g["unidades"])
    for n, v in r["variables"].items():
        assert media(f"Variable · {n}") == pytest.approx(v["media"])
    sin = simular(p, 900, series=False)
    assert sin.pop("series") == {} and r.pop("series") and sin == r


def test_series_view(window, example):
    window.set_project(example)
    window.simulation.count.setValue(3)
    window.simulation.warm.setValue(60)
    window.run_simulation()
    r = window.results
    r.switch(4)
    assert r.views.currentWidget() is r.series and r.buttons[4].isChecked()
    view = r.series
    view.measure.setCurrentText("Contenido · Fila")
    assert view.chart.high is not None and view.chart.warm == 60
    assert max(view.chart.line[120:180]) > 5*max(view.chart.line[:100])
    view.replica.setCurrentIndex(2)
    assert view.chart.line == r.job.rows[1]["series"]["Contenido · Fila"] and view.chart.high is None
    view.chart.hover = 10
    assert not view.chart.grab().isNull()


# Excel ------------------------------------------------------------------

def leer(path):
    """Lector mínimo e independiente del que escribe."""
    ns = {"m": excel.MAIN}
    with ZipFile(path) as z:
        assert z.testzip() is None
        for name in z.namelist():
            ElementTree.fromstring(z.read(name))
        names = [s.get("name") for s in ElementTree.fromstring(z.read("xl/workbook.xml")).iter(f"{{{excel.MAIN}}}sheet")]
        book = {}
        for i, name in enumerate(names, 1):
            rows = []
            for row in ElementTree.fromstring(z.read(f"xl/worksheets/sheet{i}.xml")).iter(f"{{{excel.MAIN}}}row"):
                cells = {}
                for c in row:
                    v = c.find("m:v", ns)
                    cells[re.sub(r"\d", "", c.get("r"))] = float(v.text) if v is not None else c.find("m:is/m:t", ns).text
                rows.append(cells)
            book[name] = rows
    return book


def test_excel_cells(tmp_path):
    path = tmp_path/"libro.xlsx"
    excel.guardar(path, [("Uno/dos: [prueba] con un nombre larguísimo", [("A", "B"), (1, 2.5), ("=1+1 <b> & \x07", None), (True, excel.Porcentaje(.5))]),
                         ("uno dos   prueba  con un nombre l", [("Único",)]), ("", [])])
    book = leer(path)
    assert len(book) == 3 and all(len(n) <= 31 for n in book)
    first = next(iter(book.values()))
    assert first == [{"A": "A", "B": "B"}, {"A": 1, "B": 2.5}, {"A": "=1+1 <b> & "}, {"A": "Sí", "B": .5}]
    assert [excel.columna(i) for i in (0, 25, 26, 701, 702)] == ["A", "Z", "AA", "ZZ", "AAA"]
    assert not list(tmp_path.glob(".*"))


def test_results_book(window, example, tmp_path, monkeypatch):
    window.set_project(example)
    window.simulation.count.setValue(3)
    window.run_simulation()
    monkeypatch.setattr(QFileDialog, "getSaveFileName", lambda *a: (str(tmp_path/"Resultados"), "Excel (*.xlsx)"))
    window.results.save_file()
    book = leer(tmp_path/"Resultados.xlsx")
    assert list(book) == ["Resumen", "Intervalos", "Réplicas", "Entidades", "Locaciones", "Series (promedio)"]
    runs = [simular(example, 480, 42+i) for i in range(3)]
    assert [r["D"] for r in book["Réplicas"][1:]] == [r["salidas"] for r in runs]
    assert book["Réplicas"][1]["H"] == pytest.approx(runs[0]["tiempo_medio"])
    assert book["Locaciones"][2]["E"] == pytest.approx(runs[0]["utilizacion"]["Caja"])
    assert len(book["Series (promedio)"]) == TRAMOS+1
    monkeypatch.setattr(QFileDialog, "getSaveFileName", lambda *a: (str(tmp_path/"Resultados"), "Detalle CSV (*.csv)"))
    window.results.save_file()
    assert "Réplica" in (tmp_path/"Resultados.csv").read_text(encoding="utf-8-sig")


@pytest.mark.parametrize("nombre", ["Montacargas", "TurnosYFallas", "ClasificacionPorPeso", "Interbloqueo", "RedDeCaminos"])
def test_every_sheet_can_be_written(window, nombre, tmp_path):
    window.set_project(load_project(ROOT/f"src/promodel_next/ayuda/ejemplos/{nombre}.pmnext"))
    window.run_simulation()
    sheets = window.results.report.book(window.results.job)
    excel.guardar(tmp_path/"x.xlsx", sheets)
    book = leer(tmp_path/"x.xlsx")
    assert list(book) == [n for n, _ in sheets] and "Series" in book


def test_scenarios_book(window, tmp_path, monkeypatch):
    window.set_project(load_project(ROOT/"src/promodel_next/ayuda/ejemplos/Escenarios.pmnext"))
    window.scenarios.replicas.setValue(3)
    window.scenarios.run.click()
    monkeypatch.setattr(QFileDialog, "getSaveFileName", lambda *a: (str(tmp_path/"E.xlsx"), "Excel (*.xlsx)"))
    window.scenarios.compare.save_file()
    book = leer(tmp_path/"E.xlsx")
    assert len(book["Réplicas"]) == 13 and book["Comparación"][1]["L"] == "Referencia"


# Copias de recuperación -------------------------------------------------

def test_recovery_after_a_crash(window, example, tmp_path, monkeypatch):
    """Otro proceso guarda su copia y muere sin avisar; la siguiente sesión la encuentra."""
    code = ("import os, sys; sys.path.insert(0, sys.argv[1])\n"
            "from src.promodel_next.io.recuperacion import Copia\n"
            "from src.promodel_next.io.project_file import load_project\n"
            "Copia(sys.argv[2]).guardar(load_project(sys.argv[1]+'/src/promodel_next/ayuda/ejemplos/HoraPico.pmnext'), None)\n"
            "os._exit(1)")
    subprocess.run([sys.executable, "-c", code, str(ROOT), str(tmp_path)], timeout=60)
    monkeypatch.setattr(recuperacion, "carpeta", lambda: tmp_path)
    found = recuperacion.pendientes()
    assert [f["nombre"] for f in found] == [example.nombre]
    window.recovery = recuperacion.Copia()
    monkeypatch.setattr(QMessageBox, "exec", lambda box: None)
    monkeypatch.setattr(QMessageBox, "clickedButton", lambda box: box.buttons()[0])
    window.offer_recovery()
    assert window.project == example and window.dirty and window.project_path is None
    # La copia vieja se cambió por la de esta ventana, que otra sesión no debe ofrecer.
    assert recuperacion.pendientes() == [] and len(list(tmp_path.glob("*.pmnext"))) == 1
    window.dirty = False
    window.set_project(None)
    assert not list(tmp_path.glob("*.pmnext"))


def test_autosave_never_touches_the_file(window, example, tmp_path, monkeypatch):
    monkeypatch.setattr(recuperacion, "carpeta", lambda: tmp_path/"copias")
    window.recovery = recuperacion.Copia()
    path = tmp_path/"modelo.pmnext"
    window.set_project(example)
    assert window.write_project(path) and not window.autosave()
    before = path.read_bytes()
    example.recursos["Mesero"] = 2
    window.on_catalog_changed()
    assert window.autosave() and path.read_bytes() == before
    assert load_project(window.recovery.modelo).recursos == {"Mesero": 2}
    assert window.write_project(path) and not window.recovery.modelo.exists()
    window.on_catalog_changed()
    window.autosave()
    window.autosave_action.setChecked(False)
    assert not window.recovery.modelo.exists() and not window.autosave_timer.isActive()
    window.autosave_action.setChecked(True)
    window.autosave_timer.stop()


def test_recovery_does_not_overwrite_a_newer_file(window, example, tmp_path, monkeypatch):
    monkeypatch.setattr(recuperacion, "carpeta", lambda: tmp_path/"copias")
    window.recovery = recuperacion.Copia()
    path = tmp_path/"modelo.pmnext"
    from datetime import datetime, timedelta
    from src.promodel_next.io.project_file import save_project
    save_project(example, path)
    old = recuperacion.Copia()
    old.guardar(example, path)
    copy = dict(nombre="x", ruta=str(path), modelo=old.modelo, fecha=datetime.now()+timedelta(minutes=1))
    assert window.restore(copy) and window.project_path == path
    old.guardar(example, path)
    assert window.restore(dict(copy, fecha=datetime.now()-timedelta(hours=1))) and window.project_path is None
    old.borrar()
    window.dirty = False
    window.set_project(None)


def test_discard_with_a_file_in_use(tmp_path, monkeypatch):
    """Windows rechaza borrar el candado mientras otro programa lo tiene abierto."""
    copy = recuperacion.Copia(tmp_path)
    copy.guardar(Project(), None)
    original = Path.unlink

    def unlink(path, missing_ok=False):
        if path.suffix == ".lock":
            raise PermissionError(32, "en uso")
        original(path, missing_ok=missing_ok)
    monkeypatch.setattr(Path, "unlink", unlink)
    recuperacion.descartar(dict(modelo=copy.modelo))
    assert not copy.modelo.exists() and not copy.datos.exists() and recuperacion.pendientes(tmp_path) == []


def test_damaged_copies_are_ignored(tmp_path):
    (tmp_path/"a.json").write_text("{", encoding="utf-8")
    (tmp_path/"b.json").write_text(json.dumps(dict(nombre="x", ruta="", fecha="2026-01-01T00:00:00")), encoding="utf-8")
    assert recuperacion.pendientes(tmp_path) == []
    assert recuperacion.pendientes(tmp_path/"no existe") == []


# Actualizaciones --------------------------------------------------------

def test_version_order():
    order = ["0.9.9", "1.0.0-alpha.3", "1.0.0-alpha.4", "1.0.0-alpha.10", "1.0.0-beta.1", "1.0.0-rc.1", "1.0.0", "1.0.1", "1.1.0", "2.0.0"]
    assert sorted(order, key=versiones.clave) == order
    assert versiones.clave("v1.0") is None and versiones.clave("última") is None


BASE = f"https://github.com/{versiones.REPOSITORIO}/releases"


def release(tag, **extra):
    return dict(tag_name=tag, body="Notas", html_url=f"{BASE}/tag/{tag}", draft=False, assets=[]) | extra


def test_choose_release():
    lista = [release("v1.0.0-alpha.3"), release("v1.0.0-beta.2"), release("v1.0.0-beta.10"), release("nada"), release("v9.0.0", draft=True)]
    assert versiones.elegir(lista, "1.0.0-alpha.4")["version"] == "1.0.0-beta.10"
    assert versiones.elegir(lista, "1.0.0-beta.10") is None
    assert versiones.elegir([release("v1.1.0-beta.1")], "1.0.0") is None
    with pytest.raises(ValueError):
        versiones.elegir({"message": "error"}, "1.0.0")
    assert versiones.elegir([release("v2.0.0", html_url="https://otro.sitio/x")], "1.0.0")["pagina"] == versiones.PAGINA


def test_installer_needs_hash_and_origin():
    good = dict(name="ProModelNext-1.0.0.exe", digest="sha256:"+"a"*64, size=10, browser_download_url=f"{BASE}/download/v1.0.0/ProModelNext-1.0.0.exe")
    assert versiones.instalador(dict(assets=[good]))["sha256"] == "a"*64
    for bad in (dict(digest=None), dict(digest="sha256:12"), dict(name="..\\malo.exe"), dict(name="notas.txt"),
                dict(browser_download_url="https://github.com.malo.com/x.exe"), dict(browser_download_url="http://github.com/x.exe"),
                dict(browser_download_url="https://github.com/otra/cuenta/x.exe")):
        assert versiones.instalador(dict(assets=[good | bad])) is None


@pytest.fixture
def server():
    """GitHub de mentira en esta computadora."""
    answers = {}

    class Handler(BaseHTTPRequestHandler):
        def do_GET(self):
            code, body = answers.get(self.path, (404, b"{}"))
            self.send_response(code)
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def log_message(self, *_):
            pass
    http = HTTPServer(("127.0.0.1", 0), Handler)
    threading.Thread(target=http.serve_forever, daemon=True).start()
    yield f"http://127.0.0.1:{http.server_port}", answers
    http.shutdown()
    http.server_close()


def wait(condition, ms=8000):
    loop, timer = QEventLoop(), QTimer()
    timer.timeout.connect(lambda: condition() and loop.quit())
    timer.start(10)
    QTimer.singleShot(ms, loop.quit)
    loop.exec()
    timer.stop()
    assert condition()


def test_update_dialog(window, server, monkeypatch):
    url, answers = server
    monkeypatch.setattr(versiones, "enlace_seguro", lambda u: u.startswith((url, "https://github.com/")))
    data = b"instalador de prueba"*5000
    asset = dict(name="ProModelNext.exe", digest="sha256:"+hashlib.sha256(data).hexdigest(), size=len(data), browser_download_url=url+"/archivo")

    def ask(releases, installed=True, code=200):
        answers["/lista"] = code, json.dumps(releases).encode()
        dialog = UpdateDialog(None, "1.0.0-alpha.4", url+"/lista", installed)
        dialog.check()
        wait(lambda: dialog.reply is None)
        return dialog
    assert "más reciente" in ask([release("v1.0.0-alpha.4")]).status.text()
    assert "Todavía no hay versiones públicas" in ask([], code=404).status.text()
    assert "Intenta de nuevo en una hora" in ask([], code=403).status.text()
    source = ask([release("v1.0.0", assets=[asset])], installed=False)
    assert "git pull" in source.status.text() and source.action.isHidden()
    assert "verificable" in ask([release("v1.0.0")]).status.text()

    answers["/archivo"] = 200, data
    good = ask([release("v1.0.0", assets=[asset])])
    good.action.click()
    wait(lambda: good.reply is None)
    assert good.file.read_bytes() == data and "huella es correcta" in good.status.text()
    folder = good.folder
    good.reject()
    assert not folder.exists()

    answers["/archivo"] = 200, data+b"alterado"
    bad = ask([release("v1.0.0", assets=[asset])])
    bad.action.click()
    wait(lambda: bad.reply is None)
    assert bad.file is None and bad.folder is None and "no coincide" in bad.status.text()


def test_offline(window):
    dialog = UpdateDialog(None, "1.0.0", "http://127.0.0.1:9/nada", True)
    dialog.check()
    wait(lambda: dialog.reply is None)
    assert "conexión a internet" in dialog.status.text()


# Barra de herramientas --------------------------------------------------

def test_toolbar_is_square_icons(window):
    window.show()
    QApplication.processEvents()
    buttons = [window.toolbar.widgetForAction(a) for a in window.toolbar.actions() if not a.isSeparator()]
    assert len(buttons) == 6
    from PySide6.QtCore import Qt
    for b in buttons:
        assert b.width() == b.height() >= 32 and not b.icon().isNull()
        assert b.toolButtonStyle() == Qt.ToolButtonStyle.ToolButtonIconOnly and b.accessibleName() in b.toolTip()
    assert "F5" in window.run_action.toolTip()

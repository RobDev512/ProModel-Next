"""Avisos de versiones nuevas y barra lateral contraíble."""
import json
import sys
import threading
import xml.etree.ElementTree as ET
from datetime import date
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

import pytest
from PySide6.QtCore import QEventLoop, QObject, QSettings, Qt, QTimer, Signal
from PySide6.QtWidgets import QApplication

from src.promodel_next import __main__ as inicio
from src.promodel_next import avisos
from src.promodel_next.ui.updates import Lookup, UpdateNotice

ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture
def settings(tmp_path):
    return QSettings(str(tmp_path/"a.ini"), QSettings.Format.IniFormat)


@pytest.fixture
def github():
    """GitHub de mentira: cuenta las consultas y publica la versión 9.0.0."""
    state = dict(code=200, body=json.dumps([dict(tag_name="v9.0.0", body="", html_url="", draft=False, assets=[])]).encode(), asked=0)

    class Handler(BaseHTTPRequestHandler):
        def do_GET(self):
            state["asked"] += 1
            self.send_response(state["code"])
            self.send_header("Content-Length", str(len(state["body"])))
            self.end_headers()
            self.wfile.write(state["body"])

        def log_message(self, *_):
            pass
    http = HTTPServer(("127.0.0.1", 0), Handler)
    threading.Thread(target=http.serve_forever, daemon=True).start()
    state["url"] = f"http://127.0.0.1:{http.server_port}/lista"
    yield state
    http.shutdown()
    http.server_close()


def ask(settings, url, **options):
    """Versión que anuncia una consulta, o None."""
    lookup, told, loop = Lookup(None, settings, url, **options), [], QEventLoop()
    lookup.found.connect(told.append)
    lookup.finished.connect(loop.quit)
    QTimer.singleShot(8000, loop.quit)
    QTimer.singleShot(0, lookup.start)
    loop.exec()
    return told[0] if told else None


# Consulta al abrir ------------------------------------------------------

def test_tells_once_per_hour_without_asking_again(settings, github):
    QApplication.instance() or QApplication([])
    assert ask(settings, github["url"], current="1.0.0") == "9.0.0"
    assert ask(settings, github["url"], current="1.0.0") == "9.0.0"
    assert github["asked"] == 1
    # Recién actualizada, lo recordado ya no es una novedad.
    assert ask(settings, github["url"], current="9.0.0") is None
    settings.setValue("update_checked", 0.0)
    ask(settings, github["url"], current="1.0.0")
    assert github["asked"] == 2


def test_skipped_version_stays_quiet(settings, github):
    settings.setValue("update_skip", "9.0.0")
    assert ask(settings, github["url"], current="1.0.0", wait=0) is None
    settings.setValue("update_skip", "8.0.0")
    assert ask(settings, github["url"], current="1.0.0", wait=0) == "9.0.0"


@pytest.mark.parametrize("code,body", [(200, b"no es json"), (200, b"{}"), (403, b"{}"), (404, b"{}")])
def test_problems_are_silent(settings, github, code, body):
    github.update(code=code, body=body)
    assert ask(settings, github["url"], current="1.0.0") is None
    # No cuenta como consulta hecha: la próxima vez se intenta de nuevo.
    assert settings.value("update_checked", 0.0, type=float) == 0.0


def test_offline_is_silent(settings):
    assert ask(settings, "http://127.0.0.1:9/nada", current="1.0.0") is None


def test_notice_buttons():
    notice, opened, skipped = UpdateNotice(), [], []
    notice.opened.connect(lambda: opened.append(1))
    notice.skipped.connect(skipped.append)
    assert notice.isHidden()
    notice.offer("1.2.0")
    assert not notice.isHidden() and "1.2.0" in notice.label.text()
    notice.open_button.click()
    assert opened == [1] and notice.isHidden()
    notice.offer("1.2.0")
    notice.skip_button.click()
    assert skipped == ["1.2.0"] and notice.isHidden()
    notice.offer("1.2.0")
    notice.close_button.click()
    assert notice.isHidden() and skipped == ["1.2.0"]


def test_window_asks_only_if_allowed(window, github):
    for key in ("update_checked", "update_known", "update_skip"):
        window.settings.remove(key)
    window.notice_action.setChecked(False)
    window.look_for_updates(github["url"])
    assert not hasattr(window, "lookup")
    window.notice_action.setChecked(True)
    loop = QEventLoop()
    window.look_for_updates(github["url"])
    window.lookup.finished.connect(loop.quit)
    QTimer.singleShot(8000, loop.quit)
    loop.exec()
    assert github["asked"] == 1 and not window.notice.isHidden()
    window.notice.skip_button.click()
    assert window.settings.value("update_skip") == "9.0.0"
    for key in ("update_checked", "update_known", "update_skip"):
        window.settings.remove(key)


# Con la app cerrada -----------------------------------------------------

class Tray(QObject):
    messageClicked = Signal()

    def __init__(self, click=False):
        super().__init__()
        self.click, self.shown = click, []

    def setToolTip(self, text):
        pass

    def show(self):
        pass

    def hide(self):
        pass

    def showMessage(self, title, *_):
        self.shown.append(title)
        QTimer.singleShot(0, self.messageClicked.emit if self.click else QApplication.instance().quit)


def test_daily_check_notifies_each_version_once(settings, github):
    app = QApplication.instance() or QApplication([])
    quit_with_window = app.quitOnLastWindowClosed()
    opened, tray = [], Tray(click=True)
    try:
        assert avisos.avisar(app, settings, github["url"], lambda: opened.append(1), tray) == 0
        assert "9.0.0" in tray.shown[0] and opened == [1]
        avisos.avisar(app, settings, github["url"], lambda: opened.append(1), tray)
        assert len(tray.shown) == 1 and opened == [1]
    finally:
        app.setQuitOnLastWindowClosed(quit_with_window)


def test_task_definition():
    text = avisos.texto_tarea(r"C:\Users\Ana & Leo\ProModelNext.exe", r"PC\Ana", date(2026, 12, 24))
    root = ET.fromstring(text.split("?>", 1)[1])
    ns = {"t": "http://schemas.microsoft.com/windows/2004/02/mit/task"}

    def get(path):
        return root.find(path, ns).text
    assert get(".//t:Command") == r"C:\Users\Ana & Leo\ProModelNext.exe" and get(".//t:Arguments") == "--avisar"
    assert get(".//t:RunLevel") == "LeastPrivilege" and get(".//t:LogonType") == "InteractiveToken"
    assert get(".//t:StartBoundary") == "2026-12-24T12:00:00" and get(".//t:DaysInterval") == "1"


def test_switch_the_task(settings, monkeypatch):
    calls, works = [], {"/Create": True, "/Delete": True, "/Query": False}

    def fake(*parts):
        calls.append(parts)
        return works[parts[0]]
    monkeypatch.setattr(avisos, "schtasks", fake)
    assert avisos.cambiar(True, settings) and settings.value("update_task", type=bool)
    assert calls[0][:3] == ("/Create", "/TN", avisos.TAREA)
    assert avisos.cambiar(False, settings) and not settings.value("update_task", type=bool)
    works["/Delete"] = False
    assert avisos.cambiar(False, settings)  # Ya no existía.
    works["/Query"] = True
    assert not avisos.cambiar(False, settings)
    works["/Create"] = False
    assert not avisos.cambiar(True, settings) and not settings.value("update_task", type=bool)


@pytest.mark.skipif(sys.platform != "win32", reason="Programador de tareas de Windows")
def test_windows_accepts_the_task(settings, monkeypatch):
    """Registra una tarea con otro nombre y la quita enseguida. No llega a ejecutarse."""
    monkeypatch.setattr(avisos, "TAREA", "ProModel Next - Prueba")
    try:
        assert avisos.cambiar(True, settings)
        assert avisos.schtasks("/Query", "/TN", avisos.TAREA)
    finally:
        assert avisos.cambiar(False, settings)
    assert not avisos.schtasks("/Query", "/TN", avisos.TAREA)


def test_failed_switch_returns_the_mark(window, monkeypatch):
    from src.promodel_next.ui import main_window
    warned = []
    monkeypatch.setattr(main_window.QMessageBox, "warning", lambda *a: warned.append(a[2]))
    monkeypatch.setattr(avisos, "cambiar", lambda *_: False)
    window.task_action.setChecked(False)
    window.task_action.trigger()
    assert not window.task_action.isChecked() and len(warned) == 1


def test_only_the_installed_app_offers_the_task(window):
    assert not avisos.disponible() and not window.task_action.isVisible()


def test_installer_uses_the_same_task():
    text = (ROOT/"Empaquetado/ProModelNext.iss").read_text(encoding="utf-8-sig")
    assert f'""{avisos.TAREA}""' in text
    for argument in ("--avisos activar", "--avisos quitar"):
        assert f'"{argument}"' in text
        assert inicio.arguments(argument.split()).avisos == argument.split()[1]


# Barra lateral ----------------------------------------------------------

def test_sidebar_collapses_and_remembers(window):
    from src.promodel_next.ui.main_window import MainWindow
    from src.promodel_next.ui.widgets.sidebar import ANCHA, ANGOSTA
    bar = window.sidebar
    bar.set_collapsed(False)
    names = [bar.navigation.item(i).text() for i in range(bar.navigation.count())]
    assert bar.width() == ANCHA and not bar.brand.isHidden()
    assert bar.button.width() == bar.button.height() and not bar.button.text()
    bar.button.click()
    try:
        assert bar.width() == ANGOSTA and bar.brand.isHidden() and "Expandir" in bar.button.toolTip()
        # Los nombres pasan a la ayuda emergente, y siguen en la lista para los lectores de pantalla.
        assert [bar.navigation.item(i).toolTip() for i in range(len(names))] == names
        assert [bar.navigation.item(i).text() for i in range(len(names))] == names
        other = MainWindow()
        assert other.sidebar.collapsed
        other.deleteLater()
    finally:
        window.sidebar_action.trigger()
    assert bar.width() == ANCHA and "Contraer" in bar.button.toolTip()
    assert not any(bar.navigation.item(i).toolTip() for i in range(len(names)))


def test_sidebar_paints_without_warnings(window):
    from PySide6.QtCore import qInstallMessageHandler
    said = []
    before = qInstallMessageHandler(lambda kind, context, text: said.append(text))
    try:
        for collapsed in (True, False, True):
            window.sidebar.set_collapsed(collapsed)
            for row in range(window.navigation.count()):
                window.navigation.setCurrentRow(row)
                window.navigation.grab()
    finally:
        qInstallMessageHandler(before)
        window.sidebar.set_collapsed(False)
    assert not [t for t in said if "QPainter" in t]


def test_collapsed_sidebar_draws_centered_icons(window):
    window.show()
    window.sidebar.set_collapsed(True)
    try:
        QApplication.processEvents()
        nav = window.navigation
        rect = nav.visualItemRect(nav.item(4))
        image = nav.viewport().grab(rect).toImage()
        back = image.pixelColor(3, 3)
        columns = [x for x in range(image.width()) for y in range(image.height()) if image.pixelColor(x, y) != back]
        assert columns and abs((min(columns)+max(columns))/2-image.width()/2) <= 3
        assert max(columns)-min(columns) <= 24
        assert rect.right() <= nav.viewport().width()
    finally:
        window.sidebar.set_collapsed(False)


def test_disabled_sections_explain_why(window):
    window.set_project(None)
    item = window.navigation.item(1)
    assert "Abre o crea" in item.toolTip()
    window.sidebar.set_collapsed(True)
    assert item.toolTip().startswith("Modelo") and "Abre o crea" in item.toolTip()
    window.sidebar.set_collapsed(False)

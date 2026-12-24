"""v1.0.0-alpha.1: Inicio dinámico y textos estándar en español."""
from pathlib import Path

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QApplication, QMessageBox, QPushButton
import pytest

from src.promodel_next import APP_VERSION
from src.promodel_next.__main__ import arguments, use_spanish
from src.promodel_next.io.project_file import load_project
from src.promodel_next.ui.main_window import MainWindow

ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture
def quiet(window):
    window.recent_projects = [str(ROOT/"src/promodel_next/ayuda/ejemplos/PrensasALT.pmnext"), str(ROOT/"no-existe.pmnext")]
    window.settings.setValue("recent_projects", window.recent_projects)
    window.refresh_home()
    return window


def enabled(window):
    items = [window.navigation.item(i) for i in range(window.navigation.count())]
    return [bool(i.flags() & Qt.ItemFlag.ItemIsEnabled) for i in items]


def recents(window):
    return [b for b in window.home.findChildren(QPushButton, "recentModel") if not b.parentWidget().isHidden()]


def test_home_without_model(quiet):
    quiet.set_project(None)
    home = quiet.home
    assert quiet.stack.currentWidget() is home
    assert home.title.text() == "Bienvenido a ProModel Next"
    assert home.current.isHidden() and home.actions_title.isHidden()
    assert enabled(quiet) == [True] + [False]*13
    assert len(recents(quiet)) == 1


def test_home_with_model(quiet):
    home = quiet.home
    assert not home.current.isHidden() and all(enabled(quiet))
    assert home.title.text() == quiet.project.nombre
    assert "Guardado" in home.subtitle.text() and "Todavía no tiene archivo" in home.subtitle.text()
    assert "2</b> locaciones" in home.facts.text() and "1</b> arribo" in home.facts.text()
    quiet.edit_metadata("Otro nombre", "")
    assert home.title.text() == "Otro nombre" and "Cambios sin guardar" in home.subtitle.text()
    quiet.navigation.setCurrentRow(0)
    home.resume.click()
    assert quiet.stack.currentWidget() is quiet.workspace_page


def test_open_recent_and_close(quiet):
    recents(quiet)[0].click()
    assert quiet.project.nombre and quiet.project_path.name == "PrensasALT.pmnext"
    assert recents(quiet) == []  # el modelo abierto no se ofrece a sí mismo
    quiet.home.close_model.click()
    assert quiet.project is None and quiet.stack.currentWidget() is quiet.home
    assert len(recents(quiet)) == 1


def test_run_from_home(quiet):
    assert quiet.home.run.isEnabled()
    quiet.home.run.click()
    assert quiet.stack.currentWidget() is quiet.results
    quiet.project.importacion_parcial = True
    quiet.update_window_state()
    assert not quiet.home.run.isEnabled()


def test_spanish_buttons(window):
    app = QApplication.instance()
    translator = use_spanish(app)
    try:
        box = QMessageBox(QMessageBox.Warning, "", "", QMessageBox.Save | QMessageBox.Discard | QMessageBox.Cancel)
        assert {b.text().replace("&", "") for b in box.buttons()} == {"Guardar", "Descartar", "Cancelar"}
        box.deleteLater()
    finally:
        app.removeTranslator(translator)


def test_version():
    from src.promodel_next import APP_STATUS
    assert APP_VERSION == "1.0.0"
    # Se ve en Acerca de: «Estable», o la fase con su número.
    phase = APP_VERSION.partition("-")[2].split(".")
    assert APP_STATUS == (" ".join(phase).capitalize() if phase[0] else "Estable")
    assert (ROOT/f"docs/versions/v{APP_VERSION}.md").is_file()


def test_menus_need_a_model(quiet):
    """Construir y Configuración permitían entrar a secciones vacías."""
    names = {a.text() for a in quiet.model_actions}
    assert {"Lienzo gráfico", "Información del modelo", "Variables y atributos", "Configuración"} <= names
    assert len(quiet.model_actions) == 12 and all(a.isEnabled() for a in quiet.model_actions)
    quiet.set_project(None)
    for action in quiet.model_actions:
        action.trigger()
        assert not action.isEnabled() and quiet.stack.currentWidget() is quiet.home


def test_other_window_command(quiet, monkeypatch):
    calls = []
    monkeypatch.setattr("subprocess.Popen", lambda command, **options: calls.append((command, options)))
    quiet.new_window_action.trigger()
    monkeypatch.setattr("src.promodel_next.ui.main_window.QFileDialog.getOpenFileName", lambda *_: ("a b.pmnext", ""))
    quiet.other_window_action.trigger()
    assert calls[0][0][1:] == ["-m", "src.promodel_next", "--otra-ventana"]
    assert calls[1][0][-1] == "a b.pmnext"
    assert Path(calls[0][1]["cwd"]) == ROOT
    options = arguments(calls[1][0][3:])
    assert options.modelo == "a b.pmnext" and options.otra_ventana


def test_two_windows_do_not_overwrite(quiet, tmp_path, monkeypatch):
    path = tmp_path/"Compartido.pmnext"
    path.write_bytes((ROOT/"src/promodel_next/ayuda/ejemplos/PrensaFIFO.pmnext").read_bytes())
    other = MainWindow()
    answers = []
    monkeypatch.setattr("src.promodel_next.ui.main_window.QMessageBox.question",
                        lambda *_: answers.append(1) or QMessageBox.StandardButton.No)
    quiet.open_native_path(path)
    other.open_native_path(path)
    other.edit_metadata("Desde la otra", "")
    assert other.save_current_project() and not answers
    quiet.edit_metadata("Desde esta", "")
    assert not quiet.save_current_project() and answers and quiet.dirty
    assert load_project(path).nombre == "Desde la otra"
    assert other.save_current_project() and len(answers) == 1  # sus propios guardados no avisan
    other.deleteLater()


def test_recents_are_shared(quiet):
    """Una ventana no borra los recientes que agregó otra."""
    first, second = str(ROOT/"src/promodel_next/ayuda/ejemplos/PrensaFIFO.pmnext"), str(ROOT/"src/promodel_next/ayuda/ejemplos/Reproceso.pmnext")
    other = MainWindow()
    quiet.add_recent_project(first)
    other.add_recent_project(second)
    assert other.recent_projects[:2] == [str(Path(second).resolve()), str(Path(first).resolve())]
    other.deleteLater()

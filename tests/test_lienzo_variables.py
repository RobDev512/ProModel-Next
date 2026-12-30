"""Variables que se ven en el lienzo y cambian durante la animación."""
import pytest
from PySide6.QtWidgets import QDialog, QPushButton, QToolButton

from src.promodel_next.io import formato_mod as mod
from src.promodel_next.io.exportar_mod import exportar
from src.promodel_next.io.importers.promodel import importar_promodel
from src.promodel_next.models.decoration import validate, valor
from src.promodel_next.models.simbolos import guardar
from src.promodel_next.motor.simulador import simular
from src.promodel_next.ui.pages import decor
from src.promodel_next.ui.pages.playback import Trace
from src.promodel_next.ui.pages.simulation import Progress


def cartel(nombre="Total", **datos):
    return dict(kind="Variable", text=nombre, x=0, y=-120, w=140, h=56, color="#fbbf24", size=22, png="") | datos


def contar(p, nombre="Total", inicial=0):
    p.variables[nombre] = dict(tipo="Entera", inicial=inicial)
    fila = p.procesos[-1]
    fila["operacion"] = (fila["operacion"]+f"\nINC {nombre}").strip()
    return p


@pytest.mark.parametrize("numero,texto", [(0, "0"), (-0.001, "0"), (12, "12"), (2.5, "2.5"), (3.14159, "3.14"), (1200000, "1200000"), (1e14, "1e+14")])
def test_short_values(numero, texto):
    assert valor(numero) == texto


def test_unknown_variable_is_rejected():
    validate([cartel()], {"Total": {}})
    with pytest.raises(ValueError, match="Variables y lógica"):
        validate([cartel()])


def test_rename_and_delete(window):
    p = contar(window.project)
    p.variables["Libre"] = dict(tipo="Real", inicial=0)
    p.decoraciones = [cartel(), cartel("Libre")]
    guardar(p, "variables", "Total", "Hechas", dict(tipo="Entera", inicial=0))
    assert [d["text"] for d in p.decoraciones] == ["Hechas", "Libre"]
    with pytest.raises(ValueError, match="Decoración del lienzo"):
        guardar(p, "variables", "Libre", None, None)
    p.validar_estructura()


def test_only_shown_variables_are_recorded(window):
    p = contar(contar(window.project), "Otra")
    sin = simular(p, 480, 42)
    p.decoraciones = [cartel()]
    trace = Trace()
    con = simular(p, 480, 42, registrar=trace)
    assert list(trace.values) == ["Total"]
    final = con["variables"]["Total"]["final"]
    assert final > 5 and trace.valor("Total", 480, 0) == final and trace.valor("Total", 0, 7) == 7
    assert sin["variables"] == con["variables"] and sin["salidas"] == con["salidas"]
    times, values = trace.values["Total"]
    assert list(values) == list(range(1, final+1)) and list(times) == sorted(set(times))


def test_animation_shows_the_value(window, monkeypatch):
    p = contar(window.project, inicial=3)
    p.decoraciones = [cartel()]
    window.set_project(p)
    window.simulation.live.setChecked(True)
    window.simulation.count.setValue(1)

    def execute(dialog):
        dialog.finish_fast()
        while not dialog.done_running:
            dialog.advance()
        return 1
    monkeypatch.setattr(Progress, "exec", execute)
    window.run_simulation()
    stage, shown = window.results.replay.stage, []
    monkeypatch.setattr(decor, "draw", lambda q, d, selected=False, background=None, value=None: shown.append(value))
    for t in (0, 240, 480, 0):
        stage.at_time(t)
        stage.grab()
    assert shown[0] == shown[-1] == 3 < shown[1] < shown[2]


def test_add_from_the_dialog(window, monkeypatch):
    page = window.workspace_page

    def accept(dialog):
        next(b for b in dialog.findChildren(QToolButton) if b.text() == "Variable").click()
        next(b for b in dialog.findChildren(QPushButton) if b.text() == "Guardar").click()
        return dialog.result()
    monkeypatch.setattr(QDialog, "exec", accept)
    said = []
    monkeypatch.setattr(decor.QMessageBox, "warning", lambda *a: said.append(a[-1]))
    decor.edit(page)
    assert not window.project.decoraciones and "Variables y lógica" in said[0]
    contar(window.project)
    decor.edit(page)
    d = window.project.decoraciones[0]
    assert (d["kind"], d["text"]) == ("Variable", "Total") and len(said) == 1
    page.undo()
    assert not window.project.decoraciones


@pytest.mark.parametrize("size", [(140, 56), (24, 24), (300, 30), (60, 200)])
def test_any_size_is_drawn(size):
    icon = decor.thumbnail(cartel(w=size[0], h=size[1], size=96), 123456789)
    assert not icon.isNull()


def test_promodel_keeps_the_place(window, tmp_path):
    p = contar(window.project)
    p.decoraciones = [cartel(x=40), cartel(x=900)]
    datos, avisos = exportar(p)
    assert not any("Decorar" in a for a in avisos)
    (tmp_path/"m.mod").write_bytes(datos)
    q = importar_promodel(tmp_path/"m.mod")
    assert [(d["kind"], d["text"]) for d in q.decoraciones] == [("Variable", "Total")]
    # En ProModel queda igual que en el lienzo, aunque nadie haya movido las locaciones.
    leido = mod.leer(datos)[0]
    g, (a, b) = leido["variables"][0]["grafico"], leido["locaciones"][:2]
    assert not p.posiciones_graficas and (a["x"]-g["x"], a["y"]-g["y"]) == (105, 110) and (b["x"]-a["x"], b["y"]-a["y"]) == (130, 0)
    d = q.decoraciones[0]
    assert all(d["y"]+d["h"] <= y for x, y in (q.posiciones_graficas[q.clave_grafica("location", i)] for i in range(len(q.locaciones))))

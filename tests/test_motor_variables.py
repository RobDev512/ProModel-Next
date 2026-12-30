"""Motor 14: variables, atributos, expresiones y lógica de arribo."""
import csv
import math
from pathlib import Path
import random

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QApplication, QMessageBox, QPushButton
import pytest

from src.promodel_next.io.project_file import load_project, save_project
from src.promodel_next.models.builder import editar
from src.promodel_next.models.project import Project
from src.promodel_next.models.simbolos import actualizar, numero, usos
from src.promodel_next.motor.agenda import Motor
from src.promodel_next.motor.expresiones import (Contexto, ErrorEvaluacion, ErrorExpresion, Lector, Simbolos)
from src.promodel_next.motor.simulador import _unidad, revisar_textos, simular, validar

ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture
def model():
    return load_project(ROOT/"src/promodel_next/ayuda/ejemplos/PiezasConPeso.pmnext")


@pytest.fixture
def simple():
    """Diez piezas cada 5 min; la prensa tarda 2 min."""
    p = load_project(ROOT/"src/promodel_next/ayuda/ejemplos/PrensaFIFO.pmnext")
    p.arribos[0].update(ocurrencias="10", frecuencia="5 min")
    next(r for r in p.procesos if r["locacion"] == "Prensa")["operacion"] = "WAIT 2 min"
    return p


def press(p):
    return next(r for r in p.procesos if r["locacion"] == "Prensa")


def evaluate(text, project=None, **values):
    project = project or Project()
    for name, value in values.items():
        actualizar(project, "variables", None, name, "Real", value)
    from src.promodel_next.motor.expresiones import Variable
    context = Contexto([Variable(d, 0) for d in project.variables.values()], Motor(1), {})
    context.rng = random.Random(1)
    return Lector(text, Simbolos(project), _unidad, 1).leer().evaluar(context)


@pytest.mark.parametrize("text, value", [
    ("2 + 3 * 4", 14), ("(2 + 3) * 4", 20), ("-2 ^ 2", -4), ("2 ^ 3 ^ 2", 512), ("2 ** -1", .5), ("--3", 3),
    ("7 mod 3", 1), ("10 / 4", 2.5), ("a * 2 - B", 4), ("ROUND(2.5) + ROUND(-2.5)", 0), ("trunc(-2.7)", -2),
    ("MAX(1, a, 2) + min(4, 9)", 7), ("sqrt(16) + abs(-1)", 5), (".5 + 1.25", 1.75),
])
def test_arithmetic(text, value):
    assert evaluate(text, a=3, b=2) == pytest.approx(value)


def test_matches_python():
    """La precedencia coincide con la de Python en expresiones al azar."""
    rng = random.Random(7)

    def build(depth):
        if not depth or rng.random() < .25:
            return rng.choice(["x", "y", str(rng.randint(1, 9)), f"{rng.random():.3f}"])
        kind = rng.random()
        if kind < .15:
            return f"-{build(depth-1)}"
        if kind < .4:
            return f"({build(depth-1)})"
        return f"{build(depth-1)} {rng.choice('+-*/')} {build(depth-1)}"
    checked = 0
    for _ in range(3000):
        text = build(5)
        try:
            expected = eval(text, {"x": 2.5, "y": -1.75})  # texto generado aquí mismo
        except ZeroDivisionError:
            with pytest.raises(ErrorEvaluacion, match="división entre cero"):
                evaluate(text, x=2.5, y=-1.75)
            continue
        assert evaluate(text, x=2.5, y=-1.75) == pytest.approx(expected, rel=1e-9, abs=1e-9), text
        checked += 1
    assert checked > 2900


@pytest.mark.parametrize("text", ["2 +", "* 3", "(1", "1)", "2 3", "a..b", "__import__('os')", "x", "FOO(1)", "MIN(1)",
                                  "U(1)", "1 = 1", "", "(" * 200 + "1" + ")" * 200, "a.b", "[1]", "CONTENTS(Nada)", "CLOCK(kg)"])
def test_rejects(text):
    with pytest.raises(ErrorExpresion):
        evaluate(text)


@pytest.mark.parametrize("text", ["1 / 0", "SQRT(-1)", "(-8) ^ 0.5", "10 ^ 400", "E(0) + 1", "U(5, 2) * 1", "N(1, -1) + 0"])
def test_calculation_errors(text):
    with pytest.raises(ErrorEvaluacion):
        evaluate(text)


def test_example(model):
    result = simular(model, 480)
    v = result["variables"]
    assert v["Terminadas"]["final"] == result["salidas"] and v["Terminadas"]["minimo"] == 0
    assert v["En_sistema"]["final"] == result["generadas"] - result["salidas"]
    # La media en el tiempo de la variable equivale a la ocupación total del sistema.
    assert v["En_sistema"]["media"] == pytest.approx(sum(result["ocupacion_media"].values()))
    # 0.8 min por kilo: el tiempo ocupado explica los kilos terminados.
    busy = result["utilizacion"]["Prensa"] * 480
    assert v["Kilos"]["final"] * .8 == pytest.approx(busy, abs=5 * .8)
    assert simular(model, 480) == result and simular(model, 480, 43) != result


def test_little_law(model):
    """L = λW con el inventario medido por una variable del modelo."""
    model.arribos[0]["frecuencia"] = "E(5) min"
    r = simular(model, 200_000)
    rate = r["salidas"] / 200_000
    assert r["variables"]["En_sistema"]["media"] == pytest.approx(rate * r["tiempo_medio"], rel=.01)


def test_statistics_by_hand(simple):
    actualizar(simple, "variables", None, "Nivel", "Entera", 5)
    press(simple)["operacion"] = "INC Nivel, 2; WAIT 2 min; DEC Nivel"
    v = simular(simple, 50)["variables"]["Nivel"]
    # Sube 2 al entrar (0, 5, 10...) y baja 1 a los 2 min: 7,6 · 8,7 · ... 16,15.
    levels = [(5 + i + 2) * 2 + (5 + i + 1) * 3 for i in range(10)]
    assert v == dict(inicial=5, media=pytest.approx(sum(levels) / 50), minimo=5, maximo=16, final=15, cambios=20)
    warm = simular(simple, 50, 42, 21)["variables"]["Nivel"]
    assert warm["minimo"] == 10 and warm["cambios"] == 11
    area = (5 + 4 + 2) * 1 + (5 + 4 + 1) * 3 + sum(levels[5:])
    assert warm["media"] == pytest.approx(area / 29)


def test_attributes_belong_to_each_piece(simple):
    actualizar(simple, "variables", None, "Folio", "Entera", 0)
    actualizar(simple, "variables", None, "Suma", "Real", 0)
    actualizar(simple, "atributos", None, "Numero", "Entera", 0)
    simple.arribos[0].update(cantidad="3", ocurrencias="1", logica="INC Folio; numero = FOLIO")
    press(simple)["operacion"] = "Suma = Suma * 10 + Numero; WAIT Numero min"
    r = simular(simple, 100)
    assert r["variables"]["Suma"]["final"] == 123
    assert r["tiempo_medio"] == pytest.approx((1 + 3 + 6) / 3)


def test_integers_truncate(simple):
    actualizar(simple, "variables", None, "Lote", "Entera", 0)
    simple.arribos[0]["logica"] = "Lote = 0 - 7 / 2"
    assert simular(simple, 10)["variables"]["Lote"]["final"] == -3


def test_expressions_everywhere(simple):
    actualizar(simple, "variables", None, "Ritmo", "Real", 5)
    actualizar(simple, "atributos", None, "Viaje", "Real", 30)
    simple.recursos = {"Operario": 1}
    simple.arribos[0]["frecuencia"] = "Ritmo * 60 seg"
    press(simple).update(operacion="USE Operario FOR Ritmo - 3 min", movimiento="MOVE FOR Viaje * 2 seg")
    r = simular(simple, 100)
    assert r["salidas"] == 10 and r["tiempo_medio"] == pytest.approx(3)
    assert r["recursos"]["Operario"]["utilizacion"] == pytest.approx(.2)
    simple.unidades_tiempo = "Horas"
    press(simple)["operacion"] = "Ritmo = CLOCK() + CLOCK(min) + CONTENTS(prensa); WAIT 0"
    simple.arribos[0].update(ocurrencias="1", primera_vez="2", frecuencia="1")
    assert simular(simple, 300)["variables"]["Ritmo"]["final"] == 2 + 120 + 1


@pytest.mark.parametrize("change, message", [
    (dict(operacion="WAIT Peso min"), "Operación de Pieza en Prensa: «Peso» no existe"),
    (dict(operacion="Peso = 3"), "«Peso» no existe"),
    (dict(operacion="WAIT Total kg"), "Sobra «kg»"),
    (dict(operacion="WAIT Total * min"), "Falta un valor antes de «min»"),
    (dict(movimiento="MOVE FOR Total +"), "Movimiento de Pieza en Prensa"),
    (dict(operacion="WAIT 2 - 5 min"), "dio -3"),
])
def test_syntax_messages(simple, change, message):
    actualizar(simple, "variables", None, "Total", "Real", 1)
    press(simple).update(change)
    with pytest.raises(ValueError) as error:
        validar(simple)
    assert message in str(error.value)
    assert revisar_textos(simple, **change)


def test_runtime_messages(simple):
    actualizar(simple, "variables", None, "Total", "Real", 2)
    actualizar(simple, "atributos", None, "Peso", "Real", 2)
    press(simple)["operacion"] = "DEC Total; WAIT Total min"
    with pytest.raises(ValueError, match=r"Minuto 10\.00, Pieza en Prensa: «Total min» dio -1; el tiempo debe ser cero o positivo"):
        simular(simple, 100)
    simple.arribos[0]["frecuencia"] = "Total - 1 min"
    press(simple)["operacion"] = "WAIT 1 min; Total = 1"
    with pytest.raises(ValueError, match="frecuencia del arribo 1.*mayor que cero"):
        simular(simple, 100)
    simple.arribos[0]["frecuencia"] = "Peso min"
    with pytest.raises(ValueError, match="es un atributo y pertenece a cada pieza"):
        validar(simple)
    simple.arribos[0].update(frecuencia="5 min", logica="WAIT 5 min")
    with pytest.raises(ValueError, match="Lógica de arribo no admitida"):
        validar(simple)


def test_catalog_rules(model):
    for name in ("WAIT", "min", "u", "2x", "con espacio", "peso", "KILOS", ""):
        with pytest.raises(ValueError):
            actualizar(model, "variables", None, name)
    model.recursos = {"Grua": 1}
    with pytest.raises(ValueError, match="un recurso"):
        actualizar(model, "atributos", None, "grua")
    with pytest.raises(ValueError, match="se usa en"):
        actualizar(model, "atributos", "Peso", None)
    with pytest.raises(ValueError):
        numero("1.5", "Entera")
    actualizar(model, "variables", None, "Libre")
    actualizar(model, "variables", "Libre", None)
    before = simular(model, 480)
    actualizar(model, "atributos", "Peso", "Masa", "Real", 0)
    assert "Masa * 0.8" in press(model)["operacion"] and "Kilos + Masa" in press(model)["operacion"]
    assert usos(model, "masa") == ["Proceso de Pieza en Prensa", "Arribo de Pieza en Fila"]
    assert simular(model, 480) == before


def test_rename_location_in_contents(simple):
    actualizar(simple, "variables", None, "Cola", "Entera", 0)
    actualizar(simple, "variables", None, "Fila", "Entera", 0)
    press(simple)["operacion"] = "Cola = CONTENTS(fila) + Fila; WAIT 1 min"
    editar(simple, "locaciones", 0, "Fila de espera", "INF")
    assert press(simple)["operacion"] == 'Cola = CONTENTS("Fila de espera") + Fila; WAIT 1 min'
    actualizar(simple, "variables", "Fila", "Extra", "Entera", 0)
    assert press(simple)["operacion"] == 'Cola = CONTENTS("Fila de espera") + Extra; WAIT 1 min'
    simular(simple, 50)


def test_schema(model, tmp_path):
    path = save_project(model, tmp_path/"m.pmnext")
    assert load_project(path) == model
    data = model.to_dict()
    data["version_esquema"] = 11
    with pytest.raises(ValueError, match="versión anterior"):
        Project.from_dict(data)
    old = data["proyecto"]
    del old["variables"], old["atributos"]
    old["decoraciones"] = []  # Un archivo de entonces no podía mostrar variables.
    assert Project.from_dict(data).variables == {}
    model.variables["Kilos"]["inicial"] = math.nan
    with pytest.raises(ValueError):
        model.to_dict()


def test_page(window, model, monkeypatch):
    window.set_project(model)
    page = window.symbols
    window.navigation.setCurrentRow(window.stack.indexOf(window.symbols))
    assert window.stack.currentWidget() is page
    table = page.variables.table
    assert [table.item(i, 0).text() for i in range(3)] == ["En_sistema", "Terminadas", "Kilos"]
    assert "Prensa" in table.item(2, 3).text()
    page.variables.name.setText("Meta")
    page.variables.initial.setText("12.5")
    page.variables.add_button.click()
    assert model.variables["Meta"] == {"tipo": "Real", "inicial": 12.5} and window.dirty
    table.cellWidget(3, 1).setCurrentText("Entera")
    assert model.variables["Meta"] == {"tipo": "Entera", "inicial": 12}
    table.item(3, 0).setText("Objetivo")
    assert "Objetivo" in model.variables and table.rowCount() == 4
    messages = []
    monkeypatch.setattr(QMessageBox, "warning", lambda *a: messages.append(a[2]))
    page.attributes.table.item(0, 0).setText("kilos")
    assert "ya es el nombre de una variable" in messages[0]
    assert page.attributes.table.item(0, 0).text() == "Peso"


def test_page_type_list_and_removal(window, model, monkeypatch):
    """La lista de tipos muestra las dos opciones aunque la columna sea angosta."""
    window.set_project(model)
    window.navigation.setCurrentRow(window.stack.indexOf(window.symbols))
    window.show()
    QApplication.processEvents()
    catalog = window.symbols.variables
    box = catalog.table.cellWidget(2, 1)
    box.showPopup()
    QApplication.processEvents()
    popup = box.popup
    assert not popup.horizontalScrollBar().isVisible() and not popup.verticalScrollBar().isVisible()
    area = popup.viewport().rect()
    assert all(area.contains(popup.visualItemRect(popup.item(i))) for i in range(2))
    box.hidePopup()
    asked, warned = [], []
    monkeypatch.setattr("src.promodel_next.ui.removal.confirm", lambda *a: asked.append(1) or True)
    monkeypatch.setattr(QMessageBox, "warning", lambda *a: warned.append(a[2]))
    catalog.table.selectRow(2)
    catalog.remove()
    assert not asked and "se usa en" in warned[0] and "Kilos" in model.variables
    actualizar(model, "variables", None, "Libre")
    catalog.load(model)
    catalog.table.selectRow(3)
    catalog.remove()
    assert asked and "Libre" not in model.variables
    window.hide()


def test_results_and_csv(window, model, tmp_path):
    window.set_project(model)
    window.simulation.count.setValue(2)
    window.run_simulation()
    table = window.results.dashboard.tables[-1]
    assert table.columnCount() == 7 and table.rowCount() == 6 and table.item(1, 1).text() == "Terminadas"
    window.results.report.export(tmp_path/"d.csv", True)
    rows = list(csv.reader(open(tmp_path/"d.csv", encoding="utf-8-sig", newline="")))
    assert sum(len(r) > 1 and r[1] == "Kilos" for r in rows) == 2
    actualizar(model, "variables", None, "Nueva")
    window.results.check(model)
    assert window.results.source is None


def test_form_hint(window, model):
    from src.promodel_next.ui.widgets.flow_editor import ArrivalDialog, ProcessDialog
    arrival, process = ArrivalDialog(window, model, 0), ProcessDialog(window, model, 1)
    assert arrival.syntax.isHidden() and process.syntax.isHidden()
    process.operacion.setText("WAIT Peso * min")
    assert not process.syntax.isHidden() and "Así no se podrá simular" in process.syntax.text()
    process.operacion.setText("WAIT Peso min")
    assert process.syntax.isHidden()
    arrival.logica.setText("Color = 3")
    assert "«Color» no existe" in arrival.syntax.text()
    assert arrival.guardar_registro()  # avisa, pero no impide guardar
    arrival.deleteLater()
    process.deleteLater()


def test_forget_recents(window):
    files = [str(ROOT/f"src/promodel_next/ayuda/ejemplos/{n}.pmnext") for n in ("PrensasALT", "Reproceso", "ZonaProduccion")]
    window.settings.setValue("recent_projects", files)
    window.recent_projects = files
    window.refresh_home()

    def buttons(name):
        return [b for b in window.home.findChildren(QPushButton, name) if not b.parentWidget().isHidden()]
    assert len(buttons("recentModel")) == 3
    buttons("forgetRecent")[1].click()
    assert window.recent_projects == [files[0], files[2]] and Path(files[1]).is_file()
    assert len(buttons("recentModel")) == 2
    window.home.clear_button.click()
    assert window.recent_projects == [] and window.home.recent_title.isHidden()

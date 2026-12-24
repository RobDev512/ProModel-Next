"""Motor 15: condiciones, bloques y editor de varias líneas."""
import random

from PySide6.QtCore import Qt
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication, QDialog, QPushButton
import pytest

from test_motor_variables import ROOT, press, simple
from src.promodel_next.io.project_file import load_project, save_project
from src.promodel_next.models.project import Project
from src.promodel_next.models.simbolos import actualizar
from src.promodel_next.motor.agenda import Motor
from src.promodel_next.motor.expresiones import Contexto, ErrorExpresion, Lector, Simbolos, Variable
from src.promodel_next.motor.simulador import _unidad, revisar_textos, simular, validar
from src.promodel_next.ui.pages.resources import update_resource
from src.promodel_next.ui.widgets.flow_editor import ArrivalDialog, ProcessDialog
from src.promodel_next.ui.widgets.logic_editor import LogicEditor


@pytest.fixture
def model():
    return load_project(ROOT/"src/promodel_next/ayuda/ejemplos/ClasificacionPorPeso.pmnext")


def condition(text, **values):
    project = Project()
    for name, value in values.items():
        actualizar(project, "variables", None, name, "Real", value)
    context = Contexto([Variable(d, 0) for d in project.variables.values()], Motor(1), {})
    return Lector(text, Simbolos(project), _unidad, 1).leer(condicion=True).evaluar(context)


@pytest.mark.parametrize("text, value", [
    ("a > 3", False), ("a >= 3", True), ("a = 3", True), ("a <> 3", False), ("a != 4", True), ("a == 3", True),
    ("NOT a > 5", True), ("NOT NOT a > 5", False), ("a > 5 OR b < 3 AND a = 3", True),
    ("(a > 5 OR b < 3) AND a = 4", False), ("(a + 1) * 2 > 7", True), ("((a) > (2))", True), ("0.1 * 3 = 0.3", True),
    ("0.1 * 3 > 0.3", False), ("a > 5 AND 1 / 0 > 1", False), ("a = 3 or 1 / 0 > 1", True),
])
def test_conditions(text, value):
    assert condition(text, a=3, b=2) is value


def test_conditions_match_python():
    rng = random.Random(3)

    def number(d):
        return rng.choice(["x", "y", str(rng.randint(0, 3))]) if not d else f"({number(d-1)} {rng.choice('+-*')} {number(d-1)})"

    def logic(d):
        kind = rng.random()
        if not d or kind < .3:
            return f"{number(rng.randint(0, 1))} {rng.choice(['<', '>', '<=', '>=', '==', '!='])} {number(rng.randint(0, 1))}"
        if kind < .45:
            return f"not ({logic(d-1)})"
        if kind < .6:
            return f"({logic(d-1)})"
        return f"{logic(d-1)} {rng.choice(['and', 'or'])} {logic(d-1)}"
    results = []
    for _ in range(2000):
        text = logic(3)
        expected = eval(text, {"x": 1, "y": 2})  # texto generado aquí mismo
        assert condition(text, x=1, y=2) == expected, text
        results.append(expected)
    assert 500 < sum(results) < 1500


@pytest.mark.parametrize("text", ["a", "a + 1", "a > 2 + (b > 1)", "a > b > 1", "a AND b", "NOT a", "a >", "> 3", "(a > 1", "-(a > 1) = 1"])
def test_not_conditions(text):
    with pytest.raises(ErrorExpresion):
        condition(text, a=3, b=2)


def test_comparison_is_not_a_number():
    with pytest.raises(ErrorExpresion, match="comparación"):
        Lector("(2 > 1)", Simbolos(Project()), _unidad, 1).leer()


def test_random_programs_match_python(simple):
    """Programas con IF anidados: el resultado es el de su traducción a Python."""
    names = "ABC"
    for name in names:
        actualizar(simple, "variables", None, name, "Real", 0)
    actualizar(simple, "variables", None, "Reloj", "Real", 0)
    simple.arribos[0].update(ocurrencias="1")
    rng = random.Random(9)

    def build(depth, pad):
        """Devuelve (texto del modelo, líneas de Python)."""
        if not depth or rng.random() < .35:
            if rng.random() < .3:
                n = rng.randint(0, 3)
                return f"WAIT {n} min", [f"{pad}t += {n}"]
            a, b, n = rng.choice(names), rng.choice(names), rng.randint(1, 4)
            return f"{a} = {b} + {n}", [f"{pad}{a} = {b} + {n}"]
        a, b, n = rng.choice(names), rng.choice(names), rng.randint(0, 6)
        op = rng.choice("<>")
        yes, no = block(depth-1, pad+" "), block(depth-1, pad+" ")
        text, code = f"IF {a} {op} {b} + {n} - 3 THEN {yes[0]}", [f"{pad}if {a} {op} {b} + {n} - 3:", *yes[1]]
        if rng.random() < .7:
            text += rng.choice([" ", "\n", ";\n"]) + f"ELSE {no[0]}"
            code += [f"{pad}else:", *no[1]]
        return text, code

    def block(depth, pad):
        parts = [build(depth, pad) for _ in range(rng.randint(1, 3))]
        inner = rng.choice([";", "\n", " ; \n"]).join(p[0] for p in parts)
        opening, closing = rng.choice([("BEGIN ", " END"), ("{", "}"), ("begin\n", "\nend")])
        return opening + inner + closing, [line for p in parts for line in p[1]]
    for _ in range(400):
        parts = [build(3, "") for _ in range(3)]
        text = "\n".join(p[0] for p in parts)
        state = dict(A=0, B=0, C=0, t=0)
        exec("\n".join(line for p in parts for line in p[1]), {}, state)
        press(simple)["operacion"] = text + "\nReloj = CLOCK()"
        found = {k: v["final"] for k, v in simular(simple, 1000)["variables"].items()}
        assert found == dict(A=state["A"], B=state["B"], C=state["C"], Reloj=state["t"]), text


def test_example(model):
    r = simular(model, 480)
    v = r["variables"]
    assert v["Pesadas"]["final"] + v["Ligeras"]["final"] == r["salidas"]
    busy = r["utilizacion"]["Prensa"] * 480
    assert v["Pesadas"]["final"] * 5 + v["Ligeras"]["final"] * 2 == pytest.approx(busy, abs=5)
    long = simular(model, 200_000)
    share = long["variables"]["Pesadas"]["final"] / long["salidas"]
    assert share == pytest.approx(1/3, abs=.01)  # P(U(2, 5) > 4)


def test_resources_inside_blocks(simple):
    simple.recursos = {"Operario": 1}
    actualizar(simple, "variables", None, "Num", "Entera", 0)
    text = "INC Num; IF Num MOD 2 = 0 THEN BEGIN GET Operario; WAIT 2 min; FREE Operario END ELSE USE Operario FOR 1 min"
    press(simple)["operacion"] = text
    r = simular(simple, 100)
    assert r["recursos"]["Operario"]["capturas"] == 10 and r["recursos"]["Operario"]["utilizacion"] == pytest.approx(.15)
    assert r["tiempo_medio"] == pytest.approx(1.5)
    update_resource(simple, "Operario", "Tecnico", 1)
    assert press(simple)["operacion"] == text.replace("Operario", "Tecnico")
    press(simple)["operacion"] = "IF Num > 0 THEN {FREE Tecnico}ELSE{GET Tecnico; FREE Tecnico}"
    update_resource(simple, "Tecnico", "Grua", 1)
    assert "Tecnico" not in press(simple)["operacion"]
    with pytest.raises(ValueError, match="asignado"):
        update_resource(simple, "Grua", None, 0)


def test_arrival_logic(simple):
    actualizar(simple, "atributos", None, "Tipo", "Entera", 0)
    actualizar(simple, "variables", None, "Folio", "Entera", 0)
    simple.arribos[0]["logica"] = "INC Folio\nIF Folio MOD 5 = 0 THEN Tipo = 3 ELSE IF Folio > 6 THEN Tipo = 2 ELSE Tipo = 1"
    press(simple)["operacion"] = "WAIT Tipo min"
    # 1 1 1 1 3 1 2 2 2 3
    assert simular(simple, 100)["tiempo_medio"] == pytest.approx(1.7)
    simple.arribos[0]["logica"] = "IF Folio = 0 THEN WAIT 1 min"
    with pytest.raises(ValueError, match="Lógica de arribo no admitida"):
        validar(simple)


@pytest.mark.parametrize("text, message", [
    ("IF Num > 1 WAIT 2 min", "Falta THEN"), ("IF THEN WAIT 2 min", "Falta la condición"),
    ("IF Num > 1 THEN", "después de THEN"), ("IF Num > 1 THEN WAIT 1 ELSE", "después de ELSE"),
    ("IF Num > 1 THEN BEGIN WAIT 1", "Falta END"), ("IF Num > 1 THEN WAIT 1 END", "END sin su BEGIN"),
    ("ELSE WAIT 1; IF Num > 1 THEN WAIT 1", "ELSE necesita un IF"), ("IF Num THEN WAIT 1", "no es una condición"),
    ("IF Num > 1 THEN BEGIN WAIT 1 END WAIT 2", "punto y coma"), ("IF Num > 1 THEN SALTA", "Operación no admitida"),
    ("IF Num > 1 THEN " * 60 + "WAIT 1", "anidadas"), ("IF Nada > 1 THEN WAIT 1", "«Nada» no existe"),
])
def test_messages(simple, text, message):
    actualizar(simple, "variables", None, "Num", "Entera", 0)
    assert message in revisar_textos(simple, operacion=text)
    press(simple)["operacion"] = text
    with pytest.raises(ValueError, match="Operación de Pieza en Prensa|Operación no admitida"):
        validar(simple)


def test_editor(window, model):
    model.recursos = {"Operario": 1}
    text = press(model)["operacion"]
    editor = LogicEditor(window, model, text)
    assert editor.text() == text and editor.status.text() == "Sintaxis correcta."
    editor.editor.setPlainText("IF Peso > THEN WAIT 2 min")
    assert "Así no se podrá simular" in editor.status.text()
    editor.editor.clear()
    QTest.keyClicks(editor.editor, "IF Peso > 4 THEN BEGIN")
    QTest.keyClick(editor.editor, Qt.Key_Return)
    QTest.keyClicks(editor.editor, "WAIT 5 min")
    assert editor.text() == "IF Peso > 4 THEN BEGIN\n    WAIT 5 min"
    editor.editor.clear()
    editor.templates["Condición"].click()
    assert editor.editor.textCursor().selectedText() == "condición"
    editor.names.setCurrentIndex(editor.names.findText("Peso"))
    assert editor.text().startswith("IF Peso THEN BEGIN") and editor.names.currentIndex() == 0
    editor.editor.setPlainText("WAIT 1 min")
    editor.templates["Usar recurso"].click()
    assert editor.text() == "WAIT 1 min\nUSE recurso FOR 5 min"
    editor.deleteLater()
    simple_text = LogicEditor(window, model, "INC Pesadas; WAIT 2 min ;DEC Ligeras")
    assert simple_text.text() == "INC Pesadas\nWAIT 2 min\nDEC Ligeras"
    simple_text.deleteLater()
    arrival = LogicEditor(window, model, "", arrival=True)
    assert set(arrival.templates) == {"Condición", "Contar"} and arrival.names.findText("Operario") < 0
    arrival.editor.setPlainText("WAIT 5 min")
    assert "Lógica de arribo no admitida" in arrival.status.text()
    arrival.deleteLater()


def test_form_opens_editor_and_keeps_lines(window, model, tmp_path, monkeypatch):
    def fake(dialog):
        dialog.editor.setPlainText("IF Peso > 3 THEN WAIT 4 min\nELSE WAIT 1 min\n")
        return QDialog.Accepted
    monkeypatch.setattr(LogicEditor, "exec", fake)
    form = ProcessDialog(window, model, 1)
    form.findChild(QPushButton, "expandLogic").click()
    assert form.operacion.text() == "IF Peso > 3 THEN WAIT 4 min\nELSE WAIT 1 min"
    form.aplicar(False)
    assert "\n" in press(load_project(save_project(model, tmp_path/"m.pmnext")))["operacion"]
    monkeypatch.setattr(LogicEditor, "exec", lambda d: QDialog.Rejected)
    arrival = ArrivalDialog(window, model, 0)
    arrival.findChild(QPushButton, "expandLogic").click()
    assert arrival.logica.text() == "Peso = U(2, 5)"
    for dialog in (form, arrival):
        dialog.deleteLater()


def test_form_resizes_once(window, model):
    """El aviso ámbar provocaba mensajes QWindowsWindow::setGeometry en la consola."""
    form = ProcessDialog(window, model, 1)
    form.show()
    QApplication.processEvents()
    initial, heights = form.height(), []
    original = type(form).resizeEvent
    form.resizeEvent = lambda event: (heights.append(event.size().height()), original(form, event))
    form.operacion.setText("WAIT Peso * min")
    QApplication.processEvents()
    assert len(heights) == 1 and form.height() > initial
    form.operacion.setText("WAIT Peso min")
    QApplication.processEvents()
    assert len(heights) == 2 and form.height() == initial
    form.deleteLater()


def test_table_opens_editor_for_blocks(window, model, monkeypatch):
    from src.promodel_next.ui.pages.project_pages import TablePage
    page = TablePage("procesos")
    page.set_project(model)
    page.show()
    changes, opened = [], []
    page.cell_changed.connect(lambda: changes.append(1))

    def fake(dialog):
        opened.append(dialog.text())
        dialog.editor.setPlainText("IF Peso > 3 THEN WAIT 4 min\nELSE WAIT 1 min")
        return QDialog.Accepted
    monkeypatch.setattr(LogicEditor, "exec", fake)
    original = press(model)["operacion"]
    column = page.fields.index("operacion")
    page.table.setCurrentCell(1, column)
    QTest.keyClick(page.table, Qt.Key_F2)
    QApplication.processEvents()
    assert opened == [original] and changes == [1]
    assert press(model)["operacion"] == page.table.item(1, column).text() == "IF Peso > 3 THEN WAIT 4 min\nELSE WAIT 1 min"
    page.start_edit(page.table.model().index(0, column))  # una sola línea: se edita en la celda
    assert len(opened) == 1 and page.table.state() == page.table.State.EditingState
    page.close()
    page.deleteLater()


def test_form_shows_start_of_block(window, model):
    form = ProcessDialog(window, model, 1)
    form.show()
    QTest.qWait(20)
    assert form.operacion.cursorPosition() == 0 and not form.operacion.hasSelectedText()
    form.deleteLater()

"""Exportar a .mod y volver a importarlo. Los archivos se crean aquí: no hacen falta muestras de ProModel."""
import math
from pathlib import Path

import pytest

from src.promodel_next.io import formato_mod as mod
from src.promodel_next.io.exportar_mod import Exportador, exportar
from src.promodel_next.io.importers.promodel import ImportErrorProModel, importar_promodel
from src.promodel_next.io.importers.revision import revisar
from src.promodel_next.io.project_file import load_project
from src.promodel_next.models.simbolos import textos
from src.promodel_next.motor.simulador import simular
from test_motor_grupos import modelo

EJEMPLOS = Path(__file__).resolve().parents[1]/"src"/"promodel_next"/"ayuda"/"ejemplos"
# PrimerModelo no está terminado. Los demás cambian algo que ProModel no tiene igual.
DISTINTOS = {"PrimerModelo", "HoraPico", "TurnosYFallas", "CamionDeReparto"}
IGUALES = sorted(r for r in EJEMPLOS.glob("*.pmnext") if r.stem not in DISTINTOS)


def vuelta(p, carpeta, corrida=None):
    """El modelo después de escribirlo y leerlo, y los avisos de cada paso."""
    datos, avisos = exportar(p, corrida)
    ruta = carpeta/"Modelo.mod"
    ruta.write_bytes(datos)
    r = revisar(importar_promodel(ruta))
    assert r.lista, r.problema
    r.proyecto.precision_reloj = p.precision_reloj
    return r.proyecto, avisos, r.avisos


@pytest.mark.parametrize("ruta", IGUALES, ids=lambda r: r.stem)
def test_examples_give_the_same_results(ruta, tmp_path):
    p = load_project(ruta)
    q, _, _ = vuelta(p, tmp_path)
    a, b = simular(p, 1500, 5), simular(q, 1500, 5)
    assert (a["generadas"], a["salidas"]) == (b["generadas"], b["salidas"]) and a["salidas"]
    assert a["tiempo_medio"] == pytest.approx(b["tiempo_medio"], abs=1e-5)


def test_what_is_read_is_written_the_same():
    datos, _ = exportar(load_project(EJEMPLOS/"Montacargas.pmnext"))
    leido, fin = mod.leer(datos)
    s = mod.Escritor()
    mod.modelo(s, leido)
    assert bytes(s.salida) == datos[:fin]


def test_the_seal_of_promodel_is_not_imitated():
    datos, _ = exportar(load_project(EJEMPLOS/"PrensaFIFO.pmnext"))
    assert datos[4:20] == bytes(16)


@pytest.mark.parametrize("corte", [3, 40, 300, 700])
def test_a_cut_file_is_rejected(tmp_path, corte):
    datos, _ = exportar(load_project(EJEMPLOS/"PrensaFIFO.pmnext"))
    (tmp_path/"m.mod").write_bytes(datos[:corte])
    with pytest.raises(ImportErrorProModel):
        importar_promodel(tmp_path/"m.mod")


def test_run_settings_travel(tmp_path):
    p = load_project(EJEMPLOS/"PrensaFIFO.pmnext")
    datos, _ = exportar(p, (600, 120, 5))
    leido, _ = mod.leer(datos)
    assert (leido["duracion"], leido["calentamiento"], leido["replicas"]) == ("480 min", "120 min", "5")
    _, _, avisos = vuelta(p, tmp_path, (600, 120, 5))
    assert any("calentamiento" in a for a in avisos)


@pytest.fixture
def base():
    def crear(op="WAIT 1 min", **catalogos):
        p = modelo([("Pieza", "A", 1, 1, "1")], [("Pieza", "A", "", "", "EXIT")], {"A": 5}, {"Op": 2})
        p.procesos[0]["operacion"] = op
        for clave, valor in catalogos.items():
            setattr(p, clave, valor)
        return p
    return crear


@pytest.mark.parametrize("op, esperado", [
    ("WAIT U(2, 6) min", ["WAIT U(4, 2) min"]), ("WAIT TRI(1, 2, 3) h", ["WAIT T(1, 2, 3) hr"]), ("USE Op FOR 30 seg", ["USE Op FOR 30 sec"]),
    ("WAIT 2 d; GET 2 Op\nFREE 2 Op", ["WAIT 2 day", "GET 2 Op", "FREE 2 Op"]), ("WAIT GAMMA(2, 3)", ["WAIT G(2, 3)"]),
    ("IF CLOCK(h) > 2 THEN WAIT 5 MOD 3", ["IF CLOCK(hr) > 2 THEN WAIT 5 @ 3"]),
    ("WAIT UNTIL CONTENTS(A) > 3", ["WHILE NOT (CONTENTS(A) > 3) DO WAIT 0.1 min"]),
    ("IF 1 = 1 THEN BEGIN WAIT 5 min END ELSE WAIT 2 s", ["IF 1 = 1 THEN BEGIN WAIT 5 min END", "ELSE WAIT 2 sec"]),
])
def test_logic_in_promodel_words(base, op, esperado):
    assert Exportador(base()).instrucciones(op) == esperado


def test_lognormal_keeps_its_mean(base):
    texto = Exportador(base()).logica("LOGN(4, 0.5)")
    media, desviacion = map(float, texto[2:-1].split(","))
    assert texto.startswith("L(") and media == pytest.approx(4*math.exp(.125), abs=1e-5) and desviacion == pytest.approx(media*math.sqrt(math.exp(.25)-1), abs=1e-5)


def test_names_that_promodel_rejects(tmp_path):
    p = modelo([("Pieza buena", "Almacén 1", 1, 3, "5 min")], [("Pieza buena", "Almacén 1", "", "", "Group"), ("Pieza buena", "Group", "", "", "EXIT")],
               {"Almacén 1": "INF", "Group": 1}, variables={"Año": ("Entera", 0)})
    p.procesos[1]["operacion"] = 'Año = CONTENTS("Almacén 1") + 1; WAIT 3 min'
    q, avisos, _ = vuelta(p, tmp_path)
    assert [l["nombre"] for l in q.locaciones] == ["Almacen_1", "Group_2"] and list(q.variables) == ["Ano"]
    assert q.procesos[1]["operacion"] == "Ano = CONTENTS(Almacen_1) + 1\nWAIT 3 min"
    assert any("espacios ni acentos" in a and "Almacen_1" in a for a in avisos)
    assert simular(p, 60)["salidas"] == simular(q, 60)["salidas"] == 3


def test_catalogs_survive(base, tmp_path):
    p = base("Total = Precio(Tabla[2, 1]) + Fijo; WAIT Demora() min; Usar(2)",
             variables={"Total": dict(tipo="Real", inicial=1.5)}, atributos={"Peso": dict(tipo="Real", inicial=3)},
             arreglos={"Tabla": dict(tipo="Real", dimensiones=[2, 2], inicial=[1, 2, 3, 4])}, macros={"Fijo": "10"},
             subrutinas={"Precio": dict(parametros=[["Clase", "Real"]], texto="IF Clase = 3 THEN RETURN Fijo * 4\nRETURN Fijo * Clase"),
                         "Usar": dict(parametros=[["Lapso", "Entera"]], texto="USE Op FOR Lapso min")},
             distribuciones={"Demora": dict(tipo="Continua", acumulada=False, puntos=[[0, 1], [60, 2], [40, 5]])})
    q, _, _ = vuelta(p, tmp_path)
    assert q.arreglos == p.arreglos and q.distribuciones == p.distribuciones and q.macros == p.macros and q.variables == p.variables
    assert "Peso = 3" in q.arribos[0]["logica"]  # En ProModel, un atributo siempre empieza en cero.
    assert "RETURN 10 * Clase" in q.subrutinas["Precio"]["texto"]  # ProModel no acepta una macro después de RETURN.
    a, b = simular(p, 200, 3), simular(q, 200, 3)
    assert a["variables"]["Total"] == b["variables"]["Total"] and a["tiempo_medio"] == b["tiempo_medio"]


def test_belts_sizes_and_costs_survive(tmp_path):
    p = load_project(EJEMPLOS/"Embotelladora.pmnext")
    p.medidas[p.entidades[0]["id"]] = [2, 1.5]
    p.costos_recursos["Inspector"] = dict(hora=80, uso=2.5)
    p.locaciones[1]["costos"], p.entidades[0]["costos"] = "12.5", "3"
    q, _, _ = vuelta(p, tmp_path)
    assert list(q.transportadores.values()) == list(p.transportadores.values())
    assert list(q.medidas.values()) == [[2, 1.5]] and q.costos_recursos == p.costos_recursos
    assert q.locaciones[1]["costos"] == "12.5" and q.entidades[0]["costos"] == "3"


def test_downtimes_by_clock_and_by_use(base, tmp_path):
    p = base()
    p.disponibilidad["locaciones"][p.locaciones[0]["id"]] = dict(turno="", fallas=[
        dict(nombre="Uso", base="uso", cada="50 min", dura="3 min"), dict(nombre="Reloj", base="reloj", cada="100 min", dura="4 min"),
        dict(nombre="Fijo", base="reloj", cada="200 min", dura="1 h", desde="inicio")])
    datos, _ = exportar(p)
    lugar = mod.leer(datos)[0]["locaciones"][0]
    assert [(f["cada"], f["primera"]) for f in lugar["paros_reloj"]] == [("100+4 min", "100 min"), ("200 min", "200 min")]
    assert [(f["cada"], f["logica"]) for f in lugar["paros_uso"]] == [("50 min", ["WAIT 3 min"])]
    q, _, _ = vuelta(p, tmp_path)
    fallas = next(iter(q.disponibilidad["locaciones"].values()))["fallas"]
    assert sorted((f["base"], f["cada"]) for f in fallas) == [("reloj", "100 min"), ("reloj", "200 min"), ("uso", "50 min")]
    assert simular(q, 1000)["paros"] == simular(p, 1000)["paros"]


def test_what_promodel_does_not_have_is_told(base):
    p = load_project(EJEMPLOS/"TurnosYFallas.pmnext")
    assert any("turnos no se exportan" in a for a in exportar(p)[1])
    assert any("pierde las llegadas" in a for a in exportar(base())[1])
    assert any("MIN" in a for a in exportar(base("WAIT MIN(3, 4) min"))[1])
    p = modelo([("P1", "A", 1, 1, "1")], [("P1", "A", "", "", "EXIT")], {"A": "INF"}, atributos={f"a{i}": ("Real", 0) for i in range(6)})
    assert any("estudiantes" in a and "5 atributos" in a for a in exportar(p)[1])


def test_unfinished_model_is_not_exported():
    with pytest.raises(ValueError):
        exportar(load_project(EJEMPLOS/"PrimerModelo.pmnext"))


def test_last_split_is_the_quantity_of_the_route(base, tmp_path):
    p = base("WAIT 2 min; SPLIT 3")
    datos, _ = exportar(p)
    fila = mod.leer(datos)[0]["procesos"][0]
    assert fila["logica"] == ["WAIT 2 min"] and fila["rutas"][0]["cantidad"] == "3"
    q, _, _ = vuelta(p, tmp_path)
    assert simular(q, 100)["salidas"] == simular(p, 100)["salidas"] == 3


def test_menu_writes_the_file_and_tells_the_changes(tmp_path, monkeypatch):
    from PySide6.QtWidgets import QApplication, QFileDialog, QMessageBox
    from src.promodel_next.ui.main_window import MainWindow
    QApplication.instance() or QApplication([])
    w = MainWindow()
    try:
        assert not w.export_action.isEnabled()
        w.set_project(load_project(EJEMPLOS/"PrensaFIFO.pmnext"))
        assert w.export_action.isEnabled()
        dichos = []
        monkeypatch.setattr(QFileDialog, "getSaveFileName", lambda *a, **k: (str(tmp_path/"Salida"), ""))
        monkeypatch.setattr(QMessageBox, "exec", lambda box: dichos.append(box.text()+box.informativeText()))
        w.export_action.trigger()
        assert (tmp_path/"Salida.mod").exists() and "no deja editarlo" in dichos[0]
        w.project.importacion_parcial = True
        w.update_window_state()
        assert not w.export_action.isEnabled()
    finally:
        w.dirty = False
        w.close()
        w.deleteLater()


def test_every_text_of_the_model_is_translated(base):
    """Ningún lugar con lógica conserva la escritura de esta app."""
    p = base("WAIT TRI(1, 2, 3) h", subrutinas={"Uno": dict(parametros=[], texto="WAIT TRI(1, 2, 3) h")}, macros={"Otra": "WAIT TRI(1, 2, 3) h"})
    p.arribos[0]["frecuencia"] = "TRI(1, 2, 3) h"
    p.procesos[0]["movimiento"] = "MOVE FOR TRI(1, 2, 3) h"
    datos, _ = exportar(p)
    assert b"TRI" not in datos and datos.count(b"T(1, 2, 3) hr") == 5 and sum(1 for _ in textos(p))

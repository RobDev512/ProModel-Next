"""Precisión del reloj, como en ProModel: motor, archivo, importación y ventana."""
import math

import pytest

from src.promodel_next.io.importers.mod_parser import clock_precision
from src.promodel_next.io.importers.binary_reader import Reader
from src.promodel_next.io.importers.revision import revisar
from src.promodel_next.models.project import Project
from src.promodel_next.models.reloj import OPCIONES, minutos, nombre
from src.promodel_next.motor.simulador import simular
from test_importacion import importado, muestra
from test_manual import first_model
from test_motor03 import window


def test_values():
    assert minutos("") == 0 and minutos("0.001 día") == pytest.approx(1.44) and minutos("0.001 hora") == pytest.approx(.06)
    assert all(minutos(o) >= 0 for o in OPCIONES) and nombre("") == "Exacto" and "1.44 min" in nombre("0.001 día")
    for malo in ("0.5 día", "día", "0.001", None, 3):
        with pytest.raises(ValueError):
            minutos(malo)


def test_every_event_falls_on_the_grid():
    p = first_model("1")
    p.precision_reloj = "0.001 día"
    instantes = []
    x = simular(p, 5000, 42, registrar=lambda t, *_: instantes.append(t))
    assert x["salidas"] > 100 and len(set(instantes)) > 100
    assert all(abs(t/1.44-round(t/1.44)) < 1e-9 for t in instantes)


@pytest.mark.parametrize("media", [2, 5])
def test_rounding_changes_the_mean_as_expected(media):
    """Una exponencial redondeada al paso q tiene media q / (2 senh(q / 2m))."""
    p = first_model("1")
    p.arribos[0]["frecuencia"] = f"E({media}) min"
    p.precision_reloj = "0.001 día"
    x = simular(p, 200_000, 7, series=False)
    esperada = 1.44/(2*math.sinh(1.44/2/media))
    assert 200_000/x["generadas"] == pytest.approx(esperada, rel=.01)


def test_exact_clock_changes_nothing_and_fine_clock_barely():
    a, b = first_model("1"), first_model("1")
    b.precision_reloj = "0.001 minuto"
    x, y = simular(a, 480, 42), simular(b, 480, 42)
    assert (x["generadas"], x["salidas"]) == (98, 94) == (y["generadas"], y["salidas"])
    assert y["tiempo_medio"] == pytest.approx(x["tiempo_medio"], abs=.02) and y["tiempo_medio"] != x["tiempo_medio"]


def test_arrivals_faster_than_the_clock_are_rejected():
    p = first_model("1")
    p.arribos[0]["frecuencia"] = "0.5 min"
    p.precision_reloj = "0.001 día"
    with pytest.raises(ValueError, match="reloj más preciso"):
        simular(p, 480, 42)


def test_schema():
    p = first_model("1")
    p.precision_reloj = "0.001 día"
    data = p.to_dict()
    assert Project.from_dict(data) == p
    data["version_esquema"] = 17
    with pytest.raises(ValueError, match="reloj"):
        Project.from_dict(data)
    del data["proyecto"]["precision_reloj"]
    assert Project.from_dict(data).precision_reloj == ""


def test_reads_only_the_known_pattern():
    def leer(a, b, unidad):
        return clock_precision(Reader(b"".join(n.to_bytes(2, "little") for n in (0, a, b, unidad, 0))))
    assert [leer(2, 4, n) for n in range(6)] == ["", "0.001 segundo", "0.001 minuto", "0.001 hora", "0.001 día", ""]
    assert leer(3, 4, 2) == "" and clock_precision(Reader(b"")) == ""


def test_review_tells_the_clock():
    r = revisar(importado(precision_reloj="0.001 día"))
    assert any("0.001 día" in c for c in r.cambios) and any("1.44" in a for a in r.avisos)
    r = revisar(importado(precision_reloj="0.001 minuto"))
    assert not any("reloj" in a for a in r.avisos)
    assert any("No se reconoció" in a for a in revisar(importado()).avisos)


def test_all_against_promodel():
    """Promedios de tres réplicas en ProModel 2016, leídos de sus tablas con el mismo archivo."""
    assert muestra("Actividad0").precision_reloj == "0.001 minuto"
    p = revisar(muestra("Actividad3")).proyecto
    assert p.precision_reloj == "0.001 día"
    filas = [simular(p, 2160*60, s, series=False) for s in (42, 43, 44)]
    media = lambda f: sum(map(f, filas))/3
    assert media(lambda x: x["generadas"]) == pytest.approx(66564, rel=.01)
    assert media(lambda x: x["salidas"]) == pytest.approx(31755.67, rel=.005)
    assert media(lambda x: x["tiempo_medio"])/1440 == pytest.approx(23.60, rel=.02)
    for lugar, uso in dict(Lavado=85.30, AlmacenPintura=93.58, Pintura=99.99, AlmacenHorno=99.46, Horno=99.99).items():
        assert media(lambda x: x["utilizacion"][lugar])*100 == pytest.approx(uso, abs=.5), lugar
    assert media(lambda x: x["utilizacion"]["Inspección"])*100 == pytest.approx(73.47, abs=1)


def test_window(window):
    window.set_project(first_model("1"))
    s = window.simulation
    window.dirty = False
    assert s.clock.currentText() == "Exacto"
    window.run_action.trigger()
    antes = window.results.summary.text()
    s.clock.setCurrentIndex(s.clock.findData("0.001 día"))
    assert window.project.precision_reloj == "0.001 día" and window.dirty
    assert "El modelo cambió" in window.results.caption.text() and not window.results.summary.text()
    window.run_action.trigger()
    assert window.results.summary.text() != antes and "Reloj 0.001 día" in window.results.caption.text()
    window.workspace_page.undo()
    assert window.project.precision_reloj == "" and s.clock.currentText() == "Exacto"
    p = first_model("1")
    p.precision_reloj = "0.01 hora"
    window.set_project(p)
    assert s.clock.currentData() == "0.01 hora" and not window.dirty
    window.dirty = False

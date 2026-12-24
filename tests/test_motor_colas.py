from pathlib import Path
from copy import deepcopy

import pytest

from src.promodel_next.io.project_file import load_project
from src.promodel_next.motor.simulador import simular, LimiteEventos


@pytest.fixture
def modelo():
    p = load_project(Path(__file__).resolve().parents[1] / "src/promodel_next/ayuda/ejemplos/PrensaFIFO.pmnext")
    p.arribos[0].update(frecuencia="2min", ocurrencias="3")
    p.procesos[1]["operacion"] = "wait 4min"
    return p


def test_cola_y_promedios(modelo):
    original = deepcopy(modelo)
    r = simular(modelo, 12)
    assert r["generadas"] == r["salidas"] == 3
    assert r["tiempo_medio"] == 6
    assert r["ocupacion_media"] == {"Fila": 0.5, "Prensa": 1}
    assert r["utilizacion"] == {"Prensa": 1}
    assert modelo == original


def test_bloqueo_y_lote(modelo):
    modelo.locaciones[0]["capacidad"] = "1"
    modelo.arribos[0].update(cantidad="4", ocurrencias="1")
    r = simular(modelo, 3)
    assert r["externas"] == 2
    assert r["ocupacion_final"] == {"Fila": 1, "Prensa": 1}
    assert r["tiempo_medio"] is None
    assert simular(modelo, 16)["salidas"] == 4


def test_calentamiento(modelo):
    r = simular(modelo, 12, calentamiento=6)
    assert r["salidas_medidas"] == 2 and r["tiempo_medio"] == 7
    assert r["ocupacion_media"]["Fila"] == pytest.approx(2/6)


def test_conversion_y_empate(modelo):
    modelo.procesos[1]["operacion"] = "WAIT 120 seg"
    modelo.arribos[0]["frecuencia"] = "0.05h"
    assert simular(modelo, 8)["salidas"] == 3


def test_paralelo(modelo):
    modelo.locaciones[1]["capacidad"] = "2"
    assert simular(modelo, 8)["tiempo_medio"] == 4


def test_semillas(modelo):
    modelo.arribos[0].update(frecuencia="e(5)min", ocurrencias="INF")
    modelo.procesos[1]["operacion"] = "wait e(4)min"
    a = simular(modelo, 480)
    assert a == simular(modelo, 480)
    assert a != simular(modelo, 480, 43)
    assert a["generadas"] == a["salidas"] + sum(a["ocupacion_final"].values())


@pytest.mark.parametrize("campo,valor", [("destino", "Fila"), ("regla", "ALT"),
                                         ("operacion", "wait -3"), ("movimiento", "MOVE")])
def test_rutas_no_admitidas(modelo, campo, valor):
    modelo.procesos[1][campo] = valor
    with pytest.raises(ValueError):
        simular(modelo, 10)


def test_sin_ruta(modelo):
    modelo.procesos.clear()
    with pytest.raises(ValueError):
        simular(modelo, 10)


def test_limite(modelo):
    modelo.arribos[0]["cantidad"] = "9999999"
    with pytest.raises(LimiteEventos):
        simular(modelo, 10)

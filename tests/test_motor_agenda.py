import random

import pytest

from src.promodel_next.motor import LimiteEventos, Motor


def test_orden_sin_comparar_datos():
    m = Motor(1)
    a = m.programar(3, "a", {})
    b = m.programar(3, "b", object())
    c = m.programar(3, "c", prioridad=-1)
    d = m.programar(0, "d")
    assert m.siguiente is d
    assert [m.paso() for _ in range(5)] == [d, c, a, b, None]
    assert m.reloj == 3 and m.siguiente is None


def test_pausa_y_eventos_generados():
    m = Motor(1)
    m.programar(8, "fin")
    m.programar(2, "inicio")
    traza = []

    def atender(e):
        traza.append((e.tipo, m.reloj))
        if e.tipo == "inicio":
            m.en(3, "paso")
        if e.tipo == "paso":
            m.en(0, "otro")

    assert m.ejecutar(5, atender, limite=3) == 3
    assert traza == [("inicio", 2), ("paso", 5), ("otro", 5)]
    assert m.siguiente.instante == 8
    assert m.ejecutar(7, atender) == 0 and m.reloj == 7
    assert m.ejecutar(10, atender) == 1 and m.reloj == 10
    assert traza[-1] == ("fin", 8)


@pytest.mark.parametrize("valor", [-1, float("inf"), float("-inf"), float("nan"), True, "5", None])
def test_tiempos_invalidos(valor):
    m = Motor(0)
    for f in (lambda: m.programar(valor, "a"), lambda: m.en(valor, "a"),
              lambda: m.ejecutar(valor, print)):
        with pytest.raises((ValueError, TypeError)):
            f()
    assert m.reloj == m.pendientes == 0


def test_reloj_monotono():
    m = Motor(0)
    m.ejecutar(5, print)
    with pytest.raises(ValueError):
        m.programar(4, "a")
    with pytest.raises(ValueError):
        m.ejecutar(3, print)
    with pytest.raises(ValueError):
        m.en(-1, "b")
    assert m.reloj == 5


def test_ciclo_en_tiempo_cero():
    m = Motor(0)
    m.en(0, "a")
    with pytest.raises(LimiteEventos):
        m.ejecutar(9, lambda e: m.en(0, "a"), limite=10)
    assert m.reloj == 0 and m.pendientes == 1 and m.paso().orden == 10


def test_aislamiento():
    estado = random.getstate()
    a, b = Motor(42), Motor(42)
    for _ in range(50):
        a.flujo("servicio").random()
        assert a.flujo("arribo").random() == b.flujo("arribo").random()
    assert Motor(1).flujo("a").random() != Motor(2).flujo("a").random()
    assert random.getstate() == estado


def test_reentrada_y_recuperacion():
    m = Motor(0)
    m.en(2, "a")
    m.en(3, "b")
    with pytest.raises(RuntimeError):
        m.ejecutar(9, lambda e: m.paso())
    assert m.reloj == 2 and m.paso().tipo == "b"


def test_argumentos():
    with pytest.raises(TypeError):
        Motor(True)
    m = Motor(0)
    with pytest.raises(ValueError):
        m.programar(0, " ")
    with pytest.raises(TypeError):
        m.en(0, "x", prioridad=0.5)
    with pytest.raises(ValueError):
        m.ejecutar(1, print, limite=0)
    assert m.pendientes == 0

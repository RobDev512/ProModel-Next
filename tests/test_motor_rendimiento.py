"""Las mejoras de velocidad no cambian ningún resultado."""
import random

import pytest

from src.promodel_next.motor.agenda import Motor
from src.promodel_next.motor.interbloqueos import Vigilante
from src.promodel_next.ui.pages.movements import Movements


def test_agenda_keeps_the_order():
    motor, rng, esperado = Motor(1), random.Random(3), []
    for i in range(500):
        t, prioridad = float(rng.randrange(20)), rng.randrange(3)
        motor.programar(t, "x", i, prioridad=prioridad)
        esperado.append((t, prioridad, i))
    assert motor.siguiente.datos == min(esperado)[2] and motor.pendientes == 500
    salen = []
    motor.ejecutar(100, lambda e: salen.append((e.instante, e.prioridad, e.datos)))
    assert salen == sorted(esperado)


@pytest.mark.parametrize("malo", [True, "3", float("nan"), float("inf"), -1.0, None])
def test_agenda_still_rejects_bad_times(malo):
    with pytest.raises((TypeError, ValueError)):
        Motor(1).programar(malo, "x")


def test_quick_check_agrees_with_the_full_analysis():
    """Cuando el descarte rápido dice que una pieza avanzará, el análisis completo opina igual."""
    rng, rapidos, detenidos = random.Random(11), 0, 0
    for _ in range(3000):
        lugares = [f"L{i}" for i in range(rng.randint(2, 6))]
        capacidad = {l: rng.randint(1, 3) for l in lugares}
        ocupadas, v = dict.fromkeys(lugares, 0), None
        v = Vigilante(capacidad, ocupadas, dict.fromkeys(lugares, 0), {l: {} for l in lugares}, {}, {})
        uid = 0
        for l in lugares:
            for _ in range(rng.randint(0, capacidad[l])):
                ocupadas[l] += 1
                if rng.random() < .85:
                    v.bloquear(uid, l, "Pieza", 0., destinos=rng.sample(lugares, rng.randint(1, min(2, len(lugares)))))
                uid += 1
        for u in v.bloqueadas:
            fija = u in v.detenidas_desde([u], {})
            if v.escapa(u):
                rapidos += 1
                assert not fija
            detenidos += fija
    assert rapidos > 500 and detenidos > 500


def test_movements_can_be_read_while_they_are_written():
    m, rng, copia = Movements(), random.Random(5), []
    for i in range(6000):
        dato = (float(i), i, f"L{i % 7}", f"L{(i+1) % 7}", "Pieza")
        m.append(dato, end=i % 5-1.0)
        copia.append((dato, i % 5-1.0))
        if rng.random() < .02:
            j = rng.randrange(len(m))
            assert (m[j], m.record(j)[2]) == copia[j]
    assert len(m) == 6000 and m[-1] == copia[-1][0] and all(m[j] == copia[j][0] for j in range(0, 6000, 37))
    m.close()

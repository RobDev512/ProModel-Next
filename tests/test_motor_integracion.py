"""v1.0.0-alpha.3: redes, recursos móviles, turnos, fallas y lógica en un mismo modelo."""
import math
from copy import deepcopy
from pathlib import Path
from random import Random

import pytest

from src.promodel_next.io.project_file import load_project
from src.promodel_next.models import turnos as T
from src.promodel_next.models.project import Project
from src.promodel_next.motor.simulador import simular

EXAMPLES = Path(__file__).resolve().parents[1]/"src/promodel_next/ayuda/ejemplos"
OPERACIONES = ("IF Peso > 4 THEN USE Operario FOR 6 min ELSE WAIT 3 min; INC Hechas", "WAIT U(2,6) min",
               "USE Operario FOR Peso min", "GET Operario; WAIT 2 min; FREE Operario; INC Hechas")


def mezcla(base, azar):
    """Montacargas con turno, fallas, operarios, atributos y condiciones al azar."""
    p = deepcopy(base)
    p.recursos.update(Montacargas=azar.randint(1, 3), Operario=azar.randint(1, 2))
    p.moviles["Montacargas"]["regresa"] = azar.random() < .5
    p.variables["Hechas"] = {"tipo": "Entera", "inicial": 0}
    p.atributos["Peso"] = {"tipo": "Real", "inicial": 0}
    p.arribos[0].update(logica="Peso = U(1, 6)", frecuencia=f"e({azar.choice([4, 6, 9])}) min")
    for fila in p.procesos:
        if fila["locacion"] in ("Corte", "Ensamble"):
            fila["operacion"] = azar.choice(OPERACIONES)
    inicio, largo = azar.randrange(0, 1440, 30), azar.randrange(300, 1200, 30)
    a = azar.randrange(30, largo-60, 15)
    p.turnos["Uno"] = dict(dias=sorted(azar.sample(range(7), azar.randint(3, 7))), inicio=inicio, fin=(inicio+largo) % 1440,
                           descansos=[[(inicio+a) % 1440, (inicio+a+30) % 1440]])
    p.disponibilidad["inicio"] = [azar.randrange(7), azar.randrange(0, 1440, 15)]
    for clase, claves in (("locaciones", [l["id"] for l in p.locaciones]), ("recursos", list(p.recursos))):
        for clave in claves:
            fallas = [dict(nombre=f"Falla {i}", base="uso" if clase == "locaciones" and azar.random() < .5 else "reloj",
                           cada=f"e({azar.choice([40, 150, 600])}) min", dura="U(5, 20) min") for i in range(azar.randint(0, 2))]
            T.guardar_ficha(p, clase, clave, dict(turno="Uno" if azar.random() < .5 else "", fallas=fallas))
    return Project.from_dict(p.to_dict())


def test_everything_together_keeps_the_books():
    base, azar, movidas = load_project(EXAMPLES/"Montacargas.pmnext"), Random(3), 0
    for caso in range(30):
        p = mezcla(base, azar)
        minutos = azar.choice([480, 3000])
        r = simular(p, minutos, caso, azar.choice([0, minutos/4]))
        movidas += r["salidas"]
        assert r["generadas"] == r["salidas"]+r["externas"]+r["en_transito"]+sum(r["ocupacion_final"].values()), caso
        for l in p.locaciones:
            limite = math.inf if l["capacidad"] == "INF" else int(l["capacidad"])
            assert 0 <= r["ocupacion_final"][l["nombre"]] <= limite, caso
        for g in r["recursos"].values():
            assert 0 <= g["ocupadas"] <= g["unidades"] and 0 <= g["utilizacion"] <= 1+1e-9, caso
        for f in r["paros"]:
            assert f["disponible"]+f["turno"]+f["falla"] == pytest.approx(1), caso
        for m in r["moviles"].values():
            assert 0 <= m["cargado"]+m["vacio"]+m["regreso"] <= 1+1e-9, caso
    assert movidas > 500


@pytest.mark.parametrize("nombre,generadas,salidas,media", [
    ("ZonaProduccion", 98, 94, 13.03), ("PiezasConPeso", 98, 97, 4.22), ("ClasificacionPorPeso", 98, 97, 4.81),
    ("RedDeCaminos", 80, 68, 39.62), ("Montacargas", 80, 68, 32.95), ("TurnosYFallas", 80, 70, 28.35)])
def test_reference_results(nombre, generadas, salidas, media):
    r = simular(load_project(EXAMPLES/f"{nombre}.pmnext"), 480)
    assert (r["generadas"], r["salidas"], round(r["tiempo_medio"], 2)) == (generadas, salidas, media)

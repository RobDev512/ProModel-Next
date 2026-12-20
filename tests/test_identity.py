from copy import deepcopy
import json

import pytest

from src.promodel_next.models.project import Project, CAMPOS_TABLAS
from src.promodel_next.models.builder import editar, eliminar
from src.promodel_next.io.project_file import save_project, load_project


def anterior():
    data = Project().to_dict()
    data["version_esquema"] = 2
    model = data["proyecto"]
    model.pop("marcadores")
    model.pop("figuras")
    for tabla, campos in CAMPOS_TABLAS.items():
        model[tabla].append(dict.fromkeys(campos, ""))
    model["locaciones"][0].update(nombre="Horno", capacidad="15")
    model["entidades"][0]["nombre"] = "Pieza"
    model["arribos"][0].update(entidad="Pieza", locacion="Horno")
    model["procesos"][0].update(entidad="Pieza", locacion="Horno", destino="EXIT")
    model["posiciones_graficas"] = {
        "location:0": [22, 35], "arrival:0": [-200, 15], "exit:0": [400, 15]
    }
    return data


def test_migrar_sin_sobrescribir(tmp_path):
    original = tmp_path / "anterior.pmnext"
    original.write_text(json.dumps(anterior()), encoding="utf-8")
    contenido = original.read_bytes()
    p = load_project(original)
    assert original.read_bytes() == contenido
    assert len({getattr(p, key)[0]["id"] for key in CAMPOS_TABLAS}) == 4
    assert p.posiciones_graficas[p.clave_grafica("location", 0)] == [22, 35]
    assert p.posiciones_graficas[p.clave_grafica("arrival", 0)] == [-200, 15]
    assert p.posiciones_graficas["exit:0"] == [400, 15]
    nueva = tmp_path / "nuevo.pmnext"
    save_project(p, nueva)
    assert load_project(nueva) == p


def test_reordenar_y_renombrar():
    data = anterior()
    copia = deepcopy(data)
    p = Project.from_dict(data)
    assert data == copia
    key = p.clave_grafica("location", 0)
    editar(p, "locaciones", None, "Fila")
    p.locaciones.reverse()
    editar(p, "locaciones", 1, "Horno_Principal", "15")
    assert p.clave_grafica("location", 1) == key
    assert p.arribos[0]["locacion"] == p.procesos[0]["locacion"] == "Horno_Principal"
    eliminar(p, "locaciones", 0)
    assert p.clave_grafica("location", 0) == key
    assert p.posiciones_graficas[key] == [22, 35]


def test_recrear_nombre():
    p = Project()
    editar(p, "locaciones", None, "Prensa")
    key = p.clave_grafica("location", 0)
    p.posiciones_graficas[key] = [22, 35]
    eliminar(p, "locaciones", 0)
    editar(p, "locaciones", None, "Prensa")
    assert not p.posiciones_graficas
    assert p.clave_grafica("location", 0) != key


@pytest.mark.parametrize("valor", ["", "abc", 5, None, "z"*32])
def test_id_invalido(valor):
    data = Project.from_dict(anterior()).to_dict()
    data["proyecto"]["locaciones"][0]["id"] = valor
    with pytest.raises(ValueError):
        Project.from_dict(data)


def test_duplicado():
    data = Project.from_dict(anterior()).to_dict()
    model = data["proyecto"]
    model["entidades"][0]["id"] = model["procesos"][0]["id"]
    with pytest.raises(ValueError, match="duplicado"):
        Project.from_dict(data)


def test_faltante():
    data = Project.from_dict(anterior()).to_dict()
    del data["proyecto"]["entidades"][0]["id"]
    with pytest.raises(ValueError):
        Project.from_dict(data)


def test_indice_huerfano():
    data = anterior()
    data["proyecto"]["posiciones_graficas"]["location:7"] = [1, 1]
    with pytest.raises(ValueError):
        Project.from_dict(data)


def test_no_editar_identidad():
    p = Project.from_dict(anterior())
    with pytest.raises(ValueError):
        editar(p, "entidades", 0, "Caja", id="a"*32)

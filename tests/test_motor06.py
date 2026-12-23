from PySide6.QtCore import QPointF
from src.promodel_next.ui.pages.playback import slots_for
from src.promodel_next.ui.pages.speed import PRESETS, STEPS
from test_motor03 import window


def test_selector(window):
    speed = window.results.replay.speed
    for i in (6, 0, 5):
        speed.group.button(i).click()
        assert speed.currentData() == PRESETS[i]
        assert speed.text() == speed.panel.value.text() == f"{PRESETS[i]:g}×"
        assert speed.slider.progress == STEPS.index(PRESETS[i])/(len(STEPS)-1)


def test_margenes():
    spec = {"items":[["Punto de entidad",0,0,""],["Punto de entidad",10000,10000,""]]}
    assert slots_for(spec,(244,94), True) == [QPointF(14,14),QPointF(230,80)]
    assert spec["items"][0][1] == 0
    assert all(p.x()+12 < 150 for p in slots_for({},(244,94),True))


def test_trayecto(window):
    p = window.project
    loc = p.locaciones[0]["id"]
    p.figuras[loc] = "forklift"
    p.figuras[p.entidades[0]["id"]] = "drum"
    p.graficos[loc] = {"items":[["Punto de entidad",6500,9900,""]]}
    window.run_simulation()
    stage = window.results.replay.stage
    assert not stage.icons["Pieza"].isNull()
    end = stage.anchor("Fila",0,True)
    stage.seek(1)
    assert stage.anchor("Fila",0) == end
    assert stage.cards["Fila"][0].bottom()-end.y() >= 14
    stage.fraction = 0.5
    assert not stage.grab().isNull()

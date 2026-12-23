from PySide6.QtCore import Qt,QPoint
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication
import pytest
from test_motor03 import window
from src.promodel_next.ui.pages.simulation import Progress
from src.promodel_next.motor.simulador import simular


@pytest.mark.parametrize("where",["unit","replica"])
def test_popup(window,where):
    window.showNormal()
    if where=="unit":
        window.navigation.setCurrentRow(window.stack.indexOf(window.simulation))
        selector=window.simulation.unit
    else:
        window.simulation.count.setValue(3)
        window.run_simulation()
        window.results.switch(2)
        selector=window.results.replay.replica
    QApplication.processEvents()
    popup=selector.popup
    for action in ("esc","outside","enter","esc","outside"):
        previous=selector.currentIndex()
        QTest.mouseClick(selector,Qt.LeftButton)
        QApplication.processEvents()
        assert popup.isVisible()
        popup.setCurrentRow(1)
        if action=="outside":
            QTest.mouseClick(popup.viewport(),Qt.LeftButton,Qt.NoModifier,QPoint(-24,-24))
        else:
            QTest.keyClick(popup,Qt.Key_Escape if action=="esc" else Qt.Key_Return)
        QApplication.processEvents()
        assert not popup.isVisible() and QApplication.activePopupWidget() is None
        assert selector.currentIndex()==(1 if action=="enter" else previous)


def test_subframe(window,monkeypatch):
    window.simulation.adapt.setChecked(False)
    window.run_simulation()
    replay=window.results.replay
    monkeypatch.setattr(replay.frames,"seconds",lambda:0.016)
    replay.play()
    replay.tick()
    first=replay.slider.progress
    assert replay.timer.interval()==16
    assert first == pytest.approx(.016/60)
    replay.tick()
    assert replay.slider.progress>first and replay.stage.index>0
    replay.pause()
    replay.jump(4)
    assert replay.slider.progress==replay.stage.trace.moves[3][0]/replay.minutes


def test_movimiento_instantaneo_en_vivo(window,monkeypatch):
    window.simulation.live.setChecked(True)
    window.simulation.duration.setValue(480)
    def run(d):
        monkeypatch.setattr(d.frames,"seconds",lambda:0.016)
        # La preparación puede consumir varios bloques de 8 ms.
        for _ in range(100):
            d.advance()
            if d.window_time is not None or d.done_running:
                break
        assert d.stage.index>0 and d.stage.flashes()
        assert d.stage.trace.moves[0][2]==0
        assert not d.stage.grab().isNull()
        d.finish_fast()
        while not d.done_running:
            d.advance()
        assert d.job.rows[0]==simular(window.project,480)
        return 1
    monkeypatch.setattr(Progress,"exec",run)
    window.run_simulation()


def test_horizonte_largo(window,monkeypatch):
    window.simulation.adapt.setChecked(False)
    window.project.arribos[0]["ocurrencias"]="1"
    window.simulation.live.setChecked(True)
    window.simulation.duration.setValue(900000)
    def run(d):
        monkeypatch.setattr(d.frames,"seconds",lambda:0.016)
        for _ in range(3900):  # Incluye la transición de cierre.
            d.advance()
            if d.done_running:
                break
        assert d.done_running and d.stage.exits==1
        assert d.now==900000
        return 1
    monkeypatch.setattr(Progress,"exec",run)
    window.run_simulation()

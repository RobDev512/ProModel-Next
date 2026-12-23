"""Control de velocidad de la animación."""
import pytest
from PySide6.QtCore import QEvent, QPoint, Qt
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication

from src.promodel_next.ui.pages.simulation import Progress
from src.promodel_next.ui.pages.speed import NORMAL, PRESETS, STEPS
from test_motor03 import window


@pytest.fixture
def speed(window):
    window.show()
    window.run_simulation()
    window.results.switch(2)
    QApplication.processEvents()
    return window.results.replay.speed


def test_slow_mirrors_fast():
    assert list(STEPS) == sorted(set(STEPS)) and set(PRESETS) <= set(STEPS)
    assert NORMAL == (len(STEPS)-1)/2
    for value in PRESETS:
        assert round(1/value, 6) in PRESETS


def test_panel_opens_and_closes(speed):
    panel = speed.panel
    QTest.mouseClick(speed, Qt.LeftButton)
    assert panel.isVisible()
    screen = speed.screen().availableGeometry()
    assert screen.contains(panel.frameGeometry())
    button = speed.rect().translated(speed.mapToGlobal(QPoint(0, 0)))
    assert not panel.frameGeometry().intersects(button)
    QTest.keyClick(panel.slider, Qt.Key_Escape)
    assert not panel.isVisible() and speed.window().isVisible()
    # El mismo clic que lo cierra no lo vuelve a abrir.
    QTest.mouseClick(speed, Qt.LeftButton)
    assert not panel.isVisible()
    speed.closed_at = 0
    QTest.mouseClick(speed, Qt.LeftButton)
    assert panel.isVisible()
    speed.setEnabled(False)
    assert not panel.isVisible()


def test_slider_buttons_and_keys(speed):
    speed.show_panel()
    panel, slider = speed.panel, speed.slider
    y = slider.height()//2
    QTest.mousePress(slider, Qt.LeftButton, pos=QPoint(10, y))
    assert speed.currentData() == 0.1 and not panel.minus.isEnabled()
    QTest.mouseMove(slider, QPoint(slider.width()//2, y))
    QTest.mouseRelease(slider, Qt.LeftButton, pos=QPoint(slider.width()//2, y))
    assert speed.currentData() == 1
    panel.minus.click()
    assert speed.currentData() == 0.8 and speed.text() == "0.8×"
    assert not any(b.isChecked() for b in panel.group.buttons())
    QTest.keyClick(slider, Qt.Key_Left)
    assert speed.currentData() == 0.6
    QTest.keyClick(slider, Qt.Key_End)
    assert speed.currentData() == 10 and not panel.plus.isEnabled()
    for _ in range(2):
        panel.group.button(3).click()
        assert speed.currentData() == 1 and panel.group.button(3).isChecked()


def test_arrows_after_clicking_buttons(speed):
    speed.show_panel()
    panel = speed.panel
    QTest.mouseClick(panel.group.button(0), Qt.LeftButton)
    QTest.mouseClick(panel.plus, Qt.LeftButton)
    assert speed.currentData() == 0.15
    for button in (panel.minus, panel.plus, *panel.group.buttons()):
        assert button.focusPolicy() == Qt.NoFocus
    QTest.keyClick(panel.focusWidget(), Qt.Key_Right)
    assert speed.currentData() == 0.2


def test_change_while_playing(window, speed, monkeypatch):
    replay = window.results.replay
    monkeypatch.setattr(replay.frames, "seconds", lambda: .1)
    replay.play()
    w = replay.window_time
    unit = (w.end-w.start)*.1/w.seconds
    for value in (1, 0.1, 0.25, 10):
        speed.choose(value)
        before = replay.stage.clock()
        replay.tick()
        assert replay.timer.isActive()
        assert replay.stage.clock()-before == pytest.approx(unit*value)


def test_live_dialog(window, monkeypatch):
    window.simulation.live.setChecked(True)

    def run(dialog):
        dialog.show()
        monkeypatch.setattr(dialog.frames, "seconds", lambda: .1)
        dialog.speed.show_panel()
        dialog.speed.group.button(0).click()
        dialog.advance()
        first = dialog.now
        dialog.advance()
        slow = dialog.now-first
        dialog.speed.choose(1)
        before = dialog.now
        dialog.advance()
        assert dialog.now-before == pytest.approx(10*slow) and slow > 0
        dialog.finish_fast()
        assert not dialog.speed.panel.isVisible()
        return 0

    monkeypatch.setattr(Progress, "exec", run)
    window.run_simulation()

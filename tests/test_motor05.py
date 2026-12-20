from PySide6.QtCore import QTimer
from src.promodel_next.ui.pages.playback import Speed
from src.promodel_next.ui.pages.simulation import Progress
from test_motor03 import window


def test_panel(window):
    window.run_simulation()
    r = window.results
    for mode, count in [(0,8), (1,5), (3,3), (0,8)]:
        r.switch(mode)
        assert sum(not c.isHidden() for c in r.dashboard.blocks) == count
    assert r.dashboard.plots[2].data[0][1] == 94


def test_velocidad(window):
    speed = window.findChild(Speed)
    assert speed.currentData() == 1
    for i, value in enumerate((0.5, 1, 2, 5, 10)):
        speed.group.button(i).click()
        assert speed.currentData() == value
        assert sum(b.isChecked() for b in speed.group.buttons()) == 1


def test_cancelar_y_repetir(window, monkeypatch):
    original = Progress.exec

    def interrupt(dialog):
        QTimer.singleShot(12, dialog.reject)
        status = original(dialog)
        assert not dialog.timer.isActive()
        return status

    with monkeypatch.context() as patch:
        patch.setattr(Progress, "exec", interrupt)
        window.simulation.duration.setValue(900000)
        for _ in range(5):
            window.run_simulation()
            assert window.results.source is None
            assert "cancelada" in window.simulation.message.text()
    window.simulation.duration.setValue(480)
    window.run_simulation()
    assert "13.03" in window.results.summary.text()

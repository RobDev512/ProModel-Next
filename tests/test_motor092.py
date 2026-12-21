from PySide6.QtCore import Qt
from PySide6.QtTest import QTest
from test_motor03 import window
from test_motor09 import setup_model
from src.promodel_next.ui.pages.simulation import Progress
from src.promodel_next.ui.widgets.flow_editor import ArrivalDialog
from src.promodel_next.ui.widgets.gallery import Selector


def test_arrival_selectors(window):
    dialog = ArrivalDialog(window, window.project, 0)
    dialog.show()
    for field in (dialog.entidad, dialog.locacion):
        assert isinstance(field, Selector)
        before = field.currentText()
        field.showPopup()
        QTest.keyClick(field.popup, Qt.Key_Escape)
        assert dialog.isVisible() and not field.popup.isVisible()
        assert field.currentText() == before
    dialog.reject()


def test_live_end(window, monkeypatch):
    setup_model(window)
    window.simulation.duration.setValue(480)
    window.simulation.live.setChecked(True)
    def run(d):
        d.show()
        monkeypatch.setattr(d.frames, "seconds", lambda: .016)
        d.speed.group.button(4).click()
        values = [[], [], []]
        for _ in range(1400):
            d.advance()
            values[d.job.active].append(d.bar.value())
            if d.done_running:
                break
        assert d.done_running
        for row in values:
            assert row == sorted(row)
            assert any(400 < v < 600 for v in row)
            assert row.count(1000) >= 15
        return 1
    monkeypatch.setattr(Progress, "exec", run)
    window.run_simulation()

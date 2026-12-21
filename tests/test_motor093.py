import pytest
from test_motor03 import window
from test_motor09 import setup_model
from src.promodel_next.ui.pages.simulation import Progress
from src.promodel_next.motor.simulador import simular


@pytest.mark.parametrize("unit,duration,scale", [(0,480,1),(1,8,60),(1,480,60)])
def test_full_clock(window, monkeypatch, unit, duration, scale):
    project = setup_model(window)
    sim = window.simulation
    sim.unit.setCurrentIndex(unit)
    sim.duration.setValue(duration)
    sim.adapt.setChecked(False)
    sim.live.setChecked(True)
    horizon = duration*scale
    def run(d):
        # Simular también el presupuesto de CPU de cada fotograma.
        monkeypatch.setattr("src.promodel_next.ui.pages.simulation.perf_counter",lambda: 0.)
        monkeypatch.setattr(d.frames, "seconds", lambda: .1)
        d.speed.group.button(4).click()
        for replica in range(3):
            for tick in range(1,61):
                d.advance()
                assert d.job.active == replica
                assert d.now == pytest.approx(tick*horizon/60)
                assert d.stage.clock() == pytest.approx(d.now)
                assert abs(d.bar.value()/1000 - tick/60) <= .00101
            assert d.stage.exits == 10
            for _ in range(20):
                d.advance()
                if d.done_running or d.job.active != replica:
                    break
        assert d.done_running
        assert d.job.rows == [simular(project,horizon,42+i) for i in range(3)]
        return 1
    monkeypatch.setattr(Progress,"exec",run)
    window.run_simulation()
    r = window.results.replay
    monkeypatch.setattr(r.frames,"seconds",lambda:.1)
    r.speed.group.button(4).click()
    r.play()
    for replica in range(3):
        for tick in range(1,61):
            r.tick()
            assert r.replica.currentIndex()==replica
            assert r.slider.progress == pytest.approx(tick/60)
            assert r.stage.clock() == pytest.approx(tick*horizon/60)
        assert r.stage.exits == 10
        r.tick()
    assert not r.timer.isActive()
    r.slider.setValue(75000)
    assert r.stage.clock() == .75*horizon
    assert r.stage.exits==10
    assert sim.unit.currentText().lower() in r.info.text()
    r.slider.setValue(0)
    assert r.stage.clock()==0 and r.stage.exits==0

from types import SimpleNamespace
import pytest
from test_motor03 import window
from test_motor09 import setup_model
from src.promodel_next.motor.simulador import simular
from src.promodel_next.ui.pages.playback import Activity
from src.promodel_next.ui.pages.simulation import Progress


def test_auto_both_views(window,monkeypatch):
    p = setup_model(window)
    sim = window.simulation
    sim.duration.setValue(480)
    sim.live.setChecked(True)
    assert sim.adapt.isChecked()
    ends = {}
    def run(d):
        monkeypatch.setattr(d.frames,"seconds",lambda:.05)
        d.speed.group.button(4).click()
        for _ in range(300):
            d.advance()
            if d.done_running:
                break
            if d.tail is not None:
                ends[d.job.active] = d.now
                assert d.now == d.stage.trace.moves[-1][0]
                assert d.bar.value()==1000 and d.stage.exits==10
                assert not d.stage.flashes()
        assert d.done_running and len(ends)==3
        assert d.job.rows == [simular(p,480,42+i) for i in range(3)]
        return 1
    monkeypatch.setattr(Progress,"exec",run)
    window.run_simulation()
    r = window.results.replay
    monkeypatch.setattr(r.frames,"seconds",lambda:.05)
    r.speed.group.button(4).click()
    r.play()
    for i in range(3):
        assert r.replica.currentIndex()==i
        assert 40 < ends[i] < 60
        for _ in range(60):
            r.tick()
            if r.slider.progress==1:
                break
        assert r.stage.clock()==ends[i] and r.stage.exits==10
        assert r.slider.progress == 1
        r.tick()
    assert not r.timer.isActive()
    r.slider.setValue(50000)
    assert r.stage.clock()==pytest.approx(ends[2]/2)


@pytest.mark.parametrize("times,travel,expected", [
    ([],0,(0,0)), ([12,12],0,(12,12)), ([50,61],0,(50,61)), ([50,61],1,(50,480))])
def test_limits(times,travel,expected):
    job=SimpleNamespace(adaptive=True,minutes=480,rows=[{"en_transito":travel}],
                        traces=[SimpleNamespace(moves=[(t,) for t in times])])
    w=Activity(job,0)
    assert (w.start,w.end)==expected
    assert w.ratio(w.end)==1

from pathlib import Path
import pytest
from test_motor03 import window
from src.promodel_next.io.project_file import load_project
from src.promodel_next.motor.simulador import simular
from src.promodel_next.ui.pages.playback import Trace
from src.promodel_next.ui.pages.simulation import Progress


def setup_model(w):
    p=load_project(Path(__file__).resolve().parents[1]/"examples/Reproceso.pmnext")
    w.set_project(p)
    w.simulation.duration.setValue(120)
    w.simulation.count.setValue(3)
    return p


def test_indicadores(window,tmp_path):
    setup_model(window)
    window.run_simulation()
    report=window.results.report
    assert report.table.rowCount()==1
    assert report.table.item(0,2).text()=="10"  # Promedio de tres réplicas con 10 salidas cada una.
    assert report.table.item(0,3).text()=="4.83"
    assert report.table.item(0,2).font().bold()
    assert len(report.occupancy.items)==2 and len(report.utilization.items)==1
    assert [x[3] for x in report.chart.items]==["10","10","5.03 min","10","5.02 min","10","4.45 min"]
    report.export(tmp_path/"detalle.csv",True)
    assert "21.77 %" in (tmp_path/"detalle.csv").read_text(encoding="utf-8-sig")


def test_seleccion(window):
    p=setup_model(window)
    window.run_simulation()
    r=window.results.replay
    for i in [2,0,1]:
        r.replica.setCurrentIndex(i)
        assert r.stage.index==0
        r.scrub(r.slider.maximum())
        assert r.stage.exits==simular(p,120,42+i)["salidas"]
    r.tick()
    assert r.replica.currentIndex()==2 and r.stage.index==0
    r.pause()
    old=list(r.traces)
    window.results.clear()
    assert all(t.moves.stream.closed for t in old)


@pytest.mark.parametrize("finish",[False,True])
def test_en_vivo(window,monkeypatch,finish):
    p=setup_model(window)
    window.simulation.live.setChecked(True)
    seen=set()
    def run(d):
        d.speed.choose(10)
        for _ in range(1500):
            d.advance()
            if d.live:
                seen.add(d.job.active)
                if finish and d.job.active==1:
                    d.finish_fast()
            if d.done_running:
                break
        assert d.done_running
        assert d.job.rows==[simular(p,120,42+i) for i in range(3)]
        assert len(d.job.traces)==3
        return 1
    monkeypatch.setattr(Progress,"exec",run)
    window.run_simulation()
    assert seen==({0,1} if finish else {0,1,2})


def test_conector(window):
    setup_model(window)
    window.run_simulation()
    stage=window.results.replay.stage
    stage.seek(1)
    a,b=stage.links["Fila","Prensa"]
    path=stage.route("Fila","Prensa",0)
    middle=(a+b)*.5
    from math import hypot
    def length(v):
        return hypot(v.x(),v.y())
    distance=length(path.pointAtPercent(0)-a)+length(a-b)/2
    assert length(stage.along(path,distance/path.length())-middle)<1e-5
    assert path.pointAtPercent(0)==stage.anchor("Fila",0)


def test_traza_larga():
    t=Trace()
    for i in range(50003):
        t.partida(i,i,"A","B","Pieza",i+1)
    assert not t.truncated
    assert t.moves[-1][1]==50002 and t.departures[50002]==50003
    assert t.moves[0][2]=="A"
    t.moves.close()


def test_sin_registro(window):
    setup_model(window)
    window.simulation.record.setChecked(False)
    window.run_simulation()
    assert not window.results.replay.traces
    assert not window.results.buttons[2].isEnabled()

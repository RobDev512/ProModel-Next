"""Indicadores por entidad y tres vistas horizontales del mismo experimento."""
import csv
from statistics import mean
from PySide6.QtCore import Qt, QRectF
from ...motor.interbloqueos import describir_pieza
from ...motor.estadistica import resumir
from ...io.excel import Porcentaje
from PySide6.QtGui import QColor, QPainter
from PySide6.QtWidgets import (QWidget, QVBoxLayout, QTableWidget, QTableWidgetItem,
                               QHeaderView, QAbstractItemView, QScrollArea, QLabel, QFrame, QGridLayout)


def fmt(v):
    return "—" if v is None else f"{v:.2f}"


class Bars(QWidget):
    def __init__(self):
        super().__init__()
        self.items = []

    def set_rows(self, items):
        self.items = items
        self.setMinimumHeight(max(62,len(items)*26+4))
        self.setToolTip("\n".join(f"{k}   {text}" for k,_,_,text,_ in items[:20]))
        self.update()

    def paintEvent(self, event):
        q = QPainter(self)
        q.setRenderHint(QPainter.Antialiasing)
        if not self.items:
            q.setPen(QColor("#a7bdd4"))
            q.drawText(self.rect(),Qt.AlignCenter,"Sin locaciones de capacidad finita")
        left = min(235,int(self.width()*.37))
        span = max(1,self.width()-left-107)
        step = min(52,self.height()/max(1,len(self.items)))
        for i,(label,value,limit,text,color) in enumerate(self.items):
            y = (i+.5)*step
            q.setPen(QColor("#dbeafe"))
            q.drawText(QRectF(3,y-14,left-10,28),Qt.AlignVCenter,
                       q.fontMetrics().elidedText(label,Qt.ElideRight,left-10))
            q.setPen(Qt.NoPen)
            q.setBrush(QColor("#22344c"))
            q.drawRoundedRect(QRectF(left,y-8,span,16),4,4)
            if value:
                q.setBrush(QColor(color))
                q.drawRoundedRect(QRectF(left,y-8,span*value/limit,16),4,4)
            q.setPen(QColor(color))
            q.drawText(QRectF(left+span+4,y-14,98,28),Qt.AlignRight|Qt.AlignVCenter,text)
        q.end()


def panel(title, child):
    box = QFrame()
    box.setObjectName("summaryCard")
    box.setStyleSheet("QFrame#summaryCard{background:#111e32;border:1px solid #334760;border-radius:10px;}")
    layout = QVBoxLayout(box)
    layout.setContentsMargins(14,10,14,9)
    name = QLabel(title)
    name.setStyleSheet("background:transparent;color:#bddbff;font-size:14px;font-weight:600")
    layout.addWidget(name)
    if isinstance(child,Bars):
        area = QScrollArea()
        area.setStyleSheet("QScrollArea{border:0;background:transparent}")
        area.setWidgetResizable(True)
        area.setWidget(child)
        area.viewport().setAutoFillBackground(False)
        child.setAutoFillBackground(False)
        child = area
    layout.addWidget(child,1)
    return box


class Report(QWidget):
    def __init__(self):
        super().__init__()
        grid = QGridLayout(self)
        grid.setContentsMargins(0,0,0,0)
        grid.setSpacing(10)
        self.table = QTableWidget(0,6)
        self.table.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self.table.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.table.verticalHeader().hide()
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.table.horizontalHeader().setMinimumSectionSize(115)
        self.table.setAlternatingRowColors(True)
        self.table.verticalHeader().setDefaultSectionSize(34)
        self.table.setMinimumHeight(76)
        self.kpi = panel("Indicadores por entidad",self.table)
        grid.addWidget(self.kpi,0,0,1,2)
        self.occupancy,self.utilization,self.chart = Bars(),Bars(),Bars()
        grid.addWidget(panel("Ocupación media por locación",self.occupancy),1,0)
        grid.addWidget(panel("Utilización media  ·  0 a 100 %",self.utilization),1,1)
        grid.addWidget(panel("Salidas y tiempo medio  ·  Escalas independientes para piezas y minutos",self.chart),2,0,1,2)
        grid.setRowStretch(1,3)
        grid.setRowStretch(2,5)
        for col in range(2):
            grid.setColumnStretch(col,1)

    def load(self, rows, level=95):
        self.level = level
        headers = ("Entidad","Salidas","Media (min)","Generadas","Medidas","Total (min)")
        self.rows = rows
        self.data = [headers]
        self.table.setHorizontalHeaderLabels(headers)
        self.table.setRowCount(len(rows[0]["entidades"]))
        self.table.setFixedHeight(48+34*min(4,max(1,self.table.rowCount())))
        blue,green,amber = "#75b6ff","#43dac5","#ffc375"
        combined = []
        for i,name in enumerate(rows[0]["entidades"]):
            group = [r["entidades"][name] for r in rows]
            generated, exited, n, time = [sum(d[k] for d in group) for k in ("generadas","salidas","medidas","tiempo")]
            row = (name,exited,fmt(time/n if n else None),generated,n,fmt(time))
            self.data.append(row)
            combined.append((f"Salidas · {name}",exited,blue))
            for j,v in enumerate(row):
                cell = QTableWidgetItem(str(v))
                cell.setToolTip(str(v))
                if j:
                    cell.setTextAlignment(Qt.AlignCenter)
                if j in (1,2):
                    font = cell.font()
                    font.setBold(True)
                    cell.setFont(font)
                    cell.setForeground(QColor(green if j==1 else amber))
                    cell.setBackground(QColor("#14313d" if j==1 else "#312c29"))
                self.table.setItem(i,j,cell)
        for i,r in enumerate(rows,1):
            combined.extend([(f"Salidas · Réplica {i}",r["salidas"],green),
                             (f"Tiempo medio · Réplica {i}",r["tiempo_medio"],amber)])
        counts = max([1]+[v for _,v,c in combined if c!=amber])
        times = max([1]+[v or 0 for _,v,c in combined if c==amber])
        self.chart.set_rows([(k,v,times if c==amber else counts,fmt(v)+" min" if c==amber and v is not None else "—" if v is None else str(v),c) for k,v,c in combined])
        places = [(k,mean(r["ocupacion_media"][k] for r in rows)) for k in rows[0]["ocupacion_media"]]
        peak = max([0]+[v for _,v in places]) or 1
        self.occupancy.set_rows([(k,v,peak,fmt(v),blue) for k,v in places])
        self.utilization.set_rows([(k,v,100,fmt(v)+" %",green) for k in rows[0]["utilizacion"]
                                   for v in [100*mean(r["utilizacion"][k] for r in rows)]] +
                                  [("Recurso · "+k,v,100,fmt(v)+" %",amber)
                                   for k in rows[0].get("recursos",{})
                                   for v in [100*mean(r["recursos"][k]["utilizacion"] for r in rows)]])

    def detail(self):
        yield from self.data
        yield ("Locación","Ocupación media","Final promedio","Utilización","Viaje total (min)","Traslados")
        for loc in self.rows[0]["ocupacion_media"]:
            util = fmt(100*mean(r["utilizacion"][loc] for r in self.rows))+" %" if loc in self.rows[0]["utilizacion"] else "Sin límite"
            yield (loc,fmt(mean(r["ocupacion_media"][loc] for r in self.rows)),
                   fmt(mean(r["ocupacion_final"][loc] for r in self.rows)),util,
                   fmt(sum(r["minutos_traslado"][loc] for r in self.rows)),
                   sum(r["traslados"][loc] for r in self.rows))
        yield ("Réplica","Generadas","Salidas","Externas","En tránsito","Media (min)")
        for i,r in enumerate(self.rows,1):
            yield (i,r["generadas"],r["salidas"],r["externas"],r["en_transito"],fmt(r["tiempo_medio"]))
        if len(self.rows) > 1:
            yield (f"Confianza {self.level} %","Media","± intervalo","Desviación","Mínimo","Máximo")
            for key,d in resumir(self.rows,self.level).items():
                yield (key[1],*(fmt(d[k]) for k in ("media","mitad","desviacion","minimo","maximo")))
        if self.rows[0].get("recursos"):
            yield ("Réplica","Recurso","Unidades","Capturas","Liberaciones","Libres al fin","En cola al fin","Espera media (min)","Utilización")
            for i,r in enumerate(self.rows,1):
                for name,g in r["recursos"].items():
                    yield (i,name,g["unidades"],g["capturas"],g["liberaciones"],g["disponibles"],
                           g["en_cola"],fmt(g["espera_media"]),fmt(100*g["utilizacion"])+" %")
        if self.rows[0].get("moviles"):
            yield ("Réplica","Recurso móvil","Viajes con carga","Con carga","Va por piezas","Regresa a base","Distancia")
            for i,r in enumerate(self.rows,1):
                for name,m in r["moviles"].items():
                    yield (i,name,m["viajes"],*(fmt(100*m[k])+" %" for k in ("cargado","vacio","regreso")),fmt(m["distancia"]))
        if self.rows[0].get("paros"):
            yield ("Réplica","Turnos y fallas","Tipo","Disponible","Fuera de turno","En falla","Fallas","Uso del tiempo disponible")
            for i,r in enumerate(self.rows,1):
                for f in r["paros"]:
                    yield (i,f["nombre"],f["tipo"],*(fmt(100*f[k])+" %" for k in ("disponible","turno","falla")),f["fallas"],
                           "—" if f["uso"] is None else fmt(100*f["uso"])+" %")
        if any(self.rows[0].get("redes", {}).values()):
            yield ("Réplica","Red","Tramo","Distancia","Recorridos","Piezas en promedio")
            for i,r in enumerate(self.rows,1):
                for name,red in r["redes"].items():
                    for t in red:
                        yield (i,name,t["tramo"],f"{t['distancia']:g}",t["recorridos"],f"{t['ocupacion']:.6g}")
        if self.rows[0].get("variables"):
            yield ("Réplica","Variable","Media","Mínimo","Máximo","Final","Cambios")
            for i,r in enumerate(self.rows,1):
                for name,v in r["variables"].items():
                    yield (i,name,*(f"{v[k]:.6g}" for k in ("media","minimo","maximo","final")),v["cambios"])
        if any(r["interbloqueos"]["casos"] for r in self.rows):
            yield ("Réplica","Interbloqueo","Minuto","Pieza","Locación","Retiene","Espera","Espera desde (min)")
            for i,r in enumerate(self.rows,1):
                for n,case in enumerate(r["interbloqueos"]["casos"],1):
                    for p in case["piezas"]:
                        yield (i,n,fmt(case["minuto"]),f"{p['entidad']} {p['pieza']}",p["locacion"],
                               *describir_pieza(p),fmt(p["desde"]))

    def book(self, job):
        """Hojas de Excel con números sin redondear."""
        rows, percent = self.rows, Porcentaje
        minutes = lambda v: None if v is None else float(v)
        sheets = [("Resumen", [("Dato", "Valor"), ("Modelo", job.project.nombre), ("Ejecución", job.label), ("Duración (min)", float(job.minutes)),
                               ("Calentamiento (min)", float(job.warm)), ("Semilla inicial", job.seed), ("Réplicas", len(rows)),
                               ("Generadas", sum(r["generadas"] for r in rows)), ("Salidas", sum(r["salidas"] for r in rows))])]
        if len(rows) > 1:
            sheets.append(("Intervalos", [("Indicador", f"Media ({self.level} % de confianza)", "Límite inferior", "Límite superior", "Desviación", "Mínimo", "Máximo")] + [
                (k[1], float(d["media"]), float(d["media"]-d["mitad"]), float(d["media"]+d["mitad"]), float(d["desviacion"]), float(d["minimo"]), float(d["maximo"]))
                for k, d in resumir(rows, self.level).items()]))
        each = lambda f: [line for i, r in enumerate(rows, 1) for line in f(i, r)]
        sheets.append(("Réplicas", [("Réplica", "Semilla", "Generadas", "Salidas", "Externas", "En tránsito", "Medidas", "Tiempo medio (min)")] + each(
            lambda i, r: [(i, job.seed+i-1, r["generadas"], r["salidas"], r["externas"], r["en_transito"], r["salidas_medidas"], minutes(r["tiempo_medio"]))])))
        sheets.append(("Entidades", [("Réplica", "Entidad", "Generadas", "Salidas", "Medidas", "Tiempo medio (min)")] + each(
            lambda i, r: [(i, n, e["generadas"], e["salidas"], e["medidas"], e["tiempo"]/e["medidas"] if e["medidas"] else None) for n, e in r["entidades"].items()])))
        sheets.append(("Locaciones", [("Réplica", "Locación", "Contenido medio", "Contenido final", "Utilización", "Traslados", "Viaje total (min)")] + each(
            lambda i, r: [(i, n, float(v), r["ocupacion_final"][n], percent(r["utilizacion"][n]) if n in r["utilizacion"] else "Sin límite",
                           r["traslados"][n], float(r["minutos_traslado"][n])) for n, v in r["ocupacion_media"].items()])))
        if rows[0]["recursos"]:
            sheets.append(("Recursos", [("Réplica", "Recurso", "Unidades", "Capturas", "Utilización", "Espera media (min)", "En cola al fin")] + each(
                lambda i, r: [(i, n, g["unidades"], g["capturas"], percent(g["utilizacion"]), minutes(g["espera_media"]), g["en_cola"]) for n, g in r["recursos"].items()])))
        if rows[0]["moviles"]:
            sheets.append(("Recursos móviles", [("Réplica", "Recurso", "Viajes con carga", "Con carga", "Va por piezas", "Regresa a base", "Distancia")] + each(
                lambda i, r: [(i, n, m["viajes"], *(percent(m[k]) for k in ("cargado", "vacio", "regreso")), float(m["distancia"])) for n, m in r["moviles"].items()])))
        if rows[0]["paros"]:
            sheets.append(("Turnos y fallas", [("Réplica", "Elemento", "Tipo", "Disponible", "Fuera de turno", "En falla", "Fallas", "Uso del tiempo disponible")] + each(
                lambda i, r: [(i, f["nombre"], f["tipo"], *(percent(f[k]) for k in ("disponible", "turno", "falla")), f["fallas"],
                               None if f["uso"] is None else percent(f["uso"])) for f in r["paros"]])))
        if any(rows[0]["redes"].values()):
            sheets.append(("Redes", [("Réplica", "Red", "Tramo", "Distancia", "Recorridos", "Piezas en promedio")] + each(
                lambda i, r: [(i, n, t["tramo"], float(t["distancia"]), t["recorridos"], float(t["ocupacion"])) for n, red in r["redes"].items() for t in red])))
        if rows[0]["variables"]:
            sheets.append(("Variables", [("Réplica", "Variable", "Media", "Mínimo", "Máximo", "Final", "Cambios")] + each(
                lambda i, r: [(i, n, *(float(v[k]) for k in ("media", "minimo", "maximo", "final")), v["cambios"]) for n, v in r["variables"].items()])))
        if any(r["interbloqueos"]["casos"] for r in rows):
            sheets.append(("Interbloqueos", [("Réplica", "Caso", "Minuto", "Pieza", "Locación", "Retiene", "Espera", "Desde (min)")] + each(
                lambda i, r: [(i, n, float(c["minuto"]), f"{p['entidad']} {p['pieza']}", p["locacion"], *describir_pieza(p), float(p["desde"]))
                              for n, c in enumerate(r["interbloqueos"]["casos"], 1) for p in c["piezas"]])))
        names = list(rows[0]["series"])
        if names:
            count = len(rows[0]["series"][names[0]])
            title = "Series (promedio)" if len(rows) > 1 else "Series"
            sheets.append((title, [("Minuto", *names)] + [
                (job.minutes*(k+.5)/count, *(sum(r["series"][n][k] for r in rows)/len(rows) for n in names)) for k in range(count)]))
        return sheets

    def export(self,path,detail=False):
        with open(path,"w",encoding="utf-8-sig",newline="") as out:
            writer = csv.writer(out)
            for row in (self.detail() if detail else self.data):
                writer.writerow(["'"+v if isinstance(v,str) and v.lstrip().startswith(("=","+","-","@")) else v for v in row])

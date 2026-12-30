"""Indicadores por entidad y tres vistas horizontales del mismo experimento."""
import csv
from itertools import product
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


def conteo(valores):
    """Un conteo se muestra entero; con varias réplicas, su promedio, como en ProModel."""
    valores = list(valores)
    return valores[0] if len(valores) == 1 else mean(valores)


def media(valores):
    """Promedio entre réplicas de una medida que alguna réplica puede no tener."""
    valores = [v for v in valores if v is not None]
    return mean(valores) if valores else None


def texto(v):
    return str(v) if isinstance(v, int) else fmt(v)


def miles(v):
    """El mismo número con separador de miles, para leerlo en pantalla."""
    try:
        return f"{int(v):,}" if str(v).isdecimal() else f"{float(v):,.2f}"
    except ValueError:
        return str(v)


def transforma(rows):
    """Si el modelo junta, divide o crea piezas."""
    return any(r["creadas"] or r["unidas"] for r in rows)


def costos(rows):
    """Tablas de costos por réplica: (títulos, renglones). Vacío si el modelo no tiene costos."""
    if rows[0]["costos"] is None:
        return
    yield (("Réplica", "Locación", "Costo de operación"),
           [(i, n, float(v)) for i, r in enumerate(rows, 1) for n, v in r["costos"]["locaciones"].items()])
    if rows[0]["costos"]["recursos"]:
        yield (("Réplica", "Recurso", "Costo de uso", "Costo sin usar", "Costo total"),
               [(i, n, float(c["uso"]), float(c["ocioso"]), float(c["uso"]+c["ocioso"]))
                for i, r in enumerate(rows, 1) for n, c in r["costos"]["recursos"].items()])


def casillas(row):
    """Nombre, posición y valor final de cada casilla de los arreglos."""
    for name, (dims, values) in row["arreglos"].items():
        for place, value in zip(product(*(range(1, n+1) for n in dims)), values):
            yield name, "["+", ".join(map(str, place))+"]", value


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


class Indicators(QTableWidget):
    """Tabla que nunca corta los títulos de sus columnas."""

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self.fit_titles()

    def fit_titles(self):
        """Columnas iguales si caben todos los títulos; si no, cada una del ancho de su contenido."""
        header = self.horizontalHeader()
        wide = [max(header.sectionSizeHint(j), self.sizeHintForColumn(j)) for j in range(header.count())]
        room = self.viewport().width()
        even = room >= max(wide)*len(wide)
        for j in range(len(wide)):
            stretch = even or j == 1 and room >= sum(wide)
            header.setSectionResizeMode(j, QHeaderView.Stretch if stretch else QHeaderView.ResizeToContents)


class Report(QScrollArea):
    """Resumen de la corrida. En ventanas bajas se desplaza en lugar de cortar el cuadro."""

    def __init__(self):
        super().__init__()
        self.setObjectName("report")
        self.setStyleSheet("QScrollArea#report{border:0;background:transparent}")
        self.setWidgetResizable(True)
        body = QWidget()
        self.setWidget(body)
        self.viewport().setAutoFillBackground(False)
        body.setAutoFillBackground(False)
        grid = QGridLayout(body)
        grid.setContentsMargins(0,0,0,0)
        grid.setSpacing(10)
        self.table = Indicators(0,6)
        self.table.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self.table.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.table.verticalHeader().hide()
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.table.setHorizontalScrollMode(QAbstractItemView.ScrollPerPixel)
        self.table.horizontalHeader().setMinimumSectionSize(60)
        self.table.setAlternatingRowColors(True)
        self.table.verticalHeader().setDefaultSectionSize(34)
        self.table.horizontalHeader().setFixedHeight(52)
        self.table.setMinimumHeight(98)
        self.kpi = panel("Cuadro de indicadores",self.table)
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
        self.rows = rows
        self.kpi.findChild(QLabel).setText("Cuadro de indicadores"+(f"  ·  Promedio de {len(rows)} réplicas" if len(rows) > 1 else ""))
        # Mismos campos y orden que el cuadro de indicadores de ProModel.
        self.data = [("Réplica","Nombre","Total salidas","Tiempo en sistema promedio (min)",
                      "Tiempo en operación promedio (min)","Costo promedio","Generadas","Medidas")]
        blue,green,amber = "#75b6ff","#43dac5","#ffc375"
        combined, found = [], []
        for name in rows[0]["entidades"]:
            group = [r["entidades"][name] for r in rows]
            generated, exited, n = [conteo(d[k] for d in group) for k in ("generadas","salidas","medidas")]
            times = [media(d[k]/d["medidas"] if d["medidas"] else None for d in group) for k in ("tiempo","operacion")]
            label = "Promedio" if len(rows) > 1 else "1"
            cost = media(d["costo"]/d["medidas"] if d["medidas"] else None for d in group) if rows[0]["costos"] else None
            self.data.append((label,name,texto(exited),*map(fmt,times),fmt(cost),texto(generated),texto(n)))
            combined.append((f"Salidas · {name}",exited,blue))
            found.append((label,name,miles(texto(exited)),*times,cost))
        # Un tiempo de más de un día se lee mejor en días.
        units = [("días",1440) if max([0]+[f[k] or 0 for f in found]) >= 1440 else ("min",1) for k in (3,4)]
        self.table.setHorizontalHeaderLabels(("Réplica","Nombre","Total\nsalidas",f"Tiempo en sistema\npromedio ({units[0][0]})",
                                              f"Tiempo en operación\npromedio ({units[1][0]})","Costo\npromedio"))
        self.table.setRowCount(len(found))
        self.table.setFixedHeight(64+34*min(4,max(1,self.table.rowCount())))
        for i,(label,name,exited,*times,cost) in enumerate(found):
            shown = [label,name,exited]
            tips = list(shown)
            for value,(unit,size) in zip(times,units):
                shown.append("—" if value is None else f"{value/size:,.2f}")
                tips.append("—" if value is None else f"{value:,.2f} min")
            for j,v in enumerate((*shown,"—" if cost is None else f"{cost:,.2f}")):
                cell = QTableWidgetItem(v)
                cell.setToolTip((*tips,"Costo medio de cada salida." if rows[0]["costos"] else "Escribe costos en Entidades, Locaciones o Recursos para calcularlo.")[j])
                if j != 1:
                    cell.setTextAlignment(Qt.AlignCenter)
                if j == 2:
                    font = cell.font()
                    font.setBold(True)
                    cell.setFont(font)
                    cell.setForeground(QColor(green))
                    cell.setBackground(QColor("#14313d"))
                self.table.setItem(i,j,cell)
        self.table.fit_titles()
        for i,r in enumerate(rows,1):
            combined.extend([(f"Salidas · Réplica {i}",r["salidas"],green),
                             (f"Tiempo medio · Réplica {i}",r["tiempo_medio"],amber)])
        counts = max([1]+[v for _,v,c in combined if c!=amber])
        times = max([1]+[v or 0 for _,v,c in combined if c==amber])
        self.chart.set_rows([(k,v,times if c==amber else counts,fmt(v)+" min" if c==amber and v is not None else "—" if v is None else texto(v),c) for k,v,c in combined])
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
        if transforma(self.rows):
            yield ("Réplica","Entidad","Creadas en el modelo","Unidas a otra")
            for i,r in enumerate(self.rows,1):
                for name,e in r["entidades"].items():
                    yield (i,name,e["creadas"],e["unidas"])
        for title, lines in costos(self.rows):
            yield title
            yield from ((*l[:2], *(fmt(v) for v in l[2:])) for l in lines)
        if self.rows[0]["cintas"]:
            yield ("Réplica","Transportador","Largo ocupado","Con la primera pieza detenida")
            for i,r in enumerate(self.rows,1):
                for name,c in r["cintas"].items():
                    yield (i,name,*(fmt(100*c[k])+" %" for k in ("ocupado","parada")))
        yield ("Locación","Ocupación media","Final promedio","Utilización","Viaje total (min)","Traslados")
        for loc in self.rows[0]["ocupacion_media"]:
            util = fmt(100*mean(r["utilizacion"][loc] for r in self.rows))+" %" if loc in self.rows[0]["utilizacion"] else "Sin límite"
            yield (loc,fmt(mean(r["ocupacion_media"][loc] for r in self.rows)),
                   fmt(mean(r["ocupacion_final"][loc] for r in self.rows)),util,
                   fmt(mean(r["minutos_traslado"][loc] for r in self.rows)),
                   texto(conteo(r["traslados"][loc] for r in self.rows)))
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
        if self.rows[0].get("arreglos"):
            yield ("Réplica","Arreglo","Casilla","Valor final")
            for i,r in enumerate(self.rows,1):
                yield from ((i,n,c,f"{v:.10g}") for n,c,v in casillas(r))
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
        por = ", promedio por réplica" if len(rows) > 1 else ""
        sheets = [("Resumen", [("Dato", "Valor"), ("Modelo", job.project.nombre), ("Ejecución", job.label), ("Duración (min)", float(job.minutes)),
                               ("Calentamiento (min)", float(job.warm)), ("Semilla inicial", job.seed), ("Réplicas", len(rows)),
                               (f"Generadas{por}", conteo(r["generadas"] for r in rows)), (f"Salidas{por}", conteo(r["salidas"] for r in rows))])]
        if len(rows) > 1:
            sheets.append(("Intervalos", [("Indicador", f"Media ({self.level} % de confianza)", "Límite inferior", "Límite superior", "Desviación", "Mínimo", "Máximo")] + [
                (k[1], float(d["media"]), float(d["media"]-d["mitad"]), float(d["media"]+d["mitad"]), float(d["desviacion"]), float(d["minimo"]), float(d["maximo"]))
                for k, d in resumir(rows, self.level).items()]))
        each = lambda f: [line for i, r in enumerate(rows, 1) for line in f(i, r)]
        sheets.append(("Réplicas", [("Réplica", "Semilla", "Generadas", "Salidas", "Externas", "En tránsito", "Medidas", "Tiempo medio (min)")] + each(
            lambda i, r: [(i, job.seed+i-1, r["generadas"], r["salidas"], r["externas"], r["en_transito"], r["salidas_medidas"], minutes(r["tiempo_medio"]))])))
        sheets.append(("Entidades", [("Réplica", "Entidad", "Generadas", "Salidas", "Medidas", "Tiempo medio (min)", "Tiempo en operación (min)", "Creadas en el modelo", "Unidas a otra", "Costo medio")] + each(
            lambda i, r: [(i, n, e["generadas"], e["salidas"], e["medidas"], *(e[k]/e["medidas"] if e["medidas"] else None for k in ("tiempo", "operacion")),
                           e["creadas"], e["unidas"], e["costo"]/e["medidas"] if e["medidas"] and r["costos"] else None) for n, e in r["entidades"].items()])))
        sheets.append(("Locaciones", [("Réplica", "Locación", "Contenido medio", "Contenido final", "Utilización", "Traslados", "Viaje total (min)")] + each(
            lambda i, r: [(i, n, float(v), r["ocupacion_final"][n], percent(r["utilizacion"][n]) if n in r["utilizacion"] else "Sin límite",
                           r["traslados"][n], float(r["minutos_traslado"][n])) for n, v in r["ocupacion_media"].items()])))
        if rows[0]["cintas"]:
            sheets.append(("Transportadores", [("Réplica", "Transportador", "Largo ocupado", "Primera pieza detenida")] + each(
                lambda i, r: [(i, n, percent(c["ocupado"]), percent(c["parada"])) for n, c in r["cintas"].items()])))
        for title, lines in costos(rows):
            sheets.append(("Costos de "+("recursos" if title[1] == "Recurso" else "locaciones"), [title, *lines]))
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
        if rows[0]["arreglos"]:
            sheets.append(("Arreglos", [("Réplica", "Arreglo", "Casilla", "Valor final")] + each(
                lambda i, r: [(i, n, c, float(v)) for n, c, v in casillas(r)])))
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

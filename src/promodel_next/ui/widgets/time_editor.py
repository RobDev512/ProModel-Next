"""Asistente de tiempos con vista previa independiente de la simulación."""
import math
import random
import re
from PySide6.QtCore import Qt,QRectF
from PySide6.QtGui import QColor,QPainter
from PySide6.QtWidgets import (QDialog,QWidget,QPushButton,QLabel,QLineEdit,
    QHBoxLayout,QVBoxLayout,QFormLayout,QMessageBox)
from .gallery import Selector
from .distribution_picker import CARDS, DistributionPicker
from ...motor.simulador import _tiempo,_unidad,muestra_tiempo
from ...motor.distribuciones import PARAMETROS

FAMILIES = {
    "": ("Fijo",("Duración",),"5","El mismo tiempo en cada repetición."),
    "E": ("Exponencial",("Media",),"5","La media es el tiempo esperado entre eventos."),
    "U": ("Uniforme",("Mínimo","Máximo"),"2,6","Todos los tiempos del intervalo son igualmente probables."),
    "TRI": ("Triangular",("Mínimo","Moda","Máximo"),"2,4,8","La moda es el tiempo más probable."),
    "N": ("Normal positiva",PARAMETROS["N"],"5,1","Media y desviación antes del truncamiento. Se vuelven a sortear tiempos no positivos."),
    "GAMMA": ("Gamma",PARAMETROS["GAMMA"],"2,2","Forma sin unidades. Media = forma × escala."),
    "WEIBULL": ("Weibull",PARAMETROS["WEIBULL"],"2,5","Primero la forma sin unidades y después la escala de tiempo."),
    "LOGN": ("Lognormal",PARAMETROS["LOGN"],"4,0.35","Mediana en la unidad elegida. La dispersión del logaritmo natural no lleva unidades."),
}
UNITS = {"seg":1/60,"min":1,"h":60,"d":1440}
if tuple(card[0] for card in CARDS)!=tuple(FAMILIES):
    raise RuntimeError("La galería debe seguir el orden de FAMILIES.")


class Histogram(QWidget):
    def __init__(self):
        super().__init__()
        self.setFixedHeight(135)
        self.values = []

    def paintEvent(self,event):
        q = QPainter(self)
        try:
            q.setRenderHint(QPainter.Antialiasing)
            q.setPen(Qt.NoPen)
            q.setBrush(QColor("#101b30"))
            q.drawRoundedRect(self.rect(),9,9)
            if not self.values:
                return
            lo,hi = min(self.values),max(self.values)
            bins = [0]*20
            for x in self.values:
                bins[min(19,int((x-lo)/(hi-lo)*20)) if hi>lo else 10]+=1
            width = (self.width()-28)/20
            q.setBrush(QColor("#38cfbd"))
            for i,n in enumerate(bins):
                height = 88*n/max(bins)
                if n:
                    q.drawRoundedRect(QRectF(14+i*width,103-height,width-3,height),3,3)
            q.setPen(QColor("#c8d9ec"))
            area = self.rect().adjusted(14,104,-14,-3)
            q.drawText(area,Qt.AlignCenter if lo==hi else Qt.AlignLeft|Qt.AlignVCenter,f"{lo:.4g}")
            if hi!=lo:
                q.drawText(area,Qt.AlignRight|Qt.AlignVCenter,f"{hi:.4g}")
        finally:
            q.end()


class TimeEditor(QDialog):
    def __init__(self,parent,expression,base,positive=False):
        super().__init__(parent)
        self.setWindowTitle("Distribución de tiempo")
        self.setFixedWidth(510)
        self.positive = positive
        layout = QVBoxLayout(self)
        layout.setSizeConstraint(QVBoxLayout.SetNoConstraint)  # fit_height fija el alto
        layout.setContentsMargins(20,18,20,18)
        layout.setSpacing(10)
        form = QFormLayout()
        form.setLabelAlignment(Qt.AlignLeft|Qt.AlignVCenter)
        layout.addLayout(form)
        self.family = DistributionPicker([f"{f[0]}. {f[3]}" for f in FAMILIES.values()])
        self.unit = Selector()
        self.unit.addItems(["Segundos","Minutos","Horas","Días"])
        form.addRow("Distribución",self.family)
        form.addRow("Unidad",self.unit)
        self.fields = []
        for i in range(3):
            title,field = QLabel(),QLineEdit()
            field.setMaxLength(25)
            form.addRow(title,field)
            self.fields.append((title,field))
        self.form = form
        self.note = QLabel()
        self.note.setWordWrap(True)
        self.hist = Histogram()
        self.summary = QLabel()
        self.summary.setWordWrap(True)
        self.expression = QLabel()
        self.expression.setTextFormat(Qt.PlainText)
        self.expression.setWordWrap(True)
        self.expression.setStyleSheet("font-weight:bold;color:#78baff")
        for widget in (self.note,self.hist,self.summary,self.expression):
            layout.addWidget(widget)
        buttons = QHBoxLayout()
        buttons.addStretch()
        layout.addLayout(buttons)
        cancel = QPushButton("Cancelar")
        cancel.clicked.connect(self.reject)
        cancel.setAutoDefault(False)
        self.apply = QPushButton("Aplicar")
        self.apply.setDefault(True)
        self.apply.clicked.connect(self.accept)
        buttons.addWidget(cancel)
        buttons.addWidget(self.apply)
        m = re.fullmatch(r"(?:(\w+)\s*\(([^()]*)\)|([\d.]+))\s*([a-zí]*)",expression.strip(),re.I)
        key = (m[1] or "").upper() if m else ""
        if key not in FAMILIES or (expression.strip() and not m):
            raise ValueError("Este tiempo es una expresión o no se reconoce. Edítalo directamente en el campo.")
        self.family.setCurrentIndex(list(FAMILIES).index(key))
        factor = _unidad(m[4] if m and m[4] else base)
        self.unit.setCurrentIndex(list(UNITS.values()).index(factor))
        self.configure((m[2] or m[3]) if m else None)
        self.family.currentIndexChanged.connect(lambda _:self.configure())
        self.unit.currentIndexChanged.connect(self.preview)
        for _,field in self.fields:
            field.textChanged.connect(self.preview)

    def fit_titles(self):
        """La columna de etiquetas cabe con el nombre más largo de cualquier distribución."""
        names = {n for family in FAMILIES.values() for n in family[1]}
        for title,_ in self.fields:
            title.ensurePolished()
            metrics = title.fontMetrics()
            title.setMinimumWidth(max(metrics.horizontalAdvance(n) for n in names)+6)

    def configure(self,existing=None):
        self.key = list(FAMILIES)[self.family.currentIndex()]
        _,names,defaults,note = FAMILIES[self.key]
        self.note.setText(note)
        values = (existing or defaults).split(",")
        self.fit_titles()
        for i,(title,field) in enumerate(self.fields):
            self.form.setRowVisible(field,i<len(names))
            if i<len(names):
                title.setText(names[i])
                field.blockSignals(True)
                field.setText(values[i].strip() if i<len(values) else "")
                field.blockSignals(False)
        self.preview()
        self.fit_height()

    def fit_height(self,grow=False):
        """Un solo cambio de tamaño con el alto exacto; evita que Windows corrija la petición."""
        layout = self.layout()
        layout.invalidate()
        layout.activate()
        height = layout.totalHeightForWidth(self.width())
        if height != self.height() and (not grow or height > self.height()):
            self.setFixedHeight(height)

    def preview(self,*_):
        unit,factor = list(UNITS.items())[self.unit.currentIndex()]
        count = len(FAMILIES[self.key][1])
        args = [f.text().strip() for _,f in self.fields[:count]]
        expr = (f"{self.key}({', '.join(args)})" if self.key else args[0])+" "+unit
        self.hist.values = []
        self.apply.setEnabled(False)
        try:
            if not all(re.fullmatch(r"(?:[0-9]+(?:\.[0-9]+)?|\.[0-9]+)",a) for a in args):
                raise ValueError("Escribe un número por campo. Usa punto decimal.")
            params = _tiempo(expr,1,positivo=self.positive)
            rng = random.Random(42)
            values = [muestra_tiempo(params,rng)/factor for _ in range(512)]
            if not all(math.isfinite(x) for x in values):
                raise ValueError("Parámetros fuera de rango.")
        except (ValueError,ArithmeticError) as error:
            self.summary.setText(str(error))
            self.expression.clear()
        else:
            self.hist.values = values
            self.summary.setText(f"512 muestras · Media muestral {sum(values)/512:.4g} {unit} · Semilla de vista previa 42")
            self.expression.setText(expr)
            self.apply.setEnabled(True)
        self.hist.update()
        self.fit_height(grow=True)


def split_time(text,role):
    text = text.strip()
    if role=="frecuencia":
        return "",text,""
    if role=="movimiento":
        if re.match(r"move\s+dist\b",text,re.I):
            raise ValueError("El traslado usa distancia y velocidad. Conserva MOVE DIST o limpia el campo para usar tiempo.")
        return "MOVE FOR ",re.sub(r"^move(?:\s+for)?\s+","",text,flags=re.I),""
    if not text:
        return "WAIT ","",""
    matches = list(re.finditer(r"(?:^|[;\n])[ \t]*(?:wait|use\s+(?:\d+\s+)?\w+\s+for)[ \t]+([^;\n]+)",text,re.I))
    if len(matches)!=1:
        raise ValueError("El asistente necesita una sola espera WAIT o USE. Edita las operaciones múltiples en el campo.")
    start,end = matches[0].span(1)
    return text[:start],text[start:end],text[end:]


def assist(parent,field,role):
    try:
        prefix,expr,suffix = split_time(field.text(),role)
        dialog = TimeEditor(parent,expr,parent.project.unidades_tiempo,role=="frecuencia")
    except ValueError as error:
        QMessageBox.warning(parent,"Distribución",str(error))
        return
    if dialog.exec() and dialog.apply.isEnabled():
        field.setText(prefix+dialog.expression.text()+suffix)
    dialog.deleteLater()

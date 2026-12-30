"""Lo que un modelo de ProModel trae además de sus tablas: arreglos, macros, subrutinas, distribuciones,
ciclos de arribo, tablas de funciones, transportadores, medidas y costos.

Igual que `tablas.py`, recibe los mismos datos del texto y del .mod.
"""
import math
import re

from ...models import cintas, logica
from .logica import limpiar, unidades

HORAS = {"seg": 3600, "sec": 3600, "min": 60, "hr": 1, "hor": 1, "hou": 1, "día": 1/24, "dia": 1/24, "day": 1/24}
NUMERO = r"[+-]?(?:\d+(?:\.\d*)?|\.\d+)"


def corto(valor):
    """Número sin decimales sobrantes."""
    valor = round(valor, 10)
    return int(valor) if valor == int(valor) and abs(valor) < 1e15 else valor


def calcular(texto):
    """Valor de una cuenta sencilla con números, o None."""
    texto = texto.strip()
    if re.fullmatch(NUMERO, texto):
        return float(texto)
    if len(texto) > 200 or not re.fullmatch(r"[\d.+\-*/() ]+", texto) or "**" in texto or "//" in texto:
        return None
    try:
        valor = float(eval(texto, {"__builtins__": {}}))  # Solo dígitos, signos y paréntesis.
    except (SyntaxError, ValueError, TypeError, ZeroDivisionError, OverflowError):
        return None
    return valor if math.isfinite(valor) else None


def promedio(texto):
    """Media de un número o de una distribución de ProModel, y si era al azar."""
    valor = calcular(texto)
    if valor is not None:
        return valor, False
    m = re.fullmatch(rf"\s*(E|N|U|L|ER)\s*\(\s*({NUMERO})\s*(?:,[^()]*)?\)\s*", texto, re.I)
    if m:
        return float(m[2]), True  # En ProModel, el primer parámetro de todas ellas es la media.
    m = re.fullmatch(rf"\s*T\s*\(\s*({NUMERO})\s*,\s*({NUMERO})\s*,\s*({NUMERO})\s*(?:,[^()]*)?\)\s*", texto, re.I)
    return (sum(map(float, m.groups()))/3, True) if m else (None, True)


def repartir(partes, total):
    """Enteros proporcionales a `partes` que suman `total`."""
    suma = math.fsum(partes)
    exactos = [p*total/suma for p in partes]
    enteros = [math.floor(x+1e-9) for x in exactos]
    for i in sorted(range(len(partes)), key=lambda i: enteros[i]-exactos[i])[:total-sum(enteros)]:
        enteros[i] += 1
    return enteros


class Catalogos:
    """Parte de `Traslado`: usa su proyecto, sus notas y sus nombres."""

    def fijar(self, texto):
        """Sustituye macros y valores iniciales. Si queda una cuenta, entrega su resultado."""
        try:
            nuevo = logica.expandir_texto(self.p.macros, texto)
        except ValueError:
            return texto

        def valor(m):
            clave = m[1].casefold()
            for n, d in self.p.variables.items():
                if n.casefold() == clave and not m[2]:
                    return str(d["inicial"])
            for n, d in self.p.arreglos.items():
                if n.casefold() == clave and m[2]:
                    indices = [int(i) for i in m[2].split(",")]
                    if len(indices) == len(d["dimensiones"]) and all(1 <= i <= n for i, n in zip(indices, d["dimensiones"])):
                        lugar = 0
                        for i, n in zip(indices, d["dimensiones"]):
                            lugar = lugar*n+i-1
                        return str(d["inicial"][lugar if len(d["inicial"]) > 1 else 0])
            return m[0]
        numero = calcular(re.sub(r"([^\W\d]\w*)(?:\s*\[([\d,\s]+)\])?", valor, nuevo))
        return str(corto(numero)) if numero is not None else nuevo

    def numero(self, texto, omision=None):
        valor = calcular(self.fijar(texto))
        return omision if valor is None else valor

    def duracion(self, texto):
        """Minutos de un tiempo fijo, con unidad o sin ella."""
        m = re.fullmatch(r"(.*?)\s*((?:seg|sec|min|hr|hor|hou|d|día|dia)[^\W\d]*)?\s*", self.fijar(unidades(texto)), re.I | re.S)
        valor, unidad = calcular(m[1]), (m[2] or "").casefold()[:3]
        return None if valor is None else valor*(60/HORAS.get(unidad, 1/24) if unidad else self.base)

    # Lógica ------------------------------------------------------------------
    def macros(self, filas):
        for nombre, texto in filas:
            self.p.macros[self.nombre(nombre, "macro")] = limpiar(texto, None, self.omitidas)

    def arreglos(self, filas):
        """filas: (nombre, dimensiones, tipo)."""
        for nombre, dimensiones, tipo in filas:
            clase = {"integer": "Entera", "entero": "Entera", "real": "Real"}.get(tipo.casefold())
            if clase is None or not 1 <= len(dimensiones) <= 3 or not all(dimensiones) or math.prod(dimensiones) > logica.MAX_CASILLAS:
                self.nota(f"El arreglo {nombre} no se importó. Aquí tienen de una a tres dimensiones y hasta {logica.MAX_CASILLAS:,} casillas.")
                continue
            self.p.arreglos[self.nombre(nombre, "arreglo")] = dict(tipo=clase, dimensiones=list(dimensiones), inicial=[0])

    def subrutinas(self, filas):
        """filas: (nombre, parámetros con su tipo, lógica)."""
        for nombre, parametros, texto in filas:
            nuevos = [[n, "Entera" if t.casefold() in ("integer", "entero") else "Real"] for n, t in parametros]
            texto = limpiar(texto, None, self.omitidas)
            ocupados = {n.casefold() for n in self.usados()}
            for p in nuevos:
                if p[0].casefold() in ocupados or self.reservada(p[0]):
                    texto = re.sub(rf"(?i)(?<!\w){re.escape(p[0])}(?!\w)", p[0]+"_", texto)
                    p[0] += "_"
            self.p.subrutinas[self.nombre(nombre, "subrutina")] = dict(parametros=nuevos, texto=texto)

    def distribuciones(self, filas):
        """filas: (nombre, tipo, acumulada, puntos de porcentaje y valor)."""
        for nombre, tipo, acumulada, puntos in filas:
            valores = [[calcular(self.fijar(x)) for x in punto] for punto in puntos]
            datos = dict(tipo=tipo or "Discreta", acumulada=acumulada, puntos=[[corto(a), corto(b)] for a, b in valores if None not in (a, b)])
            try:
                if any(None in v for v in valores):
                    raise ValueError("alguno de sus valores no es un número")
                logica.REVISAR["distribuciones"](nombre, datos)
            except ValueError as error:
                self.nota(f"La distribución {nombre} no se importó: {str(error).removeprefix(f'«{nombre}»: ')}")
                continue
            self.p.distribuciones[self.nombre(nombre, "distribucion")] = datos

    def funciones(self, filas):
        """Una tabla de ProModel une sus puntos con rectas. Aquí es una subrutina que hace esa cuenta."""
        for nombre, puntos in filas:
            valores = [(calcular(self.fijar(a)), calcular(self.fijar(b))) for a, b in puntos]
            if not valores or any(None in v for v in valores) or any(a[0] >= b[0] for a, b in zip(valores, valores[1:])):
                self.nota(f"La tabla de funciones {nombre} no se importó, porque no son números en orden.")
                continue
            lineas = [f"IF Dato <= {corto(valores[0][0])} THEN RETURN {corto(valores[0][1])}"]
            for (x0, y0), (x1, y1) in zip(valores, valores[1:]):
                pendiente = (y1-y0)/(x1-x0)
                cuenta = f"{corto(y0)}" if not pendiente else f"{corto(y0)} {'+' if pendiente > 0 else '-'} (Dato - {corto(x0)}) * {corto(abs(pendiente))}"
                lineas.append(f"IF Dato <= {corto(x1)} THEN RETURN {cuenta.replace('- -', '+ ')}")
            lineas.append(f"RETURN {corto(valores[-1][1])}")
            nuevo = self.nombre(nombre, "tabla")
            self.p.subrutinas[nuevo] = dict(parametros=[["Dato", "Real"]], texto="\n".join(lineas))
            self.nota(f"La tabla de funciones {nombre} pasa a ser una subrutina que da los mismos valores.")

    def ciclos(self, filas):
        """filas: (nombre, por cantidad, acumulada, tramos de hora y valor). Se completan al leer sus arribos."""
        self.guardados = {n.casefold(): (n, *resto) for n, *resto in filas}
        for a in self.p.arribos:
            cantidad, _, ciclo = a["cantidad"].partition(";")
            if ciclo.strip():
                self.aplicar_ciclo(a, cantidad.strip(), ciclo.strip())

    def aplicar_ciclo(self, a, cantidad, ciclo):
        lugar, dato = f"{a['entidad']} en {a['locacion']}", self.guardados.get(ciclo.casefold())
        a["cantidad"] = "1"
        total, azar = promedio(self.fijar(cantidad or "1"))
        cada = self.duracion(a["frecuencia"] or "0")
        if dato is None or total is None or cada is None:
            self.nota(f"El ciclo {ciclo} de {lugar} no se importó. Créalo en Arribos, Ciclos de arribo.")
            return
        nombre, por_cantidad, acumulada, tramos = dato
        horas, valores = [self.numero(h) for h, _ in tramos], [promedio(self.fijar(v)) for _, v in tramos]
        azar = azar or any(x for _, x in valores)
        valores = [v for v, _ in valores]
        if None in horas or None in valores or not valores:
            self.nota(f"El ciclo {ciclo} de {lugar} no se importó, porque alguno de sus tramos no es un número.")
            return
        if acumulada:
            valores = [b-c for b, c in zip(valores, [0, *valores])]
        minutos = [(b-c)*60 for b, c in zip(horas, [0, *horas])]
        if por_cantidad:
            enteros = [round(v*total) for v in valores]
        else:
            enteros = repartir(valores, round(total)) if math.fsum(valores) > 0 else []
        filas = [[corto(m), n] for m, n in zip(minutos, enteros)]
        falta = cada-math.fsum(minutos)
        if falta > 1e-6:
            filas.append([corto(falta), 0])  # Tiempo sin llegadas hasta que empieza el ciclo siguiente.
        from ...models import ciclos as modelo
        nuevo = re.sub(r"\W+", " ", nombre).strip()[:36]
        n = 1
        while nuevo in self.p.ciclos and self.p.ciclos[nuevo]["tramos"] != filas:
            n += 1
            nuevo = re.sub(r"\W+", " ", nombre).strip()[:36]+f" {n}"
        datos = dict(azar=False, tramos=filas)
        try:
            modelo.validar_ciclo(nuevo, datos)
        except ValueError as error:
            self.nota(f"El ciclo {ciclo} de {lugar} no se importó: {error}")
            return
        self.p.ciclos[nuevo] = datos
        a["frecuencia"] = modelo.cita(nuevo)
        if azar:
            self.nota(f"En el ciclo {ciclo}, la cantidad «{cantidad}» cambia al azar en ProModel. Aquí llega siempre su promedio.")

    # Transportadores, medidas y costos --------------------------------------------
    def bandas(self, filas):
        """filas: (locación, datos del transportador o None)."""
        ids = {l["nombre"]: l for l in self.p.locaciones}
        for nombre, banda in filas:
            if not banda or nombre not in ids:
                continue
            largo, velocidad = (self.numero(banda[c]) for c in ("largo", "velocidad"))
            if not largo or not velocidad or min(largo, velocidad) <= 0:
                self.nota(f"{nombre} es un transportador sin largo o velocidad fijos y quedó como una locación normal. Complétalo en Locaciones.")
                continue
            self.p.transportadores[ids[nombre]["id"]] = dict(largo=corto(largo), velocidad=corto(velocidad), acumula=banda["acumula"],
                                                            orientacion=banda["orientacion"])
            ids[nombre]["capacidad"] = self.fijar(ids[nombre]["capacidad"])

    def medidas(self, filas):
        """filas: (entidad, [largo, ancho]). Solo importan si hay transportadores."""
        if not self.p.transportadores:
            return
        ids = {e["nombre"]: e["id"] for e in self.p.entidades}
        for nombre, medida in filas:
            valores = [self.numero(m) for m in medida or ()]
            if nombre in ids and len(valores) == 2 and all(v and v > 0 for v in valores):
                cintas.guardar_medida(self.p, ids[nombre], *map(corto, valores))

    def por_hora(self, texto, lugar):
        """Costo por hora a partir de 15/hr, .5/min o 20."""
        texto = texto.strip()
        if not texto:
            return 0
        cuenta, _, unidad = texto.rpartition("/") if re.search(r"/\s*[^\W\d]+\s*$", texto) else (texto, "", "hr")
        valor, factor = self.numero(cuenta), HORAS.get(unidad.strip().casefold()[:3])
        if valor is None or factor is None or valor < 0:
            self.nota(f"El costo de {lugar}, «{texto}», no es un número y no se importó.")
            return 0
        return corto(valor*factor)

    def costos(self, recursos):
        """recursos: (nombre, costo por hora, costo por uso)."""
        for l in self.p.locaciones:
            valor = self.por_hora(l["costos"], l["nombre"])
            l["costos"] = str(valor) if valor else ""
        for e in self.p.entidades:
            valor = self.por_hora(e["costos"], e["nombre"])
            e["costos"] = str(valor) if valor else ""
        for nombre, hora, uso in recursos:
            nombre = self.cambios.get(nombre, nombre)
            if nombre in self.p.recursos:
                cintas.guardar_costo(self.p, nombre, self.por_hora(hora, nombre), self.por_hora(uso, nombre))

    def cantidades(self):
        """Los números que en ProModel pueden ser una macro o el valor inicial de una variable."""
        for l in self.p.locaciones:
            l["capacidad"] = self.fijar(l["capacidad"])
            l["unidades"] = self.fijar(l["unidades"])
        for e in self.p.entidades:
            e["velocidad"] = self.fijar(e["velocidad"])
        for a in self.p.arribos:
            nuevo = self.fijar(a["ocurrencias"])
            if nuevo != a["ocurrencias"] and calcular(nuevo) is not None and calcular(a["ocurrencias"]) is None:
                self.nota(f"{a['entidad']} en {a['locacion']}: las ocurrencias «{a['ocurrencias']}» pasan a ser {nuevo}, su valor al empezar.")
            a["ocurrencias"] = nuevo

"""Escribe un proyecto como modelo de ProModel 2016 (.mod).

Usa la descripción de `formato_mod` y traduce al revés lo que convierte el importador: distribuciones, unidades,
nombres y reglas. Devuelve también avisos con lo que ProModel no tiene o se escribe de otra forma.

Los 16 bytes que siguen a la marca son un sello con el que ProModel reconoce los archivos que guardó él mismo. Aquí
van en cero, sin imitarlo: el modelo abre, se simula y se imprime, pero ProModel no deja editarlo.
"""
import math
import re

from ..models import ciclos, logica, movimientos
from ..models.graphics import card_size, normal_place
from ..motor.simulador import validar
from . import formato_mod as mod
from .importers.catalogos import corto

# Palabras de ProModel que no pueden ser nombres.
RESERVADAS = set("""accum activate all and animate arraydims arraydimsize background begin bi break breakblk by calday caldom calhour calmin
calmonth calyear cap char clock close combine contents create day debug dec display do down downqty dtdelay dtleft dtlen dynplot e else
empty end endsim ent entity entqty er exit exp first for forlocation forresource format free freecap freeunits full g geo get getcost
getreplicationnum getresrate goto graphic group groupqty hr if iff in inc incentcost incloccost increscost inf infinite int ig join
jointly l last ln load loc locqty locstate log lu maparr match min mod most move n next not on open or order ownedresource p p5 p6 pause
percentop percentutil perm preemptor priority prompt rand random read real rename report res reset resetstats resource resqty return round
route sec send set setrate skip sound split sqrt stats stop t then timeleft times timesused to trace trunc turn u ungroup units unload
until use variable view w wait warmup while with wk write writeline xsub xwrite b bi min hr day if""".split())
UNIDADES = {**dict.fromkeys("d dia día días dias".split(), "day"), **dict.fromkeys("s seg segundo segundos".split(), "sec"),
            **dict.fromkeys("m min minuto minutos".split(), "min"), **dict.fromkeys("h hr hora horas".split(), "hr")}
MINUTOS = {"day": 1440, "hr": 60, "min": 1, "sec": 1/60}
TIEMPOS = {"Segundos": 1, "Minutos": 2, "Horas": 3, "Días": 4}
# Límites de la versión de estudiantes de ProModel 2016.
ESTUDIANTES = (("locaciones", 20, "locaciones"), ("entidades", 8, "tipos de entidad"), ("recursos", 8, "tipos de recurso"), ("atributos", 5, "atributos"))
# Figura propia y su número más parecido en la biblioteca PROMOD.GLB.
FIGURAS = {"coil": 1, "gear": 2, "box": 3, "load": 4, "pallet": 5, "pipe": 6, "worker": 7, "trailer": 12, "van": 13, "forklift": 14,
           "pallet_jack": 15, "agv": 16, "factory": 17, "office": 18, "warehouse": 19, "cnc": 20, "lathe": 21, "inspection": 23, "drill": 24,
           "press": 25, "saw": 26, "station": 28, "computer": 29, "motor": 30, "car": 31, "drum": 32, "supervisor": 34, "crane": 35, "robot": 36}
BIBLIOTECA = r"C:\Program Files (x86)\ProModel Corporation\ProModel\9.3\Graphics\PROMOD.GLB"
LETRA = bytes.fromhex("f0ffffff00000000000000000000000090010000000000000302012241"
                      "7269616c").ljust(60, b"\0")  # Arial de 16 puntos.
ESCALA, MARGEN, PIES = .5, 60, 7  # Un pie son 7 puntos en el lienzo de ProModel.
COLOR_CONTADOR = bytes.fromhex("ffff000006000000ff00000000000104")  # Amarillo sobre negro, seis cifras.
VERDE = bytes.fromhex("8080800000000000140000")


def exportar(proyecto, corrida=None):
    """(bytes del archivo, avisos). Lanza ValueError si el modelo todavía no se puede simular.

    corrida: duración y calentamiento en minutos, y réplicas. Sin ella se usa lo que diga el proyecto, u 8 horas.
    """
    validar(proyecto)
    return Exportador(proyecto).archivo(corrida)


def _numero(texto):
    return float(texto) if re.fullmatch(r"\s*[+-]?(?:\d+(?:\.\d*)?|\.\d+)\s*", texto) else None


def _escribir(valor):
    return f"{corto(round(valor, 6))}"


def _argumentos(texto, inicio):
    nivel, partes, desde = 0, [], inicio+1
    for i in range(inicio, len(texto)):
        nivel += (texto[i] in "([")-(texto[i] in ")]")
        if not nivel:
            return [*partes, texto[desde:i]], i+1
        if texto[i] == "," and nivel == 1:
            partes.append(texto[desde:i])
            desde = i+1
    raise ValueError(f"Falta cerrar un paréntesis en «{texto}».")


class Exportador:
    def __init__(self, proyecto):
        self.p, self.avisos = proyecto, []
        self.nombres, self.usados = {}, set()
        for tabla in ("entidades", "locaciones"):
            for fila in getattr(proyecto, tabla):
                self.nombrar(fila["nombre"], tabla)
        for clase in ("recursos", "redes", "variables", "atributos", "arreglos", "subrutinas", "macros", "distribuciones", "ciclos"):
            for nombre in getattr(proyecto, clase):
                self.nombrar(nombre, clase)
        cambiados = {a: b for (_, a), b in self.nombres.items() if a != b}
        if cambiados:
            self.aviso("ProModel no admite espacios ni acentos en los nombres: "
                       + ", ".join(f"«{a}» se llama {b}" for a, b in list(cambiados.items())[:12])+("…" if len(cambiados) > 12 else "")+".")
        propios = {a.casefold(): b for a, b in cambiados.items()}
        # En la lógica, un nombre con espacios va entre comillas.
        self.patron = re.compile(r'"([^"]*)"|(?<![\w.])('+"|".join(sorted(map(re.escape, propios), key=len, reverse=True))+r")(?!\w)", re.I) if propios else None
        self.propios = propios
        self.macros = {self.nombre("macros", n): self.logica(t) for n, t in proyecto.macros.items()}

    def aviso(self, texto):
        if texto not in self.avisos:
            self.avisos.append(texto)

    # Nombres y lógica -------------------------------------------------------------
    def nombrar(self, original, clase):
        import unicodedata
        plano = unicodedata.normalize("NFKD", original).encode("ascii", "ignore").decode()
        nuevo = re.sub(r"\W+", "_", plano).strip("_") or clase[:3]
        if not nuevo[0].isalpha():
            nuevo = "N"+nuevo
        base, n = nuevo[:70], 1
        nuevo = base
        while nuevo.casefold() in RESERVADAS or nuevo.casefold() in self.usados:
            n += 1
            nuevo = f"{base}_{n}"
        self.usados.add(nuevo.casefold())
        self.nombres[clase, original] = nuevo

    def nombre(self, clase, original):
        return self.nombres[clase, original]

    def renombrar(self, texto):
        def cambio(m):
            if m[1] is not None:
                clave = m[1].casefold()
                return self.propios.get(clave, m[1] if re.fullmatch(r"\w+", m[1]) else m[0])
            return self.propios[m[2].casefold()]
        texto = self.patron.sub(cambio, texto) if self.patron else texto
        return re.sub(r'(?i)(\b(?:CONTENTS|CAP|FREECAP)\s*\(\s*)"(\w+)"', r"\1\2", texto)

    def distribuciones(self, texto):
        salida, i = [], 0
        for m in iter(lambda: re.compile(r"(?<![\w.])(U|TRI|GAMMA|WEIBULL|LOGN|MIN|MAX)\s*\(", re.I).search(texto, i), None):
            salida.append(texto[i:m.start()])
            partes, i = _argumentos(texto, m.end()-1)
            nombre, partes = m[1].upper(), [self.distribuciones(x).strip() for x in partes]
            valores = [_numero(x) for x in partes]
            if nombre == "U":
                a, b = partes
                partes = [_escribir((valores[0]+valores[1])/2), _escribir((valores[1]-valores[0])/2)] if None not in valores else [f"(({a})+({b}))/2", f"(({b})-({a}))/2"]
            elif nombre == "LOGN":
                if None in valores:
                    self.aviso(f"LOGN({', '.join(partes)}) usa nombres. ProModel pide la media y la desviación: corrígelo allá.")
                else:
                    media = valores[0]*math.exp(valores[1]**2/2)
                    partes = [_escribir(media), _escribir(media*math.sqrt(math.exp(valores[1]**2)-1))]
            elif nombre in ("MIN", "MAX"):
                self.aviso(f"ProModel no tiene la función {nombre}. Cámbiala allá por un IF.")
            salida.append(f"{dict(TRI='T', GAMMA='G', WEIBULL='W', LOGN='L').get(nombre, nombre)}({', '.join(partes)})")
        return "".join(salida)+texto[i:]

    def tiempo(self, texto):
        """Un tiempo completo: 5 min, E(3) h, Peso * 2 seg."""
        m = re.fullmatch(rf"(.*[\w)\]])\s+({'|'.join(sorted(UNIDADES, key=len, reverse=True))})\s*|(.*[\d)])({'|'.join(sorted(UNIDADES, key=len, reverse=True))})\s*", texto, re.I | re.S)
        if m and not re.fullmatch(r"(?i).*\b(?:AS|TO|GET|FREE|ON|WITH)", m[1] or ""):
            texto = f"{(m[1] or m[3]).rstrip()} {UNIDADES[(m[2] or m[4]).lower()]}"
        return self.logica(texto)

    def logica(self, texto):
        """Expresiones: nombres, distribuciones, operadores y unidad del reloj."""
        texto = self.distribuciones(self.renombrar(texto))
        texto = re.sub(r"(?i)(\bCLOCK\s*\(\s*)([a-zí]+)(\s*\))", lambda m: m[1]+UNIDADES.get(m[2].lower(), m[2])+m[3], texto)
        return re.sub(r"(?i)(?<=[\s)])MOD(?=[\s(])", "@", texto).replace("^", "**")

    def instrucciones(self, texto):
        """Operación o lógica, una instrucción en cada renglón."""
        lineas = []
        for linea in re.split(r";[ \t]*|\n", re.sub(r"(?i)(?<!\w)(END)[ \t]+(?=\w)", r"\1\n", texto)):
            if not linea.strip():
                continue
            m = re.fullmatch(r"(?is)(.*?(?<!\w)(?:WAIT|FOR)\s+)(?!UNTIL\b)(.+?)((?:\s+(?:END|ELSE|THEN\s+FREE)(?!\w).*)?)", linea)
            linea = self.logica(m[1])+self.tiempo(m[2].strip())+self.instrucciones_extra(m[3]) if m else self.logica(linea)
            espera = re.fullmatch(r"(?is)(.*?)(?<!\w)WAIT\s+UNTIL\s+(.*\w\s*\(.*)", linea)
            if espera:
                linea = f"{espera[1]}WHILE NOT ({espera[2].strip()}) DO WAIT 0.1 min"
                self.aviso("ProModel no admite funciones en WAIT UNTIL. Esa espera revisa su condición cada 0.1 minutos.")
            if re.search(r"(?i)(?<!\w)RETURN(?!\w)", linea):  # ProModel no acepta una macro después de RETURN.
                inicio, orden, resto = re.fullmatch(r"(?is)(.*?(?<!\w)RETURN)(\s*)(.*)", linea).groups()
                linea = inicio+orden+logica.expandir_texto(self.macros, resto)
            linea = re.sub(r"(?i)(?<!\w)UNLOAD\s*$", "UNLOAD GROUPQTY()", linea.rstrip())
            lineas.append(linea)
        return lineas

    def instrucciones_extra(self, texto):
        return " "+" ".join(self.instrucciones(texto.strip())) if texto.strip() else ""

    # Tablas ------------------------------------------------------------------------
    def indice(self, tabla, nombre):
        return next(i for i, f in enumerate(getattr(self.p, tabla), 1) if f["nombre"] == nombre)

    def lugares(self):
        """Esquina de cada locación en el lienzo de ProModel."""
        p, claves = self.p, []
        for i in range(len(p.locaciones)):
            claves.append(p.posiciones_graficas.get(p.clave_grafica("location", i)) or normal_place(i))
        nodos = [n for r in p.redes.values() for n in r["nodos"].values()]
        # ProModel muestra cada variable en un solo lugar.
        self.contadores = {d["text"]: d for d in reversed(p.decoraciones) if d["kind"] == "Variable"}
        puntos = claves+nodos+[(d["x"], d["y"]) for d in self.contadores.values()]
        x0, y0 = min(c[0] for c in puntos), min(c[1] for c in puntos)
        self.mover = lambda x, y: (round((x-x0)*ESCALA)+MARGEN, round((y-y0)*ESCALA)+MARGEN)
        ancho, alto = card_size(None)
        self.ancho, self.alto = round(ancho*ESCALA), round(alto*ESCALA)
        return [self.mover(*c) for c in claves]

    def contador(self, nombre):
        d = self.contadores.get(nombre)
        if d is None:
            return {}
        x, y = self.mover(d["x"], d["y"])
        return dict(hay=1, grafico=dict(tipo=mod.CONTADOR, fuente=LETRA, color=COLOR_CONTADOR, x=x, y=y, x2=x+round(d["w"]*ESCALA),
                                        y2=y+round(d["h"]*ESCALA), fin=bytes(3)))

    def figura(self, identidad, normal):
        return FIGURAS.get(self.p.figuras.get(identidad), normal)

    def entidades(self):
        filas = []
        for i, e in enumerate(self.p.entidades):
            largo, ancho = self.p.medidas.get(e["id"], (2, 2))
            filas.append(dict(nombre=self.nombre("entidades", e["nombre"]), velocidad=e["velocidad"].strip() or "150", costo=e.get("costos", "").strip(),
                              treinta=30, indice=i, estadistica=3, graficos=[dict(hay=1, tipo=mod.FIGURA, ancho_pies=4., alto_pies=4.,
                              figura=self.figura(e["id"], 3), largo_real=str(largo), ancho_real=str(ancho))]))
        return filas

    def paros(self, ficha, termina, campo):
        """Fallas de una ficha en la forma de ProModel."""
        filas = []
        for f in ficha["fallas"]:
            if (f["base"] == "uso") != (campo == "uso"):
                continue
            cada, dura = self.tiempo(f["cada"]), self.tiempo(f["dura"])
            if f["base"] == "reloj" and f.get("desde", "fin") != "inicio":
                cada = self.sumar(cada, dura)
            filas.append(dict(logica=[f"WAIT {dura}"], cada=cada, primera=self.tiempo(f["cada"]), prioridad="99" if termina else "100"))
        return filas

    def sumar(self, a, b):
        """ProModel cuenta desde que empezó la falla anterior: a su frecuencia se le suma la reparación."""
        partes = [re.fullmatch(r"(.*?)(?:\s+(day|hr|min|sec))?", x) for x in (a, b)]
        base = {v: k for k, v in dict(sec="Segundos", min="Minutos", hr="Horas", day="Días").items()}[self.p.unidades_tiempo]
        unidad = partes[0][2] or base
        factor = MINUTOS[partes[1][2] or base]/MINUTOS[unidad]
        segunda = partes[1][1] if factor == 1 else f"({partes[1][1]})*{factor:.10g}"
        return f"{partes[0][1]}+{segunda} {unidad}"

    def locaciones(self, lugares):
        p, filas = self.p, []
        fichas = p.disponibilidad["locaciones"]
        for i, (l, (x, y)) in enumerate(zip(p.locaciones, lugares)):
            nombre, banda = self.nombre("locaciones", l["nombre"]), p.transportadores.get(l["id"])
            if banda:
                figura = dict(tipo=mod.BANDA, estilo=3, velocidad=str(banda["velocidad"]), largo=str(banda["largo"]), banda=1, acumula=int(banda["acumula"]),
                              transversal=int(banda["orientacion"] == "ancho"), puntos=[dict(x=x, y=y+self.alto//2), dict(x=x+self.ancho, y=y+self.alto//2)], color=VERDE)
                graficos = [figura]
            else:
                graficos = [dict(tipo=mod.FIGURA, ancho_pies=self.ancho/PIES, alto_pies=self.alto/PIES, figura=self.figura(l["id"], 28), x0=x, y0=y, x=x, y=y),
                            dict(tipo=mod.PUNTO, x=x+self.ancho//2, y=y+self.alto-10)]
            graficos.append(dict(tipo=mod.ROTULO, fuente=LETRA, texto=l["nombre"].encode("cp1252", "ignore").decode("cp1252"), color=bytes.fromhex("ffffff00000000000101"),
                                 x=x, y=y+self.alto+4, x2=x+self.ancho, y2=y+self.alto+26, marco=bytes.fromhex("000000000200000000000000"), letras=len(l["nombre"]), c=2, d=1))
            ficha = fichas.get(l["id"], dict(fallas=[]))
            fila = dict(nombre=nombre, capacidad=l["capacidad"].strip(), costo=l.get("costos", "").strip(), unidades=1, estadistica=3, salida=1, entrada=1, indice=i,
                        hay=1, graficos=graficos, x=x, y=y, ancho=self.ancho, alto=self.alto+26,
                        **{f"paros_{c}": self.paros(ficha, ficha.get("termina", False), c) for c in ("reloj", "uso")})
            filas.append(dict(fila, costo_unidad=3 if fila["costo"] else 0, salida=2 if banda else 1))  # Una banda siempre es FIFO.
        return filas

    def arribos(self):
        filas, iniciales = [], [f"{self.nombre('atributos', n)} = {corto(d['inicial'])}" for n, d in self.p.atributos.items() if d["inicial"]]
        for a in self.p.arribos:
            citado = ciclos.citado(a["frecuencia"])
            frecuencia, ciclo = self.tiempo(a["frecuencia"]), 0
            if citado:
                propio = ciclos.buscar(self.p, citado)
                ciclo = list(self.p.ciclos).index(propio)+1
                frecuencia = f"{corto(ciclos.duracion(self.p.ciclos[propio]))} min"
                self.aviso("ProModel reparte de otra forma las llegadas dentro de cada tramo de un ciclo. El total es el mismo.")
            filas.append(dict(entidad=self.indice("entidades", a["entidad"]), clase=1, locacion=self.indice("locaciones", a["locacion"]), frecuencia=frecuencia,
                              ocurrencias=a["ocurrencias"].strip(), cantidad=self.logica(a["cantidad"]), primera=self.tiempo(a["primera_vez"] or "0"),
                              logica=iniciales+self.instrucciones(a["logica"]), ciclo=ciclo))
        return filas

    def redes(self):
        filas, ids = [], {l["id"]: i for i, l in enumerate(self.p.locaciones, 1)}
        for nombre, red in self.p.redes.items():
            nodos = {n: i for i, n in enumerate(red["nodos"], 1)}
            puntos = {n: self.mover(x, y) for n, (x, y) in red["nodos"].items()}
            filas.append(dict(
                nombre=self.nombre("redes", nombre), por_velocidad=1, rebasa=1,
                fin=bytes((0, 0, 255, 0, 0, len(filas), 0, 1)),  # Color, número de red y, al final, que ProModel calcule los caminos.
                nodos=[dict(nombre=f"N{i}", x=puntos[n][0], y=puntos[n][1], indice=i-1) for n, i in nodos.items()],
                tramos=[dict(desde=nodos[t["desde"]], hasta=nodos[t["hasta"]], factor=_escribir(t["factor"]), distancia=_escribir(t["distancia"]), doble=int(t["doble"]),
                             puntos=[dict(x=puntos[t[c]][0], y=puntos[t[c]][1]) for c in ("desde", "hasta")]) for t in red["tramos"]],
                interfaces=[dict(locacion=ids[k], nodo=nodos[n], z=1) for k, n in red["accesos"].items()]))
        return filas

    def recursos(self):
        p, filas = self.p, []
        for i, (nombre, unidades) in enumerate(p.recursos.items()):
            m, c = p.moviles.get(nombre), p.costos_recursos.get(nombre, dict(hora=0, uso=0))
            ficha = p.disponibilidad["recursos"].get(nombre, dict(fallas=[]))
            fila = dict(nombre=self.nombre("recursos", nombre), uno="1", unidades=str(unidades), paros_reloj=self.paros(ficha, True, "reloj"),
                        graficos=[dict(hay=1, tipo=mod.FIGURA, ancho_pies=3., alto_pies=7., figura=FIGURAS.get(m["figura"] if m else "worker", 7))],
                        cargado="150", vacio="150", costo_hora=str(corto(c["hora"])) if c["hora"] else "", costo_uso=str(corto(c["uso"])) if c["uso"] else "",
                        costo_unidad=3 if c["hora"] or c["uso"] else 0, busca=1, estadistica=3)
            if m:
                red = list(p.redes).index(m["red"])+1
                base = list(p.redes[m["red"]]["nodos"]).index(m["base"])+1
                fila.update(red=red, base=base, descanso=base, fuera=base, recoger=_escribir(m["recoger"]*60), dejar=_escribir(m["dejar"]*60),
                            cargado=_escribir(m["cargado"]), vacio=_escribir(m["vacio"]), lugares=[dict(nodo=base, x=0, y=0)], regresa=int(m["regresa"]), elige=1)
            else:
                fila["lugares"] = [dict(nodo=0, x=20, y=60+60*i)]
            filas.append(fila)
        return filas

    def movimiento(self, fila):
        antes, traslado, despues = movimientos.separar(fila["movimiento"])
        traslado = traslado.strip()
        distancia = re.fullmatch(r"(?i)MOVE\s+DIST\s+([\d.]+)", traslado)
        if distancia:
            velocidad = next(e["velocidad"] for e in self.p.entidades if e["nombre"] == (fila["salida"] or fila["entidad"]))
            traslado = f"MOVE FOR {_escribir(float(distancia[1])/float(velocidad))} min"
        elif traslado and not re.match(r"(?i)MOVE\s+(?:FOR|ON|WITH)\b", traslado):
            traslado = "MOVE FOR "+re.sub(r"(?i)^MOVE\s+", "", traslado)
        if traslado.upper() == "MOVE FOR MOVE":
            traslado = ""
        return [*self.instrucciones(antes), *(self.instrucciones(traslado) if traslado else []), *self.instrucciones(despues)]

    def procesos(self, lugares):
        grupos, filas = {}, []
        for f in self.p.procesos:
            grupos.setdefault((f["entidad"], f["locacion"]), []).append(f)
        centro = [(x+self.ancho//2, y+self.alto//2) for x, y in lugares]
        for (entidad, locacion), rutas in grupos.items():
            origen, operacion = self.indice("locaciones", locacion), rutas[0]["operacion"]
            veces = "1"
            divide = re.search(r"(?i)(?:^|[;\n])\s*SPLIT\s+([^;\n]+?)\s*$", operacion)
            if divide and not re.search(r"(?i)\sAS\s", divide[1]):
                operacion, veces = operacion[:divide.start()], self.logica(divide[1])  # La ruta entrega las partes.
            condiciones, salidas = [], []
            for i, f in enumerate(rutas):
                if not f["destino"]:
                    continue
                regla = " ".join(f["regla"].split())
                clase = re.match(r"[A-Za-z]*", regla)[0].upper()
                ruta = dict(primera=int(not i), cantidad=veces if not i else "", probabilidad="0.000000", salida=self.indice("entidades", f["salida"] or entidad), salida_clase=1,
                            movimiento=self.movimiento(f), regla={v: k for k, v in mod.REGLAS.items()}.get(clase, 1))
                if clase == "ALT":
                    ruta["regla"] = 1
                elif clase == "PROB":
                    ruta["probabilidad"] = _escribir(float(re.search(r"[\d.]+", regla)[0])/100)
                elif clase == "IF":
                    ruta["condicion"] = self.logica(regla[2:].strip())
                    condiciones.append(ruta["condicion"])
                elif clase == "ELSE":
                    ruta.update(regla=10, condicion="NOT ("+" OR ".join(f"({c})" for c in condiciones)+")")
                x, y = centro[origen-1]
                if f["destino"].upper() == "EXIT":
                    ruta.update(final=1, puntos=[dict(x=x, y=y), dict(x=x+self.ancho, y=y)])
                else:
                    destino = self.indice("locaciones", f["destino"])
                    ruta.update(destino=destino, puntos=[dict(x=x, y=y), dict(x=centro[destino-1][0], y=centro[destino-1][1])])
                salidas.append(ruta)
            filas.append(dict(entidad=self.indice("entidades", entidad), clase=1, locacion=origen, logica=self.instrucciones(operacion), rutas=salidas))
        return filas

    def catalogos(self):
        p = self.p
        numero = {"Entera": 2, "Real": 4}
        inicial, arreglos = [], []
        for nombre, d in p.arreglos.items():
            dims, propio, saltos = d["dimensiones"], self.nombre("arreglos", nombre), []
            for i in range(len(dims)):
                saltos.append(math.prod(dims[i+1:]))
            arreglos.append(dict(nombre=propio, dimensiones=[dict(n=n, salto=s) for n, s in zip(dims, saltos)], casillas=math.prod(dims), tipo=numero[d["tipo"]]))
            for lugar in range(math.prod(dims)):
                valor = d["inicial"][lugar if len(d["inicial"]) > 1 else 0]
                if valor:
                    indices = [str(lugar//s % n+1) for n, s in zip(dims, saltos)]
                    inicial.append(f"{propio}[{','.join(indices)}] = {corto(valor)}")
        return dict(
            inicial=inicial, arreglos=arreglos,
            macros=[dict(nombre=self.nombre("macros", n), texto=self.instrucciones(t)) for n, t in p.macros.items()],
            subrutinas=[dict(nombre=self.nombre("subrutinas", n), logica=self.instrucciones(d["texto"]),
                             parametros=[dict(nombre=a, tipo=numero[b]) for a, b in d["parametros"]],
                             tipo=4 if re.search(r"(?i)(?<!\w)RETURN(?!\w)", d["texto"]) else 0) for n, d in p.subrutinas.items()],
            variables=[dict(nombre=self.nombre("variables", n), inicial=str(corto(d["inicial"])), tipo=numero[d["tipo"]], estadistica=3, **self.contador(n)) for n, d in p.variables.items()],
            atributos=[dict(nombre=self.nombre("atributos", n), clase=1, tipo=numero[d["tipo"]]) for n, d in p.atributos.items()],
            distribuciones=[dict(nombre=self.nombre("distribuciones", n), acumulada=int(d["acumulada"]), tipo=1 if d["tipo"] == "Discreta" else 2,
                                 filas=[dict(a=str(corto(a)), b=str(corto(b))) for a, b in d["puntos"]]) for n, d in p.distribuciones.items()],
            ciclos=[dict(nombre=self.nombre("ciclos", n), por_cantidad=1, filas=self.tramos(d["tramos"])) for n, d in p.ciclos.items()])

    @staticmethod
    def tramos(tramos):
        filas, hora = [], 0
        for minutos, cantidad in tramos:
            hora += minutos/60
            filas.append(dict(a=str(cantidad), b=_escribir(hora)))
        return filas

    def reloj(self):
        if not self.p.precision_reloj:
            self.aviso("ProModel redondea cada tiempo a su reloj. Se eligió 0.001 minutos.")
            return 4, 2
        paso, unidad = self.p.precision_reloj.split()
        return 1-round(math.log10(float(paso))), ["segundo", "minuto", "hora", "día"].index(unidad)+1

    def archivo(self, corrida=None):
        p = self.p
        for clase, maximo, texto in ESTUDIANTES:
            if len(getattr(p, clase)) > maximo:
                self.aviso(f"La versión de estudiantes de ProModel abre hasta {maximo} {texto} y este modelo tiene {len(getattr(p, clase))}.")
        asignados = [f for c in ("locaciones", "recursos") for f in p.disponibilidad[c].values() if f["turno"]]
        if asignados:
            self.aviso("Los turnos no se exportan. Créalos en ProModel con su editor de turnos y asígnalos allá.")
        if p.escenarios["casos"]:
            self.aviso("Los escenarios no se exportan.")
        if any(d["kind"] != "Variable" for d in p.decoraciones):
            self.aviso("Las figuras y textos de Decorar no se exportan.")
        finitas = {l["nombre"] for l in p.locaciones if l["capacidad"].strip().upper() != "INF"}
        justas = sorted({a["locacion"] for a in p.arribos} & finitas)
        if justas:
            self.aviso(f"ProModel pierde las llegadas que no caben. Aquí esperan afuera. Para que coincidan, da capacidad INF a {', '.join(justas)} o pon antes una fila.")
        lugares = self.lugares()
        precision, unidad = self.reloj()
        duracion, calentamiento, replicas = f"{p.duracion or 8} {UNIDADES.get(p.unidad_duracion.strip().lower(), 'hr')}", "", 1
        if corrida:
            total, inicio, replicas = corrida
            # ProModel cuenta el calentamiento aparte. Aquí es parte de la duración total.
            duracion, calentamiento = f"{_escribir(total-inicio)} min", f"{_escribir(inicio)} min" if inicio else ""
        titulo = p.nombre.encode("cp1252", "ignore").decode("cp1252")
        modelo = dict(
            firma=mod.FIRMA, titulo=titulo, duracion=duracion, calentamiento=calentamiento, replicas=str(replicas), tiempo=TIEMPOS[p.unidades_tiempo], precision=precision, reloj=unidad,
            biblioteca=BIBLIOTECA, h5=bytes.fromhex("0000000100000000010e0000000000000000000000"), distancia=2 if p.unidades_distancia == "Metros" else 1,
            h6=bytes.fromhex("00ffffff000e001300"), h7=bytes.fromhex("0000070080808000000000007b14ae47e17a843f000000000000f03f000000000000ff0000ff00000000000000000000000000803f"),
            h10=bytes.fromhex("01000004000000"), base="Baseline", h11=1, **self.catalogos(),
            entidades=self.entidades(), locaciones=self.locaciones(lugares), arribos=self.arribos(), redes=self.redes(), recursos=self.recursos(), procesos=self.procesos(lugares))
        s = mod.Escritor()
        mod.modelo(s, modelo)
        # Sin fondo, turnos ni escenarios.
        return bytes(s.salida)+mod.FIRMA+bytes(10)+b"\1"+bytes(12)+b"\1"+bytes(12), self.avisos

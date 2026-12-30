"""Pasa las tablas de un modelo de ProModel a un proyecto de esta app.

Trabaja igual con el texto y con el .mod: ambos lectores entregan las mismas tablas.
"""
import math
import re
from xml.etree import ElementTree

from ...models import logica, moviles, redes, simbolos, turnos
from .catalogos import Catalogos, corto, promedio
from .logica import limpiar, unidades

TIPOS = {"integer": "Entera", "entero": "Entera", "real": "Real"}
MINUTOS = {"seg": 1/60, "sec": 1/60, "min": 1, "hr": 60, "hor": 60, "hou": 60, "día": 1440, "dia": 1440, "day": 1440}


def minutos(texto, unidad="min"):
    """Minutos de un tiempo fijo como 120 Segundos."""
    m = re.fullmatch(r"\s*(\d*\.?\d+)\s*([^\W\d]*)\s*", texto)
    factor = MINUTOS.get((m[2] or unidad).casefold()[:3]) if m else None
    if factor is None:
        raise ValueError(f"No se reconoció el tiempo «{texto}».")
    return float(m[1])*factor


class Traslado(Catalogos):
    """Convierte cada tabla y reúne en `notas` lo que la persona debe saber."""

    def __init__(self, proyecto, carpeta=None):
        self.p, self.carpeta = proyecto, carpeta
        self.unidad = proyecto.unidades_tiempo or "min"
        self.base = MINUTOS.get(self.unidad.casefold()[:3], 1)  # Minutos de un tiempo escrito sin unidad.
        self.notas, self.omitidas, self.locales = [], set(), {}
        self.cambios = {}  # nombre original: nombre permitido
        self.hijas = {}  # unidad suelta, como Caja.2: su locación
        self.por_tiempo = set()  # redes medidas en tiempo

    def nota(self, texto):
        if texto not in self.notas:
            self.notas.append(texto)

    # Lógica y nombres ---------------------------------------------------
    def logica(self):
        for tabla, campos in (("procesos", ("operacion", "movimiento")), ("arribos", ("logica",))):
            for fila in getattr(self.p, tabla):
                for campo in campos:
                    fila[campo] = limpiar(fila[campo], self.locales, self.omitidas)
        for fila in self.p.procesos:  # En una operación, MOVE FOR es el tiempo de recorrer la locación.
            fila["operacion"] = re.sub(r"(?im)(?<!\w)MOVE\s+FOR(?!\w)", "WAIT", fila["operacion"])
        for fila in self.p.arribos:
            for campo in ("primera_vez", "frecuencia"):
                fila[campo] = unidades(fila[campo])

    def usados(self):
        return *self.p.recursos, *self.p.redes, *(n for clase in simbolos.CATALOGOS for n in getattr(self.p, clase))

    @staticmethod
    def reservada(nombre):
        return nombre.casefold() in simbolos.RESERVADAS | simbolos.NUEVAS

    def nombre(self, original, clase):
        """Un nombre que aquí es palabra reservada o ya se usa recibe un sufijo."""
        usados = {n.casefold() for n in self.usados()}
        nuevo = re.sub(r"\W", "_", original)
        if not re.match(r"[^\W\d]", nuevo):
            nuevo = clase+"_"+nuevo
        while self.reservada(nuevo) or nuevo.casefold() in usados:
            nuevo += "_"+clase
        if nuevo != original:
            self.cambios[original] = nuevo
            self.nota(f"«{original}» pasa a llamarse «{nuevo}», porque aquí ese nombre ya tiene otro uso.")
        return nuevo

    def renombrar(self):
        """Los nombres que cambiaron, en toda la lógica. Una palabra seguida de paréntesis es una función."""
        llamadas = {n.casefold() for clase in ("subrutinas", "distribuciones") for n in getattr(self.p, clase)}
        for original, nuevo in self.cambios.items():
            funcion = "" if nuevo.casefold() in llamadas else r"(?!\s*\()"
            patron = re.compile(rf"(?i)(?<!\w){re.escape(original)}(?!\w){funcion}")
            for _, registro, clave in simbolos.textos(self.p):
                registro[clave] = patron.sub(nuevo, registro[clave])

    # Tablas ---------------------------------------------------------------
    def variables(self, filas, atributos):
        """filas: (nombre, tipo, valor inicial). atributos: (nombre, tipo, clasificación)."""
        for nombre, tipo, inicial in filas:
            clase = TIPOS.get(tipo.casefold())
            if clase is None:
                self.nota(f"La variable {nombre} es de tipo {tipo} y no se importó.")
                continue
            valor = self.numero(inicial or "0")
            if valor is None:
                valor = 0.
                self.nota(f"La variable {nombre} empieza con «{inicial}». Aquí empieza en 0: escribe su valor en Variables y atributos.")
            self.p.variables[self.nombre(nombre, "variable")] = dict(tipo=clase, inicial=int(valor) if clase == "Entera" else valor)
        for nombre, tipo, clasificacion in atributos:
            clase = TIPOS.get(tipo.casefold())
            if clase and clasificacion.casefold()[:3] == "loc":
                self.atributo_de_locacion(nombre, clase)
                continue
            if clase is None or clasificacion.casefold()[:3] not in ("ent", ""):
                self.nota(f"El atributo {nombre} es de {clasificacion.lower() or tipo} y no se importó. Aquí los atributos son de cada entidad.")
                continue
            self.p.atributos[self.nombre(nombre, "atributo")] = dict(tipo=clase, inicial=0 if clase == "Entera" else 0.)
        existentes = {n.casefold() for n in (*self.p.variables, *self.p.atributos)}
        for nombre, clase in self.locales.items():
            if nombre.casefold() not in existentes:
                self.p.atributos[self.nombre(nombre, "local")] = dict(tipo=clase, inicial=0 if clase == "Entera" else 0.)
                self.nota(f"La variable local {nombre} pasa a ser un atributo. Funciona igual: cada entidad tiene la suya.")

    def atributo_de_locacion(self, nombre, clase):
        """Cada locación tiene su propio valor: aquí es un arreglo con una casilla por locación."""
        lugares = {l["nombre"]: i+1 for i, l in enumerate(self.p.locaciones)}
        nuevo = self.nombre(nombre, "arreglo")
        self.cambios.pop(nombre, None)  # Se cambia aquí, con su casilla.
        self.p.arreglos[nuevo] = dict(tipo=clase, dimensiones=[len(lugares)], inicial=[0])
        patron = re.compile(rf"(?i)(?<!\w){re.escape(nombre)}(?!\w)")
        for tabla, campos in (("procesos", ("operacion", "movimiento", "regla")), ("arribos", ("logica",))):
            for fila in getattr(self.p, tabla):
                for campo in campos:
                    fila[campo] = patron.sub(f"{nuevo}[{lugares.get(fila['locacion'], 1)}]", fila[campo])
        self.nota(f"{nombre} es un atributo de locación. Aquí es un arreglo con una casilla para cada locación, en su orden.")

    def redes(self, filas, interfaces):
        """filas: (red, tipo, medida, desde, hasta, sentido, valor, factor). interfaces: (red, nodo, locación)."""
        nombres = {l["nombre"].casefold(): l["id"] for l in self.p.locaciones}
        for original in dict.fromkeys(f[0] for f in filas):
            red = redes.nueva()
            for _, tipo, medida, desde, hasta, sentido, valor, factor in (f for f in filas if f[0] == original):
                por_tiempo = "elocidad" not in medida and "peed" not in medida
                largo = self.numero(valor or "0.001")
                if largo is None:
                    m = re.fullmatch(r"(.+?)\s*([^\W\d]+)?", unidades(valor))
                    largo, azar = promedio(self.fijar(m[1]))
                    if largo is not None and por_tiempo:
                        largo *= MINUTOS.get((m[2] or self.unidad).casefold()[:3], 1)/self.base
                    if largo is not None and azar:
                        self.nota(f"En la red {original}, el tiempo «{valor}» cambia al azar en ProModel. Aquí es siempre su promedio.")
                largo = largo or largo is not None and 0.001
                if largo is None:
                    raise ValueError(f"La red {original} tiene un tramo de «{valor}», que no es un número.")
                if por_tiempo:
                    # A 100 por minuto, una distancia de 100 dura un minuto.
                    largo, factor = largo*self.base*100, "1"
                    self.por_tiempo.add(original)
                if "no" in tipo.casefold().split() or "non" in tipo.casefold():
                    self.nota(f"En la red {original} de ProModel no se puede rebasar. Aquí sí, y los tiempos pueden ser menores.")
                for nodo in (desde, hasta):
                    red["nodos"].setdefault(nodo, None)
                red["tramos"].append(dict(desde=desde, hasta=hasta, distancia=float(largo), auto=False,
                                          doble=sentido.casefold().startswith("bi"), factor=self.numero(factor or "1", 1.)))
            for _, nodo, locacion in (i for i in interfaces if i[0] == original):
                locacion = self.hijas.get(locacion, locacion)
                if locacion.casefold() in nombres and nodo in red["nodos"]:
                    red["accesos"][nombres[locacion.casefold()]] = nodo
            self.p.redes[self.nombre(original, "red")] = red
        if self.por_tiempo:
            self.velocidades_por_tiempo()

    def velocidades_por_tiempo(self):
        """En una red medida en tiempo nadie usa su velocidad: todo se mueve a 100 por minuto."""
        cuales = ", ".join(sorted(self.por_tiempo))
        self.nota(f"La red {cuales} mide tiempos en ProModel. Aquí tiene las distancias que duran lo mismo a 100 por minuto.")
        nombres = {self.cambios.get(n, n).casefold() for n in self.por_tiempo}
        otras = {n.casefold() for n in self.p.redes}-nombres
        for e in self.p.entidades:
            textos = " ".join(f["movimiento"] for f in self.p.procesos if (f["salida"] or f["entidad"]) == e["nombre"]).casefold()
            usa = [{n for n in grupo if re.search(rf"(?<!\w)on\s+{re.escape(n)}(?!\w)", textos)} for grupo in (nombres, otras)]
            if usa[0]:
                e["velocidad"] = "100"
                if usa[1]:
                    self.nota(f"{e['nombre']} usa esa red y también {', '.join(sorted(usa[1]))}. Revisa su velocidad, que ahora es 100.")

    def dibujar_redes(self):
        """Los accesos quedan junto a su locación y los demás nodos, entre sus vecinos."""
        if not self.p.redes:
            return
        lugares = ubicaciones(self.p)
        for red in self.p.redes.values():
            nodos = dict.fromkeys(red["nodos"])
            for uid, nodo in red["accesos"].items():
                x, y = lugares[uid]
                if nodos[nodo] is None:
                    nodos[nodo] = [x+ANCHO/2, y+ALTO+36.]
            vecinos = {n: [] for n in nodos}
            for t in red["tramos"]:
                vecinos[t["desde"]].append(t["hasta"])
                vecinos[t["hasta"]].append(t["desde"])
            for vuelta in range(len(nodos)):
                for i, n in enumerate(n for n in nodos if nodos[n] is None):
                    cerca = [nodos[v] for v in vecinos[n] if nodos[v]]
                    if cerca or vuelta == len(nodos)-1:
                        cerca = cerca or [[0., 0.]]
                        nodos[n] = [sum(c[0] for c in cerca)/len(cerca)+36*(i+1), sum(c[1] for c in cerca)/len(cerca)+48.]
            red["nodos"] = {n: [round(x, 2), round(y, 2)] for n, (x, y) in nodos.items()}

    def recursos(self, filas):
        """filas: dict con nombre, unidades, red, base, regresa y, en segundos o por minuto, los datos de su movimiento."""
        for f in filas:
            if not f["nombre"].strip():
                continue
            cuantas = self.numero(f["unidades"])
            if cuantas is None or cuantas != int(cuantas) or cuantas < 1:
                self.nota(f"El recurso {f['nombre']} tiene «{f['unidades']}» unidades en ProModel, que no es un número. Quedó con 1: escribe las que son en Recursos.")
                cuantas = 1
            nombre = self.nombre(f["nombre"], "recurso")
            self.p.recursos[nombre] = int(cuantas)
            if not f["red"]:
                continue
            red = self.cambios.get(f["red"], f["red"])
            if red not in self.p.redes:
                raise ValueError(f"El recurso {nombre} usa la red {f['red']}, que no está en el archivo.")
            base = f["base"] if f["base"] in self.p.redes[red]["nodos"] else next(iter(self.p.redes[red]["nodos"]))
            datos = {c: self.numero(str(f[c])) for c in ("vacio", "cargado", "recoger", "dejar")}
            if None in datos.values():
                malo = next(c for c, v in datos.items() if v is None)
                self.nota(f"{nombre}: «{f[malo]}» no es un número. Revisa su movimiento en Recursos.")
                datos = {c: v if v is not None else dict(vacio=150., cargado=150.).get(c, 0.) for c, v in datos.items()}
            if f["red"] in self.por_tiempo:
                datos.update(vacio=100., cargado=100.)
            datos.update(recoger=datos["recoger"]/60, dejar=datos["dejar"]/60)
            self.p.moviles[nombre] = dict(moviles.nuevo(red, base), figura="worker", regresa=f["regresa"], **datos)

    def paros(self, filas, clase, base="reloj"):
        """filas: (nombre, frecuencia, primera vez, lógica, prioridad)."""
        ids = {l["nombre"].casefold(): l["id"] for l in self.p.locaciones}
        recursos = {n.casefold(): n for n in self.p.recursos}
        for nombre, cada, primera, texto, prioridad in filas:
            if nombre in self.hijas:
                self.nota(f"La falla de {nombre} no se importó, porque es de una sola de las unidades de {self.hijas[nombre]}.")
                continue
            if clase == "recursos" and base == "uso":
                self.nota(f"La falla de {nombre} es por uso y no se importó. Aquí los recursos fallan por reloj: agrégala en Turnos y fallas.")
                continue
            cada, primera = (unidades(self.expandido(x)).strip() for x in (cada, primera))
            dura = self.expandido(limpiar(texto, {}, self.omitidas)).strip()
            espera = re.fullmatch(r"(?i)WAIT\s+(.+)", dura)
            clave = ids.get(nombre.casefold()) if clase == "locaciones" else recursos.get(nombre.casefold())
            if clave is None or not espera or not cada:
                self.nota(f"La falla de {nombre} no se importó: su lógica es «{' '.join(dura.split()) or 'vacía'}» y aquí solo dura un tiempo. "
                          "Agrégala en Turnos y fallas.")
                continue
            pausa = espera[1].strip()
            suma = re.fullmatch(r"(.+)\+(.+?)(\s+[^\W\d]+)?", cada)
            despues = bool(suma) and [suma[1]+(suma[3] or ""), suma[2]+(suma[3] or "")] == [primera, pausa]
            if despues:  # Cuenta desde que termina la reparación: así lo escribe esta app al exportar.
                cada = primera
            elif self.duracion(cada) is not None and not re.fullmatch(r"[\d.]+\s*[^\W\d]*", cada):
                cada = f"{corto(self.duracion(cada))} min"
            if primera and primera != cada:
                self.nota(f"La primera falla de {nombre} ocurre en «{primera}» en ProModel. Aquí la primera también espera «{cada}».")
            datos = turnos.ficha(self.p, clase, clave)
            falla = dict(nombre=f"Paro {len(datos['fallas'])+1}", base=base, cada=cada, dura=pausa)
            datos["fallas"].append(falla if base == "uso" or despues else dict(falla, desde="inicio"))
            self.terminar_antes(datos, clase, prioridad)
            turnos.guardar_ficha(self.p, clase, clave, datos)

    def expandido(self, texto):
        try:
            return logica.expandir_texto(self.p.macros, texto)
        except ValueError:
            return texto

    @staticmethod
    def terminar_antes(datos, clase, prioridad):
        """Con prioridad menor de 100, ProModel deja terminar a la locación antes de pararla."""
        numeros = [int(n) for n in re.findall(r"\d+", prioridad)]
        if clase == "locaciones" and (not numeros or numeros[0] < 100):
            datos["termina"] = True

    def turnos(self, filas):
        """filas: (locaciones, recursos, archivo de calendario, prioridades)."""
        ids = {l["nombre"].casefold(): l["id"] for l in self.p.locaciones}
        recursos = {n.casefold(): n for n in self.p.recursos}
        for locaciones, equipos, ruta, prioridad in filas:
            archivo = re.split(r"[\\/]", ruta)[-1]
            calendario = buscar(self.carpeta, archivo)
            if calendario is None:
                quienes = ", ".join((*locaciones, *equipos))
                self.nota(f"No se encontró el turno {archivo}, de {quienes}. Ponlo en la misma carpeta que el modelo y vuelve a importar, "
                          "o crea el horario en Turnos y fallas.")
                continue
            nombre = self.leer_turno(calendario)
            if nombre is None:
                continue
            self.p.disponibilidad["inicio"] = [0, 0]
            for clase, lista, claves in (("locaciones", locaciones, ids), ("recursos", equipos, recursos)):
                for quien in lista:
                    if quien.casefold() in claves:
                        clave = claves[quien.casefold()]
                        datos = dict(turnos.ficha(self.p, clase, clave), turno=nombre)
                        self.terminar_antes(datos, clase, prioridad)
                        turnos.guardar_ficha(self.p, clase, clave, datos)

    def leer_turno(self, calendario):
        base = re.sub(r"[^\w ]", " ", calendario.stem).strip()[:36] or "Turno"
        nombre = base if re.match(r"[^\W\d]", base) else "Turno "+base
        if nombre in self.p.turnos:
            return nombre
        try:
            dias = leer_calendario(calendario)
        except (OSError, ValueError, ElementTree.ParseError) as error:
            self.nota(f"No se pudo leer el turno {calendario.name}: {error}")
            return None
        horarios = {}
        for dia, horario in sorted(dias.items()):
            horarios.setdefault(repr(horario), []).append(dia)
        principal = max(horarios.values(), key=len)
        if len(horarios) > 1:
            otros = turnos.escribir_dias(sorted(d for g in horarios.values() if g is not principal for d in g))
            self.nota(f"En {calendario.name}, {otros} tienen otro horario y no se importaron. Aquí cada turno usa el mismo horario todos sus días.")
        inicio, fin, descansos = dias[principal[0]]
        turno = dict(dias=principal, inicio=inicio, fin=fin % 1440, descansos=descansos)
        try:
            turnos.validar_turno(nombre, turno)
        except ValueError as error:
            self.nota(f"No se pudo usar el turno {calendario.name}: {error}")
            return None
        self.p.turnos[nombre] = turno
        return nombre

    def arranque(self, inicial, final):
        """La lógica de inicialización que solo da valores pasa a los valores iniciales."""
        variables = {n.casefold(): n for n in self.p.variables}
        arreglos = {n.casefold(): n for n in self.p.arreglos}
        resto = []
        for linea in limpiar(self.expandido(limpiar(inicial, {}, self.omitidas)), {}, self.omitidas).splitlines():
            m = re.fullmatch(r"\s*([^\W\d]\w*)\s*(?:\[([\d,\s]+)\])?\s*=\s*(.+?)\s*;?\s*", linea)
            valor = self.numero(m[3]) if m else None
            clave = self.cambios.get(m[1], m[1]).casefold() if m else None
            if valor is not None and not m[2] and clave in variables:
                dato = self.p.variables[variables[clave]]
                dato["inicial"] = int(valor) if dato["tipo"] == "Entera" else valor
            elif valor is not None and m[2] and clave in arreglos and self.poner(self.p.arreglos[arreglos[clave]], m[2], valor):
                continue
            elif linea.strip():
                resto.append(linea.strip())
        if resto:
            texto = "; ".join(resto)
            self.nota(f"La lógica de inicialización no se importó: «{texto[:300]+'…' if len(texto) > 300 else texto}». "
                      "Aquí cada variable y cada arreglo tienen su valor inicial.")
        if limpiar(final, {}, self.omitidas).strip():
            self.nota("La lógica de terminación no se importó. Los resultados finales se ven en Resultados.")

    @staticmethod
    def poner(arreglo, indices, valor):
        """Escribe el valor inicial de una casilla. Falso si no existe."""
        indices, dims = [int(i) for i in indices.split(",") if i.strip()], arreglo["dimensiones"]
        if len(indices) != len(dims) or not all(1 <= i <= n for i, n in zip(indices, dims)):
            return False
        if len(arreglo["inicial"]) == 1:
            arreglo["inicial"] = arreglo["inicial"]*math.prod(dims)
        lugar = 0
        for i, n in zip(indices, dims):
            lugar = lugar*n+i-1
        arreglo["inicial"][lugar] = int(valor) if arreglo["tipo"] == "Entera" else corto(valor)
        return True

    def terminar(self):
        self.renombrar()
        self.dibujar_redes()
        finitas = {l["nombre"] for l in self.p.locaciones if not l["capacidad"].strip().upper().startswith("INF") and l["id"] not in self.p.transportadores}
        justas = sorted({a["locacion"] for a in self.p.arribos if a["ocurrencias"].strip() != "1" or a["cantidad"].strip() != "1"} & finitas)
        if justas:
            self.nota(f"Si llega una entidad y no cabe en {', '.join(justas)}, ProModel la pierde. Aquí espera afuera hasta que haya lugar.")
        if "STOP" in self.omitidas:
            self.omitidas.remove("STOP")
            self.nota("STOP termina la simulación en ProModel. Aquí se quitó: la corrida termina al llegar a su duración.")
        if "prioridad" in self.omitidas:
            self.omitidas.remove("prioridad")
            self.nota("Las prioridades para pedir recursos no se usan aquí. Se atienden por orden de llegada.")
        if self.omitidas:
            self.nota(f"Se quitaron instrucciones que solo muestran o anotan algo: {', '.join(sorted(self.omitidas))}. No cambian el resultado.")


# Unidades sueltas y bloques de ruta ------------------------------------------

def juntar_unidades(tablas):
    """ProModel anota también cada unidad de una locación, como Caja.1 y Caja.2. Devuelve de quién es cada una."""
    varias = {l["nombre"] for l in tablas["locaciones"] if l["unidades"].strip() not in ("", "0", "1")}
    hijas = {}
    for l in tablas["locaciones"]:
        m = re.fullmatch(r"(.+)\.\d+", l["nombre"])
        if m and m[1] in varias:
            hijas[l["nombre"]] = m[1]
    tablas["locaciones"][:] = [l for l in tablas["locaciones"] if l["nombre"] not in hijas]
    for fila in tablas["arribos"]:
        fila["locacion"] = hijas.get(fila["locacion"], fila["locacion"])
    propias = {(f["entidad"], f["locacion"]) for f in tablas["procesos"]}
    tablas["procesos"][:] = [f for f in tablas["procesos"] if f["locacion"] not in hijas or (f["entidad"], hijas[f["locacion"]]) not in propias]
    for fila in tablas["procesos"]:
        for campo in ("locacion", "destino"):
            fila[campo] = hijas.get(fila[campo], fila[campo])
    return hijas


def repetidos(procesos, nota):
    """Una entidad puede tener dos procesos en la misma locación: al desagruparse sigue con el segundo.

    Aquí tiene uno solo. El atributo Paso_proceso recuerda que ya hizo la primera parte.
    """
    salida, primeros, usa = [], {}, False
    for f in procesos:
        clave = f["entidad"], f["locacion"]
        previo = primeros.get(clave)
        if previo is None:
            primeros[clave] = f
            salida.append(f)
        elif previo["rutas"]:
            nota(f"{clave[0]} en {clave[1]} tiene otro proceso que no se importó. Aquí cada entidad tiene uno en cada locación.")
        else:
            usa = True
            previo.update(operacion=f"IF Paso_proceso = 0 THEN BEGIN\nPaso_proceso = 1\n{previo['operacion']}\nEND\nPaso_proceso = 0\n{f['operacion']}".strip(),
                          rutas=f["rutas"])
    if usa:
        nota("Algunas entidades tienen dos procesos en la misma locación, antes y después de agruparse. Aquí es uno solo, y el atributo "
             "Paso_proceso indica cuál parte toca.")
    procesos[:] = salida
    return usa


def partir_regla(texto):
    """Regla sin su cantidad, y la cantidad: FIRST 10, 0.3 1, IF Peso > 4, 2."""
    texto = " ".join(texto.split())
    m = re.fullmatch(r"(IF\b.*?),\s*([^,()]+)", texto, re.I) or re.fullmatch(r"(\d*\.\d+|\d+|[A-Za-z]+(?: Unoccupied)?)\s+(.+)", texto, re.I)
    return (m[1], m[2].strip()) if m and not (re.match(r"IF\b", texto, re.I) and "," not in m[0]) else (texto, "1")


RUTA = re.compile(r"(?i)(?<![\w.])ROUTE\s+(\d+|\([^()\n]*\)|[^\W\d]\w*(?:\([^()\n]*\)|\[[^\]\n]*\])?)")


def bloques(t):
    """Bloques de ruta de ProModel escritos con lo que tiene esta app.

    Con ROUTE, un atributo recuerda el bloque elegido y sus rutas lo revisan con IF. Sin ROUTE se cumplen todos: el
    primero es de la entidad y los demás crean otras nuevas, igual que un bloque marcado como entidad nueva, 2*.
    Una cantidad mayor de uno divide la entidad.
    """
    p, grupos = t.p, {}
    for f in p.procesos:
        grupos.setdefault((f["entidad"], f["locacion"]), []).append(f)
    eligen = {n.casefold() for clase in ("subrutinas", "macros") for n, d in getattr(p, clase).items()
              if RUTA.search(d if clase == "macros" else d["texto"])}
    estado = dict(existentes=set(grupos), usa=False, azar=False)
    salida = []
    for (entidad, lugar), filas in grupos.items():
        partes = {}
        for f in filas:
            partes.setdefault(f["bloque"] or "1", []).append(f)
        operacion = filas[0]["operacion"]
        elige = RUTA.search(operacion) or eligen & {x.casefold() for x in re.findall(r"[^\W\d]\w*", operacion)}
        if not elige and set(partes) == {"1"} and len({f["destino"] for f in filas}) < len(filas) and None not in elegidas("1", filas):
            # Dos probabilidades llevan al mismo lugar: aquí se eligen con IF.
            operacion, elige = f"{operacion}\nROUTE 1".strip(), True
        if not elige and set(partes) == {"1"} and all(partir_regla(f["regla"])[1] == "1" for f in filas):
            salida.extend(filas)
            continue
        nuevas = (con_route if elige else sin_route)(entidad, lugar, partes, operacion, estado)
        if nuevas is None:
            t.nota(f"{entidad} en {lugar}: sus bloques de ruta no se pudieron convertir. Escribe sus rutas con IF, y usa CREATE o SPLIT si entrega varias entidades.")
            salida.extend(filas)
            continue
        salida.extend(nuevas)
        if not elige or "CREATE" in nuevas[0]["operacion"] and "CREATE" not in operacion:
            t.nota(f"{entidad} en {lugar}: en ProModel, su ruta entrega varias entidades. Aquí lo hace la operación, con CREATE o SPLIT.")
    p.procesos = salida
    if estado["usa"]:
        p.atributos["Bloque_ruta"] = dict(tipo="Entera", inicial=0)
        if estado["azar"]:
            p.atributos["Azar_ruta"] = dict(tipo="Real", inicial=0.)
        extra = "; Azar_ruta = RAND(1)" if estado["azar"] else ""
        for _, registro, clave in simbolos.textos(p):
            if clave != "regla":
                registro[clave] = cambiar_route(registro[clave], lambda n: f"Bloque_ruta = {n}{extra}")
        t.nota("ROUTE elige un bloque de rutas. Aquí guarda su número en el atributo Bloque_ruta y las rutas lo revisan con IF.")


def cambiar_route(texto, nuevo):
    """Sustituye cada ROUTE n por lo que indique `nuevo(n)`; si devuelve None, queda igual."""
    solo = not re.search(r"(?i)(?<!\w)(?:THEN|ELSE|DO)(?!\w)", texto)  # Sin condiciones no hace falta BEGIN.

    def cambio(m):
        orden = nuevo(m[1])
        return m[0] if orden is None else orden if solo or ";" not in orden else f"BEGIN {orden} END"
    return RUTA.sub(cambio, texto)


def _bloque(filas, entidad):
    """Cantidad y entidad que entrega un bloque, o None si varían, y sus filas ya sin cantidad."""
    veces, nombres = {partir_regla(f["regla"])[1] for f in filas}, {f["salida"] or entidad for f in filas}
    limpias = [dict(f, bloque="1", operacion="", regla=partir_regla(f["regla"])[0]+(" 1" if not i else "")) for i, f in enumerate(filas)]
    return next(iter(veces)) if len(veces) == 1 else None, next(iter(nombres)) if len(nombres) == 1 else None, limpias


def _creada(filas, nombre):
    """El proceso de una entidad que aparece en esta locación: solo tiene rutas."""
    return [dict({k: v for k, v in f.items() if k != "id"}, entidad=nombre, salida=nombre) for f in filas]


def con_route(entidad, lugar, partes, operacion, estado):
    propias, aparte, ordenes = [], [], {}
    for bloque, filas in partes.items():
        veces, nombre, limpias = _bloque(filas, entidad)
        numero = bloque.rstrip("*")
        if bloque.endswith("*"):
            if veces is None or nombre is None or (nombre, lugar) in estado["existentes"]:
                return None
            estado["existentes"].add((nombre, lugar))
            ordenes[numero] = f"CREATE {veces} AS {nombre}"
            aparte.extend(_creada(limpias, nombre))
            continue
        reglas = elegidas(numero, filas)
        if None in reglas or veces != "1" and (veces is None or nombre != entidad):
            return None
        if veces != "1":
            ordenes[numero] = f"Bloque_ruta = {numero}; SPLIT {veces}"
        estado["azar"] = estado["azar"] or any("Azar_ruta" in r for r in reglas)
        propias.extend(dict(f, bloque="1", operacion="", regla=r) for f, r in zip(filas, reglas))
    if not propias or ordenes and not all(m[1].isdecimal() for m in RUTA.finditer(operacion)):
        return None
    estado["usa"] = True
    propias[0]["operacion"] = cambiar_route(operacion, ordenes.get)
    return propias+aparte


def sin_route(entidad, lugar, partes, operacion, estado):
    propias, aparte, crean, divide = [], [], [], ""
    for i, (bloque, filas) in enumerate(partes.items()):
        veces, nombre, limpias = _bloque(filas, entidad)
        nueva = i > 0 or bloque.endswith("*")
        if not nueva and veces == "1":
            propias = [dict(f, bloque="1", operacion="") for f in filas]
            continue
        if veces is None or nombre is None:
            return None
        if not nueva and nombre == entidad and len(partes) == 1:  # Se divide en partes iguales, que siguen su camino.
            propias, divide = limpias, f"SPLIT {veces}"
            continue
        if (nombre, lugar) in estado["existentes"]:
            return None
        estado["existentes"].add((nombre, lugar))
        aparte.extend(_creada(limpias, nombre))
        if nueva:
            crean.append(f"CREATE {veces} AS {nombre}")
        else:
            divide = f"SPLIT {veces} AS {nombre}"
            propias = [dict(filas[0], bloque="1", salida="", destino="", regla="", movimiento="")]
    if not propias:
        return None
    # Dividir va al final: la entidad deja de existir.
    propias[0]["operacion"] = "\n".join(x for x in (operacion, *crean, divide) if x)
    return propias+aparte


def elegidas(bloque, filas):
    """Reglas IF equivalentes a las de un bloque elegido con ROUTE, o [None]."""
    condicion = f"Bloque_ruta = {bloque}"
    reglas = [partir_regla(f["regla"])[0] for f in filas]
    if all(re.fullmatch(r"\d*\.\d+|1", r) for r in reglas):
        limites = [0.]
        for r in reglas:
            limites.append(round(limites[-1]+float(r), 9))
        return [f"IF {condicion} AND Azar_ruta >= {corto(a)} AND Azar_ruta < {corto(b) if b < 1 else 2}" for a, b in zip(limites, limites[1:])]
    if len(reglas) == 1 and re.fullmatch(r"[A-Za-z ]+", reglas[0]) and reglas[0].upper() not in ("JOIN", "LOAD", "SEND", "CONT"):
        return ["IF "+condicion]
    if all(r.upper() in ("FIRST", "ALT") for r in reglas):
        return ["IF "+condicion]*len(reglas)
    if all(re.match(r"IF\b", r, re.I) for r in reglas):
        return [f"IF {condicion} AND ({r[2:].strip()})" for r in reglas]
    return [None]


# Entidad ALL ------------------------------------------------------------

def expandir_all(p, nota):
    """ALL vale para cualquier entidad que llegue: se escribe una fila para cada una."""
    if not any(f["entidad"].upper() == "ALL" for f in p.procesos):
        return
    propios = {(f["entidad"], f["locacion"]) for f in p.procesos if f["entidad"].upper() != "ALL"}
    comunes, propias = {}, {}
    for f in p.procesos:
        (comunes.setdefault(f["locacion"], []) if f["entidad"].upper() == "ALL" else propias.setdefault((f["entidad"], f["locacion"]), [])).append(f)
    llegan, pila = set(), [(a["entidad"], a["locacion"]) for a in p.arribos]
    juntas, separan = set(), set()  # Entidades que se agrupan o se cargan, y lugares donde vuelven a salir.
    nombres = {e["nombre"].casefold(): e["nombre"] for e in p.entidades}
    lugares = {l["nombre"].casefold(): l["nombre"] for l in p.locaciones}
    while pila:
        entidad, locacion = clave = pila.pop()
        if clave in llegan or locacion.upper() in ("EXIT", ""):
            pila = pila or [(e, l) for e in juntas for l in separan if (e, l) not in llegan]
            continue
        llegan.add(clave)
        for f in propias.get(clave) or comunes.get(locacion, ()):
            salida = f["salida"] if f["salida"] and f["salida"].upper() != "ALL" else entidad
            pila.append((salida, f["destino"]))
            for orden, otra in re.findall(r"(?i)(?<!\w)(GROUP|COMBINE|SPLIT|CREATE|RENAME)\b[^\n;]*?\bAS\s+(\w+)", f["operacion"]):
                pila.append((nombres.get(otra.casefold(), entidad), locacion))
            for otra, lugar in re.findall(r"(?i)(?<!\w)ORDER\s[^\n;]*?(\w+)\s+TO\s+(\w+)", f["operacion"]):
                pila.append((nombres.get(otra.casefold(), entidad), lugares.get(lugar.casefold(), "")))
            if re.search(r"(?i)(?<!\w)GROUP(?!\w)", f["operacion"]) or partir_regla(f["regla"])[0].upper() == "LOAD":
                juntas.add(salida if "LOAD" in f["regla"].upper() else entidad)
            if re.search(r"(?i)(?<!\w)(UNGROUP|UNLOAD)(?!\w)", f["operacion"]):
                separan.add(locacion)
        pila = pila or [(e, l) for e in juntas for l in separan if (e, l) not in llegan]
    procesos, hechas = [], set()
    for f in p.procesos:
        if f["entidad"].upper() != "ALL":
            procesos.append(dict(f, salida="" if f["salida"].upper() == "ALL" else f["salida"]))
        elif f["locacion"] not in hechas:
            hechas.add(f["locacion"])
            for e in p.entidades:
                clave = e["nombre"], f["locacion"]
                if clave in llegan and clave not in propios:
                    procesos.extend(dict(g, entidad=e["nombre"], salida=e["nombre"] if g["salida"].upper() in ("ALL", "") else g["salida"])
                                    for g in comunes[f["locacion"]])
    p.procesos = procesos
    nota("Los procesos con la entidad ALL se escriben una vez para cada entidad que pasa por esa locación.")


# Posiciones y turnos ------------------------------------------------------

from ...models.graphics import card_size  # noqa: E402

ANCHO, ALTO = card_size(None)


def ubicaciones(p):
    """Esquina de cada locación en el lienzo. Si el archivo no las trae, se acomodan en dos o más renglones."""
    if any(p.clave_grafica("location", i) not in p.posiciones_graficas for i in range(len(p.locaciones))):
        por_fila = max(2, math.ceil(math.sqrt(len(p.locaciones)*1.6)))
        for i in range(len(p.locaciones)):
            fila, columna = divmod(i, por_fila)
            columna = por_fila-1-columna if fila % 2 else columna  # Ida y vuelta, para que el flujo siga cerca.
            p.posiciones_graficas[p.clave_grafica("location", i)] = [columna*(ANCHO+96.), fila*(ALTO+150.)]
    return {l["id"]: p.posiciones_graficas[p.clave_grafica("location", i)] for i, l in enumerate(p.locaciones)}


def buscar(carpeta, archivo):
    """Archivo junto al modelo, sin importar mayúsculas."""
    if carpeta is None or not archivo:
        return None
    return next((r for r in carpeta.iterdir() if r.name.casefold() == archivo.casefold() and r.is_file()), None)


def leer_calendario(ruta):
    """Turnos de un .sft o .pmcal: día (0 lunes) a (inicio, fin, descansos)."""
    if ruta.stat().st_size > 5_000_000:
        raise ValueError("el archivo es demasiado grande.")
    crudo = ruta.read_bytes()
    if b"<!DOCTYPE" in crudo or b"<!ENTITY" in crudo:
        raise ValueError("no es un calendario de ProModel.")
    dias, pausas = {}, []
    for dato in ElementTree.fromstring(crudo).iter("Data"):
        m = re.fullmatch(r"\s*([sb]):(\d+)\.(\d+)\.(\d+)-(\d+)\.(\d+)\.(\d+)\s*", dato.text or "")
        if not m:
            raise ValueError(f"no se reconoció «{(dato.text or '').strip()}».")
        d1, h1, m1, d2, h2, m2 = map(int, m.groups()[1:])
        desde, hasta = (d1*24+h1)*60+m1, (d2*24+h2)*60+m2
        if m[1] == "b":
            pausas.append((desde, hasta))
            continue
        dia = (d1-1) % 7  # En el archivo, 1 es lunes.
        if dia in dias or not 0 < hasta-desde <= 1440:
            raise ValueError("tiene dos turnos el mismo día o uno de más de 24 horas.")
        dias[dia] = [desde % 1440, (desde % 1440)+hasta-desde, [], desde]
    if not dias:
        raise ValueError("no tiene horarios.")
    for desde, hasta in sorted(pausas):
        for dia in dias.values():
            if dia[3] <= desde and hasta <= dia[3]+dia[1]-dia[0]:
                dia[2].append([desde % 1440, hasta % 1440])
    return {d: v[:3] for d, v in dias.items()}

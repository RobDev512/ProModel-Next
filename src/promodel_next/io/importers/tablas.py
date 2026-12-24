"""Pasa las tablas de un modelo de ProModel a un proyecto de esta app.

Trabaja igual con el texto y con el .mod: ambos lectores entregan las mismas tablas.
"""
import math
import re
from xml.etree import ElementTree

from ...models import moviles, redes, simbolos, turnos
from .logica import limpiar

TIPOS = {"integer": "Entera", "entero": "Entera", "real": "Real"}
MINUTOS = {"seg": 1/60, "sec": 1/60, "min": 1, "hr": 60, "hor": 60, "hou": 60, "día": 1440, "dia": 1440, "day": 1440}


def minutos(texto, unidad="min"):
    """Minutos de un tiempo fijo como 120 Segundos."""
    m = re.fullmatch(r"\s*(\d*\.?\d+)\s*([^\W\d]*)\s*", texto)
    factor = MINUTOS.get((m[2] or unidad).casefold()[:3]) if m else None
    if factor is None:
        raise ValueError(f"No se reconoció el tiempo «{texto}».")
    return float(m[1])*factor


class Traslado:
    """Convierte cada tabla y reúne en `notas` lo que la persona debe saber."""

    def __init__(self, proyecto, carpeta=None):
        self.p, self.carpeta = proyecto, carpeta
        self.notas, self.omitidas, self.locales = [], set(), {}
        self.cambios = {}  # nombre original: nombre permitido

    def nota(self, texto):
        if texto not in self.notas:
            self.notas.append(texto)

    # Lógica y nombres ---------------------------------------------------
    def logica(self):
        for tabla, campos in (("procesos", ("operacion", "movimiento")), ("arribos", ("logica",))):
            for fila in getattr(self.p, tabla):
                for campo in campos:
                    fila[campo] = limpiar(fila[campo], self.locales, self.omitidas)

    def nombre(self, original, clase):
        """Un nombre que aquí es palabra reservada o ya se usa recibe un sufijo."""
        usados = {n.casefold() for n in (*self.p.variables, *self.p.atributos, *self.p.recursos, *self.p.redes)}
        nuevo = original
        while nuevo.casefold() in simbolos.RESERVADAS or nuevo.casefold() in usados:
            nuevo += "_"+clase
        if nuevo != original:
            self.cambios[original] = nuevo
            self.nota(f"«{original}» pasa a llamarse «{nuevo}», porque aquí ese nombre ya tiene otro uso.")
        return nuevo

    def renombrar(self):
        for original, nuevo in self.cambios.items():
            for tabla, campos in (("procesos", ("operacion", "movimiento", "regla")), ("arribos", ("logica", "frecuencia"))):
                for fila in getattr(self.p, tabla):
                    for campo in campos:
                        fila[campo] = re.sub(rf"(?i)(?<!\w){re.escape(original)}(?!\w)(?!\s*\()", nuevo, fila[campo])

    # Tablas ---------------------------------------------------------------
    def variables(self, filas, atributos):
        """filas: (nombre, tipo, valor inicial). atributos: (nombre, tipo, clasificación)."""
        for nombre, tipo, inicial in filas:
            clase = TIPOS.get(tipo.casefold())
            if clase is None:
                self.nota(f"La variable {nombre} es de tipo {tipo} y no se importó.")
                continue
            try:
                valor = float(inicial or 0)
            except ValueError:
                valor = 0.
                self.nota(f"La variable {nombre} empieza con «{inicial}». Aquí empieza en 0: escribe su valor en Variables y atributos.")
            self.p.variables[self.nombre(nombre, "variable")] = dict(tipo=clase, inicial=int(valor) if clase == "Entera" else valor)
        for nombre, tipo, clasificacion in atributos:
            clase = TIPOS.get(tipo.casefold())
            if clase is None or clasificacion.casefold()[:3] not in ("ent", ""):
                self.nota(f"El atributo {nombre} es de {clasificacion.lower() or tipo} y no se importó. Aquí los atributos son de cada entidad.")
                continue
            self.p.atributos[self.nombre(nombre, "atributo")] = dict(tipo=clase, inicial=0 if clase == "Entera" else 0.)
        existentes = {n.casefold() for n in (*self.p.variables, *self.p.atributos)}
        for nombre, clase in self.locales.items():
            if nombre.casefold() not in existentes:
                self.p.atributos[self.nombre(nombre, "local")] = dict(tipo=clase, inicial=0 if clase == "Entera" else 0.)
                self.nota(f"La variable local {nombre} pasa a ser un atributo. Funciona igual: cada entidad tiene la suya.")

    def redes(self, filas, interfaces):
        """filas: (red, tipo, medida, desde, hasta, sentido, valor, factor). interfaces: (red, nodo, locación)."""
        nombres = {l["nombre"].casefold(): l["id"] for l in self.p.locaciones}
        for original in dict.fromkeys(f[0] for f in filas):
            red = redes.nueva()
            for _, tipo, medida, desde, hasta, sentido, valor, factor in (f for f in filas if f[0] == original):
                por_tiempo = "elocidad" not in medida and "peed" not in medida
                if por_tiempo:
                    raise ValueError(f"La red {original} usa tiempos en lugar de distancias y eso no está disponible. "
                                     "En ProModel cámbiala a Velocidad y Distancia, y vuelve a exportar.")
                if "no" in tipo.casefold().split() or "non" in tipo.casefold():
                    self.nota(f"En la red {original} de ProModel no se puede rebasar. Aquí sí, y los tiempos pueden ser menores.")
                for nodo in (desde, hasta):
                    red["nodos"].setdefault(nodo, None)
                red["tramos"].append(dict(desde=desde, hasta=hasta, distancia=float(valor), auto=False,
                                          doble=sentido.casefold().startswith("bi"), factor=float(factor or 1)))
            for _, nodo, locacion in (i for i in interfaces if i[0] == original):
                if locacion.casefold() in nombres and nodo in red["nodos"]:
                    red["accesos"][nombres[locacion.casefold()]] = nodo
            self.p.redes[self.nombre(original, "red")] = red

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
        """filas: dict con nombre, unidades, red, base, vacio, cargado, recoger, dejar, regresa."""
        for f in filas:
            if not f["unidades"].isdecimal() or not int(f["unidades"]):
                raise ValueError(f"El recurso {f['nombre']} tiene unidades «{f['unidades']}».")
            nombre = self.nombre(f["nombre"], "recurso")
            self.p.recursos[nombre] = int(f["unidades"])
            if not f["red"]:
                continue
            red = self.cambios.get(f["red"], f["red"])
            if red not in self.p.redes:
                raise ValueError(f"El recurso {nombre} usa la red {f['red']}, que no está en el archivo.")
            base = f["base"] if f["base"] in self.p.redes[red]["nodos"] else next(iter(self.p.redes[red]["nodos"]))
            self.p.moviles[nombre] = dict(moviles.nuevo(red, base), figura="worker", regresa=f["regresa"], **{
                c: float(f[c]) for c in ("vacio", "cargado", "recoger", "dejar")})

    def paros(self, filas, clase):
        """filas: (nombre, frecuencia, primera vez, lógica, prioridad)."""
        ids = {l["nombre"].casefold(): l["id"] for l in self.p.locaciones}
        recursos = {n.casefold(): n for n in self.p.recursos}
        for nombre, cada, primera, logica, prioridad in filas:
            dura = limpiar(logica, {}, self.omitidas).strip()
            espera = re.fullmatch(r"(?i)WAIT\s+(.+)", dura)
            clave = ids.get(nombre.casefold()) if clase == "locaciones" else recursos.get(nombre.casefold())
            if clave is None or not espera or not cada:
                self.nota(f"La falla de {nombre} no se importó: su lógica es «{' '.join(dura.split()) or 'vacía'}» y aquí solo dura un tiempo. "
                          "Agrégala en Turnos y fallas.")
                continue
            if primera and primera != cada:
                self.nota(f"La primera falla de {nombre} ocurre en «{primera}» en ProModel. Aquí la primera también espera «{cada}».")
            datos = turnos.ficha(self.p, clase, clave)
            datos["fallas"].append(dict(nombre=f"Paro {len(datos['fallas'])+1}", base="reloj", cada=cada, dura=espera[1].strip(), desde="inicio"))
            self.terminar_antes(datos, clase, prioridad)
            turnos.guardar_ficha(self.p, clase, clave, datos)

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
        resto = []
        for linea in limpiar(inicial, {}, self.omitidas).splitlines():
            m = re.fullmatch(r"\s*([^\W\d]\w*)\s*=\s*(-?\d*\.?\d+)\s*", linea)
            nombre = variables.get(self.cambios.get(m[1], m[1]).casefold()) if m else None
            if nombre:
                dato = self.p.variables[nombre]
                dato["inicial"] = int(float(m[2])) if dato["tipo"] == "Entera" else float(m[2])
            elif linea.strip():
                resto.append(linea.strip())
        if resto:
            self.nota(f"La lógica de inicialización no se importó: «{'; '.join(resto)}». Aquí cada variable tiene un valor inicial.")
        if limpiar(final, {}, self.omitidas).strip():
            self.nota("La lógica de terminación no se importó. Los resultados finales se ven en Resultados.")

    def terminar(self):
        self.renombrar()
        self.dibujar_redes()
        if self.omitidas:
            self.nota(f"Se quitaron instrucciones que solo muestran o anotan algo: {', '.join(sorted(self.omitidas))}. No cambian el resultado.")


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
    while pila:
        entidad, locacion = clave = pila.pop()
        if clave in llegan or locacion.upper() == "EXIT":
            continue
        llegan.add(clave)
        for f in propias.get(clave) or comunes.get(locacion, ()):
            salida = f["salida"] if f["salida"] and f["salida"].upper() != "ALL" else entidad
            pila.append((salida, f["destino"]))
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

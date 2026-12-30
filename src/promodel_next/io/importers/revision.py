"""Revisión de un modelo importado de ProModel antes de permitir su simulación.

Convierte lo que en ProModel se escribe distinto, dice qué cambió y qué no se pudo leer. Trabaja
sobre una copia: el modelo original solo cambia cuando la persona acepta.
"""
import math
import re
from copy import deepcopy
from dataclasses import dataclass, field

from ...models.cintas import costo
from ...models.reloj import minutos as minutos_reloj, nombre as nombre_reloj
from ...motor.simulador import validar
from .logica import azar, regla as traducir_regla

UNIDADES = ("Segundos", "Minutos", "Horas", "Días")
SIN_LEER = "Secciones del archivo que no se leyeron: "
SIN_FIGURA = "Figuras sin equivalente de la biblioteca "
REPLICAS = "Réplicas en ProModel: "
NOTA = "• "  # Cada línea de la descripción que empieza así es un aviso del importador.


def replicas(descripcion):
    """Réplicas que tenía el modelo en ProModel, anotadas al importarlo."""
    dato = re.search(re.escape(REPLICAS)+r"(\d{1,4})\.", descripcion)
    return max(1, int(dato[1])) if dato else 1

# Reglas de ProModel que equivalen a atender por orden de llegada.
FIFO = {"", "fifo", "más tiempo", "mas tiempo", "oldest"}
UNICA = {"", "primero", "first", "por turno", "by turn", "en turno"}

# Nombre en ProModel: (nombre aquí, parámetros propios). Uno más es el número de flujo.
DISTRIBUCIONES = {"E": ("E", 1), "N": ("N", 2), "T": ("TRI", 3), "G": ("GAMMA", 2), "W": ("WEIBULL", 2),
                  "U": ("U", 2), "L": ("LOGN", 2), "ER": ("GAMMA", 2)}
NO_ADMITIDAS = {"B": "beta", "BI": "binomial", "GEO": "geométrica", "IG": "gaussiana inversa", "P": "Poisson",
                "P5": "Pearson V", "P6": "Pearson VI"}


@dataclass
class Revision:
    proyecto: object
    cambios: list = field(default_factory=list)
    avisos: list = field(default_factory=list)
    problema: str | None = None

    @property
    def lista(self):
        return self.problema is None


def _numero(texto):
    if not re.fullmatch(r"\s*\d*\.?\d+\s*", texto):
        raise ValueError
    return float(texto)


def _corto(valor):
    return f"{valor:.6g}" if abs(valor) < 1e6 else f"{valor:.0f}"


def _parametros(texto, inicio):
    """Parámetros separados por comas desde el paréntesis en `inicio` y la posición que le sigue."""
    nivel, partes, desde = 0, [], inicio+1
    for i in range(inicio, len(texto)):
        if texto[i] == "(":
            nivel += 1
        elif texto[i] == ")":
            nivel -= 1
            if not nivel:
                return [*partes, texto[desde:i]], i+1
        elif texto[i] == "," and nivel == 1:
            partes.append(texto[desde:i])
            desde = i+1
    raise ValueError("Falta cerrar un paréntesis.")


def traducir(texto):
    """Distribuciones de ProModel escritas como las lee ProModel Next."""
    return azar(_distribuciones(texto))  # RAND va al final: su resultado ya está en la forma de esta app.


def _distribuciones(texto):
    salida, i = [], 0
    for m in iter(lambda: re.compile(r"(?<![\w.])([A-Za-z]{1,3}\d?)\s*\(").search(texto, i), None):
        nombre = m[1].upper()
        salida.append(texto[i:m.start()])
        if nombre in NO_ADMITIDAS:
            raise ValueError(f"La distribución {NO_ADMITIDAS[nombre]}, {nombre}( ), no está disponible. Elige otra en «{texto.strip()}».")
        if nombre not in DISTRIBUCIONES:
            salida.append(m[0])
            i = m.end()
            continue
        partes, fin = _parametros(texto, m.end()-1)
        nuevo, propios = DISTRIBUCIONES[nombre]
        if not propios <= len(partes) <= propios+1:
            raise ValueError(f"Revisa los parámetros de «{texto[m.start():fin]}».")
        partes = [_distribuciones(p).strip() for p in partes[:propios]]  # Sin el número de flujo de ProModel.
        if nombre in ("U", "L", "ER"):
            try:
                a, b = map(_numero, partes)
            except ValueError:
                if nombre == "L":
                    raise ValueError(f"No se puede convertir «{texto[m.start():fin]}» porque no usa números. Escríbela con {nuevo}( ).") from None
                a, b = (p if re.fullmatch(r"[\w.]+(?:\([^()]*\)|\[[^\]]*\])?", p) else f"({p})" for p in partes)
                partes = [f"{a} - {b}", f"{a} + {b}"] if nombre == "U" else [b, f"{a} / {b}"]
                salida.append(f"{nuevo}({', '.join(partes)})")
                i = fin
                continue
            if nombre == "U":
                partes = [a-b, a+b]
            elif a <= 0 or b <= 0:
                raise ValueError(f"Los parámetros de «{texto[m.start():fin]}» deben ser positivos.")
            elif nombre == "L":
                razon = 1+(b/a)**2
                partes = [a/math.sqrt(razon), math.sqrt(math.log(razon))]
            else:
                partes = [b, a/b]
            partes = [_corto(p) for p in partes]
        salida.append(f"{nuevo}({', '.join(partes)})")
        i = fin
    return "".join(salida)+texto[i:]


def requiere_unidad(p):
    """Si algún tiempo depende de la unidad general del modelo. Ante la duda, responde que sí."""
    unidad = r"(?:\d|\)|\s)(?:d|dias?|días?|s|seg|segundos?|sec|m|min|minutos?|h|hr|horas?)\s*"

    def completo(texto):
        return re.fullmatch(r"(?is).*"+unidad, texto) is not None

    for a in p.arribos:
        if "CLOCK" in a["logica"].upper():
            return True
        if a["frecuencia"].strip() and not completo(a["frecuencia"]):
            return True
        if not re.fullmatch(r"\s*0*\.?0*\s*", a["primera_vez"]) and not completo(a["primera_vez"]):
            return True
    for clase in ("locaciones", "recursos"):
        for ficha in p.disponibilidad[clase].values():
            if any(not completo(falla[c]) for falla in ficha["fallas"] for c in ("cada", "dura")):
                return True
    for fila in p.procesos:
        for linea in (fila["operacion"]+"\n"+fila["movimiento"]).splitlines():
            linea = re.sub(r"(?i)\s+THEN\s+FREE\s*$", "", linea)
            tiempos = re.findall(r"(?i)\b(?:WAIT|FOR)\b", linea)
            if "CLOCK" in linea.upper() or len(tiempos) > 1 or tiempos and not completo(linea):
                return True
    return False


def revisar(original, unidad="", duracion=""):
    """Propuesta lista para simular. `unidad` y `duracion` completan lo que el archivo no dice."""
    p = deepcopy(original)
    r = Revision(p)
    leidas = re.search(re.escape(SIN_LEER)+r"(.+?)\.(?:\s|$)", p.descripcion)
    if leidas:
        r.avisos.append(f"El archivo también tiene {leidas[1]}. Eso no se importó: agrégalo si tu modelo lo necesita.")
    r.avisos.extend(l[len(NOTA):] for l in p.descripcion.splitlines() if l.startswith(NOTA))
    if not p.unidades_tiempo and not requiere_unidad(p):
        unidad = unidad or "Minutos"
    if unidad and unidad != p.unidades_tiempo:
        r.cambios.append(f"Unidad de tiempo del modelo: {unidad}.")
        p.unidades_tiempo = unidad
    if p.duracion and not p.unidad_duracion:
        # ProModel cuenta en horas la duración que se escribe sin unidad.
        p.unidad_duracion = duracion or "Horas"
        r.cambios.append(f"Duración: {p.duracion} {p.unidad_duracion.lower()}."
                         + (" ProModel usa horas cuando no se escribe la unidad." if p.unidad_duracion == "Horas" else ""))
    if p.precision_reloj:
        paso = minutos_reloj(p.precision_reloj)
        r.cambios.append(f"Reloj: {nombre_reloj(p.precision_reloj)}, como en ProModel. Cada tiempo se redondea a ese paso.")
        if paso >= .1:
            r.avisos.append(f"El reloj de este modelo avanza de {paso:.4g} en {paso:.4g} minutos y altera los tiempos cortos. Se conserva para "
                            "que los resultados se parezcan a los de ProModel. Si buscas exactitud, elige Exacto en Simulación.")
    elif p.origen == "promodel-mod":
        r.avisos.append("No se reconoció la precisión del reloj de ProModel. Aquí los tiempos no se redondean.")
    if replicas(p.descripcion) > 1:
        r.cambios.append(f"Réplicas: {replicas(p.descripcion)}, como en ProModel.")
    if p.figuras:
        r.cambios.append(f"Figuras: {len(p.figuras)} de ProModel se cambiaron por las más parecidas de esta app. Puedes cambiarlas en el lienzo.")
    otra = re.search(re.escape(SIN_FIGURA)+r"(.+?) \((\d+)\)\.", p.descripcion)
    if otra:
        cuantas = "1 figura es" if otra[2] == "1" else f"{otra[2]} figuras son"
        r.avisos.append(f"{cuantas} de la biblioteca {otra[1]}, sin equivalente aquí. Elige otra en el lienzo.")

    reglas = False
    for l in p.locaciones:
        nombre = l["nombre"]
        if l["capacidad"].strip().upper() in ("INFINITE", "INFINITO", "INFINITA"):
            l["capacidad"] = "INF"
        partes = [x.strip() for x in l["reglas"].split(",")]+["", "", ""]
        entrada, salida, seleccion = (x.casefold() for x in partes[:3])
        if l["reglas"].strip().upper() not in ("", "FIFO"):
            varias = l["capacidad"].strip() != "1"
            if entrada not in FIFO:
                r.avisos.append(f"{nombre}: la regla de entrada «{partes[0]}» se cambia por orden de llegada. El resultado puede variar.")
            espera = any(f["locacion"] == nombre and re.search(r"(?i)\b(WAIT|USE|GET|ACCUM)\b", f["operacion"]) for f in p.procesos)
            if salida and not (salida == "fifo" and (not varias or not espera)):  # Sin espera, salen como llegaron.
                r.avisos.append(f"{nombre}: la regla de salida «{partes[1]}» no existe aquí. Cada entidad sale en cuanto termina.")
            if seleccion not in UNICA and l["unidades"].strip() not in ("", "1"):
                r.avisos.append(f"{nombre}: la selección de unidad «{partes[2]}» no se usa.")
            reglas = reglas or entrada in FIFO
            l["reglas"] = ""
        unidades = l["unidades"].strip() or "1"
        if unidades != "1" and unidades.isdecimal() and int(unidades) > 0:
            total = "INF" if l["capacidad"].strip().upper() == "INF" else l["capacidad"]
            if total != "INF" and total.strip().isdecimal():
                total = str(int(total)*int(unidades))
            r.cambios.append(f"{nombre}: {unidades} unidades de capacidad {l['capacidad']} pasan a una locación de capacidad {total}.")
            l["capacidad"], unidades = total, "1"
        l["unidades"] = unidades
    for fila in (*p.entidades, *p.locaciones):
        try:
            costo(fila.get("costos", ""), fila["nombre"])
        except ValueError:
            r.avisos.append(f"{fila['nombre']}: el costo «{fila['costos'].strip()}» no se pudo leer y queda vacío.")
            fila["costos"] = ""
    if reglas:
        r.cambios.append("La regla «Más tiempo» de las locaciones pasa a orden de llegada, que atiende igual cuando no hay prioridades.")

    rutas = {}
    for fila in p.procesos:
        rutas.setdefault((fila["entidad"], fila["locacion"]), []).append(fila)
    convertidas = {}
    for (entidad, locacion), grupo in rutas.items():
        for i, fila in enumerate(grupo):
            try:
                nueva = traducir_regla(fila["regla"], not i, len(grupo) == 1)
            except ValueError as error:
                r.problema = r.problema or f"{entidad} en {locacion}: {error}"
                continue
            if nueva != " ".join(fila["regla"].split()).upper() and nueva != " ".join(fila["regla"].split()):
                convertidas[fila["regla"]] = nueva
            fila["regla"] = nueva
    if convertidas:
        r.cambios.append("Reglas de ruta: " + "; ".join(f"«{a}» se escribe «{b}»" for a, b in convertidas.items()) + ".")

    for clase, clave in (("subrutinas", "texto"), ("macros", None)):
        for nombre, dato in getattr(p, clase).items():
            registro, campo = (dato, clave) if clave else (p.macros, nombre)
            try:
                nuevo = traducir(registro[campo])
            except ValueError as error:
                r.problema = r.problema or f"{nombre}: {error}"
                continue
            if nuevo != registro[campo]:
                r.cambios.append(f"{nombre}: sus distribuciones se escriben como en esta app.")
                registro[campo] = nuevo
    for tabla, campos in (("arribos", ("primera_vez", "cantidad", "frecuencia", "logica")), ("procesos", ("operacion", "movimiento", "regla"))):
        for fila in getattr(p, tabla):
            for campo in campos:
                try:
                    nuevo = traducir(fila[campo])
                except ValueError as error:
                    r.problema = r.problema or f"{fila['entidad']} en {fila['locacion']}: {error}"
                    continue
                if re.sub(r"\s", "", nuevo).upper() != re.sub(r"\s", "", fila[campo]).upper():
                    for antes, despues in zip(fila[campo].splitlines(), nuevo.splitlines()):
                        linea = f"«{antes.strip()}» se escribe «{despues.strip()}»."
                        if antes != despues and re.sub(r"\s", "", antes).upper() != re.sub(r"\s", "", despues).upper() and linea not in r.cambios:
                            r.cambios.append(linea)
                fila[campo] = nuevo
        if tabla == "procesos":
            for fila in p.procesos:  # La tabla usa un renglón por movimiento.
                fila["movimiento"] = "; ".join(l.strip() for l in fila["movimiento"].splitlines() if l.strip())
    for clase in ("locaciones", "recursos"):
        for ficha in p.disponibilidad[clase].values():
            for falla in ficha["fallas"]:
                for campo in ("cada", "dura"):
                    try:
                        falla[campo] = traducir(falla[campo])
                    except ValueError as error:
                        r.problema = r.problema or f"{falla['nombre']}: {error}"
    for a in p.arribos:
        if a["ocurrencias"].strip() == "1" and re.fullmatch(r"\s*0*\.?0*\s*", a["frecuencia"]):
            a["frecuencia"] = "1 min"
            r.cambios.append(f"{a['entidad']} en {a['locacion']}: frecuencia de 1 min. No influye, porque llega una sola vez.")

    p.importacion_parcial = False
    if r.problema is None:
        try:
            if not p.unidades_tiempo:
                raise ValueError("Elige la unidad de tiempo del modelo.")
            validar(p)
        except ValueError as error:
            r.problema = str(error)
    return r

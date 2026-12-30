"""Simulación FIFO de rutas alternativas y traslados. La unidad interna es el minuto."""
from collections import deque, OrderedDict
from copy import copy
import math
import re

from .distribuciones import Distribucion
from .agenda import Evento, Motor, LimiteEventos
from .interbloqueos import Vigilante, describir
from .instrucciones import compilar
from ..models.reloj import minutos as minutos_reloj
from ..models.redes import camino, recorrido, red_citada
from ..models.movimientos import separar
from ..models import moviles as movilidad
from .flota import Flota
from .paros import Paros
from .series import Serie
from ..models import ciclos
from ..models import cintas as bandas
from ..models.decoration import mostradas
from .cintas import Cinta
from .expresiones import Contexto, ErrorEvaluacion, ErrorExpresion, Expresion, Lector, Simbolos, Variable, casilla
from .piezas import MAX_PIEZAS, PEDIDAS, TRANSFORMAN, cambios, cantidad, comprobar_pedidas, transformacion
from .rutinas import LIMITE_PASOS, SIN_AVANCE, cerrar, comun
from ..models.logica import expandir, expandir_texto


# Reglas que ordenan los destinos de otra forma y toman el primero con lugar.
ORDENADAS = ("TURN", "RANDOM", "MOST", "LU")


def _unidad(nombre):
    for alias, factor in (("d dia día días dias", 1440), ("s seg segundo segundos", 1/60),
                          ("m min minuto minutos", 1), ("h hr hora horas", 60)):
        if nombre.strip().lower() in alias.split():
            return factor
    raise ValueError(f"Unidad no admitida: {nombre}")


def _tiempo(texto, base, *, positivo=False, constante=False):
    numero = r"(?:\d+(?:\.\d+)?|\.\d+)"
    extra = re.fullmatch(r"(N|GAMMA|WEIBULL|LOGN)\s*\(([^()]*)\)\s*([a-zí]*)",texto.strip(),re.I)
    if extra:
        if constante:
            raise ValueError("La primera llegada requiere un tiempo fijo.")
        dist = Distribucion.crear(extra[1].upper(),extra[2],_unidad(extra[3]) if extra[3] else base)
        return 0.0, dist
    dist = re.fullmatch(r"(U|TRI)\(([^()]*)\)\s*([a-zí]*)", texto.strip(), re.I)
    if dist:
        args = [a.strip() for a in dist[2].split(",")]
        if constante or len(args) != (2 if dist[1].upper()=="U" else 3) or not all(re.fullmatch(numero,a) for a in args):
            raise ValueError(f"Distribución inválida: {texto}")
        scale = _unidad(dist[3]) if dist[3] else base
        vals = tuple(float(a)*scale for a in args)
        if not math.isfinite(max(vals)) or vals != tuple(sorted(vals)) or vals[-1]<=vals[0] or (positivo and not vals[0]):
            raise ValueError(f"Revisa mínimo, moda y máximo: {texto}")
        return vals[0], vals
    match = re.fullmatch(rf"(?:e\(\s*({numero})\s*\)|({numero}))\s*([a-zí]*)",
                         texto.strip().lower())
    if not match:
        raise ValueError(f"Tiempo no admitido: {texto!r}")
    expo, fijo, unidad = match.groups()
    valor = float(expo or fijo) * (_unidad(unidad) if unidad else base)
    if not math.isfinite(valor) or (valor == 0 and (positivo or expo)) or (constante and expo):
        raise ValueError(f"Tiempo inválido: {texto}")
    return valor, bool(expo)


class Ciclo:
    """Frecuencia de un arribo que sigue un ciclo."""

    def __init__(self, p, nombre):
        self.datos = p.ciclos[ciclos.buscar(p, nombre)]
        self.duracion = ciclos.duracion(self.datos)


def tiempo(texto, base, simbolos=None, *, positivo=False, atributos=True):
    """Tiempo fijo o distribución como siempre; si no lo es, una expresión."""
    try:
        return _tiempo(texto, base, positivo=positivo)
    except ValueError as original:
        if simbolos is None:
            raise
        try:
            expresion = Lector(texto, simbolos, _unidad, base, atributos).leer(tiempo=True)
        except (ErrorExpresion, ErrorEvaluacion):
            # Un tiempo simple mal escrito conserva su explicación de siempre.
            if re.fullmatch(r"\s*(?:(?:E|U|TRI|N|GAMMA|WEIBULL|LOGN)\s*\([^()a-z]*\)|[\d.,]+)\s*[a-zí]*\s*", texto, re.I):
                raise original from None
            raise
        if expresion.simple:
            raise original from None
        if expresion.constante:
            valor = expresion.duracion(None, positivo)
            return valor, False
        return 0.0, expresion


def _avanza(t):
    # Una expresión puede dar cero; en ese caso protege el límite de eventos.
    return t[0] > 0 or isinstance(t[1], (Distribucion, Expresion))


def programa_arribo(texto, base, simbolos, lugar="arribo"):
    def crear_hoja(ambito):
        def hoja(linea):
            pasos = comun(linea, base, ambito, _unidad, crear_hoja)
            if pasos is None:
                raise ValueError(f"Lógica de {lugar} no admitida: {linea}. Usa asignaciones, por ejemplo Peso = U(2, 5); INC Total.")
            return pasos
        return hoja
    ambito = simbolos.ambito()
    return cerrar(compilar(texto, crear_hoja(ambito), ambito, _unidad, base))


def muestra_tiempo(parametros, rng):
    valor, ley = parametros
    if isinstance(ley, Distribucion):
        return ley.sortear(rng)
    if isinstance(ley,tuple):
        if len(ley)==2:
            return rng.uniform(*ley)
        lo,moda,hi = ley
        return rng.triangular(lo,hi,moda)
    return rng.expovariate(1 / valor) if ley else valor


def _entero(texto, infinito=False):
    if infinito and texto.strip().upper() == "INF":
        return math.inf
    if not re.fullmatch(r"[0-9]+", texto.strip()) or int(texto) < 1:
        raise ValueError(f"Se requiere entero positivo: {texto!r}")
    return int(texto)


def _por_llegar(texto, base, simbolos):
    """Cuántas piezas llegan juntas: un entero o una expresión que se calcula en cada arribo."""
    if re.fullmatch(r"\s*[\d.]*\s*", texto):
        return _entero(texto)
    return Lector(texto, simbolos, _unidad, base, atributos=False).leer()


def programa(op, base, nombres, unidades, simbolos=None):
    def crear_hoja(ambito):
        return lambda linea: hoja(linea, ambito, crear_hoja)

    def hoja(linea, simbolos, crear_hoja):
        hasta = re.fullmatch(r"wait\s+until(?!\w)\s*(.*)", linea, re.I | re.S) if simbolos else None
        if hasta:
            if not hasta[1].strip():
                raise ErrorExpresion("WAIT UNTIL necesita una condición, por ejemplo WAIT UNTIL Listas >= 4.")
            return [("UNTIL", Lector(hasta[1], simbolos, _unidad, base).leer(condicion=True), 0)]
        espera = re.fullmatch(r"wait\s+(.+)", linea, re.I)
        if espera:
            return [("WAIT", tiempo(espera[1], base, simbolos), 0)]
        pasos = comun(linea, base, simbolos, _unidad, crear_hoja) if simbolos else None
        if pasos is not None:
            return pasos
        if re.fullmatch(r"move", linea, re.I):
            return [("MOVE", None, 0)]
        if re.fullmatch(r"free\s+all", linea, re.I):
            return [("FREE", None, 0)]
        junta = re.fullmatch(r"accum\s+(.+)", linea, re.I)
        if junta and (simbolos or junta[1].isdigit()):
            return [("ACCUM", cantidad(junta[1], base, simbolos, _unidad, "ACCUM"), 0)]
        paso = transformacion(linea, base, simbolos, _unidad) if simbolos else None
        if paso:
            return [paso]
        cmd = re.fullmatch(r"(GET|FREE|USE)\s+(?:(\d{1,4})\s+)?(\w+)(?:\s+FOR\s+(.+))?", linea, re.I)
        if not cmd or (cmd[1].upper()=="USE") != bool(cmd[4]):
            raise ValueError(f"Operación no admitida: {linea}. Usa GET Operario; WAIT 5 min; FREE Operario.")
        verbo, n = cmd[1].upper(), int(cmd[2] or 1)
        nombre = nombres.get(cmd[3].casefold())
        if nombre is None:
            raise ValueError(f"Recurso inexistente: {cmd[3]}. Revisa Recursos.")
        if not 1 <= n <= unidades[nombre]:
            raise ValueError(f"{linea}: se requieren entre 1 y {unidades[nombre]} unidades.")
        if verbo == "USE":
            return [("GET",nombre,n),("WAIT",tiempo(cmd[4],base,simbolos),0),("FREE",nombre,n)]
        return [(verbo,nombre,n)]
    ambito = simbolos.ambito() if simbolos else None
    pasos = cerrar(compilar(op or "WAIT 0", crear_hoja(ambito), ambito, _unidad, base))
    if not pasos:
        raise ValueError("Operación vacía")
    return pasos


def viaje_con(p, fila, base, nombres, simbolos, usados=None):
    """Duración de un MOVE WITH ya cargado. Anota los nodos donde trabaja un recurso móvil."""
    datos = movilidad.acompanante(fila["movimiento"])
    if datos is None:
        raise ValueError("Escribe MOVE WITH Montacargas THEN FREE, o MOVE WITH Operario FOR 2 min THEN FREE.")
    nombre = nombres.get(datos[0].casefold())
    if nombre is None:
        raise ValueError(f"Recurso inexistente: {datos[0]}. Revisa Recursos.")
    if nombre not in p.moviles:
        if not datos[1]:
            raise ValueError(f"{nombre} es un recurso fijo: agrega FOR y un tiempo, o hazlo móvil en Recursos.")
        return tiempo(datos[1], base, simbolos)
    if datos[1]:
        raise ValueError(f"{nombre} es móvil: su tiempo sale de la red. Quita FOR.")
    if fila["destino"].upper() == "EXIT":
        raise ValueError("EXIT no tiene acceso a una red. Lleva la pieza a una locación de salida.")
    m = p.moviles[nombre]
    nodos = [movilidad.acceso(p, nombre, fila[c]) for c in ("locacion", "destino")]
    if usados is not None:
        usados.setdefault(nombre, set()).update(nodos)
    pasos = camino(p.redes[m["red"]], *nodos)
    if pasos is None:
        raise ValueError(f"la red {m['red']} no tiene un camino de {nodos[0]} a {nodos[1]}. Revisa tramos y sentidos.")
    tramos = p.redes[m["red"]]["tramos"]
    return m["recoger"] + math.fsum(tramos[i]["distancia"]/(m["cargado"]*tramos[i]["factor"]) for i, _, _ in pasos) + m["dejar"], False


def leer_tiempo_paro(p, texto):
    """Frecuencia o reparación de una falla: un tiempo fijo o una distribución."""
    return _tiempo(texto, _unidad(p.unidades_tiempo), positivo=True)


def leer_paros(p):
    """Fichas de disponibilidad con sus tiempos ya leídos, por nombre de locación o recurso."""
    nombres = {l["id"]: l["nombre"] for l in p.locaciones}
    fichas = {}
    for clase in ("locaciones", "recursos"):
        fichas[clase] = {}
        for clave, f in p.disponibilidad[clase].items():
            nombre, leidas = nombres.get(clave, clave), []
            for falla in f["fallas"]:
                try:
                    leidas.append((falla["nombre"], falla["base"], *(
                        leer_tiempo_paro(p, falla[c]) for c in ("cada", "dura")), falla.get("desde") == "inicio"))
                except ValueError as error:
                    raise ValueError(f"{falla['nombre']} de {nombre}: {error}") from None
            fichas[clase][nombre] = dict(turno=p.turnos.get(f["turno"]), leidas=leidas, termina=f.get("termina", False))
    return fichas


def _compilar(p):
    return _preparar(p)[:3]


def _preparar(p):
    p = expandir(p)
    p.validar_recursos()
    leer_paros(p)
    nombres = {n.casefold(): n for n in p.recursos}
    base = _unidad(p.unidades_tiempo)
    simbolos = Simbolos(p)

    programas = {}  # Dos filas con el mismo texto comparten su programa.

    def leer_operacion(op):
        if op not in programas:
            programas[op] = programa(op, base, nombres, p.recursos, simbolos)
        return programas[op]

    def leer(lugar, funcion, *datos, **opciones):
        try:
            return funcion(*datos, **opciones)
        except (ErrorExpresion, ErrorEvaluacion) as error:
            raise ValueError(f"{lugar}: {error}") from None

    usados = {}  # recurso móvil: nodos donde trabaja
    entidades = {e["nombre"] for e in p.entidades}
    capacidades, rutas, fuentes = {}, {}, []
    transportadores = bandas.por_nombre(p)
    for l in p.locaciones:
        nombre = l["nombre"]
        if nombre in capacidades or nombre.upper() == "EXIT":
            raise ValueError(f"Locación ambigua: {nombre}")
        if l.get("unidades", "1") != "1" or l.get("reglas", "").strip().upper() not in ("", "FIFO"):
            raise ValueError(f"{nombre}: solo una unidad y regla FIFO.")
        capacidades[nombre] = _entero(l["capacidad"], True)
    for r in p.procesos:
        clave = r["entidad"], r["locacion"]
        salida = r["salida"] or clave[0]
        destino = r["destino"]
        if r["bloque"] not in ("", "1"):
            raise ValueError(f"{clave}: solo se admite el bloque 1.")
        regla = " ".join(r["regla"].split()).upper() or "FIRST 1"
        pedida = re.fullmatch(rf"({'|'.join(PEDIDAS)})(?:\s+1)?", regla)
        tipo = pedida[1] if pedida else regla if regla in (*ORDENADAS, "ELSE") else "IF" if re.match(r"IF\b", regla) else ""
        condicion = None
        grupo = rutas.setdefault(clave, [])
        prob = re.fullmatch(r"PROB\s+(\d+(?:\.\d+)?)\s*%", regla)
        peso = float(prob[1]) if prob else None
        if prob:
            if not 0 < peso <= 100 or (grupo and grupo[0][3] is None):
                raise ValueError(f"{clave}: usa PROB 70% y PROB 30% sin mezclar reglas.")
        elif tipo in (*ORDENADAS, *PEDIDAS):
            if grupo and grupo[0][6][0] != tipo:
                raise ValueError(f"{clave}: con {tipo}, todas las rutas llevan {tipo}.")
        elif tipo:
            if (grupo and grupo[0][6][0] != "IF") or (tipo == "ELSE" and not grupo):
                raise ValueError(f"{clave}: empieza con IF y una condición. ELSE cierra el grupo.")
            if grupo and grupo[-1][6][0] == "ELSE":
                raise ValueError(f"{clave}: ELSE va en la última ruta.")
            if tipo == "IF":
                condicion = leer(f"Regla de {clave[0]} en {clave[1]}", lambda: Lector(
                    r["regla"].strip()[2:], simbolos, _unidad, base).leer(condicion=True))
        elif not destino:
            if grupo:
                raise ValueError(f"{clave}: una fila sin destino no lleva más rutas.")
        elif regla != ("ALT" if grupo else "FIRST 1") or (grupo and (grupo[0][3] is not None or grupo[0][6][0])):
            raise ValueError(f"{clave}: inicia con FIRST 1 y continúa con ALT, o usa PROB nn%, {', '.join((*ORDENADAS, *PEDIDAS))} o IF en todas sus rutas.")
        if grupo and not grupo[0][1]:
            raise ValueError(f"{clave}: una fila sin destino no lleva más rutas.")
        if tipo in PEDIDAS and destino == "EXIT":
            raise ValueError(f"{clave}: {tipo} lleva a una locación, no a EXIT.")
        if tipo not in ("IF", "ELSE") and any(x[1] == destino for x in grupo):
            raise ValueError(f"{clave}: destino repetido {destino}.")
        antes, mov, despues = separar(r["movimiento"])
        antes, despues = (leer(f"Movimiento de {clave[0]} en {clave[1]}", programa_arribo, t, base, simbolos, "movimiento")
                          for t in (antes, despues))
        distancia = re.fullmatch(r"MOVE\s+DIST\s+(\d+(?:\.\d+)?)",mov,re.I)
        if distancia:
            velocidad = next((e.get("velocidad","") for e in p.entidades if e["nombre"] == salida),"")
            if not re.fullmatch(r"\d+(?:\.\d+)?", velocidad.strip()) or not 0 < float(velocidad) < math.inf:
                raise ValueError(f"{salida}: MOVE DIST requiere velocidad positiva por minuto.")
            viaje = (float(distancia[1])/float(velocidad),False)
            if not math.isfinite(viaje[0]):
                raise ValueError("Distancia fuera de rango.")
        elif re.match(r"MOVE\s+WITH\b", mov, re.I):
            viaje = leer(f"Movimiento de {clave[0]} en {clave[1]}", viaje_con, p, r, base, nombres, simbolos, usados)
        elif red_citada(mov):
            viaje = (math.fsum(p[3] for p in recorrido(p, r)[1]), False)
        else:
            viaje = leer(f"Movimiento de {clave[0]} en {clave[1]}", tiempo,
                         re.sub(r"^MOVE(?:\s+FOR)?\s+", "", mov, flags=re.I) or "0", base, simbolos)
        if (clave[0] not in entidades or salida not in entidades or clave[1] not in capacidades
                or destino not in capacidades and destino not in ("EXIT", "")):
            raise ValueError(f"Referencia de ruta inválida: {clave}")
        op = r["operacion"].strip()
        pasos = leer(f"Operación de {clave[0]} en {clave[1]}", leer_operacion, op)
        for cmd, valor, _ in pasos:
            if cmd == "GET" and valor in p.moviles:
                usados.setdefault(valor, set()).add(movilidad.acceso(p, valor, clave[1]))
            if cmd in ("ACCUM", "GROUP", "COMBINE") and isinstance(valor, int) and valor > capacidades[clave[1]]:
                raise ValueError(f"{clave[1]}: {cmd} {valor} nunca se junta con capacidad {capacidades[clave[1]]}.")
        if grupo:
            if op and pasos != grupo[0][5]:
                raise ValueError(f"{clave}: indica la operación común en la primera fila.")
            pasos = grupo[0][5]
        if not destino and not any(cmd in TRANSFORMAN for cmd, _, _ in pasos):
            raise ValueError(f"{clave[0]} en {clave[1]}: falta el destino. Solo puede quedar vacío si la operación transforma la pieza, por ejemplo GROUP 4 AS Caja.")
        avanza = clave[1] in transportadores or any(_avanza(v) for cmd,v,n in pasos if cmd=="WAIT")
        grupo.append((salida, destino, (avanza,False), peso, viaje, pasos, (tipo, condicion, antes, despues)))
    movilidad.comprobar(p, usados)
    _comprobar_bandas(p, rutas)
    for clave, grupo in rutas.items():
        if grupo[0][3] is not None:
            if not math.isclose(math.fsum(x[3] for x in grupo), 100, rel_tol=0, abs_tol=1e-9):
                raise ValueError(f"{clave}: las probabilidades deben sumar 100%.")
        elif not grupo[0][6][0] and any(x[1] == "EXIT" for x in grupo[:-1]):
            raise ValueError(f"{clave}: EXIT solo puede cerrar las alternativas.")

    comprobar_pedidas(rutas)
    completas = set()
    especiales = any(cmd in (*TRANSFORMAN, "CREATE", "UNLOAD", "SEND", "ORDER") for g in rutas.values() for cmd, _, _ in g[0][5])
    relevos, nuevos = cambios(rutas, {(a["entidad"], a["locacion"]) for a in p.arribos}) if especiales else ({}, {})
    for a in p.arribos:
        clave = a["entidad"], a["locacion"]
        lugar = f"{a['entidad']} en {a['locacion']}"
        logica = leer(f"Lógica del arribo de {lugar}", programa_arribo, a["logica"], base, simbolos)
        if clave[1] == "EXIT":
            raise ValueError("Arribo sin locación.")
        pila = [clave]
        while pila:
            nodo = pila.pop()
            if nodo in completas:
                continue
            if nodo not in rutas:
                raise ValueError(f"Hay una ruta incompleta en {nodo}")
            completas.add(nodo)
            pila.extend(r[:2] for r in rutas[nodo] if r[1] not in ("EXIT", "") and r[6][0] not in ("JOIN", "LOAD"))
            pila.extend((*relevos.get(nodo, ()), *nuevos.get(nodo, ())))
        fuentes.append((_tiempo(a["primera_vez"] or "0", base, constante=True)[0],
                         _entero(a["ocurrencias"], True), leer(f"Cantidad del arribo de {lugar}", _por_llegar, a["cantidad"], base, simbolos),
                         Ciclo(p, ciclos.citado(a["frecuencia"])) if ciclos.citado(a["frecuencia"]) else
                         leer(f"Frecuencia del arribo de {lugar}", tiempo, a["frecuencia"], base, simbolos,
                              positivo=True, atributos=False), logica))
    if not fuentes:
        raise ValueError("Agrega al menos un arribo.")
    # Alcanzabilidad inversa de EXIT y detección de ciclos sin avance del reloj.
    anteriores = {k: set() for k in completas}
    instantaneas = {k: [] for k in completas}
    grado = dict.fromkeys(completas, 0)
    finales = set()
    for k in completas:
        if any(cmd == "LOAD" for cmd, _, _ in rutas[k][0][5]):
            finales.add(k)  # Un transporte puede dar vueltas siempre: lo que sale es su carga.
        for r in rutas[k]:
            if r[1] == "EXIT" or r[6][0] in ("JOIN", "LOAD"):
                finales.add(k)
                continue
            if not r[1]:
                continue
            destino = r[:2]
            anteriores[destino].add(k)
            # Con IF, la condición puede cambiar y sacarla de ahí. Si no, la corrida se detiene al llegar a su límite de eventos.
            elige = len(rutas[k]) > 1 and r[6][0] in ("IF", "ELSE")
            if not r[2][0] and not _avanza(r[4]) and not elige:
                instantaneas[k].append(destino)
                grado[destino] += 1
        for destino in relevos.get(k, ()):
            anteriores[destino].add(k)
        for destino in (*relevos.get(k, ()), *nuevos.get(k, ())):
            if not rutas[k][0][2][0]:
                instantaneas[k].append(destino)
                grado[destino] += 1
    pila = list(finales)
    while pila:
        for k in anteriores[pila.pop()] - finales:
            finales.add(k)
            pila.append(k)
    if finales != completas:
        raise ValueError(f"Ciclo sin camino a EXIT en {min(completas-finales)}")
    pila = [k for k in grado if not grado[k]]
    while pila:
        for k in instantaneas[pila.pop()]:
            grado[k] -= 1
            if not grado[k]:
                pila.append(k)
    if any(grado.values()):
        raise ValueError("Ciclo sin avance de tiempo. Agrega una espera o un traslado positivo.")
    return capacidades, rutas, fuentes, simbolos


def _comprobar_bandas(p, rutas):
    """Lo que se puede hacer sobre un transportador, y que cada entidad quepa."""
    transportadores = bandas.por_nombre(p)
    largos = {n: bandas.espacios(p, t) for n, t in transportadores.items()}
    for (entidad, lugar), grupo in rutas.items():
        pasos = [cmd for cmd, _, _ in grupo[0][5]]
        if lugar not in transportadores:
            if "MOVE" in pasos:
                raise ValueError(f"{entidad} en {lugar}: MOVE dentro de la operación solo se usa en un transportador. El traslado va en Movimiento.")
            continue
        if pasos.count("MOVE") > 1:
            raise ValueError(f"{entidad} en {lugar}: escribe un solo MOVE. Lo de antes se hace al entrar y lo de después al final de la banda.")
        otra = next((cmd for cmd in pasos if cmd in bandas.PROHIBIDAS), None)
        if otra:
            raise ValueError(f"{entidad} en {lugar}: {otra} no se puede usar sobre un transportador. Hazlo en la locación siguiente.")
        if largos[lugar][entidad] > transportadores[lugar]["largo"]:
            raise ValueError(f"{entidad} mide {largos[lugar][entidad]:g} y no cabe en {lugar}, que mide {transportadores[lugar]['largo']:g}.")


def revisar_subrutina(proyecto, nombre, datos):
    """Primer problema de una subrutina en edición, o None. Se revisa como instrucción."""
    from ..models.logica import validar as validar_logica
    try:
        copia = copy(proyecto)
        copia.subrutinas = {k: v for k, v in proyecto.subrutinas.items() if k.casefold() != nombre.casefold()} | {nombre: datos}
        validar_logica(copia)
        copia = expandir(copia)
        llamada = f"{nombre}({', '.join('1' for _ in datos['parametros'])})"
        if datos["texto"].strip():
            programa(llamada, _unidad(copia.unidades_tiempo), {n.casefold(): n for n in copia.recursos}, copia.recursos, Simbolos(copia))
    except ValueError as error:
        return re.sub(rf"^Subrutina {re.escape(nombre)}: ", "", str(error))
    return None


def revisar_textos(proyecto, operacion="", movimiento="", frecuencia=None, logica=""):
    """Primer problema de sintaxis en los textos de un formulario, o None."""
    try:
        macros = proyecto.macros
        if macros:  # Las subrutinas también pueden usarlas.
            proyecto = copy(proyecto)
            proyecto.subrutinas = {n: dict(d, texto=expandir_texto(macros, d["texto"])) for n, d in proyecto.subrutinas.items()}
        base, simbolos = _unidad(proyecto.unidades_tiempo), Simbolos(proyecto)
        operacion, movimiento, frecuencia, logica = (t and expandir_texto(macros, t) for t in (operacion, movimiento, frecuencia, logica))
        antes, movimiento, despues = separar(movimiento)
        for texto in (antes, despues):
            programa_arribo(texto, base, simbolos, "movimiento")
        if operacion.strip():
            programa(operacion, base, {n.casefold(): n for n in proyecto.recursos}, proyecto.recursos, simbolos)
        if re.match(r"\s*MOVE\s+WITH\b", movimiento, re.I):
            datos = movilidad.acompanante(movimiento)
            nombres = {n.casefold(): n for n in proyecto.recursos}
            if datos is None or datos[0].casefold() not in nombres or nombres[datos[0].casefold()] not in proyecto.moviles:
                viaje_con(proyecto, dict(movimiento=movimiento), base, nombres, simbolos)
            elif datos[1]:
                raise ValueError(f"{nombres[datos[0].casefold()]} es móvil: su tiempo sale de la red. Quita FOR.")
        elif red_citada(movimiento):
            if red_citada(movimiento).casefold() not in {n.casefold() for n in proyecto.redes}:
                raise ValueError(f"No existe la red «{red_citada(movimiento)}». Créala en Redes de caminos.")
        elif movimiento.strip() and not re.fullmatch(r"\s*MOVE\s+DIST\s+.+", movimiento, re.I):
            tiempo(re.sub(r"^\s*MOVE(?:\s+FOR)?\s+", "", movimiento, flags=re.I), base, simbolos)
        if frecuencia is not None and ciclos.citado(frecuencia):
            ciclos.buscar(proyecto, ciclos.citado(frecuencia))
        elif frecuencia is not None and frecuencia.strip():
            tiempo(frecuencia, base, simbolos, positivo=True, atributos=False)
        programa_arribo(logica, base, simbolos)
    except ValueError as error:
        return str(error)
    return None


class Cancelada(Exception):
    """El usuario interrumpió una réplica."""


def validar(proyecto):
    if proyecto.importacion_parcial:
        raise ValueError("La importación parcial requiere revisión antes de simular. Usa Archivo › Revisar importación.")
    return _compilar(proyecto)


def simular(proyecto, minutos, semilla=42, calentamiento=0, limite=1_000_000,
            *, cancelar=None, registrar=None, series=True):
    corrida = por_bloques(proyecto, minutos, semilla, calentamiento, limite,
                          cancelar=cancelar, registrar=registrar, series=series)
    while True:
        try:
            next(corrida)
        except StopIteration as fin:
            return fin.value


def por_bloques(proyecto, minutos, semilla=42, calentamiento=0, limite=1_000_000,
            *, cancelar=None, registrar=None, series=True):
    """Horizonte total inclusivo. Los promedios temporales excluyen el calentamiento."""
    if not math.isfinite(minutos) or not 0 <= calentamiento < minutos:
        raise ValueError("Se requiere 0 <= calentamiento < minutos.")
    if type(limite) is not int or limite < 1:
        raise ValueError("El límite debe ser entero positivo.")
    proyecto = expandir(proyecto)
    capacidad, rutas, fuentes, simbolos = _preparar(proyecto)
    motor = Motor(semilla, minutos_reloj(proyecto.precision_reloj))
    por_tipo = {e["nombre"]: dict(generadas=0, salidas=0, medidas=0, tiempo=0.0, operacion=0.0, creadas=0, unidas=0, costo=0.0)
                for e in proyecto.entidades}

    def comprobar():
        if cancelar and cancelar():
            raise Cancelada()

    ocupadas = dict.fromkeys(capacidad, 0)
    area = dict.fromkeys(capacidad, 0.0)
    ultimo = dict.fromkeys(capacidad, 0.0)
    colas = {l: OrderedDict() for l in capacidad}
    generadas = salidas = medidas = 0
    creadas = unidas = 0  # Piezas que aparecen o desaparecen dentro del modelo.
    siguiente = 0  # Número de la próxima pieza.
    tiempo_total = 0.0

    variables = [Variable(d, calentamiento) for d in proyecto.variables.values()]
    # Solo se registran las variables que se ven en el lienzo.
    vistas = mostradas(proyecto.decoraciones) if hasattr(registrar, "variable") else ()
    visibles = {i: n for i, n in enumerate(proyecto.variables) if n in vistas}
    iniciales = [d["inicial"] for d in proyecto.atributos.values()]+[0]*(simbolos.locales[0]-simbolos.propios)
    atributos = {}
    trabajado = {}  # Minutos en operación de cada pieza, sin esperas ni bloqueos.
    contexto = Contexto(variables, motor, ocupadas)
    contexto.locales = len(iniciales)
    contexto.arreglos = arreglos = [list(d["inicial"])*(math.prod(d["dimensiones"]) if len(d["inicial"]) == 1 else 1)
                                    for d in proyecto.arreglos.values()]
    novedades = 0  # Crece con cada cambio que puede cumplir un WAIT UNTIL.

    actual = None  # Pieza que hace el cálculo.

    def consultar(funcion, nombre):
        if funcion in ("CAP", "FREECAP"):
            total = capacidad[nombre] if capacidad[nombre] != math.inf else 999_999
            return total if funcion == "CAP" else max(0, total-ocupadas[nombre]-reservas[nombre])
        if funcion in ("UNITS", "FREEUNITS"):
            g = recursos[nombre]
            return g.unidades if funcion == "UNITS" else max(0, g.unidades-g.ocupadas-g.fuera)
        if funcion == "RESQTY":
            return asignados.get(actual, {}).get(nombre, 0)
        if funcion == "GETCOST":
            return gastos.get(actual, 0.0)
        return sum(nombre in (None, m[0]) for m in (*grupos.get(actual, ()), *cargas.get(actual, ())))
    contexto.consultar = consultar

    def calcular(expresion, metodo, nombre, uid, *datos):
        nonlocal actual
        actual = uid
        contexto.rng = motor.flujo(nombre)
        contexto.atributos = atributos.get(uid)
        try:
            return getattr(expresion, metodo)(contexto, *datos)
        except ErrorEvaluacion as error:
            clase, _, lugar = nombre.partition(":")
            lugar = f"frecuencia del arribo {int(lugar)+1}" if clase == "arribo" else lugar.replace(":", " en ")
            raise ValueError(f"Minuto {motor.reloj:.2f}, {lugar}: {error}") from None

    def sortear(parametros, nombre, uid=None, positivo=False):
        if isinstance(parametros[1], Expresion):
            return motor.redondear(calcular(parametros[1], "duracion", nombre, uid, positivo))
        if parametros[1]:
            return motor.redondear(muestra_tiempo(parametros,motor.flujo(nombre)))
        demora = motor.redondear(parametros[0])
        if positivo and not demora:
            raise ValueError(f"Un tiempo de {parametros[0]:.4g} min es menor que el paso del reloj, {motor.precision:.4g} min. "
                             "Elige un reloj más preciso en Simulación.")
        return demora

    def saltar(paso, pc, nombre, uid):
        """Siguiente paso después de un IF o un salto."""
        cmd, prueba, destino = paso
        return pc if cmd == "IF" and calcular(prueba, "evaluar", nombre, uid) else destino

    def asignar(paso, nombre, uid):
        destino, expresion = paso
        valor = calcular(expresion, "evaluar", nombre, uid)
        if destino[0] == "R":
            try:
                poner(destino, valor)
            except ErrorEvaluacion as error:
                raise ValueError(f"Minuto {motor.reloj:.2f}, {nombre.partition(':')[2].replace(':', ' en ')}: {error}") from None
        else:
            poner(destino, valor)

    def poner(destino, valor):
        nonlocal novedades
        clase, indice, entera = destino[:3]
        novedades += 1
        if entera:
            valor = math.trunc(valor)
        if clase == "R":
            c = destino[3]
            arreglos[indice][casilla(c.nombre, c.dims, c.indices, contexto)] = valor
        elif clase == "V":
            variables[indice].poner(motor.reloj, valor)
            if series:
                valores[indice].poner(motor.reloj, valor)
            if indice in visibles:
                registrar.variable(motor.reloj, visibles[indice], valor)
        else:
            contexto.atributos[indice] = valor
    contexto.asignar = poner

    def cuantas(valor, orden, flujo, uid):
        """Cantidad de piezas de una instrucción."""
        if not isinstance(valor, int):
            valor = math.trunc(calcular(valor, "evaluar", flujo, uid))
        if not (orden in ("CREATE", "ORDER", "SEND", "UNLOAD") and valor == 0) and not 1 <= valor <= MAX_PIEZAS:
            raise ValueError(f"Minuto {motor.reloj:.2f}, {flujo.partition(':')[2].replace(':', ' en ')}: {orden} recibió {valor} y necesita al menos una pieza.")
        return valor

    def correr(logica, flujo, uid):
        """Asignaciones sin espera: al llegar al modelo, al salir de una locación o al terminar un traslado."""
        pc = vueltas = 0
        while pc < len(logica):
            paso = logica[pc]
            pc += 1
            vueltas += 1
            if vueltas > LIMITE_PASOS:
                raise ValueError(f"{flujo.partition(':')[2].replace(':', ' en ')}: {SIN_AVANCE}")
            if paso[0] == "SET":
                asignar(paso[1], flujo, uid)
            else:
                pc = saltar(paso, pc, flujo, uid)

    def cambiar(l, delta):
        area[l] += ocupadas[l] * max(0, motor.reloj - max(ultimo[l], calentamiento))
        nonlocal novedades
        novedades += 1
        ultimo[l] = motor.reloj
        ocupadas[l] += delta
        if not ocupadas[l]:
            ultima_salida[l] = motor.reloj
            if l in paros.pendientes:
                paros.vaciada(l)
        if series:
            contenidos[l].poner(motor.reloj, ocupadas[l])

    if series:
        en_sistema = Serie(minutos)
        contenidos = {l: Serie(minutos) for l in capacidad}
        uso = {n: (Serie(minutos), Serie(minutos)) for n in proyecto.recursos}
        valores = [Serie(minutos, v.valor) for v in variables]
    reservas = dict.fromkeys(capacidad, 0)
    pendientes = {}
    ultima_salida = {}  # Minuto en que cada locación se quedó vacía.
    turnos = {}  # Siguiente ruta de cada grupo TURN.
    juntas = {}  # Piezas que esperan en cada ACCUM.
    elegidas = {}  # Piezas en una banda con la ruta IF que ya eligieron.
    sin_ruta = {}  # Piezas que todavía no cumplen ninguna condición IF.
    hasta = {}  # Piezas en un WAIT UNTIL: dónde siguen y su condición.
    grupos = {}  # Pieza que resultó de un GROUP: las que lleva dentro.
    cargas = {}  # Pieza que hizo LOAD: las que lleva encima.
    esperando = {}  # (regla, destino, entidad): piezas que esperan a que las pidan.
    solicitudes = {}  # (regla, destino, entidad): pedidos sin completar.
    citas = {}  # Pieza que va a unirse o a subir a otra.
    desocupadas = deque()  # Locaciones con lugar nuevo fuera de un traslado.
    por_mandar = deque()  # Piezas liberadas por SEND.
    en_transito = 0
    viajes = dict.fromkeys(capacidad, 0.0)
    traslados = dict.fromkeys(capacidad, 0)
    conteos = {f"{i+1} · {r['entidad']} · {r['locacion']} → {r['destino']}": 0
               for i, r in enumerate(proyecto.procesos)}
    # Dos rutas pueden llevar al mismo lugar: cada una se reconoce por sí misma, no por su destino.
    turno, nombres = {}, {}
    for r, k in zip(proyecto.procesos, conteos):
        clave = r["entidad"], r["locacion"]
        nombres[id(rutas[clave][turno.setdefault(clave, 0)])] = k
        turno[clave] += 1

    # Cada traslado por red se conoce completo al salir: sus tramos se suman sin eventos extra.
    recorridos = {k: r for r, k in ((recorrido(proyecto, f), k) for f, k in zip(proyecto.procesos, conteos)) if r}
    tramos = {n: [[0, 0.0] for _ in red["tramos"]] for n, red in proyecto.redes.items()}

    # Rutas con MOVE WITH: recurso y si se libera al llegar.
    acompanados = {}
    for fila, clave in zip(proyecto.procesos, conteos):
        datos = movilidad.acompanante(fila["movimiento"])
        if datos:
            acompanados[clave] = next(n for n in proyecto.recursos if n.casefold() == datos[0].casefold()), datos[2]

    def sumar_tramos(red, pasos):
        inicio = motor.reloj
        for i, _, _, duracion in pasos:
            fin = inicio + duracion
            if calentamiento <= inicio <= minutos:
                tramos[red][i][0] += 1
            tramos[red][i][1] += max(0, min(minutos, fin) - max(calentamiento, inicio))
            inicio = fin

    cintas = {n: Cinta(n, t, bandas.espacios(proyecto, t), motor, calentamiento, minutos, registrar)
              for n, t in bandas.por_nombre(proyecto).items()}

    def disponible(d, entidad):
        return (d == "EXIT" or d not in paros.detenidas and ocupadas[d] + reservas[d] < capacidad[d]
                and (d not in cintas or cintas[d].cabe(entidad)))

    def apartar(d, entidad, n):
        """Reserva (1) o devuelve (-1) el lugar de una pieza en camino."""
        reservas[d] += n
        if d in cintas:
            cintas[d].por_llegar = max(0.0, cintas[d].por_llegar+n*cintas[d].espacios[entidad])

    # Costos: por hora de operación en cada locación, por hora y por uso de cada recurso, e inicial de cada entidad.
    por_hora = {l["nombre"]: bandas.costo(l.get("costos", ""), l["nombre"])/60 for l in proyecto.locaciones}
    inicial = {e["nombre"]: bandas.costo(e.get("costos", ""), e["nombre"]) for e in proyecto.entidades}
    con_costos = any(por_hora.values()) or any(inicial.values()) or bool(proyecto.costos_recursos)
    gastos = {}  # lo que lleva gastado cada pieza
    gasto_lugar = dict.fromkeys(por_hora, 0.0)
    prestamos = {}  # (pieza, recurso): desde cuándo tiene cada unidad

    def cobrar(uid, monto):
        gastos[uid] = gastos.get(uid, 0.0)+monto

    def cobrar_toma(uid, nombre, n):
        if nombre in proyecto.costos_recursos:
            cobrar(uid, n*proyecto.costos_recursos[nombre]["uso"])
            prestamos.setdefault((uid, nombre), []).append([motor.reloj, n])

    def cobrar_entrega(uid, nombre, n):
        lista = prestamos.get((uid, nombre))
        while lista and n:
            desde, cuantas_ = lista[0]
            parte = min(n, cuantas_)
            cobrar(uid, parte*(motor.reloj-desde)*proyecto.costos_recursos[nombre]["hora"]/60)
            n -= parte
            lista[0][1] -= parte
            if not lista[0][1]:
                lista.pop(0)

    from .recursos import Grupo
    recursos = {n: Grupo(u, calentamiento) for n, u in proyecto.recursos.items()}

    flotas = {n: Flota(n, m, proyecto.redes[m["red"]], proyecto.recursos[n], calentamiento, minutos, registrar)
              for n, m in proyecto.moviles.items() if m["base"]}
    nodos = {n: {l["nombre"]: proyecto.redes[m["red"]]["accesos"].get(l["id"]) for l in proyecto.locaciones}
             for n, m in proyecto.moviles.items()}

    asignados = {}
    vigilante = Vigilante(capacidad, ocupadas, reservas, colas, recursos, asignados)

    def registrar_grupo(nombre):
        if series:
            uso[nombre][0].poner(motor.reloj, recursos[nombre].ocupadas)
            uso[nombre][1].poner(motor.reloj, len(recursos[nombre].cola))
        if hasattr(registrar, "recurso"):
            g = recursos[nombre]
            registrar.recurso(motor.reloj,nombre,g.ocupadas,len(g.cola))

    def conceder(datos, pc, valor, n):
        """La pieza ya tiene el recurso: programa cuándo puede seguir."""
        lugar, entidad, inicio, uid = datos
        propios = asignados.setdefault(uid, {})
        propios[valor] = propios.get(valor, 0) + n
        cobrar_toma(uid, valor, n)
        listo = motor.reloj
        if valor in flotas:
            listo = flotas[valor].traer(motor.reloj, uid, nodos[valor][lugar], n)
        if isinstance(pc, tuple):
            preparar(datos, pc, listo)
        else:
            motor.en(listo - motor.reloj, "continuar", (datos, pc), prioridad=-1)

    def preparar(datos, ruta, listo):
        """El recurso llega en `listo`; después recoge la pieza y salen."""
        valor = acompanados[nombres[id(ruta)]][0]
        carga = flotas[valor].datos["recoger"] if valor in flotas else 0
        motor.en(listo - motor.reloj + carga, "cargar", (datos, ruta), prioridad=-1)

    def devolver(uid, valor, n):
        """Libera unidades y las entrega a quien sigue en la cola."""
        propios = asignados[uid]
        cobrar_entrega(uid, valor, n)
        propios[valor] -= n
        if not propios[valor]:
            del propios[valor]
            if not propios:
                del asignados[uid]
        if valor in flotas:
            flotas[valor].soltar(motor.reloj, uid, n)
        for solicitud, cantidad in recursos[valor].liberar(motor.reloj, n):
            entregar(valor, solicitud, cantidad)
        paros.reparar(valor)
        registrar_grupo(valor)

    def entregar(valor, solicitud, cantidad):
        """Una pieza de la cola recibe el recurso que esperaba."""
        esperando, indice = solicitud
        vigilante.desbloquear(esperando[3])
        vigilante.apartados.pop(esperando[3], None)
        conceder(esperando, indice, valor, cantidad)
        registrar_grupo(valor)

    # Piezas que se juntan, separan o crean -------------------------------
    def contar_sistema():
        if series:
            en_sistema.poner(motor.reloj, generadas+creadas-unidas-salidas)

    def avisar(uid, origen, destino, entidad):
        """Una pieza aparece o desaparece sin moverse. El lugar vacío es ninguna parte."""
        if registrar is not None:
            registrar(motor.reloj, uid, origen, destino, entidad)

    def numerar(cantidad=1):
        nonlocal siguiente
        if siguiente+cantidad > limite:
            raise LimiteEventos("Se excedió el límite de entidades.")
        siguiente += cantidad
        return range(siguiente-cantidad, siguiente)

    def nacer(entidad, lugar, origen=None, estrena=True):
        """Pieza nueva dentro de una locación, con los atributos de `origen`. Si estrena, paga su costo inicial."""
        nonlocal creadas
        uid = numerar()[0]
        creadas += 1
        por_tipo[entidad]["creadas"] += 1
        if iniciales:
            atributos[uid] = list(atributos[origen] if origen in atributos else iniciales)
        if estrena and inicial[entidad]:
            cobrar(uid, inicial[entidad])
        avisar(uid, "", lugar, entidad)
        return uid

    def unir_a(uid, entidad, lugar, conserva=False):
        """La pieza deja de existir por separado. Con `conserva` puede volver después."""
        nonlocal unidas
        unidas += 1
        por_tipo[entidad]["unidas"] += 1
        avisar(uid, lugar, "", entidad)
        if not conserva:
            atributos.pop(uid, None)
            trabajado.pop(uid, None)
            grupos.pop(uid, None)
            cargas.pop(uid, None)

    def heredar(viejo, nuevo):
        """Los recursos de una pieza que se une pasan a la que queda."""
        propios = asignados.pop(viejo, None)
        if propios:
            suyos = asignados.setdefault(nuevo, {})
            for nombre, n in propios.items():
                suyos[nombre] = suyos.get(nombre, 0)+n
                if nombre in flotas:
                    flotas[nombre].pasar(viejo, nuevo)
                if (viejo, nombre) in prestamos:
                    prestamos.setdefault((nuevo, nombre), []).extend(prestamos.pop((viejo, nombre)))

    def volver(lugar, miembros):
        """Las piezas que salen de un grupo o de una carga empiezan el proceso de su entidad en esa locación."""
        nonlocal creadas
        creadas += len(miembros)
        for entidad, inicio, uid in miembros:
            por_tipo[entidad]["creadas"] += 1
            avisar(uid, "", lugar, entidad)
            motor.en(0, "continuar", ((lugar, entidad, inicio, uid), 0), prioridad=-1)

    def juntar(cmd, datos, nuevo, miembros):
        """La última pieza en llegar completa el grupo. Devuelve los datos de la pieza que sigue."""
        # Como en ProModel: el tiempo empieza de nuevo. El grupo lleva los atributos de la primera pieza, o ninguno
        # si estrena nombre, y lo que se combina, los de la última y el costo de todas.
        lugar, entidad, _, uid = datos
        if cmd == "GROUP":
            queda = nacer(nuevo or entidad, lugar, None if nuevo else miembros[0][3], estrena=False)
            for _, suya, _, otra in miembros:
                unir_a(otra, suya, lugar, conserva=True)
            grupos[queda] = [m[1:] for m in miembros]
        else:
            queda = uid
            for _, suya, _, otra in miembros:
                if otra != uid:
                    unir_a(otra, suya, lugar)
                    heredar(otra, uid)
                    if otra in gastos:
                        cobrar(uid, gastos.pop(otra))
            trabajado.pop(uid, None)
            renombrar(queda, lugar, entidad, nuevo)
        cambiar(lugar, 1-len(miembros))
        desocupadas.append(lugar)
        contar_sistema()
        return lugar, nuevo or entidad, motor.reloj, queda

    def renombrar(uid, lugar, entidad, nuevo):
        if nuevo and nuevo != entidad:
            avisar(uid, lugar, "", entidad)
            avisar(uid, "", lugar, nuevo)

    def surtir(tipo, destino, entidad):
        """Entrega las piezas que esperan a quien las pidió, en orden."""
        clave = tipo, destino, entidad
        cola, pedidos = esperando.get(clave), solicitudes.get(clave)
        while cola and pedidos:
            pedido = pedidos[0]
            uid, (datos, ruta) = next(iter(cola.items()))
            for otras in esperando.values():
                otras.pop(uid, None)
            pedido["faltan"] -= 1
            if not pedido["faltan"]:
                pedidos.popleft()
            if tipo == "SEND":
                por_mandar.append((datos, [ruta]))
                continue
            citas[uid] = pedido
            transferir(*datos, ruta)
            desocupadas.append(datos[0])

    def pedir(tipo, destino, entidad, cantidad, **quien):
        if cantidad:
            solicitudes.setdefault((tipo, destino, entidad), deque()).append(dict(faltan=cantidad, vienen=cantidad, **quien))
            surtir(tipo, destino, entidad)

    def acudir(uid, entidad, inicio, lugar):
        """Llegó una pieza que alguien pidió con JOIN o LOAD."""
        pedido = citas.pop(uid)
        base = pedido["datos"]
        sube = pedido["orden"] == "LOAD" and not pedido["fija"]
        unir_a(uid, entidad, lugar, conserva=sube)
        if sube:
            cargas.setdefault(base[3], []).append((entidad, inicio, uid))
        else:
            heredar(uid, base[3])
            if uid in gastos:
                cobrar(base[3], gastos.pop(uid))
        contar_sistema()
        pedido["vienen"] -= 1
        if not pedido["vienen"]:
            motor.en(0, "continuar", (base, pedido["pc"]), prioridad=-1)

    def transformar(paso, datos, pc):
        """Ejecuta una instrucción de `transformacion`. Devuelve (datos, pc) para seguir, o None si la pieza espera o dejó de existir."""
        cmd, valor, n = paso
        lugar, entidad, inicio, uid = datos
        flujo = f"logica:{entidad}:{lugar}"
        if cmd == "RENAME":
            renombrar(uid, lugar, entidad, n)
            return ((lugar, n, inicio, uid), 0) if n != entidad else (datos, pc)
        if cmd == "UNGROUP":
            miembros = grupos.pop(uid, None)
            if miembros is None:
                return datos, pc
            if uid in cargas:
                raise ValueError(f"{entidad} en {lugar}: usa UNLOAD antes de UNGROUP.")
            heredar(uid, (miembros[-1] if n else miembros[0])[2])
            # Cada pieza suma la operación que recibió dentro del grupo y paga su parte.
            operado, parte = trabajado.get(uid, 0.0), gastos.pop(uid, 0.0)/len(miembros)
            for _, _, otra in miembros:
                if operado:
                    trabajado[otra] = trabajado.get(otra, 0.0)+operado
                if parte:
                    cobrar(otra, parte)
            unir_a(uid, entidad, lugar)
            cambiar(lugar, len(miembros)-1)
            volver(lugar, miembros[::-1] if n else miembros)
            contar_sistema()
            return None
        if cmd == "UNLOAD":
            llevo = cargas.get(uid, [])
            cuantos = len(llevo) if valor is None else min(len(llevo), cuantas(valor, cmd, flujo, uid))
            if cuantos:
                bajan, cargas[uid] = llevo[:cuantos], llevo[cuantos:]
                if not cargas[uid]:
                    del cargas[uid]
                cambiar(lugar, cuantos)
                volver(lugar, bajan)
                contar_sistema()
            return datos, pc
        if cmd in ("SEND", "ORDER"):
            total, otra = cuantas(valor[0], cmd, flujo, uid), valor[1]
            if cmd == "SEND":
                pedir("SEND", n, otra, total)
                return datos, pc
            nonlocal creadas
            creadas += total
            por_tipo[otra]["creadas"] += total
            for nueva in numerar(total):
                if iniciales:
                    atributos[nueva] = list(atributos[uid])
                if inicial[otra]:
                    cobrar(nueva, inicial[otra])
                pendientes[nueva] = (None, otra, motor.reloj, "", None)
                colas[n or lugar][nueva] = None
            contar_sistema()
            desocupadas.append(n or lugar)
            return datos, pc
        if cmd in ("JOIN", "LOAD"):
            pedir(cmd, lugar, n if cmd == "JOIN" else None, cuantas(valor, cmd, flujo, uid),
                  orden=cmd, fija=bool(n), datos=datos, pc=pc)
            return None
        total = cuantas(valor, cmd, flujo, uid)
        nuevo = n if n and n != entidad else None
        desde = 0 if nuevo else pc  # Con otro nombre empieza el proceso de ese nombre; si no, sigue donde iba.
        if cmd == "SPLIT":
            if asignados.get(uid):
                raise ValueError(f"{entidad} en {lugar}: libera los recursos antes de SPLIT.")
            if uid in grupos or uid in cargas:
                raise ValueError(f"{entidad} en {lugar}: SPLIT no puede dividir un grupo ni una carga. Usa UNGROUP o UNLOAD.")
            # Cada parte empieza sus propios tiempos y el costo se reparte.
            renombrar(uid, lugar, entidad, nuevo)
            trabajado.pop(uid, None)
            inicio = motor.reloj
            if uid in gastos:
                gastos[uid] /= total
        for _ in range(total-(cmd == "SPLIT")):
            otra = nacer(n or entidad, lugar, uid, estrena=cmd == "CREATE")
            if cmd == "SPLIT" and uid in gastos:
                gastos[otra] = gastos[uid]
            motor.en(0, "continuar", ((lugar, n or entidad, motor.reloj, otra), desde), prioridad=-1)
        if total-(cmd == "SPLIT"):
            cambiar(lugar, total-(cmd == "SPLIT"))
            contar_sistema()
        return ((lugar, nuevo or entidad, inicio, uid), desde) if cmd == "SPLIT" else (datos, pc)

    def ejecutar(datos, pc=0):
        destino, entidad, inicio, uid = datos
        pasos = rutas[entidad,destino][0][5]
        cinta = cintas.get(destino)
        vueltas = 0
        while pc < len(pasos):
            cmd, valor, n = pasos[pc]
            pc += 1
            vueltas += 1
            if vueltas > LIMITE_PASOS:
                raise ValueError(f"{entidad} en {destino}: {SIN_AVANCE}")
            if cmd in ("IF", "JUMP"):
                pc = saltar(pasos[pc-1], pc, f"logica:{entidad}:{destino}", uid)
                continue
            if cmd == "SET":
                asignar(valor, f"logica:{entidad}:{destino}", uid)
                continue
            if cmd == "WAIT":
                demora = sortear(valor, f"servicio:{entidad}:{destino}", uid)
                trabajado[uid] = trabajado.get(uid, 0.0) + demora
                if por_hora[destino]:
                    cobrar(uid, demora*por_hora[destino])
                    gasto_lugar[destino] += por_hora[destino]*max(0, min(minutos, motor.reloj+demora)-max(calentamiento, motor.reloj))
                aviso = ("fin", datos) if pc==len(pasos) and not cinta else ("continuar", (datos,pc))
                if demora and destino in paros.puestos:
                    paros.trabajar(destino, demora, *aviso)
                else:
                    motor.en(demora, *aviso, prioridad=-1)
                return
            if cmd in ("ACCUM", "GROUP", "COMBINE"):
                clave = entidad, destino, pc
                if clave not in juntas:
                    juntas[clave] = cuantas(valor, cmd, f"logica:{entidad}:{destino}", uid), []
                total, grupo = juntas[clave]
                grupo.append(datos)
                if len(grupo) < total:
                    return
                del juntas[clave]
                if cmd == "ACCUM":
                    for listo in grupo:
                        motor.en(0, "continuar", (listo, pc), prioridad=-1)
                    return
                datos = juntar(cmd, datos, n, grupo)
                if datos[1] != entidad:
                    pc = 0
                _, entidad, inicio, uid = datos
                pasos = rutas[entidad, destino][0][5]
                continue
            if cmd == "MOVE":
                if mover(cinta, uid, datos, pc):
                    return
                continue
            if cmd == "UNTIL":
                if not calcular(valor, "evaluar", f"logica:{entidad}:{destino}", uid):
                    hasta[uid] = datos, pc, valor
                    return
                continue
            if cmd not in ("GET", "FREE"):
                sigue = transformar(pasos[pc-1], datos, pc)
                if sigue is None:
                    return
                datos, pc = sigue
                _, entidad, inicio, uid = datos
                pasos = rutas[entidad, destino][0][5]
                continue
            grupo = recursos[valor] if valor else None
            propios = asignados.setdefault(uid,{})
            prev = propios.get(valor,0)
            if cmd == "GET":
                if prev+n > grupo.unidades:
                    raise ValueError(f"{destino}: la pieza solicita más unidades de {valor} de las existentes.")
                concedido = grupo.solicitar(motor.reloj, (datos,pc), n)
                registrar_grupo(valor)
                if not concedido:
                    vigilante.bloquear(uid, destino, entidad, motor.reloj, recurso=valor, cantidad=n)
                    return
                if valor in flotas:
                    conceder(datos, pc, valor, n)
                    return
                propios[valor] = prev+n
                cobrar_toma(uid, valor, n)
            elif valor is None:
                for tomado, cuantos in list(asignados.get(uid, {}).items()):
                    devolver(uid, tomado, cuantos)
                asignados.pop(uid, None)
            else:
                if prev < n:
                    raise ValueError(f"{destino}: FREE {n} {valor} sin suficientes unidades asignadas.")
                devolver(uid, valor, n)
        if cinta:
            # Sin MOVE, avanza después de su operación. Como en ProModel, su condición de salida se revisa antes de avanzar.
            cumplen = que_cumplen(rutas[entidad, destino], entidad, destino, uid)
            if mover(cinta, uid, datos, len(pasos)):
                if cumplen:
                    elegidas[uid] = cumplen
                return
        motor.en(0, "fin", datos, prioridad=-1)

    def mover(cinta, uid, datos, pc):
        if not cinta.mover(uid, (datos, pc)):
            return False
        ofrecer(cinta)
        return True

    def ofrecer(cinta):
        """Avisa cuando quepa la siguiente: primero las de la boca y luego la que espera en otra locación."""
        if cinta.boca:
            cinta.buscar(cinta.espacios[cinta.boca[0][1]])
        elif colas[cinta.nombre]:
            cinta.cabe(por_entrar(cinta.nombre))
            cinta.buscar(cinta.por_llegar+cinta.espacios[por_entrar(cinta.nombre)])

    def por_entrar(l):
        """Entidad de la primera pieza formada para entrar a una locación."""
        origen, entidad, _, _, opciones = pendientes[next(iter(colas[l]))]
        return entidad if origen is None else opciones[l][0]

    def recibir(destino, entidad, inicio, uid):
        cambiar(destino, 1)
        datos = destino, entidad, inicio, uid
        if destino not in cintas or cintas[destino].entrar(datos):
            ejecutar(datos)

    def salir(salida, inicio, uid):
        for _, _, dentro in grupos.pop(uid, [])+cargas.pop(uid, []):
            olvidar(dentro, uid)
        atributos.pop(uid, None)
        gasto = gastos.pop(uid, 0.0)
        operado = trabajado.pop(uid, 0.0)
        nonlocal salidas, medidas, tiempo_total
        salidas += 1
        contar_sistema()
        por_tipo[salida]["salidas"] += 1
        if motor.reloj >= calentamiento:
            medidas += 1
            por_tipo[salida]["medidas"] += 1
            por_tipo[salida]["tiempo"] += motor.reloj - inicio
            por_tipo[salida]["operacion"] += operado
            por_tipo[salida]["costo"] += gasto
            tiempo_total += motor.reloj - inicio

    def olvidar(uid, quien):
        """Pieza que salió del modelo dentro de otra, que se queda con su costo."""
        if asignados.get(uid):
            raise ValueError(f"Una pieza salió dentro de un grupo sin liberar {', '.join(asignados[uid])}. Usa FREE antes de GROUP o LOAD.")
        atributos.pop(uid, None)
        trabajado.pop(uid, None)
        if uid in gastos:
            cobrar(quien, gastos.pop(uid))
        for _, _, dentro in grupos.pop(uid, [])+cargas.pop(uid, []):
            olvidar(dentro, quien)

    def transferir(origen, entrada, inicio, uid, ruta):
        destino, (tipo, _, antes, _) = ruta[1], ruta[6]
        nombre = nombres[id(ruta)]
        if tipo == "TURN":
            grupo = rutas[entrada, origen]
            turnos[entrada, origen] = (grupo.index(ruta)+1) % len(grupo)
        if antes:
            correr(antes, f"movimiento:{entrada}:{origen}", uid)
        valor, libera = acompanados.get(nombre, (None, False))
        if destino == "EXIT":
            quedan = {r: n for r, n in asignados.get(uid, {}).items() if r != valor or n > libera}
            if quedan or (valor and not libera):
                raise ValueError(f"{origen}: faltan instrucciones FREE antes de EXIT para {quedan or valor}.")
        if valor:
            # Aparta el destino, pide el recurso y espera en su lugar hasta que la recojan.
            aparta = destino != "EXIT" and uid not in citas
            if aparta:
                apartar(destino, ruta[0], 1)
            datos = origen, entrada, inicio, uid
            if asignados.get(uid, {}).get(valor):
                listo = flotas[valor].acercar(motor.reloj, uid, nodos[valor][origen]) if valor in flotas else motor.reloj
                preparar(datos, ruta, listo)
                return
            concedido = recursos[valor].solicitar(motor.reloj, (datos, ruta), 1)
            registrar_grupo(valor)
            if concedido:
                conceder(datos, ruta, valor, 1)
            else:
                if aparta:
                    vigilante.apartados[uid] = destino
                vigilante.bloquear(uid, origen, entrada, motor.reloj, recurso=valor, cantidad=1)
            return
        partir(origen, entrada, inicio, uid, ruta)

    def partir(origen, entrada, inicio, uid, ruta, transporte=None):
        nonlocal en_transito
        salida, destino, _, _, viaje, _, (_, _, _, despues) = ruta
        nombre = nombres[id(ruta)]
        final = (despues, f"movimiento:{entrada}:{origen}") if despues else None
        conteos[nombre] += 1
        traslados[origen] += 1
        cambiar(origen, -1)
        if origen in cintas:
            cintas[origen].salir(uid)
            ofrecer(cintas[origen])
        if transporte in flotas:
            flota = flotas[transporte]
            a, b = nodos[transporte][origen], nodos[transporte][destino]
            demora = flota.llevar(motor.reloj, uid, b) - motor.reloj
            sumar_tramos(flota.datos["red"], flota.ruta(a, b, flota.datos["cargado"]))
        else:
            demora = sortear(viaje, "viaje:" + nombre, uid)
        if nombre in recorridos:
            sumar_tramos(*recorridos[nombre])
        viajes[origen] += max(0, min(minutos, motor.reloj+demora)-max(calentamiento,motor.reloj))
        if demora or transporte:
            if destino != "EXIT" and not transporte and uid not in citas:
                apartar(destino, salida, 1)
            en_transito += 1
            fin = motor.en(demora, "llegada", (origen, destino, salida, inicio, uid, transporte if transporte and acompanados[nombre][1] else None, final), prioridad=-1)
            if hasattr(registrar, "partida"):
                registrar.partida(motor.reloj, uid, origen, destino, salida, fin.instante)
            return
        if registrar is not None:
            registrar(motor.reloj, uid, origen, destino, salida)
        if final:
            correr(*final, uid)
        if destino == "EXIT":
            salir(salida, inicio, uid)
        elif uid in citas:
            acudir(uid, salida, inicio, destino)
        else:
            recibir(destino, salida, inicio, uid)

    def admitir(l):
        # Una solicitud ALT compite en varias colas y se consume una sola vez.
        libres = deque([l])
        atendidas = 0
        while libres:
            destino = libres.popleft()
            while colas[destino] and disponible(destino, por_entrar(destino)):
                atendidas += 1
                if atendidas % 256 == 0:
                    yield
                comprobar()
                uid, _ = colas[destino].popitem(last=False)
                solicitud = pendientes.pop(uid, None)
                if solicitud is None:
                    continue
                origen, entidad, inicio, fuente, opciones = solicitud
                if origen is None:
                    if registrar is not None:
                        registrar(motor.reloj, uid, fuente, destino, entidad)
                    recibir(destino, entidad, inicio, uid)
                else:
                    for otro in opciones:
                        colas[otro].pop(uid, None)
                    vigilante.desbloquear(uid)
                    transferir(origen, entidad, inicio, uid, opciones[destino])
                    libres.append(origen)

    paros = Paros(leer_paros(proyecto), motor, proyecto, recursos, sortear, admitir, entregar,
                  calentamiento, minutos, registrar, ocupadas, cintas)

    def atender(evento):
        nonlocal generadas, salidas, medidas, tiempo_total
        comprobar()
        if evento.tipo in ("trabajo", "desgaste"):
            cuenta, version = evento.datos
            if cuenta.version != version:
                return  # Se pausó después de programarlo.
            if evento.tipo == "trabajo":
                evento = Evento(evento.instante, -1, 0, *paros.terminar(cuenta))
        if evento.tipo in ("turno", "falla", "repara", "desgaste"):
            yield from paros.atender(evento)
            return
        if evento.tipo == "continuar":
            ejecutar(*evento.datos)
            return
        if evento.tipo == "cinta":
            cinta, clase, version = evento.datos
            if clase == "final" and version == cinta.version:
                ejecutar(*cinta.llegar())
            elif clase == "lugar" and version == cinta.busqueda:
                entra = cinta.siguiente()
                if entra:
                    ejecutar(entra)
                yield from admitir(cinta.nombre)
            return
        if evento.tipo == "cargar":
            (origen, entidad, inicio, uid), ruta = evento.datos
            partir(origen, entidad, inicio, uid, ruta, acompanados[nombres[id(ruta)]][0])
            yield from admitir(origen)
            return
        if evento.tipo == "ciclo":
            i, restantes = evento.datos
            ciclo = fuentes[i][3]
            for instante in ciclos.sortear(ciclo.datos, motor.reloj, motor.flujo(f"arribo:{i}")):
                if instante <= minutos:
                    motor.programar(instante, "arribo", (i, 1), prioridad=1)
            if restantes > 1:
                motor.en(ciclo.duracion, "ciclo", (i, restantes-1))
            return
        if evento.tipo == "arribo":
            i, restantes = evento.datos
            a = proyecto.arribos[i]
            _, _, cantidad, frecuencia, logica = fuentes[i]
            if not isinstance(cantidad, int):
                cantidad = min(MAX_PIEZAS, max(0, math.trunc(calcular(cantidad, "evaluar", f"arribo:{i}", None))))
            nuevas = numerar(cantidad)
            generadas += cantidad
            contar_sistema()
            por_tipo[a["entidad"]]["generadas"] += cantidad
            l = a["locacion"]
            for uid in nuevas:
                if uid % 1024 == 0:
                    comprobar()
                    if uid > nuevas[0]:
                        yield
                if iniciales:
                    atributos[uid] = list(iniciales)
                if inicial[a["entidad"]]:
                    cobrar(uid, inicial[a["entidad"]])
                if logica:
                    correr(logica, f"llegada:{a['entidad']}:{l} ({i+1})", uid)
                pendientes[uid] = (None, a["entidad"], motor.reloj, i, None)
                colas[l][uid] = None
            yield from admitir(l)
            if restantes > 1:
                motor.en(sortear(frecuencia, f"arribo:{i}", positivo=True), "arribo", (i, restantes-1), prioridad=1)
            return
        if evento.tipo == "llegada":
            nonlocal en_transito
            origen, destino, salida, inicio, uid, soltar, final = evento.datos
            en_transito -= 1
            if soltar:
                devolver(uid, soltar, 1)
            if registrar is not None:
                registrar(motor.reloj, uid, origen, destino, salida)
            if final:
                correr(*final, uid)
            if destino == "EXIT":
                salir(salida, inicio, uid)
            elif uid in citas:
                acudir(uid, salida, inicio, destino)
            else:
                apartar(destino, salida, -1)
                recibir(destino, salida, inicio, uid)
            return
        yield from encaminar(evento.datos)

    def que_cumplen(grupo, entidad, origen, uid):
        """Rutas IF cuya condición se cumple ahora, o la de ELSE."""
        if grupo[0][6][0] != "IF":
            return []
        cumplen = [r for r in grupo if r[6][1] and calcular(r[6][1], "evaluar", f"ruta:{entidad}:{origen}", uid)]
        return cumplen or [r for r in grupo if r[6][0] == "ELSE"]

    def encaminar(datos):
        """Elige la ruta de una pieza que terminó su operación."""
        origen, entidad, inicio, uid = datos
        grupo = rutas[entidad, origen]
        tipo = grupo[0][6][0]
        if not grupo[0][1]:
            raise ValueError(f"{entidad} en {origen}: terminó su operación y no tiene destino. Agrégale una ruta en Procesos.")
        if tipo in PEDIDAS:
            claves = [(tipo, r[1], None if tipo == "LOAD" else r[0]) for r in grupo]
            for clave, ruta in zip(claves, grupo):
                esperando.setdefault(clave, OrderedDict())[uid] = datos, ruta
            for clave in claves:
                surtir(*clave)
            return
        if grupo[0][3] is not None:
            azar = motor.flujo(f"ruta:{entidad}:{origen}").random() * 100
            for ruta in grupo:
                azar -= ruta[3]
                if azar < 0:
                    break
            grupo = [ruta]
        elif tipo == "TURN":
            desde = turnos.get((entidad, origen), 0)
            grupo = grupo[desde:]+grupo[:desde]
        elif tipo == "RANDOM":
            grupo = motor.flujo(f"ruta:{entidad}:{origen}").sample(grupo, len(grupo))
        elif tipo == "MOST":  # El que tenga más lugares libres. EXIT siempre tiene.
            grupo = sorted(grupo, key=lambda r: -math.inf if r[1] == "EXIT" else ocupadas[r[1]]+reservas[r[1]]-capacidad[r[1]])
        elif tipo == "LU":  # El que lleva más tiempo desocupado.
            grupo = sorted(grupo, key=lambda r: ultima_salida.get(r[1], -1.0))
        elif tipo:
            grupo = elegidas.pop(uid, None) or que_cumplen(grupo, entidad, origen, uid)
            if not grupo:
                sin_ruta[uid] = datos
                return
        yield from enviar(datos, grupo)

    def enviar(datos, grupo):
        """Manda la pieza al primer destino con lugar, o la forma en todos."""
        origen, entidad, inicio, uid = datos
        for ruta in grupo:
            if ruta[1] == origen or disponible(ruta[1], ruta[0]):
                transferir(origen, entidad, inicio, uid, ruta)
                yield from admitir(origen)
                return
        opciones = {}
        for r in grupo:
            opciones.setdefault(r[1], r)
        pendientes[uid] = (origen, entidad, inicio, origen, opciones)
        for destino in opciones:
            colas[destino][uid] = None
        vigilante.bloquear(uid, origen, entidad, motor.reloj, destinos=opciones)

    def ponerse_al_dia():
        """Lo que dejó pendiente el último evento: lugares libres, piezas enviadas y condiciones que ya se cumplen."""
        vistas = -1
        while desocupadas or por_mandar or hasta and vistas != novedades:
            while desocupadas:
                yield from admitir(desocupadas.popleft())
            while por_mandar:
                yield from enviar(*por_mandar.popleft())
            if hasta and vistas != novedades:
                vistas, negadas = novedades, {}
                for uid, (datos, pc, condicion) in list(hasta.items()):
                    # Una condición que no depende de la pieza se calcula una vez por cada cambio.
                    if not condicion.propia and negadas.get(id(condicion)) == novedades:
                        continue
                    if calcular(condicion, "evaluar", f"logica:{datos[1]}:{datos[0]}", uid):
                        del hasta[uid]
                        ejecutar(datos, pc)
                    else:
                        negadas[id(condicion)] = novedades

    for i, (inicio, cantidad, _, frecuencia, _) in enumerate(fuentes):
        por_ciclo = isinstance(frecuencia, Ciclo)
        motor.programar(inicio, "ciclo" if por_ciclo else "arribo", (i, cantidad), prioridad=0 if por_ciclo else 1)
    paros.iniciar()
    eventos = 0
    while motor.siguiente and motor.siguiente.instante <= minutos:
        if eventos == limite:
            raise LimiteEventos(f"Límite de {limite} eventos en t={motor.reloj}.")
        if getattr(registrar, "live", False):
            yield motor.siguiente.instante
        yield from atender(motor.paso())
        if desocupadas or por_mandar or hasta:
            yield from ponerse_al_dia()
        while sin_ruta:  # Lo que acaba de pasar pudo cumplir una condición, y su salida cumplir otra.
            antes = len(sin_ruta)
            for uid in list(sin_ruta):
                yield from encaminar(sin_ruta.pop(uid))
            if desocupadas or por_mandar or hasta:
                yield from ponerse_al_dia()
            if len(sin_ruta) == antes:
                break
        if vigilante.nuevas:
            vigilante.revisar(motor.reloj)
        eventos += 1
        if eventos % 128 == 0 and not getattr(registrar,"live",False):
            yield motor.reloj
    if getattr(registrar,"live",False):
        yield minutos
    if not motor.siguiente and any(g.cola for g in recursos.values()):
        detalle = " ".join(describir(c) for c in vigilante.registros[:3])
        raise ValueError("Bloqueo de recursos sin eventos pendientes. Revisa el orden de GET y FREE. " + detalle)
    if not motor.siguiente and sin_ruta:
        origen, entidad, _, _ = next(iter(sin_ruta.values()))
        raise ValueError(f"{entidad} en {origen}: no se cumple ninguna condición IF y ya nada puede cambiarla. Agrega una ruta ELSE.")
    if not motor.siguiente and hasta:
        (lugar, entidad, _, _), _, condicion = next(iter(hasta.values()))
        raise ValueError(f"{entidad} en {lugar}: WAIT UNTIL {condicion.texto} no se cumple y ya nada puede cambiarla.")
    motor.ejecutar(minutos, atender)  # Solo avanza el reloj hasta el horizonte.

    for l in capacidad:
        cambiar(l, 0)
    medias = {l: area[l] / (minutos - calentamiento) for l in capacidad}
    for cinta in cintas.values():
        cinta.avanzar()
    informes = {n: c.informe(minutos) for n, c in cintas.items()}
    uso_recursos = {n: g.informe(minutos) for n, g in recursos.items()}
    costos = None
    if con_costos:
        de_recursos = {}
        for n, c in proyecto.costos_recursos.items():
            g, minuto = recursos[n], c["hora"]/60
            de_recursos[n] = dict(uso=g.area*minuto+g.usos*c["uso"],
                                  ocioso=max(0.0, (minutos-calentamiento)*g.unidades-g.area_turno-g.area)*minuto)
        costos = dict(locaciones=gasto_lugar, recursos=de_recursos)
    curvas = {}
    if series:
        curvas = {"Piezas en el sistema": en_sistema, **{f"Contenido · {l}": s for l, s in contenidos.items()}}
        for n, (ocupado, cola) in uso.items():
            curvas |= {f"En uso · {n}": ocupado, f"Cola · {n}": cola}
        curvas |= {f"Variable · {n}": s for n, s in zip(proyecto.variables, valores)}
    return dict(series={n: s.cerrar(minutos) for n, s in curvas.items()},
                recursos=uso_recursos, cintas=informes, costos=costos,
                interbloqueos=vigilante.informe(),
                moviles={n: f.informe() for n, f in flotas.items()},
                paros=paros.informe(minutos),
                redes={n: [dict(tramo=f"{t['desde']} {'↔' if t['doble'] else '→'} {t['hasta']}", distancia=t["distancia"],
                                recorridos=c, ocupacion=a / (minutos - calentamiento))
                           for t, (c, a) in zip(proyecto.redes[n]["tramos"], filas)] for n, filas in tramos.items()},
                variables={n: v.informe(minutos) for n, v in zip(proyecto.variables, variables)},
                entidades=por_tipo, eventos=eventos, generadas=generadas, salidas=salidas,
                traslados=traslados, minutos_traslado=viajes, en_transito=en_transito, rutas=conteos,
                creadas=creadas, unidas=unidas,
                arreglos={n: (d["dimensiones"], v) for (n, d), v in zip(proyecto.arreglos.items(), arreglos)},
                externas=generadas+creadas-unidas-salidas-sum(ocupadas.values())-en_transito, ocupacion_final=ocupadas,
                salidas_medidas=medidas, tiempo_medio=tiempo_total/medidas if medidas else None,
                ocupacion_media=medias, utilizacion={
                    l: informes[l]["ocupado"] if l in informes else medias[l]/c
                    for l, c in capacidad.items() if l in informes or math.isfinite(c)})

"""Simulación FIFO de rutas alternativas y traslados. La unidad interna es el minuto."""
from collections import deque, OrderedDict
import math
import re

from .distribuciones import Distribucion
from .agenda import Motor, LimiteEventos
from .interbloqueos import Vigilante, describir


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


def _avanza(t):
    return t[0] > 0 or isinstance(t[1], Distribucion)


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


def programa(op, base, nombres, unidades):
    pasos = []
    for linea in re.split(r"[;\n]", op or "WAIT 0"):
        linea = linea.strip()
        if not linea:
            continue
        espera = re.fullmatch(r"wait\s+(.+)", linea, re.I)
        if espera:
            pasos.append(("WAIT", _tiempo(espera[1], base), 0))
            continue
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
            pasos.extend([("GET",nombre,n),("WAIT",_tiempo(cmd[4],base),0),("FREE",nombre,n)])
        else:
            pasos.append((verbo,nombre,n))
    if not pasos:
        raise ValueError("Operación vacía")
    return tuple(pasos)


def _compilar(p):
    p.validar_recursos()
    nombres = {n.casefold(): n for n in p.recursos}
    base = _unidad(p.unidades_tiempo)
    entidades = {e["nombre"] for e in p.entidades}
    capacidades, rutas, fuentes = {}, {}, []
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
        regla = r["regla"].strip().upper() or "FIRST 1"
        grupo = rutas.setdefault(clave, [])
        prob = re.fullmatch(r"PROB\s+(\d+(?:\.\d+)?)\s*%", regla)
        peso = float(prob[1]) if prob else None
        if prob:
            if not 0 < peso <= 100 or (grupo and grupo[0][3] is None):
                raise ValueError(f"{clave}: usa PROB 70% y PROB 30% sin mezclar reglas.")
        elif regla != ("ALT" if grupo else "FIRST 1") or (grupo and grupo[0][3] is not None):
            raise ValueError(f"{clave}: inicia con FIRST 1 y continúa con ALT, o usa PROB nn%.")
        if any(x[1] == destino for x in grupo):
            raise ValueError(f"{clave}: destino repetido {destino}.")
        mov = r["movimiento"].strip()
        distancia = re.fullmatch(r"MOVE\s+DIST\s+(\d+(?:\.\d+)?)",mov,re.I)
        if distancia:
            velocidad = next((e.get("velocidad","") for e in p.entidades if e["nombre"] == salida),"")
            if not re.fullmatch(r"\d+(?:\.\d+)?", velocidad.strip()) or not 0 < float(velocidad) < math.inf:
                raise ValueError(f"{salida}: MOVE DIST requiere velocidad positiva por minuto.")
            viaje = (float(distancia[1])/float(velocidad),False)
            if not math.isfinite(viaje[0]):
                raise ValueError("Distancia fuera de rango.")
        else:
            viaje = _tiempo(re.sub(r"^MOVE(?:\s+FOR)?\s+", "", mov, flags=re.I) or "0", base)
        if (clave[0] not in entidades or salida not in entidades or clave[1] not in capacidades
                or destino not in capacidades and destino != "EXIT"):
            raise ValueError(f"Referencia de ruta inválida: {clave}")
        op = r["operacion"].strip()
        pasos = programa(op, base, nombres, p.recursos)
        if grupo:
            if op and pasos != grupo[0][5]:
                raise ValueError(f"{clave}: indica la operación común en la primera fila.")
            pasos = grupo[0][5]
        avanza = any(_avanza(v) for cmd,v,n in pasos if cmd=="WAIT")
        grupo.append((salida, destino, (avanza,False), peso, viaje, pasos))
    for clave, grupo in rutas.items():
        if grupo[0][3] is not None:
            if not math.isclose(math.fsum(x[3] for x in grupo), 100, rel_tol=0, abs_tol=1e-9):
                raise ValueError(f"{clave}: las probabilidades deben sumar 100%.")
        elif any(x[1] == "EXIT" for x in grupo[:-1]):
            raise ValueError(f"{clave}: EXIT solo puede cerrar las alternativas.")

    completas = set()
    for a in p.arribos:
        clave = a["entidad"], a["locacion"]
        if a["logica"].strip():
            raise ValueError("La lógica de arribo aún no se admite.")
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
            pila.extend(r[:2] for r in rutas[nodo] if r[1] != "EXIT")
        fuentes.append((_tiempo(a["primera_vez"] or "0", base, constante=True)[0],
                         _entero(a["ocurrencias"], True), _entero(a["cantidad"]),
                         _tiempo(a["frecuencia"], base, positivo=True)))
    if not fuentes:
        raise ValueError("Agrega al menos un arribo.")
    # Alcanzabilidad inversa de EXIT y detección de ciclos sin avance del reloj.
    anteriores = {k: set() for k in completas}
    instantaneas = {k: [] for k in completas}
    grado = dict.fromkeys(completas, 0)
    finales = set()
    for k in completas:
        for r in rutas[k]:
            if r[1] == "EXIT":
                finales.add(k)
                continue
            destino = r[:2]
            anteriores[destino].add(k)
            if not r[2][0] and not _avanza(r[4]):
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
    return capacidades, rutas, fuentes


class Cancelada(Exception):
    """El usuario interrumpió una réplica."""


def validar(proyecto):
    if proyecto.importacion_parcial:
        raise ValueError("La importación parcial requiere revisión antes de simular.")
    return _compilar(proyecto)


def simular(proyecto, minutos, semilla=42, calentamiento=0, limite=1_000_000,
            *, cancelar=None, registrar=None):
    corrida = por_bloques(proyecto, minutos, semilla, calentamiento, limite,
                          cancelar=cancelar, registrar=registrar)
    while True:
        try:
            next(corrida)
        except StopIteration as fin:
            return fin.value


def por_bloques(proyecto, minutos, semilla=42, calentamiento=0, limite=1_000_000,
            *, cancelar=None, registrar=None):
    """Horizonte total inclusivo. Los promedios temporales excluyen el calentamiento."""
    if not math.isfinite(minutos) or not 0 <= calentamiento < minutos:
        raise ValueError("Se requiere 0 <= calentamiento < minutos.")
    if type(limite) is not int or limite < 1:
        raise ValueError("El límite debe ser entero positivo.")
    capacidad, rutas, fuentes = _compilar(proyecto)
    motor = Motor(semilla)
    por_tipo = {e["nombre"]: dict(generadas=0, salidas=0, medidas=0, tiempo=0.0)
                for e in proyecto.entidades}

    def comprobar():
        if cancelar and cancelar():
            raise Cancelada()

    ocupadas = dict.fromkeys(capacidad, 0)
    area = dict.fromkeys(capacidad, 0.0)
    ultimo = dict.fromkeys(capacidad, 0.0)
    colas = {l: OrderedDict() for l in capacidad}
    generadas = salidas = medidas = 0
    tiempo_total = 0.0

    def sortear(parametros, nombre):
        return muestra_tiempo(parametros,motor.flujo(nombre)) if parametros[1] else parametros[0]

    def cambiar(l, delta):
        area[l] += ocupadas[l] * max(0, motor.reloj - max(ultimo[l], calentamiento))
        ultimo[l] = motor.reloj
        ocupadas[l] += delta

    reservas = dict.fromkeys(capacidad, 0)
    pendientes = {}
    en_transito = 0
    viajes = dict.fromkeys(capacidad, 0.0)
    traslados = dict.fromkeys(capacidad, 0)
    conteos = {f"{i+1} · {r['entidad']} · {r['locacion']} → {r['destino']}": 0
               for i, r in enumerate(proyecto.procesos)}
    nombres = {(r["entidad"], r["locacion"], r["destino"]): k
               for r, k in zip(proyecto.procesos, conteos)}

    def disponible(d):
        return d == "EXIT" or ocupadas[d] + reservas[d] < capacidad[d]

    from .recursos import Grupo
    recursos = {n: Grupo(u, calentamiento) for n, u in proyecto.recursos.items()}

    asignados = {}
    vigilante = Vigilante(capacidad, ocupadas, reservas, colas, recursos, asignados)

    def registrar_grupo(nombre):
        if hasattr(registrar, "recurso"):
            g = recursos[nombre]
            registrar.recurso(motor.reloj,nombre,g.ocupadas,len(g.cola))

    def ejecutar(datos, pc=0):
        destino, entidad, inicio, uid = datos
        pasos = rutas[entidad,destino][0][5]
        while pc < len(pasos):
            cmd, valor, n = pasos[pc]
            pc += 1
            if cmd == "WAIT":
                demora = sortear(valor, f"servicio:{entidad}:{destino}")
                motor.en(demora, "fin" if pc==len(pasos) else "continuar",
                         datos if pc==len(pasos) else (datos,pc), prioridad=-1)
                return
            grupo = recursos[valor]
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
                propios[valor] = prev+n
            else:
                if prev < n:
                    raise ValueError(f"{destino}: FREE {n} {valor} sin suficientes unidades asignadas.")
                if prev == n:
                    del propios[valor]
                    if not propios:
                        del asignados[uid]
                else:
                    propios[valor] = prev-n
                for (esperando, indice), cantidad in grupo.liberar(motor.reloj,n):
                    vigilante.desbloquear(esperando[3])
                    otra = asignados[esperando[3]]
                    otra[valor] = otra.get(valor,0)+cantidad
                    motor.en(0, "continuar", (esperando,indice), prioridad=-1)
                registrar_grupo(valor)
        motor.en(0, "fin", datos, prioridad=-1)

    def recibir(destino, entidad, inicio, uid):
        cambiar(destino, 1)
        ejecutar((destino, entidad, inicio, uid))

    def salir(salida, inicio):
        nonlocal salidas, medidas, tiempo_total
        salidas += 1
        por_tipo[salida]["salidas"] += 1
        if motor.reloj >= calentamiento:
            medidas += 1
            por_tipo[salida]["medidas"] += 1
            por_tipo[salida]["tiempo"] += motor.reloj - inicio
            tiempo_total += motor.reloj - inicio

    def transferir(origen, entrada, inicio, uid, ruta):
        nonlocal en_transito
        salida, destino, _, _, viaje, _ = ruta
        if destino == "EXIT" and asignados.get(uid):
            raise ValueError(f"{origen}: faltan instrucciones FREE antes de EXIT para {asignados[uid]}.")
        nombre = nombres[entrada, origen, destino]
        conteos[nombre] += 1
        traslados[origen] += 1
        cambiar(origen, -1)
        demora = sortear(viaje, "viaje:" + nombre)
        viajes[origen] += max(0, min(minutos, motor.reloj+demora)-max(calentamiento,motor.reloj))
        if demora:
            if destino != "EXIT":
                reservas[destino] += 1
            en_transito += 1
            fin = motor.en(demora, "llegada", (origen, destino, salida, inicio, uid), prioridad=-1)
            if hasattr(registrar, "partida"):
                registrar.partida(motor.reloj, uid, origen, destino, salida, fin.instante)
            return
        if registrar is not None:
            registrar(motor.reloj, uid, origen, destino, salida)
        if destino == "EXIT":
            salir(salida, inicio)
        else:
            recibir(destino, salida, inicio, uid)

    def admitir(l):
        # Una solicitud ALT compite en varias colas y se consume una sola vez.
        libres = deque([l])
        atendidas = 0
        while libres:
            destino = libres.popleft()
            while colas[destino] and disponible(destino):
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

    def atender(evento):
        nonlocal generadas, salidas, medidas, tiempo_total
        comprobar()
        if evento.tipo == "continuar":
            ejecutar(*evento.datos)
            return
        if evento.tipo == "arribo":
            i, restantes = evento.datos
            a = proyecto.arribos[i]
            _, _, cantidad, frecuencia = fuentes[i]
            if generadas + cantidad > limite:
                raise LimiteEventos("Se excedió el límite de entidades.")
            generadas += cantidad
            por_tipo[a["entidad"]]["generadas"] += cantidad
            l = a["locacion"]
            for uid in range(generadas - cantidad, generadas):
                if uid % 1024 == 0:
                    comprobar()
                    if uid > generadas - cantidad:
                        yield
                pendientes[uid] = (None, a["entidad"], motor.reloj, i, None)
                colas[l][uid] = None
            yield from admitir(l)
            if restantes > 1:
                motor.en(sortear(frecuencia, f"arribo:{i}"), "arribo", (i, restantes-1))
            return
        if evento.tipo == "llegada":
            nonlocal en_transito
            origen, destino, salida, inicio, uid = evento.datos
            en_transito -= 1
            if registrar is not None:
                registrar(motor.reloj, uid, origen, destino, salida)
            if destino == "EXIT":
                salir(salida, inicio)
            else:
                reservas[destino] -= 1
                recibir(destino, salida, inicio, uid)
            return
        origen, entidad, inicio, uid = evento.datos
        grupo = rutas[entidad, origen]
        if grupo[0][3] is not None:
            azar = motor.flujo(f"ruta:{entidad}:{origen}").random() * 100
            for ruta in grupo:
                azar -= ruta[3]
                if azar < 0:
                    break
            grupo = [ruta]
        for ruta in grupo:
            if ruta[1] == origen or disponible(ruta[1]):
                transferir(origen, entidad, inicio, uid, ruta)
                yield from admitir(origen)
                return
        opciones = {r[1]: r for r in grupo}
        pendientes[uid] = (origen, entidad, inicio, origen, opciones)
        for destino in opciones:
            colas[destino][uid] = None
        vigilante.bloquear(uid, origen, entidad, motor.reloj, destinos=opciones)

    for i, (inicio, cantidad, _, _) in enumerate(fuentes):
        motor.programar(inicio, "arribo", (i, cantidad))
    eventos = 0
    while motor.siguiente and motor.siguiente.instante <= minutos:
        if eventos == limite:
            raise LimiteEventos(f"Límite de {limite} eventos en t={motor.reloj}.")
        if getattr(registrar, "live", False):
            yield motor.siguiente.instante
        yield from atender(motor.paso())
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
    motor.ejecutar(minutos, atender)  # Solo avanza el reloj hasta el horizonte.

    for l in capacidad:
        cambiar(l, 0)
    medias = {l: area[l] / (minutos - calentamiento) for l in capacidad}
    return dict(recursos={n: g.informe(minutos) for n,g in recursos.items()},
                interbloqueos=vigilante.informe(),
                entidades=por_tipo, eventos=eventos, generadas=generadas, salidas=salidas,
                traslados=traslados, minutos_traslado=viajes, en_transito=en_transito, rutas=conteos,
                externas=generadas-salidas-sum(ocupadas.values())-en_transito, ocupacion_final=ocupadas,
                salidas_medidas=medidas, tiempo_medio=tiempo_total/medidas if medidas else None,
                ocupacion_media=medias, utilizacion={
                    l: medias[l]/c for l, c in capacidad.items() if math.isfinite(c)})

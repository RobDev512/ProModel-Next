"""Simulación FIFO de rutas simples. La unidad interna es el minuto."""
from collections import deque
import math
import re

from .agenda import Motor, LimiteEventos


def _unidad(nombre):
    for alias, factor in (("s seg segundo segundos", 1/60),
                          ("m min minuto minutos", 1), ("h hr hora horas", 60)):
        if nombre.strip().lower() in alias.split():
            return factor
    raise ValueError(f"Unidad no admitida: {nombre}")


def _tiempo(texto, base, *, positivo=False, constante=False):
    numero = r"(?:\d+(?:\.\d+)?|\.\d+)"
    match = re.fullmatch(rf"(?:e\(\s*({numero})\s*\)|({numero}))\s*([a-z]*)",
                         texto.strip().lower())
    if not match:
        raise ValueError(f"Tiempo no admitido: {texto!r}")
    expo, fijo, unidad = match.groups()
    valor = float(expo or fijo) * (_unidad(unidad) if unidad else base)
    if not math.isfinite(valor) or (valor == 0 and (positivo or expo)) or (constante and expo):
        raise ValueError(f"Tiempo inválido: {texto}")
    return valor, bool(expo)


def _entero(texto, infinito=False):
    if infinito and texto.strip().upper() == "INF":
        return math.inf
    if not re.fullmatch(r"[0-9]+", texto.strip()) or int(texto) < 1:
        raise ValueError(f"Se requiere entero positivo: {texto!r}")
    return int(texto)


def _compilar(p):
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
        if (clave in rutas or r["regla"].strip().upper() not in ("FIRST 1", "")
                or r["bloque"] not in ("", "1") or r["movimiento"].strip()):
            raise ValueError(f"{clave}: solo se admite una ruta FIRST 1 sin movimiento.")
        if (clave[0] not in entidades or salida not in entidades or clave[1] not in capacidades
                or destino not in capacidades and destino != "EXIT"):
            raise ValueError(f"Referencia de ruta inválida: {clave}")
        op = r["operacion"].strip()
        espera = re.fullmatch(r"wait\s+(.+)", op, re.I)
        if op and not espera:
            raise ValueError(f"Operación no admitida: {op}")
        rutas[clave] = (salida, destino, _tiempo(espera[1] if espera else "0", base))
    for a in p.arribos:
        clave = a["entidad"], a["locacion"]
        if a["logica"].strip():
            raise ValueError("La lógica de arribo aún no se admite.")
        vistas = set()
        while clave[1] != "EXIT":
            if clave in vistas or clave not in rutas:
                raise ValueError(f"Ciclo o ruta incompleta en {clave}")
            vistas.add(clave)
            clave = rutas[clave][:2]
        if not vistas:
            raise ValueError("Arribo sin locación.")
        fuentes.append((_tiempo(a["primera_vez"] or "0", base, constante=True)[0],
                         _entero(a["ocurrencias"], True), _entero(a["cantidad"]),
                         _tiempo(a["frecuencia"], base, positivo=True)))
    if not fuentes:
        raise ValueError("Agrega al menos un arribo.")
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
    colas = {l: deque() for l in capacidad}
    generadas = salidas = medidas = 0
    tiempo_total = 0.0

    def sortear(parametros, nombre):
        media, aleatoria = parametros
        return motor.flujo(nombre).expovariate(1 / media) if aleatoria else media

    def cambiar(l, delta):
        area[l] += ocupadas[l] * max(0, motor.reloj - max(ultimo[l], calentamiento))
        ultimo[l] = motor.reloj
        ocupadas[l] += delta

    def admitir(l):
        # Una pieza bloqueada sigue ocupando su origen hasta conseguir plaza.
        libres = deque([l])
        atendidas = 0
        while libres:
            destino = libres.popleft()
            while colas[destino] and ocupadas[destino] < capacidad[destino]:
                atendidas += 1
                if atendidas % 256 == 0:
                    yield
                comprobar()
                origen, entidad, inicio, uid, fuente = colas[destino].popleft()
                if origen is not None:
                    cambiar(origen, -1)
                    libres.append(origen)
                cambiar(destino, 1)
                if registrar is not None:
                    registrar(motor.reloj, uid, fuente, destino, entidad)
                demora = sortear(rutas[entidad, destino][2], f"servicio:{entidad}:{destino}")
                motor.en(demora, "fin", (destino, entidad, inicio, uid), prioridad=-1)

    def atender(evento):
        nonlocal generadas, salidas, medidas, tiempo_total
        comprobar()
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
                colas[l].append((None, a["entidad"], motor.reloj, uid, i))
            yield from admitir(l)
            if restantes > 1:
                motor.en(sortear(frecuencia, f"arribo:{i}"), "arribo", (i, restantes-1))
            return
        origen, entidad, inicio, uid = evento.datos
        salida, destino, _ = rutas[entidad, origen]
        if destino == "EXIT":
            if registrar is not None:
                registrar(motor.reloj, uid, origen, destino, salida)
            salidas += 1
            por_tipo[salida]["salidas"] += 1
            if motor.reloj >= calentamiento:
                medidas += 1
                por_tipo[salida]["medidas"] += 1
                por_tipo[salida]["tiempo"] += motor.reloj - inicio
                tiempo_total += motor.reloj - inicio
            cambiar(origen, -1)
            yield from admitir(origen)
        else:
            colas[destino].append((origen, salida, inicio, uid, origen))
            yield from admitir(destino)

    for i, (inicio, cantidad, _, _) in enumerate(fuentes):
        motor.programar(inicio, "arribo", (i, cantidad))
    eventos = 0
    while motor.siguiente and motor.siguiente.instante <= minutos:
        if eventos == limite:
            raise LimiteEventos(f"Límite de {limite} eventos en t={motor.reloj}.")
        yield from atender(motor.paso())
        eventos += 1
        if eventos % 128 == 0:
            yield
    motor.ejecutar(minutos, atender)  # Solo avanza el reloj hasta el horizonte.

    for l in capacidad:
        cambiar(l, 0)
    medias = {l: area[l] / (minutos - calentamiento) for l in capacidad}
    return dict(entidades=por_tipo, eventos=eventos, generadas=generadas, salidas=salidas,
                externas=generadas-salidas-sum(ocupadas.values()), ocupacion_final=ocupadas,
                salidas_medidas=medidas, tiempo_medio=tiempo_total/medidas if medidas else None,
                ocupacion_media=medias, utilizacion={
                    l: medias[l]/c for l, c in capacidad.items() if math.isfinite(c)})

"""Detección de interbloqueos (Motor 13). No depende de Qt ni altera la simulación.

Una pieza bloqueada espera un recurso (GET o USE) o lugar en otra locación. El
análisis es prudente: supone que toda pieza activa terminará liberando lo que
tiene. Si aun así un grupo no puede avanzar, el bloqueo es permanente. Por eso
una cola larga o una estación lenta no se confunden con un interbloqueo.

Solo se revisa cuando una pieza queda bloqueada, y a partir de ella: un ciclo
nuevo siempre pasa por la última pieza que se detuvo.
"""
from collections import OrderedDict, deque

MAX_REGISTROS = 50


class Vigilante:
    def __init__(self, capacidad, ocupadas, reservas, colas, recursos, asignados):
        self.capacidad = capacidad
        self.ocupadas = ocupadas
        self.reservas = reservas
        self.colas = colas
        self.recursos = recursos
        self.asignados = asignados
        self.apartados = {}  # pieza que espera transporte: lugar que ya reservó
        self.bloqueadas = {}
        self.en_locacion = {l: OrderedDict() for l in capacidad}
        self.nuevas = []
        self.registros = []
        self.nucleo = set()

    # Avisos del motor ---------------------------------------------------
    def bloquear(self, uid, locacion, entidad, reloj, *, recurso=None, cantidad=0, destinos=()):
        self.bloqueadas[uid] = (locacion, entidad, reloj, recurso, cantidad, tuple(destinos))
        self.en_locacion[locacion][uid] = None
        self.nuevas.append(uid)

    def desbloquear(self, uid):
        dato = self.bloqueadas.pop(uid, None)
        if dato:
            del self.en_locacion[dato[0]][uid]

    # Análisis -----------------------------------------------------------
    def retiene_algo_pedido(self, uid):
        """Sin nadie esperando lo que tiene, la pieza no puede cerrar un ciclo."""
        return any(self.pedida(l) for l in (self.bloqueadas[uid][0], self.apartados.get(uid)) if l) or any(
            self.recursos[r].cola for r in self.asignados.get(uid, ()))

    def pedida(self, locacion):
        return (self.ocupadas[locacion] + self.reservas[locacion] >= self.capacidad[locacion]
                and bool(self.colas[locacion]))

    def anteriores(self):
        """Pieza que va justo delante en la cola FIFO de cada recurso."""
        previa = {}
        for grupo in self.recursos.values():
            antes = None
            for _, (datos, _), _ in grupo.cola:
                previa[datos[3]] = antes
                antes = datos[3]
        return previa

    def impiden(self, uid, previa, detenidas):
        """Piezas de `detenidas` que impiden avanzar a uid. Vacío si puede avanzar."""
        _, _, _, recurso, cantidad, destinos = self.bloqueadas[uid]
        if recurso is None:
            causas = set()
            for destino in destinos:
                ocupan = [u for u in self.en_locacion[destino] if u in detenidas]
                ocupan += [u for u, l in self.apartados.items() if l == destino and u in detenidas]
                if len(ocupan) < self.capacidad[destino]:
                    return set()
                causas.update(ocupan)
            return causas
        causas, retenidas = set(), 0
        for otra, propios in self.asignados.items():
            if recurso in propios and otra in detenidas:
                retenidas += propios[recurso]
                causas.add(otra)
        if self.recursos[recurso].unidades - retenidas >= cantidad:
            causas.clear()
        antes = previa.get(uid)
        if antes is not None and antes in detenidas:
            causas.add(antes)
        return causas

    def escapa(self, uid):
        """Descarte rápido: hay una cadena de lugares que termina en uno que se va a desocupar.

        Si alguna pieza de un lugar lleno puede salir, deja sitio a quien espera entrar. Un falso
        no asegura nada: entonces decide el análisis completo.
        """
        vistos, pila = set(), list(self.bloqueadas[uid][5])
        while pila:
            destino = pila.pop()
            if destino in vistos:
                continue
            vistos.add(destino)
            dentro = self.en_locacion[destino]
            detenidas = len(dentro)
            if self.apartados:
                detenidas += sum(l == destino and u in self.bloqueadas for u, l in self.apartados.items())
            if detenidas < self.capacidad[destino]:
                return True
            for otra in dentro:
                pila.extend(self.bloqueadas[otra][5])
        return False

    def detenidas_desde(self, inicio, previa):
        """Cierre de causas de `inicio`, reducido a las piezas que nunca avanzarán."""
        alcance, causas = set(inicio), {}
        pila = list(inicio)
        while pila:
            uid = pila.pop()
            causas[uid] = self.impiden(uid, previa, self.bloqueadas)
            for otra in causas[uid] - alcance:
                alcance.add(otra)
                pila.append(otra)
        dependen = {uid: set() for uid in alcance}
        for uid, otras in causas.items():
            for otra in otras:
                dependen[otra].add(uid)
        libres = deque(uid for uid in alcance if not causas[uid])
        while libres:
            uid = libres.popleft()
            if uid not in alcance:
                continue
            alcance.discard(uid)
            for otra in dependen[uid]:
                if otra in alcance and not self.impiden(otra, previa, alcance):
                    libres.append(otra)
        return alcance

    def revisar(self, reloj):
        """Registra los interbloqueos que cierran las piezas recién detenidas."""
        nuevas, self.nuevas = self.nuevas, []
        nuevas = [u for u in nuevas if u in self.bloqueadas and self.retiene_algo_pedido(u)]
        if not nuevas or len(self.registros) >= MAX_REGISTROS:
            return
        nuevas = [u for u in nuevas if not self.escapa(u)]
        if not nuevas:
            return
        previa = self.anteriores()
        for uid in nuevas:
            if uid in self.nucleo or not self.impiden(uid, previa, self.bloqueadas):
                continue
            detenidas = self.detenidas_desde([uid], previa)
            if uid not in detenidas:
                continue
            causas = {u: self.impiden(u, previa, detenidas) - {u} for u in detenidas}
            ciclo = self.ciclo(uid, causas)
            if len(ciclo) < 2 or ciclo & self.nucleo:
                continue
            self.nucleo |= ciclo
            # Quien solo va formado en una cola queda detenido, pero no explica el problema.
            directas = {u: self.impiden(u, {}, detenidas) - {u} for u in detenidas}
            breve = self.ciclo(uid, directas)
            self.registros.append(dict(minuto=reloj, piezas=[
                self.ficha(u) for u in sorted(breve if len(breve) > 1 else ciclo)]))

    @staticmethod
    def ciclo(uid, causas):
        """Componente fuertemente conexa de uid en el grafo de esperas."""
        inversas = {u: set() for u in causas}
        for u, otras in causas.items():
            for otra in otras:
                inversas[otra].add(u)

        def alcanza(grafo):
            vistos, pila = {uid}, [uid]
            while pila:
                for otra in grafo[pila.pop()] - vistos:
                    vistos.add(otra)
                    pila.append(otra)
            return vistos
        return alcanza(causas) & alcanza(inversas)

    def ficha(self, uid):
        locacion, entidad, desde, recurso, cantidad, destinos = self.bloqueadas[uid]
        return dict(pieza=uid + 1, entidad=entidad, locacion=locacion, desde=desde,
                    retiene=dict(self.asignados.get(uid, {})), aparta=self.apartados.get(uid),
                    espera=dict(recurso=recurso, cantidad=cantidad) if recurso else dict(lugar=list(destinos)))

    def informe(self):
        """Interbloqueos y número de piezas que ya no pueden avanzar al final."""
        if not self.registros:
            return dict(casos=[], detenidas=0)
        return dict(casos=self.registros,
                    detenidas=len(self.detenidas_desde(list(self.bloqueadas), self.anteriores())))


def describir_pieza(p):
    """Textos de lo que retiene y de lo que espera una pieza."""
    retiene = [f"lugar en {p['locacion']}"] + [f"{n} {r}" for r, n in p["retiene"].items()]
    if p.get("aparta"):
        retiene.append(f"lugar apartado en {p['aparta']}")
    espera = p["espera"]
    falta = (f"{espera['cantidad']} {espera['recurso']}" if "recurso" in espera
             else "lugar en " + " o ".join(espera["lugar"]))
    return ", ".join(retiene), falta


def describir(caso, maximo=4):
    """Una frase por interbloqueo, legible sin conocer el motor."""
    partes = []
    for p in caso["piezas"][:maximo]:
        retiene, espera = describir_pieza(p)
        partes.append(f"{p['entidad']} {p['pieza']} retiene {retiene} y espera {espera}")
    resto = len(caso["piezas"]) - maximo
    if resto > 0:
        partes.append(f"y {resto} más")
    return f"Desde el minuto {caso['minuto']:.2f}: " + "; ".join(partes) + "."

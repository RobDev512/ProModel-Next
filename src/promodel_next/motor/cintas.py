"""Transportadores: piezas que avanzan sobre una banda en orden y con separación real.

Una pieza entra completa por el principio, avanza hasta que su frente toca el final y sale por ahí. Tarda
(largo de la banda - largo de la pieza) / velocidad si nada la detiene. Si la primera no puede salir:
  - con acumulación, las demás siguen hasta tocar a la de adelante;
  - sin acumulación, se detiene la banda completa.

Las posiciones se calculan solo cuando algo ocurre, así que una banda larga no agrega un evento por tramo.
"""
from collections import deque

HOLGURA = 1e-9


class Puesto:
    __slots__ = "uid", "largo", "frente", "etapa", "sigue"

    def __init__(self, uid, largo):
        self.uid, self.largo, self.frente = uid, largo, largo
        self.etapa = "inicio"  # inicio: hace su operación antes de avanzar; mueve; final
        self.sigue = None


class Cinta:
    def __init__(self, nombre, datos, espacios, motor, corte, horizonte, registrar=None):
        self.nombre, self.espacios, self.motor = nombre, espacios, motor
        self.largo, self.velocidad, self.acumula = float(datos["largo"]), float(datos["velocidad"]), datos["acumula"]
        self.corte, self.horizonte = corte, horizonte
        self.aviso = getattr(registrar, "cinta", None)
        self.piezas = deque()  # la primera es la más cercana al final
        self.boca = deque()  # llegaron y todavía no caben
        self.por_llegar = 0.0  # espacio apartado para las que vienen en camino
        self.detenida = False  # turno o falla
        self.ultimo = 0.0
        self.version = 0  # descarta llegadas al final ya programadas
        self.busqueda = 0  # descarta avisos de lugar ya programados
        self.anda = True
        self.ocupado = self.parada = 0.0

    # Movimiento -----------------------------------------------------------
    def marcha(self):
        """Si la banda se mueve. Con acumulación solo la paran un turno o una falla."""
        return not self.detenida and (self.acumula or not self.piezas or self.piezas[0].etapa != "final")

    def anotar(self):
        if self.anda != self.marcha():
            self.anda = not self.anda
            if self.aviso:
                self.aviso(self.motor.reloj, self.nombre, None, self.anda)

    def avanzar(self):
        """Lleva todas las posiciones al instante actual."""
        reloj = self.motor.reloj
        medido = max(0.0, min(reloj, self.horizonte)-max(self.ultimo, self.corte))
        if self.piezas and medido:
            self.ocupado += medido*sum(p.largo for p in self.piezas)
            self.parada += medido*(self.piezas[0].etapa == "final")
        paso = (reloj-self.ultimo)*self.velocidad
        self.ultimo = reloj
        if not self.piezas or not paso or not self.marcha():
            return
        tope = self.largo
        if not self.acumula and self.piezas[0].etapa == "mueve":
            paso = min(paso, self.largo-self.piezas[0].frente)
        for p in self.piezas:
            if p.etapa == "inicio":
                break  # Es la última: todavía no avanza.
            p.frente = min(p.frente+paso, tope)
            tope = p.frente-p.largo

    def programar(self):
        """Avisa cuando la primera llegue al final."""
        self.version += 1
        if self.piezas and not self.detenida and self.piezas[0].etapa == "mueve":
            demora = self.motor.redondear(max(0.0, self.largo-self.piezas[0].frente)/self.velocidad)
            self.motor.en(self.posible(demora), "cinta", (self, "final", self.version), prioridad=-1)

    def posible(self, demora):
        return demora if self.motor.reloj+demora > self.motor.reloj else 0.0

    def llegar(self):
        """La primera tocó el final. Devuelve dónde sigue su operación."""
        self.avanzar()
        p = self.piezas[0]
        p.frente, p.etapa = self.largo, "final"
        self.anotar()
        return p.sigue

    # Entrada y salida -----------------------------------------------------
    def libre(self):
        return self.piezas[-1].frente-self.piezas[-1].largo if self.piezas else self.largo

    def cabe(self, entidad):
        """Si otra pieza puede dirigirse aquí. Cuenta a las que ya vienen."""
        self.avanzar()
        falta = self.por_llegar+self.espacios[entidad]
        if not self.boca and self.libre() >= falta-HOLGURA:
            return True
        if not self.boca:
            self.buscar(falta)
        return False

    def buscar(self, falta):
        """Programa el momento en que habrá ese espacio al principio, si no depende de otra salida."""
        self.busqueda += 1
        if self.detenida:
            return
        espera = 0.0
        if self.piezas:
            ultima = self.piezas[-1]
            meta = falta+ultima.largo
            if self.acumula:
                alcance = self.largo-sum(p.largo for p in self.piezas)+ultima.largo
            else:
                alcance = ultima.frente+(self.largo-self.piezas[0].frente if self.marcha() else 0.0)
            if ultima.etapa == "inicio" or meta > alcance+HOLGURA:
                return
            espera = max(0.0, meta-ultima.frente)/self.velocidad
        if falta <= self.largo+HOLGURA:
            self.motor.en(self.posible(espera), "cinta", (self, "lugar", self.busqueda), prioridad=-1)

    def entrar(self, datos):
        """Devuelve True si la pieza ya está sobre la banda; si no, espera en la boca."""
        self.avanzar()
        largo = self.espacios[datos[1]]
        if self.boca or self.libre() < largo-HOLGURA:
            self.boca.append(datos)
            if len(self.boca) == 1:
                self.buscar(largo)
            return False
        self.piezas.append(Puesto(datos[3], largo))
        return True

    def siguiente(self):
        """La primera de la boca, si ya cabe y entró."""
        self.avanzar()
        if self.boca:
            datos, largo = self.boca[0], self.espacios[self.boca[0][1]]
            if self.libre() >= largo-HOLGURA:
                self.boca.popleft()
                self.piezas.append(Puesto(datos[3], largo))
                return datos
            self.buscar(largo)
        return None

    def mover(self, uid, sigue):
        """Empieza a avanzar. Devuelve False si ya lo había hecho."""
        p = next(p for p in reversed(self.piezas) if p.uid == uid)
        if p.etapa != "inicio":
            return False
        self.avanzar()
        p.etapa, p.sigue = "mueve", sigue
        if self.aviso:
            self.aviso(self.motor.reloj, self.nombre, uid, True)
        if p is self.piezas[0]:
            self.programar()
        return True

    def salir(self, uid):
        self.avanzar()
        primera = self.piezas[0].uid == uid
        self.piezas.remove(next(p for p in self.piezas if p.uid == uid))
        self.anotar()
        if primera:
            self.programar()

    def parar(self):
        self.avanzar()
        self.detenida = True
        self.version += 1
        self.busqueda += 1
        self.anotar()

    def seguir(self):
        self.avanzar()
        self.detenida = False
        self.anotar()
        self.programar()

    def informe(self, horizonte):
        total = horizonte-self.corte
        return dict(ocupado=self.ocupado/total/self.largo, parada=self.parada/total)

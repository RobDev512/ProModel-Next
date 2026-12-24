"""Agenda en unidades del modelo. Un solo consumidor por réplica."""
from __future__ import annotations

import heapq
import math
from dataclasses import dataclass, field
from random import Random
from typing import Callable


@dataclass(order=True, frozen=True, slots=True)
class Evento:
    instante: float
    prioridad: int
    orden: int
    tipo: str = field(compare=False)
    datos: object = field(default=None, compare=False)


class LimiteEventos(RuntimeError):
    """La agenda conserva el siguiente evento para poder reanudar."""


def _tiempo(valor: float) -> float:
    if type(valor) is float and 0. <= valor < math.inf:
        return valor  # El caso de casi todos los eventos.
    if isinstance(valor, bool) or not isinstance(valor, (float, int)):
        raise TypeError("El tiempo debe ser numérico.")
    try:
        valor = float(valor)
    except OverflowError as exc:
        raise ValueError("Tiempo fuera de rango.") from exc
    if not math.isfinite(valor) or valor < 0:
        raise ValueError("El tiempo debe ser finito y no negativo.")
    return valor


class Motor:
    def __init__(self, semilla: int, precision: float = 0.):
        if type(semilla) is not int:
            raise TypeError("La semilla debe ser entera.")
        self._semilla = semilla
        self.precision = _tiempo(precision)
        self._flujos: dict[str, Random] = {}
        self._agenda: list[tuple[float, int, int, Evento]] = []  # Las tuplas se ordenan más rápido.
        self._reloj = 0.0
        self._orden = 0
        self._activo = False

    @property
    def reloj(self) -> float:
        return self._reloj

    @property
    def pendientes(self) -> int:
        return len(self._agenda)

    @property
    def siguiente(self) -> Evento | None:
        return self._agenda[0][3] if self._agenda else None

    def flujo(self, nombre: str) -> Random:
        """Cada fuente conserva su secuencia aunque se usen otras entre sorteos."""
        if not isinstance(nombre, str) or not nombre.strip():
            raise ValueError("El flujo necesita un nombre.")
        if nombre not in self._flujos:
            self._flujos[nombre] = Random(f"{self._semilla}:{nombre}")
        return self._flujos[nombre]

    def programar(self, instante: float, tipo: str, datos=None, *, prioridad: int = 0) -> Evento:
        """Tiempo absoluto. En empates gana la menor prioridad numérica y luego FIFO."""
        instante = _tiempo(instante)
        if instante < self.reloj:
            raise ValueError("No se puede programar en el pasado.")
        if not isinstance(tipo, str) or not tipo.strip():
            raise ValueError("Indica el tipo de evento.")
        if type(prioridad) is not int:
            raise TypeError("La prioridad debe ser entera.")
        evento = Evento(instante, prioridad, self._orden, tipo, datos)
        heapq.heappush(self._agenda, (instante, prioridad, self._orden, evento))
        self._orden += 1
        return evento

    def en(self, demora: float, tipo: str, datos=None, *, prioridad: int = 0) -> Evento:
        demora = _tiempo(demora)
        instante = self.reloj + demora
        if self.precision:
            # Los tiempos ya vienen redondeados: aquí solo se quita el error de la suma, para que
            # dos eventos del mismo paso empaten de verdad.
            paso = round(instante/self.precision)*self.precision
            if paso >= self.reloj and abs(paso-instante) < 1e-6*self.precision:
                instante = paso
        if demora and instante == self.reloj:
            raise ValueError("Demora demasiado pequeña para la precisión del reloj.")
        return self.programar(instante, tipo, datos, prioridad=prioridad)

    def redondear(self, demora: float) -> float:
        """Demora en pasos completos del reloj, como la usa ProModel."""
        return round(demora/self.precision)*self.precision if self.precision else demora

    def paso(self) -> Evento | None:
        if self._activo:
            raise RuntimeError("No se puede avanzar el reloj desde un manejador.")
        if not self._agenda:
            return None
        evento = heapq.heappop(self._agenda)[3]
        self._reloj = evento.instante
        return evento

    def ejecutar(self, hasta: float, atender: Callable[[Evento], None], *,
                 limite: int = 1_000_000) -> int:
        """Procesa hasta el horizonte inclusive. Un fallo consume el evento en curso."""
        if self._activo:
            raise RuntimeError("Ejecución anidada.")
        hasta = _tiempo(hasta)
        if hasta < self.reloj:
            raise ValueError("El horizonte precede al reloj.")
        if type(limite) is not int or limite <= 0:
            raise ValueError("El límite debe ser un entero positivo.")
        if not callable(atender):
            raise TypeError("Se requiere una función para atender eventos.")
        total = 0
        while self._agenda and self._agenda[0][0] <= hasta:
            if total == limite:
                raise LimiteEventos(f"Límite de {limite} eventos en t={self.reloj}.")
            evento = self.paso()
            self._activo = True
            try:
                atender(evento)
            finally:
                self._activo = False
            total += 1
        self._reloj = hasta
        return total

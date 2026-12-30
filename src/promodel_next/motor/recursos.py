"""Recursos estáticos compartidos. Solicitudes completas en orden FIFO."""
from collections import deque


class Grupo:
    def __init__(self, unidades, calentamiento):
        self.unidades = unidades
        self.corte = calentamiento
        self.cola = deque()
        self.ocupadas = self.capturas = self.liberaciones = self.medidas = self.usos = 0
        self.ultimo = self.area = self.espera = 0.
        self.en_turno, self.averiadas = True, 0
        self.area_turno = self.area_falla = 0.

    @property
    def fuera(self):
        """Unidades que no se pueden asignar. Las ocupadas terminan antes su servicio."""
        return self.averiadas if self.en_turno else self.unidades

    def integrar(self, reloj):
        lapso = max(0, reloj - max(self.corte, self.ultimo))
        self.area += self.ocupadas * lapso
        if self.fuera:
            libres = self.unidades - self.ocupadas
            falla = min(self.averiadas, libres)
            self.area_falla += falla * lapso
            if not self.en_turno:
                self.area_turno += (libres - falla) * lapso
        self.ultimo = reloj

    def tomar(self, reloj, solicitud, cantidad):
        self.ocupadas += cantidad
        self.capturas += cantidad
        if reloj >= self.corte:
            self.medidas += 1
            self.usos += cantidad
            self.espera += reloj - max(solicitud, self.corte)

    def solicitar(self, reloj, datos, cantidad):
        if self.cola or self.ocupadas + cantidad > self.unidades - self.fuera:
            self.cola.append((reloj, datos, cantidad))
            return False
        self.integrar(reloj)
        self.tomar(reloj, reloj, cantidad)
        return True

    def liberar(self, reloj, cantidad):
        self.integrar(reloj)
        self.ocupadas -= cantidad
        self.liberaciones += cantidad
        yield from self.repartir(reloj)

    def ajustar(self, reloj, en_turno=None, averiadas=None):
        """Cambian las unidades en servicio; entrega las que ya alcancen."""
        self.integrar(reloj)
        if en_turno is not None:
            self.en_turno = en_turno
        if averiadas is not None:
            self.averiadas = averiadas
        yield from self.repartir(reloj)

    def repartir(self, reloj):
        while self.cola and self.ocupadas + self.cola[0][2] <= self.unidades - self.fuera:
            solicitud, datos, n = self.cola.popleft()
            self.tomar(reloj, solicitud, n)
            yield datos, n

    def informe(self, horizonte):
        self.integrar(horizonte)
        return dict(unidades=self.unidades, ocupadas=self.ocupadas,
                    disponibles=self.unidades-self.ocupadas, en_cola=len(self.cola),
                    capturas=self.capturas, liberaciones=self.liberaciones,
                    medidas=self.medidas, minutos_espera=self.espera,
                    espera_media=self.espera/self.medidas if self.medidas else None,
                    utilizacion=self.area/(horizonte-self.corte)/self.unidades)

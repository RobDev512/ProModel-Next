"""Recursos estáticos compartidos. Solicitudes completas en orden FIFO."""
from collections import deque


class Grupo:
    def __init__(self, unidades, calentamiento):
        self.unidades = unidades
        self.corte = calentamiento
        self.cola = deque()
        self.ocupadas = self.capturas = self.liberaciones = self.medidas = 0
        self.ultimo = self.area = self.espera = 0.

    def integrar(self, reloj):
        self.area += self.ocupadas * max(0, reloj - max(self.corte, self.ultimo))
        self.ultimo = reloj

    def tomar(self, reloj, solicitud, cantidad):
        self.ocupadas += cantidad
        self.capturas += cantidad
        if reloj >= self.corte:
            self.medidas += 1
            self.espera += reloj - max(solicitud, self.corte)

    def solicitar(self, reloj, datos, cantidad):
        if self.cola or self.ocupadas + cantidad > self.unidades:
            self.cola.append((reloj, datos, cantidad))
            return False
        self.integrar(reloj)
        self.tomar(reloj, reloj, cantidad)
        return True

    def liberar(self, reloj, cantidad):
        self.integrar(reloj)
        self.ocupadas -= cantidad
        self.liberaciones += cantidad
        while self.cola and self.ocupadas + self.cola[0][2] <= self.unidades:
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

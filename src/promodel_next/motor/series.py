"""Evolución de una medida en el tiempo, como promedio de cada uno de TRAMOS intervalos iguales."""
TRAMOS = 240


class Serie:
    __slots__ = "ancho", "areas", "valor", "ultimo"

    def __init__(self, horizonte, valor=0):
        self.ancho = horizonte/TRAMOS
        self.areas = [0.]*TRAMOS
        self.valor, self.ultimo = valor, 0.

    def poner(self, t, valor):
        if self.valor and t > self.ultimo:
            i, j = int(self.ultimo/self.ancho), min(TRAMOS-1, int(t/self.ancho))
            if i >= j:
                self.areas[j] += self.valor*(t-self.ultimo)
            else:
                self.areas[i] += self.valor*((i+1)*self.ancho-self.ultimo)
                for k in range(i+1, j):
                    self.areas[k] += self.valor*self.ancho
                self.areas[j] += self.valor*(t-j*self.ancho)
        self.ultimo, self.valor = t, valor

    def cerrar(self, horizonte):
        self.poner(horizonte, self.valor)
        return [a/self.ancho for a in self.areas]

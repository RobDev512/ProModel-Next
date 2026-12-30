"""Unidades de un recurso móvil: dónde está cada una, a quién atiende y cuánto viaja.

Los viajes se conocen completos al empezar, así que no agregan eventos. El regreso a la
base se puede interrumpir: la unidad termina el tramo en que va y desde ahí atiende.
"""
import math

from ..models.redes import camino


class Unidad:
    def __init__(self, nodo):
        self.nodo = nodo
        self.pieza = None
        self.regreso = None  # (inicio, [(fin, tramo, desde, hasta), ...])


class Flota:
    def __init__(self, nombre, datos, red, unidades, corte, horizonte, registrar=None):
        self.nombre, self.datos, self.red = nombre, datos, red
        self.corte, self.horizonte = corte, horizonte
        self.unidades = [Unidad(datos["base"]) for _ in range(unidades)]
        self.aviso = getattr(registrar, "movil", None)
        self.recortar = getattr(registrar, "movil_corte", None)
        self.caminos = {}
        self.viajes = 0
        self.distancia = 0.0
        self.tiempos = dict(cargado=0.0, vacio=0.0, regreso=0.0)
        if self.aviso:
            for i, u in enumerate(self.unidades):
                self.aviso(nombre, i, 0.0, *red["nodos"][u.nodo], None)

    def ruta(self, a, b, velocidad):
        clave = a, b, velocidad
        if clave not in self.caminos:
            pasos = camino(self.red, a, b)
            self.caminos[clave] = [(i, x, y, self.red["tramos"][i]["distancia"] /
                                    (velocidad * self.red["tramos"][i]["factor"])) for i, x, y in pasos]
        return self.caminos[clave]

    def sumar(self, clase, inicio, fin):
        self.tiempos[clase] += max(0, min(self.horizonte, fin) - max(self.corte, inicio))

    def marcar(self, i, t, nodo, pieza=None):
        if self.aviso:
            self.aviso(self.nombre, i, t, *self.red["nodos"][nodo], pieza)

    def recorrer(self, i, t, pasos, clase, pieza=None, visible=True):
        """Suma un viaje completo desde t y devuelve su final."""
        if visible:
            self.marcar(i, t, self.unidades[i].nodo, pieza)
        inicio = t
        for tramo, _, hasta, duracion in pasos:
            if self.corte <= t <= self.horizonte:
                self.distancia += self.red["tramos"][tramo]["distancia"]
            t += duracion
            if visible:
                self.marcar(i, t, hasta, pieza)
            self.unidades[i].nodo = hasta
        self.sumar(clase, inicio, t)
        return t

    def lista(self, u, t):
        """Instante y nodo desde donde la unidad libre puede salir."""
        if u.regreso:
            inicio, tramos = u.regreso
            if t <= inicio:
                return t, u.nodo
            for fin, _, _, hasta in tramos:
                if t <= fin:
                    return fin, hasta
            return t, tramos[-1][3]
        return t, u.nodo

    def cerrar_regreso(self, i, t):
        """Anota lo que la unidad alcanzó a recorrer hacia su base."""
        u = self.unidades[i]
        if not u.regreso:
            return t
        listo, nodo = self.lista(u, t)
        inicio, tramos = u.regreso
        u.regreso = None
        if self.recortar:
            self.recortar(self.nombre, i, max(inicio, listo))
        if t <= inicio:
            return t
        hechos = []
        antes = inicio
        for fin, tramo, desde, hasta in tramos:
            if fin <= listo:
                hechos.append((tramo, desde, hasta, fin - antes))
                antes = fin
        self.recorrer(i, inicio, hechos, "regreso", visible=False)  # se dibujó al planearlo
        u.nodo = nodo
        return max(t, listo)

    def traer(self, t, pieza, nodo, cantidad):
        """Asigna las unidades libres más cercanas y devuelve cuándo están todas en el nodo."""
        vacio = self.datos["vacio"]
        libres = []
        for i, u in enumerate(self.unidades):
            if u.pieza is None:
                listo, desde = self.lista(u, t)
                libres.append((listo + math.fsum(p[3] for p in self.ruta(desde, nodo, vacio)), i))
        final = t
        for _, i in sorted(libres)[:cantidad]:
            u = self.unidades[i]
            listo = self.cerrar_regreso(i, t)
            u.pieza = pieza
            final = max(final, self.recorrer(i, listo, self.ruta(u.nodo, nodo, vacio), "vacio"))
        return final

    def propias(self, pieza):
        return [i for i, u in enumerate(self.unidades) if u.pieza == pieza]

    def pasar(self, pieza, otra):
        """Las unidades de una pieza que se une a otra quedan con esa otra."""
        for u in self.unidades:
            if u.pieza == pieza:
                u.pieza = otra

    def acercar(self, t, pieza, nodo):
        """La pieza ya tenía la unidad; va por ella si quedó en otro nodo."""
        i = self.propias(pieza)[0]
        return self.recorrer(i, t, self.ruta(self.unidades[i].nodo, nodo, self.datos["vacio"]), "vacio")

    def duracion(self, a, b):
        return math.fsum(p[3] for p in self.ruta(a, b, self.datos["cargado"])) + self.datos["dejar"]

    def llevar(self, t, pieza, destino):
        """Viaje con carga; incluye el tiempo para dejarla."""
        i = self.propias(pieza)[0]
        if self.corte <= t <= self.horizonte:
            self.viajes += 1
        fin = self.recorrer(i, t, self.ruta(self.unidades[i].nodo, destino, self.datos["cargado"]), "cargado", pieza)
        self.marcar(i, fin + self.datos["dejar"], destino)
        return fin + self.datos["dejar"]

    def soltar(self, t, pieza, cantidad):
        """Libera unidades y planea su regreso; si otra pieza las toma ya, no se mueven."""
        for i in self.propias(pieza)[-cantidad:]:
            u = self.unidades[i]
            u.pieza = None
            if self.datos["regresa"] and u.nodo != self.datos["base"]:
                fin, plan = t, []
                self.marcar(i, t, u.nodo)
                for tramo, desde, hasta, duracion in self.ruta(u.nodo, self.datos["base"], self.datos["vacio"]):
                    fin += duracion
                    plan.append((fin, tramo, desde, hasta))
                    self.marcar(i, fin, hasta)
                u.regreso = t, plan

    def informe(self):
        for i, u in enumerate(self.unidades):
            if u.regreso:
                # Lo que falte después del horizonte no se cuenta en los tiempos.
                inicio, tramos = u.regreso
                antes, hechos = inicio, []
                for fin, tramo, desde, hasta in tramos:
                    hechos.append((tramo, desde, hasta, fin - antes))
                    antes = fin
                u.regreso = None
                self.recorrer(i, inicio, hechos, "regreso", visible=False)
        total = (self.horizonte - self.corte) * len(self.unidades)
        return dict(viajes=self.viajes, distancia=self.distancia, **{k: v / total for k, v in self.tiempos.items()})

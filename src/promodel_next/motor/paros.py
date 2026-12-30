"""Turnos, descansos y fallas dentro del motor. No depende de Qt.

Una locación detenida no recibe piezas y pausa sus operaciones, que después siguen con
el tiempo que faltaba; con `termina`, espera a quedar vacía. Un recurso termina el servicio en curso y deja de asignarse: el
grupo atiende con menos unidades hasta que vuelven.
"""
from collections import deque

from ..models.turnos import Calendario


class Cuenta:
    """Tiempo pendiente que se puede pausar. La versión descarta avisos ya programados."""

    __slots__ = "restante", "inicio", "version", "aviso"

    def __init__(self, restante, aviso):
        self.restante, self.aviso = restante, aviso
        self.inicio, self.version = None, 0

    def correr(self, motor):
        if self.inicio is None:
            self.inicio = motor.reloj
            self.version += 1
            if motor.reloj+self.restante == motor.reloj:
                self.restante = 0.
            tipo, prioridad = self.aviso[0], self.aviso[1]
            motor.en(self.restante, tipo, (self, self.version), prioridad=prioridad)

    def pausar(self, reloj):
        if self.inicio is not None:
            self.restante = max(0., self.restante-(reloj-self.inicio))
            self.inicio = None
            self.version += 1


class Puesto:
    """Una locación con turno o fallas."""

    def __init__(self, nombre, ficha, inicio, corte, horizonte):
        self.nombre, self.fallas = nombre, ficha["leidas"]
        self.calendario = Calendario(ficha["turno"], inicio) if ficha["turno"] else None
        self.corte, self.horizonte = corte, horizonte
        self.motivos = set()
        self.termina = ficha.get("termina", False)
        self.esperan = {}  # motivos que aguardan a que la locación se vacíe: qué hacer al parar
        self.tareas = {}
        self.desgaste = {}  # falla por uso: tiempo de operación que le falta
        self.ultimo = 0.
        self.tiempos = dict(turno=0., falla=0., operando=0.)
        self.averias = 0

    def integrar(self, reloj):
        clase = ("falla" if self.motivos-{"turno"} else "turno") if self.motivos else "operando" if self.tareas else None
        if clase:
            self.tiempos[clase] += max(0, min(reloj, self.horizonte)-max(self.ultimo, self.corte))
        self.ultimo = reloj

    @property
    def estado(self):
        return 0 if not self.motivos else 2 if self.motivos-{"turno"} else 1


class Paros:
    def __init__(self, fichas, motor, proyecto, recursos, sortear, admitir, conceder, corte, horizonte, registrar, ocupadas, cintas=()):
        self.cintas = cintas
        self.motor, self.recursos = motor, recursos
        self.sortear, self.admitir, self.conceder = sortear, admitir, conceder
        self.corte = corte
        self.aviso = getattr(registrar, "paro", None)
        inicio = proyecto.disponibilidad["inicio"]
        self.puestos = {n: Puesto(n, f, inicio, corte, horizonte) for n, f in fichas["locaciones"].items()}
        self.equipos = {n: (Calendario(f["turno"], inicio) if f["turno"] else None, f["leidas"])
                        for n, f in fichas["recursos"].items()}
        self.ocupadas = ocupadas
        self.pendientes = set()  # locaciones que pararán al vaciarse
        self.detenidas = set()
        self.por_reparar = {n: deque() for n in self.equipos}
        self.reparando = {n: {} for n in self.equipos}  # unidad: fallas en reparación
        self.averiadas = {n: {} for n in self.equipos}  # unidad: fallas activas
        self.conteo = dict.fromkeys(self.equipos, 0)

    def iniciar(self):
        """Estado del minuto cero y primeros avisos."""
        for nombre, p in self.puestos.items():
            if p.calendario:
                if not p.calendario.activo(0):
                    p.motivos.add("turno")
                    self.detenidas.add(nombre)
                    if nombre in self.cintas:
                        self.cintas[nombre].parar()
                self.programar_turno("L", nombre, p.calendario)
            for i, falla in enumerate(p.fallas):
                self.proxima_locacion(p, i)
            self.avisar("L", nombre, p.estado)
        for nombre, (calendario, fallas) in self.equipos.items():
            if calendario:
                self.recursos[nombre].en_turno = calendario.activo(0)
                self.programar_turno("R", nombre, calendario)
            for unidad in range(self.recursos[nombre].unidades if fallas else 0):
                for i in range(len(fallas)):
                    self.proxima_recurso(nombre, unidad, i)
            self.avisar("R", nombre, self.recursos[nombre].fuera)

    def avisar(self, clase, nombre, estado):
        if self.aviso:
            self.aviso(self.motor.reloj, clase, nombre, estado)

    def programar_turno(self, clase, nombre, calendario):
        cambio = calendario.siguiente(self.motor.reloj)
        if cambio < float("inf"):
            self.motor.programar(cambio, "turno", (clase, nombre))

    # Operaciones de una locación ----------------------------------------
    def trabajar(self, locacion, demora, tipo, datos):
        """Programa una operación que se pausa mientras la locación esté detenida."""
        p = self.puestos[locacion]
        p.integrar(self.motor.reloj)
        cuenta = Cuenta(demora, ("trabajo", -1, locacion, tipo, datos))
        p.tareas[cuenta] = None
        if not p.motivos:
            cuenta.correr(self.motor)
            for uso in p.desgaste.values():
                uso.correr(self.motor)

    def terminar(self, cuenta):
        """Cierra una operación y devuelve el evento original."""
        _, _, locacion, tipo, datos = cuenta.aviso
        p = self.puestos[locacion]
        p.integrar(self.motor.reloj)
        del p.tareas[cuenta]
        if not p.tareas:
            for uso in p.desgaste.values():
                uso.pausar(self.motor.reloj)
        return tipo, datos

    def detener(self, p, motivo, al_parar=None):
        if p.termina and not p.motivos and self.ocupadas[p.nombre]:
            # No recibe más piezas, pero termina las que tiene.
            p.esperan[motivo] = al_parar
            self.pendientes.add(p.nombre)
            self.detenidas.add(p.nombre)
            return
        self.parar(p, motivo)
        if al_parar:
            al_parar()

    def vaciada(self, nombre):
        """Salió la última pieza de una locación que debía parar."""
        p = self.puestos[nombre]
        self.pendientes.discard(nombre)
        esperan, p.esperan = p.esperan, {}
        for motivo, al_parar in esperan.items():
            self.parar(p, motivo)
            if al_parar:
                al_parar()

    def parar(self, p, motivo):
        p.integrar(self.motor.reloj)
        if not p.motivos:
            for cuenta in (*p.tareas, *p.desgaste.values()):
                cuenta.pausar(self.motor.reloj)
            self.detenidas.add(p.nombre)
            if p.nombre in self.cintas:
                self.cintas[p.nombre].parar()
        p.motivos.add(motivo)
        self.avisar("L", p.nombre, p.estado)

    def reanudar(self, p, motivo):
        p.integrar(self.motor.reloj)
        p.motivos.discard(motivo)
        if motivo in p.esperan:  # Terminó antes de que la locación se vaciara: no llegó a parar.
            del p.esperan[motivo]
            if not p.esperan:
                self.pendientes.discard(p.nombre)
        self.avisar("L", p.nombre, p.estado)
        if p.motivos or p.esperan:
            return
        self.detenidas.discard(p.nombre)
        if p.nombre in self.cintas:
            self.cintas[p.nombre].seguir()
        for cuenta in p.tareas:
            cuenta.correr(self.motor)
        if p.tareas:
            for uso in p.desgaste.values():
                uso.correr(self.motor)
        yield from self.admitir(p.nombre)

    def proxima_locacion(self, p, i):
        nombre, base, cada, _, _ = p.fallas[i]
        demora = self.sortear(cada, f"falla:{p.nombre}:{nombre}", positivo=True)
        if base == "uso":
            p.desgaste[i] = uso = Cuenta(demora, ("desgaste", 0, p.nombre, i))
            if p.tareas and not p.motivos:
                uso.correr(self.motor)
        else:
            self.motor.en(demora, "falla", ("L", p.nombre, 0, i))

    # Unidades de un recurso ---------------------------------------------
    def proxima_recurso(self, nombre, unidad, i):
        falla, _, cada, _, _ = self.equipos[nombre][1][i]
        self.motor.en(self.sortear(cada, f"falla:{nombre}:{falla} ({unidad+1})", positivo=True),
                      "falla", ("R", nombre, unidad, i))

    def ajustar(self, nombre, **cambios):
        """Cambia las unidades disponibles y entrega las que se puedan."""
        grupo = self.recursos[nombre]
        for solicitud, cantidad in list(grupo.ajustar(self.motor.reloj, **cambios)):
            self.conceder(nombre, solicitud, cantidad)
        self.reparar(nombre)
        self.avisar("R", nombre, grupo.fuera)

    def reparar(self, nombre):
        """La reparación empieza cuando la unidad averiada termina lo que hacía."""
        if nombre not in self.por_reparar:
            return
        grupo, cola, activas = self.recursos[nombre], self.por_reparar[nombre], self.reparando[nombre]
        while cola and (cola[0][0] in activas or grupo.unidades-grupo.ocupadas > len(activas)):
            unidad, i = cola.popleft()
            activas[unidad] = activas.get(unidad, 0)+1
            falla, _, _, dura, _ = self.equipos[nombre][1][i]
            self.motor.en(self.sortear(dura, f"reparacion:{nombre}:{falla} ({unidad+1})", positivo=True),
                          "repara", ("R", nombre, unidad, i))

    # Avisos del motor ---------------------------------------------------
    def atender(self, evento):
        if evento.tipo == "turno":
            clase, nombre = evento.datos
            calendario = self.puestos[nombre].calendario if clase == "L" else self.equipos[nombre][0]
            activo = calendario.activo(self.motor.reloj)
            self.programar_turno(clase, nombre, calendario)
            if clase == "R":
                self.ajustar(nombre, en_turno=activo)
            elif activo:
                yield from self.reanudar(self.puestos[nombre], "turno")
            else:
                self.detener(self.puestos[nombre], "turno")
            return
        if evento.tipo == "desgaste":
            _, _, nombre, i = evento.datos[0].aviso
            self.puestos[nombre].desgaste.pop(i)
            clase, unidad = "L", 0
        else:
            clase, nombre, unidad, i = evento.datos
        if evento.tipo == "repara":
            if clase == "L":
                yield from self.reanudar(self.puestos[nombre], ("falla", i))
                if not self.puestos[nombre].fallas[i][4]:
                    self.proxima_locacion(self.puestos[nombre], i)
                return
            for fallas in (self.reparando[nombre], self.averiadas[nombre]):
                fallas[unidad] -= 1
                if not fallas[unidad]:
                    del fallas[unidad]
            if not self.equipos[nombre][1][i][4]:
                self.proxima_recurso(nombre, unidad, i)
            self.ajustar(nombre, averiadas=len(self.averiadas[nombre]))
            return
        if clase == "L":
            p = self.puestos[nombre]
            falla, _, _, dura, desde_inicio = p.fallas[i]
            if desde_inicio:
                self.proxima_locacion(p, i)
                if ("falla", i) in p.motivos or ("falla", i) in p.esperan:
                    return  # La anterior sigue en curso.
            if self.motor.reloj >= self.corte:
                p.averias += 1
            self.detener(p, ("falla", i), lambda: self.motor.en(
                self.sortear(dura, f"reparacion:{nombre}:{falla}", positivo=True), "repara", ("L", nombre, 0, i)))
            return
        if self.equipos[nombre][1][i][4]:
            self.proxima_recurso(nombre, unidad, i)
            if (unidad, i) in self.por_reparar[nombre] or unidad in self.reparando[nombre]:
                return  # La anterior sigue en curso.
        if self.motor.reloj >= self.corte:
            self.conteo[nombre] += 1
        self.averiadas[nombre][unidad] = self.averiadas[nombre].get(unidad, 0)+1
        self.por_reparar[nombre].append((unidad, i))
        self.ajustar(nombre, averiadas=len(self.averiadas[nombre]))

    def informe(self, horizonte):
        """Fracciones del tiempo medido. `uso` se refiere solo al tiempo disponible."""
        total, filas = horizonte-self.corte, []
        for nombre, p in self.puestos.items():
            p.integrar(horizonte)
            t = {k: v/total for k, v in p.tiempos.items()}
            libre = 1-t["turno"]-t["falla"]
            filas.append(dict(tipo="Locación", nombre=nombre, disponible=max(0., libre), turno=t["turno"], falla=t["falla"],
                              fallas=p.averias, uso=min(1., t["operando"]/libre) if libre > 1e-12 else None))
        for nombre in self.equipos:
            g = self.recursos[nombre]
            g.integrar(horizonte)
            total_u = total*g.unidades
            turno, falla = g.area_turno/total_u, g.area_falla/total_u
            libre = 1-turno-falla
            filas.append(dict(tipo="Recurso", nombre=nombre, disponible=max(0., libre), turno=turno, falla=falla,
                              fallas=self.conteo[nombre], uso=min(1., g.area/total_u/libre) if libre > 1e-12 else None))
        return filas

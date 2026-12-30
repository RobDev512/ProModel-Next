"""Expresiones de las operaciones (Motor 14).

Lee aritmética, variables, atributos, funciones y distribuciones, y las compila
a funciones de Python. No usa eval: un modelo ajeno no puede ejecutar código.

    Peso * 1.5 + 2        (Total + 1) MOD 3        2 ^ N
    ROUND(x) TRUNC(x) ABS(x) SQRT(x) MIN(a, b) MAX(a, b)
    CLOCK() CLOCK(h) CONTENTS(Fila) CONTENTS("Fila 1")
    E(media) U(a, b) TRI(a, m, b) N(m, s) GAMMA(k, t) WEIBULL(k, t) LOGN(m, s)
    Tabla[2] Tabla[i, j]   Costo(Peso, 3)   Demanda()      arreglo, subrutina y distribución de usuario

Las condiciones añaden = <> < <= > >= y AND, OR, NOT:  Peso > 4 AND NOT Tipo = 2
"""
import math
import random
import re
from bisect import bisect_right
from copy import copy
from dataclasses import dataclass, field
from itertools import accumulate

from ..models.simbolos import CONSULTAS, DISTRIBUCIONES, RESERVADAS, UNIDADES
from .distribuciones import Distribucion

FICHAS = re.compile(r'\s*(?:(\d+(?:\.\d+)?|\.\d+)|([^\W\d]\w*)|"([^"]*)"|(\*\*|<=|>=|<>|!=|==|[-+*/^(),<>=\[\]]))')
MAX_TEXTO, MAX_NIVEL = 1000, 60


class ErrorExpresion(ValueError):
    """Texto mal escrito o con nombres desconocidos."""


class ErrorEvaluacion(ValueError):
    """El cálculo falló durante la corrida."""


class Contexto:
    """Lo que una expresión puede consultar mientras corre el modelo."""
    __slots__ = ("variables", "atributos", "rng", "motor", "ocupadas", "arreglos", "asignar", "locales", "consultar")

    def __init__(self, variables, motor, ocupadas):
        self.variables = variables
        self.atributos = None
        self.rng = None
        self.motor = motor
        self.ocupadas = ocupadas
        self.arreglos = ()
        self.asignar = None  # guarda un valor en una variable, un atributo o una casilla
        self.locales = 0  # casillas que necesita una pieza además de sus atributos
        self.consultar = None  # responde CAP, FREEUNITS y las demás consultas del modelo


class Simbolos:
    """Nombres disponibles en un modelo, sin distinguir mayúsculas."""

    def __init__(self, proyecto):
        self.variables = {n.casefold(): (i, d["tipo"] == "Entera", n) for i, (n, d) in enumerate(proyecto.variables.items())}
        self.atributos = {n.casefold(): (i, d["tipo"] == "Entera", n) for i, (n, d) in enumerate(proyecto.atributos.items())}
        self.locaciones = {l["nombre"].casefold(): l["nombre"] for l in proyecto.locaciones}
        self.entidades = {e["nombre"].casefold(): e["nombre"] for e in proyecto.entidades}
        self.recursos = {n.casefold(): n for n in proyecto.recursos}
        self.arreglos = {n.casefold(): (i, d["tipo"] == "Entera", n, d["dimensiones"]) for i, (n, d) in enumerate(proyecto.arreglos.items())}
        self.distribuciones = {n.casefold(): (n, d) for n, d in proyecto.distribuciones.items()}
        self.subrutinas = {n.casefold(): (n, d) for n, d in proyecto.subrutinas.items()}
        self.propios = len(self.atributos)  # los que siguen son variables locales
        self.raiz = self
        self.locales = [self.propios]  # siguiente casilla libre; la comparten todos los ámbitos
        self.abiertas = []  # subrutinas que se están leyendo, para detectar que una se llame a sí misma
        self.funciones = {}

    def ambito(self):
        """Copia donde se pueden declarar nombres locales sin afectar al resto del modelo."""
        otro = copy(self)
        otro.atributos = dict(self.atributos)
        return otro

    def declarar(self, nombre, entera):
        clave = nombre.casefold()
        if any(clave in c for c in (self.variables, self.atributos, self.arreglos, self.subrutinas, self.distribuciones)):
            raise ErrorExpresion(f"«{nombre}» ya existe. Usa otro nombre para la variable local.")
        self.atributos[clave] = (self.locales[0], entera, nombre)
        self.locales[0] += 1
        return self.atributos[clave]


@dataclass(frozen=True)
class Expresion:
    clave: str  # texto normalizado; dos filas con la misma expresión son iguales
    factor: float = 1.0
    texto: str = field(default="", compare=False)
    funcion: object = field(default=None, compare=False, repr=False)
    constante: bool = field(default=False, compare=False)
    simple: bool = field(default=False, compare=False)
    consulta: bool = field(default=False, compare=False)
    propia: bool = field(default=False, compare=False)  # puede dar otro valor en otra pieza u otro momento

    def evaluar(self, contexto):
        try:
            valor = self.funcion(contexto)
        except ErrorEvaluacion as error:
            raise ErrorEvaluacion(f"«{self.texto}»: {error}") from None
        except ZeroDivisionError:
            raise ErrorEvaluacion(f"«{self.texto}»: división entre cero.") from None
        except (ArithmeticError, ValueError):
            raise ErrorEvaluacion(f"«{self.texto}»: resultado fuera de rango.") from None
        if isinstance(valor, complex) or not math.isfinite(valor):
            raise ErrorEvaluacion(f"«{self.texto}»: el resultado no es un número real.")
        return valor

    def duracion(self, contexto, positivo=False):
        """Minutos. Un tiempo negativo es un error del modelo y no se recorta a cero."""
        valor = self.evaluar(contexto) * self.factor
        if valor < 0 or positivo and not valor or not math.isfinite(valor):
            regla = "mayor que cero" if positivo else "cero o positivo"
            raise ErrorEvaluacion(f"«{self.texto}» dio {valor/self.factor:g}; el tiempo debe ser {regla}.")
        return valor


def _positivos(nombre, *valores):
    if not all(0 < v < math.inf for v in valores):
        raise ErrorEvaluacion(f"{nombre} requiere parámetros positivos y recibió {', '.join(f'{v:g}' for v in valores)}.")


def _sortear(tipo, c, v):
    if tipo == "E":
        _positivos("E", v[0])
        return c.rng.expovariate(1 / v[0])
    if tipo in ("U", "TRI"):
        if list(v) != sorted(v) or v[0] == v[-1]:
            raise ErrorEvaluacion(f"{tipo} requiere valores de menor a mayor y recibió {', '.join(f'{x:g}' for x in v)}.")
        return c.rng.uniform(*v) if tipo == "U" else c.rng.triangular(v[0], v[2], v[1])
    _positivos(tipo, *v)
    try:
        return Distribucion(tipo, *map(float, v)).sortear(c.rng)
    except ValueError as error:
        raise ErrorEvaluacion(str(error)) from None


# Nombre: (mínimo de argumentos, máximo, función). ROUND redondea .5 alejándose de cero.
CALCULOS = {
    "ABS": (1, 1, lambda v: abs(v[0])),
    "ROUND": (1, 1, lambda v: math.copysign(math.floor(abs(v[0]) + .5), v[0])),
    "TRUNC": (1, 1, lambda v: math.trunc(v[0])),
    "SQRT": (1, 1, lambda v: math.sqrt(v[0])),
    "MIN": (2, 20, min),
    "MAX": (2, 20, max),
}


def _igual(a, b):
    # 0.1 * 3 = 0.3 debe cumplirse aunque la máquina guarde decimales binarios.
    return math.isclose(a, b, rel_tol=1e-12, abs_tol=1e-12)


COMPARACIONES = {
    "=": _igual,
    "<>": lambda a, b: not _igual(a, b),
    "<": lambda a, b: a < b and not _igual(a, b),
    ">": lambda a, b: a > b and not _igual(a, b),
    "<=": lambda a, b: a < b or _igual(a, b),
    ">=": lambda a, b: a > b or _igual(a, b),
}


def tabla_usuario(nombre, d):
    """Función que sortea una distribución de usuario."""
    partes, valores = [f[0]/100 for f in d["puntos"]], [f[1] for f in d["puntos"]]
    if not d["acumulada"]:
        partes = list(accumulate(partes))
    partes[-1] = 1.0
    if d["tipo"] == "Discreta":
        return lambda rng: valores[min(bisect_right(partes, rng.random()), len(valores)-1)]

    def continua(rng):
        u = rng.random()
        i = max(1, min(bisect_right(partes, u), len(partes)-1))
        ancho = partes[i]-partes[i-1]
        return valores[i-1]+(valores[i]-valores[i-1])*((u-partes[i-1])/ancho if ancho else 0)
    return continua


def casilla(nombre, dims, indices, contexto):
    """Posición de una casilla. Los índices empiezan en 1."""
    lugar = 0
    for n, leer in zip(dims, indices):
        v = leer(contexto)
        i = round(v)
        if not _igual(v, i) or not 1 <= i <= n:
            raise ErrorEvaluacion(f"{nombre} tiene casillas de 1 a {n} y se pidió la {v:g}.")
        lugar = lugar*n+i-1
    return lugar


ARGUMENTOS = dict(E=1, U=2, TRI=3, N=2, GAMMA=2, WEIBULL=2, LOGN=2)


class Lector:
    def __init__(self, texto, simbolos, unidad, base, atributos=True):
        self.texto = texto.strip()
        self.simbolos, self.unidad, self.base, self.con_atributos = simbolos, unidad, base, atributos
        self.constante, self.simple, self.consulta, self.nivel, self.i = True, True, False, 0, 0
        self.propia = False
        self.logico = False  # el último operando leído es una comparación
        if not self.texto:
            raise ErrorExpresion("Falta una expresión.")
        if len(self.texto) > MAX_TEXTO:
            raise ErrorExpresion("La expresión es demasiado larga.")
        self.fichas, pos = [], 0
        while pos < len(self.texto):
            m = FICHAS.match(self.texto, pos)
            if not m:
                raise ErrorExpresion(f"No se entiende «{self.texto[pos:].strip()[:20]}» en «{self.texto}».")
            clase = m.lastindex
            self.fichas.append(("nombre" if clase == 2 else "numero" if clase == 1 else "texto" if clase == 3 else "signo", m[clase]))
            pos = m.end()

    def ver(self):
        return self.fichas[self.i] if self.i < len(self.fichas) else (None, "")

    def tomar(self, valor):
        if self.ver() != ("signo", valor):
            raise ErrorExpresion(f"Falta «{valor}» en «{self.texto}».")
        self.i += 1

    def signo(self, *opciones):
        clase, valor = self.ver()
        if clase == "signo" and valor in opciones or clase == "nombre" and valor.upper() in opciones:
            self.i += 1
            self.simple = False
            return valor.upper()
        return None

    def numerico(self):
        if self.logico:
            raise ErrorExpresion(f"En «{self.texto}» se usa una comparación donde va un número.")

    # Precedencia lógica: OR   luego AND   luego NOT   luego la comparación.
    def disyuncion(self):
        self.nivel += 1
        if self.nivel > MAX_NIVEL:
            raise ErrorExpresion("La expresión tiene demasiados paréntesis.")
        a = self._cadena("OR", self.conjuncion, lambda x, y: lambda c: x(c) or y(c))
        self.nivel -= 1
        return a

    def conjuncion(self):
        return self._cadena("AND", self.negacion, lambda x, y: lambda c: x(c) and y(c))

    def _cadena(self, palabra, leer, unir):
        a = leer()
        while self.ver()[0] == "nombre" and self.ver()[1].upper() == palabra:
            self.exigir_condicion(palabra)
            self.i += 1
            b = leer()
            self.exigir_condicion(palabra)
            a = unir(a, b)
        return a

    def exigir_condicion(self, palabra):
        if not self.logico:
            raise ErrorExpresion(f"{palabra} une comparaciones, por ejemplo Peso > 4 {palabra} Tipo = 1. Revisa «{self.texto}».")

    def negacion(self):
        niega = hay = False
        while self.ver()[0] == "nombre" and self.ver()[1].upper() == "NOT":
            self.i += 1
            niega, hay = not niega, True
        a = self.comparacion()
        if hay:
            self.exigir_condicion("NOT")
        return (lambda c: not a(c)) if niega else a

    def comparacion(self):
        a = self.suma()
        clase, valor = self.ver()
        op = {"==": "=", "!=": "<>"}.get(valor, valor)
        if clase != "signo" or op not in COMPARACIONES:
            return a
        self.numerico()
        self.i += 1
        b = self.suma()
        self.numerico()
        self.logico, self.simple = True, False
        comparar = COMPARACIONES[op]
        return lambda c: comparar(a(c), b(c))

    # Precedencia: + -   luego * / MOD   luego signo   luego potencia.
    def suma(self):
        self.nivel += 1
        if self.nivel > MAX_NIVEL:
            raise ErrorExpresion("La expresión tiene demasiados paréntesis.")
        a = self.producto()
        while op := self.signo("+", "-"):
            a = self._binaria(op, a, self.producto)
        self.nivel -= 1
        return a

    def producto(self):
        a = self.unaria()
        while op := self.signo("*", "/", "MOD"):
            a = self._binaria(op, a, self.unaria)
        return a

    def unaria(self):
        signos = leidos = 0
        while op := self.signo("-", "+"):
            signos += op == "-"
            leidos += 1
        a = self.potencia()
        if leidos:
            self.numerico()
        return (lambda c: -a(c)) if signos % 2 else a

    def potencia(self):
        a = self.atomo()
        if self.signo("^", "**"):
            self.numerico()
            self.nivel += 1
            if self.nivel > MAX_NIVEL:
                raise ErrorExpresion("La expresión tiene demasiadas potencias.")
            b = self.unaria()
            self.numerico()
            self.nivel -= 1
            return lambda c: float(a(c)) ** b(c)
        return a

    def _binaria(self, op, a, leer):
        self.numerico()
        b = leer()
        self.numerico()
        if op == "+":
            return lambda c: a(c) + b(c)
        if op == "-":
            return lambda c: a(c) - b(c)
        if op == "*":
            return lambda c: a(c) * b(c)
        if op == "/":
            return lambda c: a(c) / b(c)
        return lambda c: a(c) % b(c)

    def argumentos(self):
        self.tomar("(")
        lista = []
        if self.ver() != ("signo", ")"):
            lista.append(self.suma())
            self.numerico()
            while self.ver() == ("signo", ","):
                self.i += 1
                lista.append(self.suma())
                self.numerico()
        self.tomar(")")
        return lista

    def atomo(self):
        clase, valor = self.ver()
        self.i += 1
        self.logico = False
        if clase == "numero":
            n = float(valor)
            return lambda c: n
        if (clase, valor) == ("signo", "("):
            a = self.disyuncion()
            self.tomar(")")
            return a
        if clase != "nombre":
            raise ErrorExpresion(f"La expresión «{self.texto}» está incompleta o mal escrita.")
        alto, clave = valor.upper(), valor.casefold()
        if clave in self.simbolos.arreglos:
            i, _, nombre, dims = self.simbolos.arreglos[clave]
            indices = self.indices(nombre, dims)
            self.constante, self.simple, self.consulta, self.logico = False, False, True, False
            return lambda c: c.arreglos[i][casilla(nombre, dims, indices, c)]
        if self.ver() == ("signo", "("):
            return self.funcion(valor, alto)
        self.simple = False
        if clave in self.simbolos.variables:
            self.constante, self.consulta = False, True
            i = self.simbolos.variables[clave][0]
            return lambda c: c.variables[i].valor
        if clave in self.simbolos.atributos:
            if not self.con_atributos:
                raise ErrorExpresion(f"«{valor}» es un atributo y pertenece a cada pieza. Aquí usa una variable.")
            self.constante, self.consulta, self.propia = False, True, True
            i = self.simbolos.atributos[clave][0]
            return lambda c: c.atributos[i]
        if clave in RESERVADAS:
            raise ErrorExpresion(f"Falta un valor antes de «{valor}» en «{self.texto}».")
        raise ErrorExpresion(f"«{valor}» no existe. Decláralo en Variables y lógica.")

    def indices(self, nombre, dims):
        if self.ver() != ("signo", "["):
            raise ErrorExpresion(f"{nombre} es un arreglo: indica la casilla, por ejemplo {nombre}[{', '.join('1' for _ in dims)}].")
        self.i += 1
        lista = [self.suma()]
        self.numerico()
        while self.ver() == ("signo", ","):
            self.i += 1
            lista.append(self.suma())
            self.numerico()
        self.tomar("]")
        if len(lista) != len(dims):
            raise ErrorExpresion(f"{nombre} tiene {len(dims)} dimensión(es) y se escribieron {len(lista)} índice(s).")
        return tuple(lista)

    def funcion(self, nombre, alto):
        clave = nombre.casefold()
        if clave in self.simbolos.distribuciones:
            sortear = tabla_usuario(*self.simbolos.distribuciones[clave])
            if self.argumentos():
                raise ErrorExpresion(f"{nombre} es una distribución de usuario y se escribe sin parámetros: {nombre}().")
            self.constante = self.simple = self.logico = False
            self.propia = True
            return lambda c: sortear(c.rng)
        if clave in self.simbolos.subrutinas:
            from .rutinas import funcion
            v = self.argumentos()
            self.constante, self.simple, self.consulta, self.logico, self.propia = False, False, True, False, True
            return funcion(clave, v, self.simbolos, self.unidad, self.base)
        if alto == "CONTENTS":
            self.constante, self.simple, self.consulta = False, False, True
            self.tomar("(")
            clase, valor = self.ver()
            lugar = self.simbolos.locaciones.get(valor.casefold()) if clase in ("nombre", "texto") else None
            if lugar is None:
                raise ErrorExpresion(f"CONTENTS requiere una locación existente. Si lleva espacios usa comillas: CONTENTS(\"Fila 1\").")
            self.i += 1
            self.tomar(")")
            return lambda c: c.ocupadas[lugar]
        if alto in CONSULTAS:
            return self.consulta_modelo(alto)
        if alto == "CLOCK":
            self.constante, self.simple, self.consulta = False, False, True
            self.tomar("(")
            factor = self.base
            if self.ver() != ("signo", ")"):
                factor = self.leer_unidad()
            self.tomar(")")
            return lambda c: c.motor.reloj / factor
        if alto in CALCULOS:
            self.simple = False
            minimo, maximo, calculo = CALCULOS[alto]
        elif alto in DISTRIBUCIONES:
            self.constante, self.propia = False, True
            minimo = maximo = ARGUMENTOS[alto]
        else:
            raise ErrorExpresion(f"La función «{nombre}» no existe.")
        v = self.argumentos()
        self.logico = False
        if not minimo <= len(v) <= maximo:
            raise ErrorExpresion(f"{alto} requiere {minimo} argumento(s){' o más' if maximo > minimo else ''} en «{self.texto}».")
        if alto in CALCULOS:
            return lambda c: calculo([a(c) for a in v])
        return lambda c: _sortear(alto, c, [a(c) for a in v])

    def consulta_modelo(self, alto):
        """CAP(Fila), FREECAP(Fila), UNITS(Operario), FREEUNITS(Operario), RESQTY(Operario), GETCOST(), GROUPQTY(Pieza)."""
        self.constante, self.simple, self.consulta, self.propia = False, False, True, True
        self.tomar("(")
        clase, valor = self.ver()
        nombre = None
        if CONSULTAS[alto] and not (alto == "GROUPQTY" and (clase, valor) == ("signo", ")")):
            tabla = dict(recurso=self.simbolos.recursos, entidad=self.simbolos.entidades).get(CONSULTAS[alto], self.simbolos.locaciones)
            nombre = tabla.get(valor.casefold()) if clase in ("nombre", "texto") else None
            if nombre is None:
                raise ErrorExpresion(f"{alto} requiere el nombre de {'un' if CONSULTAS[alto] == 'recurso' else 'una'} {CONSULTAS[alto]} existente.")
            self.i += 1
        self.tomar(")")
        return lambda c: c.consultar(alto, nombre)

    def leer_unidad(self):
        clase, valor = self.ver()
        if clase != "nombre" or valor.lower() not in UNIDADES:
            raise ErrorExpresion(f"Unidad no admitida en «{self.texto}»: usa seg, min, h o d.")
        self.i += 1
        return self.unidad(valor)

    def leer(self, tiempo=False, condicion=False):
        funcion = self.disyuncion()
        factor = 1.0
        if tiempo:
            factor = self.leer_unidad() if self.ver()[0] == "nombre" and self.ver()[1].lower() in UNIDADES else self.base
        if self.i < len(self.fichas):
            resto = self.ver()[1]
            pista = " Escribe la unidad al final." if tiempo else ""
            raise ErrorExpresion(f"Sobra «{resto}» en «{self.texto}».{pista}")
        if condicion and not self.logico:
            raise ErrorExpresion(f"«{self.texto}» no es una condición. Compara dos valores, por ejemplo Peso > 4.")
        if not condicion:
            self.numerico()
        expresion = Expresion(" ".join(v for _, v in self.fichas).casefold(), factor, self.texto, funcion,
                              self.constante, self.simple, self.consulta, self.propia)
        if not self.consulta:
            # Sin nombres del modelo se puede probar ya, antes de iniciar la corrida.
            prueba = Contexto((), None, {})
            prueba.rng = random.Random(0)
            expresion.duracion(prueba) if tiempo else expresion.evaluar(prueba)
        return expresion


class Variable:
    """Valor global con estadísticas ponderadas por tiempo, sin el calentamiento."""

    def __init__(self, dato, corte):
        self.entera = dato["tipo"] == "Entera"
        self.inicial = self.valor = self.minimo = self.maximo = dato["inicial"]
        self.corte, self.ultimo, self.area, self.cambios = corte, 0.0, 0.0, 0

    def integrar(self, reloj):
        if self.ultimo < self.corte <= reloj:
            self.minimo = self.maximo = self.valor
        self.area += self.valor * max(0, reloj - max(self.corte, self.ultimo))
        self.ultimo = reloj

    def poner(self, reloj, valor):
        self.integrar(reloj)
        self.valor = valor
        if reloj >= self.corte:
            self.cambios += 1
            self.minimo, self.maximo = min(self.minimo, valor), max(self.maximo, valor)

    def informe(self, horizonte):
        self.integrar(horizonte)
        return dict(inicial=self.inicial, media=self.area / (horizonte - self.corte), minimo=self.minimo,
                    maximo=self.maximo, final=self.valor, cambios=self.cambios)

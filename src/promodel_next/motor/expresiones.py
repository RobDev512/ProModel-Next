"""Expresiones de las operaciones (Motor 14).

Lee aritmética, variables, atributos, funciones y distribuciones, y las compila
a funciones de Python. No usa eval: un modelo ajeno no puede ejecutar código.

    Peso * 1.5 + 2        (Total + 1) MOD 3        2 ^ N
    ROUND(x) TRUNC(x) ABS(x) SQRT(x) MIN(a, b) MAX(a, b)
    CLOCK() CLOCK(h) CONTENTS(Fila) CONTENTS("Fila 1")
    E(media) U(a, b) TRI(a, m, b) N(m, s) GAMMA(k, t) WEIBULL(k, t) LOGN(m, s)
"""
import math
import random
import re
from dataclasses import dataclass, field

from ..models.simbolos import DISTRIBUCIONES, RESERVADAS, UNIDADES
from .distribuciones import Distribucion

FICHAS = re.compile(r'\s*(?:(\d+(?:\.\d+)?|\.\d+)|([^\W\d]\w*)|"([^"]*)"|(\*\*|[-+*/^(),]))')
MAX_TEXTO, MAX_NIVEL = 1000, 60


class ErrorExpresion(ValueError):
    """Texto mal escrito o con nombres desconocidos."""


class ErrorEvaluacion(ValueError):
    """El cálculo falló durante la corrida."""


class Contexto:
    """Lo que una expresión puede consultar mientras corre el modelo."""
    __slots__ = ("variables", "atributos", "rng", "motor", "ocupadas")

    def __init__(self, variables, motor, ocupadas):
        self.variables = variables
        self.atributos = None
        self.rng = None
        self.motor = motor
        self.ocupadas = ocupadas


class Simbolos:
    """Nombres disponibles en un modelo, sin distinguir mayúsculas."""

    def __init__(self, proyecto):
        self.variables = {n.casefold(): (i, d["tipo"] == "Entera", n) for i, (n, d) in enumerate(proyecto.variables.items())}
        self.atributos = {n.casefold(): (i, d["tipo"] == "Entera", n) for i, (n, d) in enumerate(proyecto.atributos.items())}
        self.locaciones = {l["nombre"].casefold(): l["nombre"] for l in proyecto.locaciones}


@dataclass(frozen=True)
class Expresion:
    clave: str  # texto normalizado; dos filas con la misma expresión son iguales
    factor: float = 1.0
    texto: str = field(default="", compare=False)
    funcion: object = field(default=None, compare=False, repr=False)
    constante: bool = field(default=False, compare=False)
    simple: bool = field(default=False, compare=False)
    consulta: bool = field(default=False, compare=False)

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
ARGUMENTOS = dict(E=1, U=2, TRI=3, N=2, GAMMA=2, WEIBULL=2, LOGN=2)


class Lector:
    def __init__(self, texto, simbolos, unidad, base, atributos=True):
        self.texto = texto.strip()
        self.simbolos, self.unidad, self.base, self.con_atributos = simbolos, unidad, base, atributos
        self.constante, self.simple, self.consulta, self.nivel, self.i = True, True, False, 0, 0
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

    # Precedencia: + -   luego * / MOD   luego signo   luego potencia.
    def suma(self):
        self.nivel += 1
        if self.nivel > MAX_NIVEL:
            raise ErrorExpresion("La expresión tiene demasiados paréntesis.")
        a = self.producto()
        while op := self.signo("+", "-"):
            a = self._binaria(op, a, self.producto())
        self.nivel -= 1
        return a

    def producto(self):
        a = self.unaria()
        while op := self.signo("*", "/", "MOD"):
            a = self._binaria(op, a, self.unaria())
        return a

    def unaria(self):
        signos = 0
        while op := self.signo("-", "+"):
            signos += op == "-"
        a = self.potencia()
        return (lambda c: -a(c)) if signos % 2 else a

    def potencia(self):
        a = self.atomo()
        if self.signo("^", "**"):
            self.nivel += 1
            if self.nivel > MAX_NIVEL:
                raise ErrorExpresion("La expresión tiene demasiadas potencias.")
            b = self.unaria()
            self.nivel -= 1
            return lambda c: float(a(c)) ** b(c)
        return a

    @staticmethod
    def _binaria(op, a, b):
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
            while self.ver() == ("signo", ","):
                self.i += 1
                lista.append(self.suma())
        self.tomar(")")
        return lista

    def atomo(self):
        clase, valor = self.ver()
        self.i += 1
        if clase == "numero":
            n = float(valor)
            return lambda c: n
        if (clase, valor) == ("signo", "("):
            a = self.suma()
            self.tomar(")")
            return a
        if clase != "nombre":
            raise ErrorExpresion(f"La expresión «{self.texto}» está incompleta o mal escrita.")
        alto, clave = valor.upper(), valor.casefold()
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
            self.constante, self.consulta = False, True
            i = self.simbolos.atributos[clave][0]
            return lambda c: c.atributos[i]
        if clave in RESERVADAS:
            raise ErrorExpresion(f"Falta un valor antes de «{valor}» en «{self.texto}».")
        raise ErrorExpresion(f"«{valor}» no existe. Decláralo en Variables y atributos.")

    def funcion(self, nombre, alto):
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
            self.constante = False
            minimo = maximo = ARGUMENTOS[alto]
        else:
            raise ErrorExpresion(f"La función «{nombre}» no existe.")
        v = self.argumentos()
        if not minimo <= len(v) <= maximo:
            raise ErrorExpresion(f"{alto} requiere {minimo} argumento(s){' o más' if maximo > minimo else ''} en «{self.texto}».")
        if alto in CALCULOS:
            return lambda c: calculo([a(c) for a in v])
        return lambda c: _sortear(alto, c, [a(c) for a in v])

    def leer_unidad(self):
        clase, valor = self.ver()
        if clase != "nombre" or valor.lower() not in UNIDADES:
            raise ErrorExpresion(f"Unidad no admitida en «{self.texto}»: usa seg, min, h o d.")
        self.i += 1
        return self.unidad(valor)

    def leer(self, tiempo=False):
        funcion = self.suma()
        factor = 1.0
        if tiempo:
            factor = self.leer_unidad() if self.ver()[0] == "nombre" and self.ver()[1].lower() in UNIDADES else self.base
        if self.i < len(self.fichas):
            resto = self.ver()[1]
            pista = " Escribe la unidad al final." if tiempo else ""
            raise ErrorExpresion(f"Sobra «{resto}» en «{self.texto}».{pista}")
        expresion = Expresion(" ".join(v for _, v in self.fichas).casefold(), factor, self.texto, funcion,
                              self.constante, self.simple, self.consulta)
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

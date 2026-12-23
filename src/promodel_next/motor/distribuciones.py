"""Tiempos positivos. La escala se expresa en minutos, la forma es adimensional."""
from dataclasses import dataclass
import math
import re

PARAMETROS = {
    "N": ("Media", "Desviación estándar"),
    "GAMMA": ("Forma", "Escala"),
    "WEIBULL": ("Forma", "Escala"),
    "LOGN": ("Mediana", "Desviación de ln(t)"),
}


@dataclass(frozen=True)
class Distribucion:
    tipo: str
    a: float
    b: float

    @classmethod
    def crear(cls, tipo, argumentos, factor):
        campos = [x.strip() for x in argumentos.split(",")]
        if len(campos)!=2 or not all(re.fullmatch(r"(?:[0-9]+(?:\.[0-9]+)?|\.[0-9]+)",x) for x in campos):
            raise ValueError(f"{tipo} requiere dos valores positivos separados por coma. Usa punto decimal.")
        a,b = map(float,campos)
        if tipo in ("GAMMA","WEIBULL"):
            b *= factor
            if not .01 <= a <= 1_000_000:
                raise ValueError(f"{tipo}: la forma debe estar entre 0.01 y 1000000.")
        else:
            a *= factor
            if tipo=="N":
                b *= factor
        if not all(0 < x < math.inf for x in (a,b)):
            raise ValueError(f"{tipo}: {' y '.join(PARAMETROS[tipo])} deben ser positivos y finitos.")
        return cls(tipo,a,b)

    def sortear(self,rng):
        a,b = self.a,self.b
        try:
            if self.tipo=="N":
                # La normal se condiciona a t > 0. Nunca se recorta a cero.
                for _ in range(128):
                    t = rng.normalvariate(a,b)
                    if t>0:
                        break
            elif self.tipo=="GAMMA":
                t = rng.gammavariate(a,b)
            elif self.tipo=="WEIBULL":
                t = rng.weibullvariate(b,a)
            else:
                t = rng.lognormvariate(math.log(a),b)
        except ArithmeticError as exc:
            raise ValueError(f"{self.tipo}: revisa el rango de los parámetros.") from exc
        if not 0 < t < math.inf:
            raise ValueError(f"{self.tipo}: tiempo fuera del rango representable. Revisa los parámetros.")
        return t

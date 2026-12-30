"""Estructura de las operaciones: instrucciones, bloques y condiciones (Motor 15).

    IF Peso > 4 THEN WAIT 5 min ELSE WAIT 2 min

    IF Peso > 4 THEN BEGIN
        WAIT 5 min
        INC Pesadas
    END ELSE INC Ligeras

    WHILE Piezas < 4 DO INC Piezas          DO INC Piezas UNTIL Piezas = 4          DO INC Piezas WHILE Piezas < 4

Las instrucciones se separan con punto y coma o salto de línea. { y } equivalen
a BEGIN y END. El resultado es una lista plana de pasos con saltos, de modo que
una pieza puede esperar a mitad de un bloque y continuar en el mismo punto.
"""
import re

from .expresiones import ErrorExpresion, Lector

SEPARADOR = re.compile(r"[;\n]")
ESTRUCTURA = re.compile(r'("[^"]*")|(?<!\w)(IF|THEN|ELSE|BEGIN|END|WHILE|DO|UNTIL)(?!\w)|([{}])|([;\n])', re.I)
MAX_BLOQUES = 40


CICLOS = ("WHILE", "DO", "UNTIL")


def _estructura(texto, nombres):
    """Palabras de bloque. Las de ciclos no cuentan si el modelo ya las usa como nombre ni en WAIT UNTIL."""
    for m in ESTRUCTURA.finditer(texto):
        palabra = (m[2] or "").upper()
        if palabra in CICLOS and (palabra.casefold() in nombres or palabra == "UNTIL" and re.search(r"(?i)(?<!\w)WAIT\s*$", texto[:m.start()])):
            continue
        yield m


def tiene_condiciones(texto, nombres=()):
    return any((m[2] or "").upper() in ("IF", *CICLOS) for m in _estructura(texto, nombres))


def nombres_propios(simbolos):
    return simbolos.variables.keys() | simbolos.atributos.keys()


def unir(pasos, nuevos):
    """Agrega pasos ya compilados. Sus saltos se cuentan desde el lugar donde quedan."""
    base = len(pasos)
    pasos.extend((p[0], p[1], p[2]+base) if p[0] in ("IF", "JUMP") else p for p in nuevos)


def _partes(texto, nombres=()):
    """Divide en palabras de estructura, separadores y texto de instrucciones."""
    partes, acumulado, pos = [], "", 0

    def cerrar():
        nonlocal acumulado
        if acumulado.strip():
            partes.append(("texto", acumulado.strip()))
        acumulado = ""
    for m in _estructura(texto, nombres):
        acumulado += texto[pos:m.start()]
        pos = m.end()
        if m[1]:
            acumulado += m[1]
            continue
        cerrar()
        if m[4]:
            partes.append(("fin", ""))
        else:
            partes.append(("palabra", {"{": "BEGIN", "}": "END"}.get(m[0]) or m[2].upper()))
    acumulado += texto[pos:]
    cerrar()
    return partes


class _Compilador:
    def __init__(self, texto, hoja, simbolos, unidad, base):
        self.partes = _partes(texto, nombres_propios(simbolos))
        self.hoja, self.simbolos, self.unidad, self.base = hoja, simbolos, unidad, base
        self.i = self.nivel = 0
        self.pasos = []

    def ver(self):
        return self.partes[self.i] if self.i < len(self.partes) else (None, None)

    def separadores(self):
        while self.ver()[0] == "fin":
            self.i += 1

    def es(self, palabra):
        return self.ver() == ("palabra", palabra)

    def bloque(self, cierre=False):
        self.separadores()
        while self.ver()[0] and not (cierre and self.es("END")):
            self.instruccion()
            if self.ver()[0] == "texto":
                raise ErrorExpresion(f"Separa las instrucciones con punto y coma antes de «{self.ver()[1]}».")
            self.separadores()

    def instruccion(self, despues=""):
        self.nivel += 1
        if self.nivel > MAX_BLOQUES:
            raise ErrorExpresion("Hay demasiadas condiciones anidadas.")
        clase, valor = self.ver()
        if clase == "texto":
            self.i += 1
            unir(self.pasos, self.hoja(valor))
        elif valor == "IF":
            self.condicion()
        elif valor == "WHILE":
            self.mientras()
        elif valor == "DO":
            self.hasta()
        elif valor == "BEGIN":
            self.i += 1
            self.bloque(cierre=True)
            if not self.es("END"):
                raise ErrorExpresion("Falta END para cerrar un bloque BEGIN.")
            self.i += 1
        elif despues:
            raise ErrorExpresion(f"Falta la instrucción después de {despues}.")
        else:
            raise ErrorExpresion({"THEN": "THEN necesita un IF antes.", "ELSE": "ELSE necesita un IF antes.",
                                  "UNTIL": "UNTIL necesita un DO antes, o escribe WAIT UNTIL y la condición.",
                                  "END": "Hay un END sin su BEGIN."}[valor])
        self.nivel -= 1

    def leer_condicion(self, palabra, cierre, ejemplo):
        """Condición entre `palabra` y `cierre`. Con cierre vacío termina con la instrucción."""
        self.i += 1
        partes = []
        while self.ver()[0] == "texto" or cierre and self.ver()[0] == "fin":
            partes.append(self.ver()[1])
            self.i += 1
        texto = " ".join(p for p in partes if p)
        if not texto:
            raise ErrorExpresion(f"Falta la condición después de {palabra}, por ejemplo {ejemplo}.")
        if cierre:
            if not self.es(cierre):
                raise ErrorExpresion(f"Falta {cierre} después de «{palabra} {texto}».")
            self.i += 1
        return Lector(texto, self.simbolos, self.unidad, self.base).leer(condicion=True)

    def mientras(self):
        inicio = len(self.pasos)
        prueba = self.leer_condicion("WHILE", "DO", "WHILE Piezas < 4 DO")
        self.pasos.append(None)
        self.separadores()
        self.instruccion("DO")
        self.pasos.append(("JUMP", None, inicio))
        self.pasos[inicio] = ("IF", prueba, len(self.pasos))

    def hasta(self):
        self.i += 1
        inicio = len(self.pasos)
        self.separadores()
        self.instruccion("DO")
        self.separadores()
        if self.es("WHILE"):
            prueba = self.leer_condicion("WHILE", "", "WHILE Piezas < 4")
            self.pasos.append(("IF", prueba, len(self.pasos)+2))
            self.pasos.append(("JUMP", None, inicio))
            return
        if not self.es("UNTIL"):
            raise ErrorExpresion("Falta UNTIL y la condición para cerrar DO.")
        self.pasos.append(("IF", self.leer_condicion("UNTIL", "", "UNTIL Piezas = 4"), inicio))

    def condicion(self):
        self.i += 1
        partes = []
        while self.ver()[0] in ("texto", "fin"):  # la condición puede ocupar varias líneas
            partes.append(self.ver()[1])
            self.i += 1
        texto = " ".join(p for p in partes if p)
        if not texto:
            raise ErrorExpresion("Falta la condición después de IF, por ejemplo IF Peso > 4 THEN.")
        if not self.es("THEN"):
            raise ErrorExpresion(f"Falta THEN después de «IF {texto}».")
        self.i += 1
        prueba = Lector(texto, self.simbolos, self.unidad, self.base).leer(condicion=True)
        salto = len(self.pasos)
        self.pasos.append(None)
        self.separadores()
        self.instruccion("THEN")
        marca = self.i
        self.separadores()
        if not self.es("ELSE"):
            self.i = marca
            self.pasos[salto] = ("IF", prueba, len(self.pasos))
            return
        self.i += 1
        fin = len(self.pasos)
        self.pasos.append(None)
        self.pasos[salto] = ("IF", prueba, len(self.pasos))
        self.separadores()
        self.instruccion("ELSE")
        self.pasos[fin] = ("JUMP", None, len(self.pasos))


def compilar(texto, hoja, simbolos, unidad, base):
    """`hoja(texto)` devuelve los pasos de una instrucción simple."""
    if simbolos is None or not tiene_condiciones(texto, nombres_propios(simbolos)):
        pasos = []
        for linea in SEPARADOR.split(texto):
            if linea.strip():
                unir(pasos, hoja(linea.strip()))
        return tuple(pasos)
    compilador = _Compilador(texto, hoja, simbolos, unidad, base)
    compilador.bloque()
    return tuple(compilador.pasos)

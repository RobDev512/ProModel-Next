"""Estructura de las operaciones: instrucciones, bloques y condiciones (Motor 15).

    IF Peso > 4 THEN WAIT 5 min ELSE WAIT 2 min

    IF Peso > 4 THEN BEGIN
        WAIT 5 min
        INC Pesadas
    END ELSE INC Ligeras

Las instrucciones se separan con punto y coma o salto de línea. { y } equivalen
a BEGIN y END. El resultado es una lista plana de pasos con saltos, de modo que
una pieza puede esperar a mitad de un bloque y continuar en el mismo punto.
"""
import re

from .expresiones import ErrorExpresion, Lector

SEPARADOR = re.compile(r"[;\n]")
ESTRUCTURA = re.compile(r'("[^"]*")|(?<!\w)(IF|THEN|ELSE|BEGIN|END)(?!\w)|([{}])|([;\n])', re.I)
MAX_BLOQUES = 40


def tiene_condiciones(texto):
    return any((m[2] or "").upper() == "IF" for m in ESTRUCTURA.finditer(texto))


def _partes(texto):
    """Divide en palabras de estructura, separadores y texto de instrucciones."""
    partes, acumulado, pos = [], "", 0

    def cerrar():
        nonlocal acumulado
        if acumulado.strip():
            partes.append(("texto", acumulado.strip()))
        acumulado = ""
    for m in ESTRUCTURA.finditer(texto):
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
        self.partes = _partes(texto)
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
            self.pasos.extend(self.hoja(valor))
        elif valor == "IF":
            self.condicion()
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
                                  "END": "Hay un END sin su BEGIN."}[valor])
        self.nivel -= 1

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
    if simbolos is None or not tiene_condiciones(texto):
        return tuple(paso for linea in SEPARADOR.split(texto) if linea.strip() for paso in hoja(linea.strip()))
    compilador = _Compilador(texto, hoja, simbolos, unidad, base)
    compilador.bloque()
    return tuple(compilador.pasos)

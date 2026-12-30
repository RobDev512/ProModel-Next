"""Instrucciones que no consumen tiempo por sí mismas: asignaciones, variables locales y subrutinas.

    Peso = 3;  Costo[2] = Costo[2] + 1;  INC Total;  DEC Total, 2
    INT Vueltas = 0                 variable local: solo existe mientras dura la operación
    Preparar(5, Peso)               subrutina como instrucción: puede esperar y usar recursos
    Total = Precio(Peso) * 2        subrutina con RETURN dentro de una expresión: solo calcula
"""
import re

from .expresiones import ErrorEvaluacion, ErrorExpresion, Lector
from .instrucciones import compilar

LIMITE_PASOS = 100_000
SIN_AVANCE = "un ciclo se repitió demasiadas veces sin que pase el tiempo. Revisa la condición de WHILE o UNTIL."


def partes(texto):
    """Divide por las comas que no están dentro de paréntesis o corchetes."""
    salida, nivel, desde = [], 0, 0
    for i, letra in enumerate(texto):
        nivel += (letra in "([")-(letra in ")]")
        if letra == "," and not nivel:
            salida.append(texto[desde:i])
            desde = i+1
    return [*salida, texto[desde:]]


def _destino(nombre, indices, base, simbolos, unidad):
    clave = nombre.casefold()
    if clave in simbolos.arreglos:
        i, entera, propio, dims = simbolos.arreglos[clave]
        # Se lee el elemento completo para revisar también el número de índices.
        lector = Lector(f"{nombre}{indices}", simbolos, unidad, base)
        lector.i = 1
        leidos = lector.indices(propio, dims)
        return "R", i, entera, _Casilla(propio, tuple(dims), leidos, lector.texto.casefold())
    if indices:
        raise ErrorExpresion(f"«{nombre}» no es un arreglo. Créalo en Variables y lógica.")
    if clave in simbolos.variables:
        return ("V", *simbolos.variables[clave][:2])
    if clave in simbolos.atributos:
        return ("A", *simbolos.atributos[clave][:2])
    raise ErrorExpresion(f"«{nombre}» no existe. Decláralo en Variables y lógica.")


class _Casilla:
    """Casilla que se calcula al ejecutar. Dos iguales se comparan por su texto."""

    def __init__(self, nombre, dims, indices, texto):
        self.nombre, self.dims, self.indices, self.texto = nombre, dims, indices, texto

    def __eq__(self, otra):
        return isinstance(otra, _Casilla) and self.texto == otra.texto

    def __hash__(self):
        return hash(self.texto)


def asignacion(linea, base, simbolos, unidad):
    """Lee `x = expresión`, `INC x`, `INC x, n`, `DEC x`. Devuelve None si no es una asignación."""
    m = re.match(r"([^\W\d]\w*)\s*(?=[=\[])", linea)
    paso = None
    if m:
        nombre, fin = m[1], m.end()
        if linea[fin] == "[":
            nivel = 0
            for i in range(fin, len(linea)):
                nivel += (linea[i] == "[")-(linea[i] == "]")
                if not nivel:
                    break
            indices, resto = linea[fin:i+1], linea[i+1:].lstrip()
        else:
            indices, resto = "", linea[fin:]
        if not resto.startswith("=") or not resto[1:].strip():
            return None
        texto = resto[1:].strip()
    else:
        paso = re.fullmatch(r"(INC|DEC)\s+([^\W\d]\w*)\s*(\[.*\])?(?:\s*,\s*(.+))?", linea, re.I)
        if not paso:
            return None
        nombre, indices = paso[2], paso[3] or ""
        texto = f"{nombre}{indices} {'+' if paso[1].upper() == 'INC' else '-'} ({paso[4] or 1})"
    destino = _destino(nombre, indices, base, simbolos, unidad)
    return "SET", (destino, Lector(texto, simbolos, unidad, base).leer()), 0


def _expresion(texto, base, simbolos, unidad):
    return Lector(texto, simbolos, unidad, base).leer()


def locales(linea, base, simbolos, unidad):
    """INT x, REAL y = 3. Devuelve las asignaciones o None si no es una declaración."""
    m = re.fullmatch(r"(INT|INTEGER|REAL)\s+([^\W\d].*)", linea, re.I)
    if not m:
        return None
    pasos = []
    for parte in partes(m[2]):
        d = re.fullmatch(r"\s*([^\W\d]\w*)\s*(?:=\s*(.+?))?\s*", parte)
        if not d:
            raise ErrorExpresion(f"Declara una variable local así: {m[1].upper()} Vueltas = 0.")
        valor = _expresion(d[2] or "0", base, simbolos, unidad)
        entera = m[1].upper() != "REAL"
        # Repetir la declaración, por ejemplo en las dos ramas de un IF, usa la misma casilla.
        previa = simbolos.atributos.get(d[1].casefold())
        i, entera, _ = previa if previa and previa[0] >= simbolos.propios and previa[1] == entera else simbolos.declarar(d[1], entera)
        pasos.append(("SET", (("A", i, entera), valor), 0))
    return pasos


def _abrir(clave, simbolos):
    nombre, datos = simbolos.subrutinas[clave]
    if clave in simbolos.abiertas:
        raise ErrorExpresion(f"La subrutina {nombre} se llama a sí misma.")
    simbolos.abiertas.append(clave)
    dentro = simbolos.raiz.ambito()
    return nombre, datos, dentro, [dentro.declarar(p, tipo == "Entera") for p, tipo in datos["parametros"]]


def _contar(nombre, datos, dados):
    if len(dados) != len(datos["parametros"]):
        raise ErrorExpresion(f"{nombre} lleva {len(datos['parametros'])} parámetro(s) y se escribieron {len(dados)}.")


def llamada(linea, base, simbolos, unidad, crear_hoja):
    """Subrutina como instrucción: sus pasos se copian en el lugar de la llamada."""
    m = re.fullmatch(r"([^\W\d]\w*)\s*\((.*)\)", linea, re.S)
    if not m or m[1].casefold() not in simbolos.subrutinas:
        return None
    clave = m[1].casefold()
    dados = [_expresion(t, base, simbolos, unidad) for t in partes(m[2])] if m[2].strip() else []
    nombre, datos, dentro, lugares = _abrir(clave, simbolos)
    try:
        _contar(nombre, datos, dados)
        cuerpo = cerrar(compilar(datos["texto"], crear_hoja(dentro), dentro, unidad, base))
    except ValueError as error:
        raise ErrorExpresion(f"Subrutina {nombre}: {error}") from None
    finally:
        simbolos.abiertas.pop()
    inicio = [("SET", (("A", i, entera), valor), 0) for (i, entera, _), valor in zip(lugares, dados)]
    return inicio+[(c, v, n+len(inicio)) if c in ("IF", "JUMP") else (c, v, n) for c, v, n in cuerpo]


def cerrar(pasos):
    """RETURN fuera de una expresión solo termina: salta al final."""
    return tuple(("JUMP", None, len(pasos)) if p[0] == "RETURN" else p for p in pasos)


def comun(linea, base, simbolos, unidad, crear_hoja):
    """Pasos de una instrucción que se admite en cualquier lógica, o None."""
    if re.fullmatch(r"RETURN(?!\w).*", linea, re.I) and "return" not in simbolos.variables | simbolos.atributos:
        resto = linea[6:].strip()
        return [("RETURN", _expresion(resto, base, simbolos, unidad) if resto else None, 0)]
    paso = asignacion(linea, base, simbolos, unidad)
    if paso:
        return [paso]
    pasos = locales(linea, base, simbolos, unidad)
    return pasos if pasos is not None else llamada(linea, base, simbolos, unidad, crear_hoja)


def funcion(clave, argumentos, simbolos, unidad, base):
    """Subrutina dentro de una expresión. Se lee una vez y puede cambiar variables, pero no esperar."""
    if clave not in simbolos.funciones:
        nombre, datos, dentro, lugares = _abrir(clave, simbolos)

        def crear_hoja(ambito):
            def hoja(linea):
                pasos = comun(linea, base, ambito, unidad, crear_hoja)
                if pasos is None:
                    raise ErrorExpresion(f"«{linea}» no se admite cuando la subrutina se usa en una expresión. Llámala como instrucción.")
                return pasos
            return hoja
        try:
            pasos = compilar(datos["texto"], crear_hoja(dentro), dentro, unidad, base)
        except ValueError as error:
            raise ErrorExpresion(f"Subrutina {nombre}: {error}") from None
        finally:
            simbolos.abiertas.pop()
        if not any(p[0] == "RETURN" and p[1] for p in pasos):
            raise ErrorExpresion(f"La subrutina {nombre} necesita RETURN y un valor para usarse en una expresión.")
        simbolos.funciones[clave] = nombre, datos, lugares, pasos
    nombre, datos, lugares, pasos = simbolos.funciones[clave]
    _contar(nombre, datos, argumentos)

    def ejecutar(c):
        valores = [a(c) for a in argumentos]
        prestados = c.atributos is None  # Una frecuencia de arribo no pertenece a ninguna pieza.
        if prestados:
            c.atributos = [0]*c.locales
        try:
            for (i, entera, _), v in zip(lugares, valores):
                c.atributos[i] = int(v) if entera else v
            pc = vueltas = 0
            while pc < len(pasos):
                cmd, valor, destino = pasos[pc]
                pc += 1
                vueltas += 1
                if vueltas > LIMITE_PASOS:
                    raise ErrorEvaluacion(f"subrutina {nombre}: {SIN_AVANCE}")
                if cmd == "SET":
                    c.asignar(valor[0], valor[1].evaluar(c))
                elif cmd == "RETURN":
                    if valor is None:
                        break
                    return valor.evaluar(c)
                elif cmd == "JUMP" or not valor.evaluar(c):
                    pc = destino
            raise ErrorEvaluacion(f"la subrutina {nombre} terminó sin RETURN y un valor.")
        finally:
            if prestados:
                c.atributos = None
    return ejecutar

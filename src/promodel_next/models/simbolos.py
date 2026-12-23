"""Variables globales y atributos de pieza (esquema 12).

Cada catálogo es un diccionario de nombre a {"tipo", "inicial"}. Las operaciones
los citan por nombre, sin distinguir mayúsculas; al renombrar se actualizan.
"""
import math
import re

from . import escenarios

TIPOS = ("Entera", "Real")
UNIDADES = ("d dia día días dias s seg segundo segundos m min minuto minutos h hr hora horas").split()
DISTRIBUCIONES = ("E", "U", "TRI", "N", "GAMMA", "WEIBULL", "LOGN")
FUNCIONES = ("ABS", "ROUND", "TRUNC", "SQRT", "MIN", "MAX", "CLOCK", "CONTENTS")
ORDENES = ("WAIT", "USE", "GET", "FREE", "FOR", "INC", "DEC", "MOVE", "DIST", "MOD", "IF", "THEN", "ELSE",
           "BEGIN", "END", "AND", "OR", "NOT", "EXIT", "INF")
RESERVADAS = {p.casefold() for p in (*UNIDADES, *DISTRIBUCIONES, *FUNCIONES, *ORDENES)}
CAMPOS = (("procesos", "operacion"), ("procesos", "movimiento"), ("arribos", "frecuencia"), ("arribos", "logica"))


def validar(variables, atributos, recursos=(), redes=()):
    vistos = {n.casefold(): "un recurso" for n in recursos if isinstance(n, str)}
    for nombre in redes:
        if isinstance(nombre, str):
            if nombre.casefold() in RESERVADAS:
                raise ValueError(f"«{nombre}» es una palabra del lenguaje de simulación. Usa otro nombre.")
            if nombre.casefold() in vistos:
                raise ValueError(f"«{nombre}» ya es el nombre de {vistos[nombre.casefold()]}.")
            vistos[nombre.casefold()] = "una red de caminos"
    for catalogo, clase in ((variables, "una variable"), (atributos, "un atributo")):
        if not isinstance(catalogo, dict):
            raise ValueError("Catálogo de variables o atributos inválido.")
        for nombre, dato in catalogo.items():
            if not isinstance(nombre, str) or not re.fullmatch(r"[^\W\d]\w{0,63}", nombre):
                raise ValueError("Usa un nombre sin espacios de hasta 64 caracteres, que empiece con letra. Por ejemplo Total_piezas.")
            clave = nombre.casefold()
            if clave in RESERVADAS:
                raise ValueError(f"«{nombre}» es una palabra del lenguaje de simulación. Usa otro nombre.")
            if clave in vistos:
                raise ValueError(f"«{nombre}» ya es el nombre de {vistos[clave]}.")
            vistos[clave] = clase
            if not isinstance(dato, dict) or set(dato) != {"tipo", "inicial"} or dato["tipo"] not in TIPOS:
                raise ValueError(f"«{nombre}»: tipo o valor inicial inválido.")
            valor = dato["inicial"]
            if type(valor) not in (int, float) or not math.isfinite(valor) or abs(valor) > 1e15:
                raise ValueError(f"«{nombre}»: el valor inicial debe ser un número.")
            if dato["tipo"] == "Entera" and valor != int(valor):
                raise ValueError(f"«{nombre}» es entera; usa un valor inicial sin decimales.")


def numero(texto, tipo):
    """Convierte el texto de la interfaz en un valor inicial."""
    texto = texto.strip() or "0"
    if not re.fullmatch(r"[+-]?(?:\d+(?:\.\d+)?|\.\d+)", texto):
        raise ValueError("Valor inicial: escribe un número. Usa punto decimal.")
    valor = float(texto)
    if tipo == "Entera":
        if valor != int(valor):
            raise ValueError("Una variable entera requiere un valor inicial sin decimales.")
        return int(valor)
    return valor


def _patron(nombre):
    return re.compile(rf'"[^"]*"|(?<!\w){re.escape(nombre)}(?!\w)', re.I)


def _cita(texto, nombre):
    return any(not m[0].startswith('"') for m in _patron(nombre).finditer(texto))


def usos(proyecto, nombre):
    """Lugares del modelo que citan el nombre, en palabras."""
    lugares = []
    for tabla, campo in CAMPOS:
        for fila in getattr(proyecto, tabla):
            if _cita(fila[campo], nombre):
                lugar = f"{'Arribo' if tabla == 'arribos' else 'Proceso'} de {fila['entidad']} en {fila['locacion']}"
                if lugar not in lugares:
                    lugares.append(lugar)
    return lugares


def actualizar(proyecto, clase, anterior, nombre, tipo="Real", inicial=0):
    """Crea, modifica o elimina (nombre None). `clase` es "variables" o "atributos"."""
    catalogo = getattr(proyecto, clase)
    if nombre is None:
        citas = usos(proyecto, anterior)
        if citas:
            raise ValueError(f"«{anterior}» se usa en: {'; '.join(citas[:3])}. Quítalo de ahí primero.")
        nuevo = {k: v for k, v in catalogo.items() if k != anterior}
    else:
        dato = {"tipo": tipo, "inicial": inicial}
        if anterior is None:
            if nombre in catalogo:
                raise ValueError(f"«{nombre}» ya existe.")
            nuevo = dict(catalogo, **{nombre: dato})
        else:
            nuevo = {}
            for k, v in catalogo.items():
                clave = nombre if k == anterior else k
                if clave in nuevo:
                    raise ValueError(f"«{nombre}» ya existe.")
                nuevo[clave] = dato if k == anterior else v
    otros = proyecto.atributos if clase == "variables" else proyecto.variables
    validar(*((nuevo, otros) if clase == "variables" else (otros, nuevo)), proyecto.recursos, proyecto.redes)
    if anterior and nombre and nombre != anterior:
        patron = _patron(anterior)
        for tabla, campo in CAMPOS:
            for fila in getattr(proyecto, tabla):
                fila[campo] = patron.sub(lambda m: m[0] if m[0].startswith('"') else nombre, fila[campo])
        escenarios.corregir_textos(proyecto, lambda t: patron.sub(lambda m: m[0] if m[0].startswith('"') else nombre, t))
        if clase == "variables":
            escenarios.renombrar(proyecto, clase, anterior, nombre)
    setattr(proyecto, clase, nuevo)
    escenarios.limpiar(proyecto)


def renombrar_locacion(proyecto, anterior, nombre):
    """CONTENTS cita locaciones; se escribe entre comillas si el nombre lleva espacios."""
    cita = nombre if re.fullmatch(r"[^\W\d]\w*", nombre) else f'"{nombre}"'
    patron = re.compile(rf'(CONTENTS\s*\(\s*)(?:"{re.escape(anterior)}"|{re.escape(anterior)}(?!\w))(\s*\))', re.I)
    for tabla, campo in CAMPOS:
        for fila in getattr(proyecto, tabla):
            fila[campo] = patron.sub(lambda m: m[1] + cita + m[2], fila[campo])
    escenarios.corregir_textos(proyecto, lambda t: patron.sub(lambda m: m[1] + cita + m[2], t))

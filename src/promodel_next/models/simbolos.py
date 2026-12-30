"""Variables globales y atributos de pieza (esquema 12).

Cada catálogo es un diccionario de nombre a {"tipo", "inicial"}. Las operaciones
los citan por nombre, sin distinguir mayúsculas; al renombrar se actualizan.
"""
import math
import re

from . import escenarios
from .decoration import mostradas

TIPOS = ("Entera", "Real")
UNIDADES = ("d dia día días dias s seg segundo segundos m min minuto minutos h hr hora horas").split()
DISTRIBUCIONES = ("E", "U", "TRI", "N", "GAMMA", "WEIBULL", "LOGN")
FUNCIONES = ("ABS", "ROUND", "TRUNC", "SQRT", "MIN", "MAX", "CLOCK", "CONTENTS")
# Consultas del estado del modelo. No son palabras reservadas: solo cuentan si llevan paréntesis.
CONSULTAS = {"CAP": "locación", "FREECAP": "locación", "UNITS": "recurso", "FREEUNITS": "recurso", "RESQTY": "recurso",
             "GETCOST": "", "GROUPQTY": "entidad"}
ORDENES = ("WAIT", "USE", "GET", "FREE", "FOR", "INC", "DEC", "MOVE", "DIST", "MOD", "IF", "THEN", "ELSE",
           "BEGIN", "END", "AND", "OR", "NOT", "EXIT", "INF")
RESERVADAS = {p.casefold() for p in (*UNIDADES, *DISTRIBUCIONES, *FUNCIONES, *ORDENES)}
# Palabras de la 1.1. Un modelo anterior puede tener una variable con ese nombre, así que solo se rechazan al crear.
NUEVAS = {p.casefold() for p in ("WHILE", "DO", "UNTIL", "RETURN", "INT", "REAL", "ACCUM", "GROUP", "UNGROUP", "COMBINE",
                                 "SPLIT", "CREATE", "RENAME", "JOIN", "LOAD", "UNLOAD", "SEND", "ORDER", "AS", "TO", "PERMANENT")}
CAMPOS = (("procesos", "operacion"), ("procesos", "regla"), ("procesos", "movimiento"), ("arribos", "frecuencia"),
          ("arribos", "cantidad"), ("arribos", "logica"))
CATALOGOS = {"variables": "una variable", "atributos": "un atributo", "arreglos": "un arreglo", "subrutinas": "una subrutina",
             "macros": "una macro", "distribuciones": "una distribución"}


def textos(proyecto):
    """Todos los textos con lógica: (lugar en palabras, registro, clave)."""
    for tabla, campo in CAMPOS:
        for fila in getattr(proyecto, tabla):
            yield f"{'Arribo' if tabla == 'arribos' else 'Proceso'} de {fila['entidad']} en {fila['locacion']}", fila, campo
    for nombre, dato in proyecto.subrutinas.items():
        yield f"Subrutina {nombre}", dato, "texto"
    for nombre in proyecto.macros:
        yield f"Macro {nombre}", proyecto.macros, nombre


def nombre_nuevo(nombre):
    """Rechaza las palabras del lenguaje que un modelo anterior todavía puede usar como nombre."""
    if nombre.casefold() in NUEVAS:
        raise ValueError(f"«{nombre}» es una palabra del lenguaje de simulación. Usa otro nombre.")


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
    lugares = [lugar for lugar, registro, clave in textos(proyecto) if _cita(registro[clave], nombre)]
    if nombre in mostradas(proyecto.decoraciones):
        lugares.append("Decoración del lienzo")
    return list(dict.fromkeys(lugares))


def sustituir(proyecto, anterior, nombre):
    """Cambia un nombre en toda la lógica, sin tocar lo que va entre comillas."""
    patron = _patron(anterior)

    def cambiar(texto):
        return patron.sub(lambda m: m[0] if m[0].startswith('"') else nombre, texto)
    for _, registro, clave in textos(proyecto):
        registro[clave] = cambiar(registro[clave])
    escenarios.corregir_textos(proyecto, cambiar)


def actualizar(proyecto, clase, anterior, nombre, tipo="Real", inicial=0):
    """Crea, modifica o elimina (nombre None). `clase` es "variables" o "atributos"."""
    guardar(proyecto, clase, anterior, nombre, {"tipo": tipo, "inicial": inicial})


def guardar(proyecto, clase, anterior, nombre, dato):
    """Igual que `actualizar`, para cualquier catálogo de CATALOGOS."""
    from .logica import validar as validar_logica
    catalogo = getattr(proyecto, clase)
    if nombre is None:
        citas = usos(proyecto, anterior)
        if citas:
            raise ValueError(f"«{anterior}» se usa en: {'; '.join(citas[:3])}. Quítalo de ahí primero.")
        nuevo = {k: v for k, v in catalogo.items() if k != anterior}
    else:
        if nombre != anterior:
            nombre_nuevo(nombre)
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
    if clase in ("variables", "atributos"):
        otros = proyecto.atributos if clase == "variables" else proyecto.variables
        validar(*((nuevo, otros) if clase == "variables" else (otros, nuevo)), proyecto.recursos, proyecto.redes)
    validar_logica(proyecto, **{clase: nuevo})
    if anterior and nombre and nombre != anterior:
        sustituir(proyecto, anterior, nombre)
        # Los textos propios de este catálogo ya cambiaron: se toman de ahí.
        if clase in ("subrutinas", "macros"):
            nuevo = {nombre if k == anterior else k: v for k, v in catalogo.items()}
        if clase == "variables":
            escenarios.renombrar(proyecto, clase, anterior, nombre)
            for d in proyecto.decoraciones:
                if d["kind"] == "Variable" and d["text"] == anterior:
                    d["text"] = nombre
    setattr(proyecto, clase, nuevo)
    escenarios.limpiar(proyecto)


def renombrar_locacion(proyecto, anterior, nombre):
    """CONTENTS cita locaciones; se escribe entre comillas si el nombre lleva espacios."""
    cita = nombre if re.fullmatch(r"[^\W\d]\w*", nombre) else f'"{nombre}"'
    patron = re.compile(rf'(CONTENTS\s*\(\s*)(?:"{re.escape(anterior)}"|{re.escape(anterior)}(?!\w))(\s*\))', re.I)
    destino = re.compile(rf'((?<!\w)(?:SEND|ORDER)\b[^;\n]*?\sTO\s+)(?:"{re.escape(anterior)}"|{re.escape(anterior)}(?!\w))', re.I)

    def cambiar(texto):
        return destino.sub(lambda m: m[1] + cita, patron.sub(lambda m: m[1] + cita + m[2], texto))
    _corregir(proyecto, cambiar)


def _corregir(proyecto, cambiar):
    for _, registro, clave in textos(proyecto):
        registro[clave] = cambiar(registro[clave])
    escenarios.corregir_textos(proyecto, cambiar)


def _patron_entidad(nombre):
    """Instrucciones que nombran una entidad: AS Caja, JOIN 2 Rueda, SEND 1 Caja TO Andén, RENAME Caja."""
    n = re.escape(nombre)
    return re.compile(rf'((?<!\w)(?:AS\s+|RENAME\s+(?:AS\s+)?|(?:JOIN|SEND|ORDER)\s+(?:[^;\n]*?\s)??))(?:"{n}"|{n}(?!\w))', re.I)


def cita_entidad(proyecto, nombre):
    """Lugares donde la lógica nombra una entidad."""
    patron = _patron_entidad(nombre)
    return list(dict.fromkeys(lugar for lugar, registro, clave in textos(proyecto) if patron.search(registro[clave])))


def renombrar_entidad(proyecto, anterior, nombre):
    cita = nombre if re.fullmatch(r"[^\W\d]\w*", nombre) else f'"{nombre}"'
    patron = _patron_entidad(anterior)
    _corregir(proyecto, lambda t: patron.sub(lambda m: m[1] + cita, t))

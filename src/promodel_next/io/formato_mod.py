"""Formato .mod de ProModel, descrito una sola vez para leerlo y escribirlo.

El formato no está publicado: se dedujo comparando archivos con su exportación de texto. Cada función
recorre un registro en orden con `s`, que es un Lector o un Escritor. El Lector guarda cada dato en el
diccionario y el Escritor lo toma de ahí, así que lo que se lee se puede volver a escribir idéntico.
Ante algo inesperado se detiene con FormatError en lugar de adivinar.

Los números que siguen a la marca identifican la versión: 57.92 es ProModel 2016 y desde 27.85 se leen
también las anteriores, que cambian en muy pocos campos.
"""
import struct

ACTUAL = 57.921417236328125
FIRMA = struct.pack("<f", ACTUAL)
ANTIGUA = 27.8
MAX_TEXTO, MAX_LISTA = 40_000, 20_000


class FormatError(ValueError):
    pass


class Lector:
    lee = True

    def __init__(self, datos, pos=0):
        self.datos, self.pos, self.version = datos, pos, 0.0

    def tomar(self, n):
        if n < 0 or self.pos+n > len(self.datos):
            raise FormatError(f"Lectura fuera de límites en 0x{self.pos:X}")
        self.pos += n
        return self.datos[self.pos-n:self.pos]

    def numero(self, o, clave, forma):
        o[clave] = struct.unpack("<"+forma, self.tomar(struct.calcsize("<"+forma)))[0]

    def crudo(self, o, clave, n):
        o[clave] = self.tomar(n)

    def cadena(self, o, clave, libre=False):
        n = struct.unpack("<H", self.tomar(2))[0]
        inicio = self.pos
        crudo = self.tomar(n)
        if n > MAX_TEXTO:
            raise FormatError(f"Texto demasiado largo en 0x{inicio:X}")
        try:
            texto = crudo.decode("latin-1" if libre else "cp1252")
        except UnicodeDecodeError as error:
            raise FormatError(f"Texto inválido en 0x{inicio:X}") from error
        if not libre and any(ord(c) < 32 and c not in "\r\n\t" for c in texto):
            raise FormatError(f"Texto con controles en 0x{inicio:X}")
        o[clave] = texto

    def lista(self, o, clave, registro):
        n = struct.unpack("<H", self.tomar(2))[0]
        if n > MAX_LISTA:
            raise FormatError(f"Lista demasiado larga en 0x{self.pos-2:X}")
        o[clave] = []
        for _ in range(n):
            fila = {}
            registro(self, fila)
            o[clave].append(fila)

    def lineas(self, o, clave):
        filas = {}
        self.lista(filas, "x", lambda s, f: s.cadena(f, "t"))
        o[clave] = [f["t"] for f in filas["x"]]


class Escritor:
    lee = False

    def __init__(self):
        self.salida, self.version = bytearray(), ACTUAL

    def numero(self, o, clave, forma):
        self.salida += struct.pack("<"+forma, o.get(clave, 0))

    def crudo(self, o, clave, n):
        dato = o.get(clave, bytes(n))
        if len(dato) != n:
            raise FormatError(f"{clave} debe medir {n} bytes.")
        self.salida += dato

    def cadena(self, o, clave, libre=False):
        texto = o.get(clave, "")
        try:
            crudo = texto.encode("latin-1" if libre else "cp1252")
        except UnicodeEncodeError as error:
            raise FormatError(f"ProModel no admite «{texto[error.start]}», en «{texto[:60]}».") from error
        if len(crudo) > MAX_TEXTO:
            raise FormatError(f"Texto demasiado largo: «{texto[:60]}…».")
        self.salida += struct.pack("<H", len(crudo))+crudo

    def lista(self, o, clave, registro):
        filas = o.get(clave, [])
        self.salida += struct.pack("<H", len(filas))
        for fila in filas:
            registro(self, fila)

    def lineas(self, o, clave):
        self.lista({"x": [{"t": t} for t in o.get(clave, [])]}, "x", lambda s, f: s.cadena(f, "t"))


def u16(s, o, *claves):
    for c in claves:
        s.numero(o, c, "H")


def u8(s, o, *claves):
    for c in claves:
        s.numero(o, c, "B")


def i32(s, o, *claves):
    for c in claves:
        s.numero(o, c, "i")


def txt(s, o, *claves):
    for c in claves:
        s.cadena(o, c)


def opcional(s, o, clave):
    """Un texto que solo está si el número anterior no es cero."""
    if not s.lee:
        o = dict(o, **{"hay_"+clave: int(clave in o)})
    u16(s, o, "hay_"+clave)
    if o["hay_"+clave]:
        s.cadena(o, clave)


# Gráficos -----------------------------------------------------------------

FIGURA, BANDA, MEDIDOR, CONTADOR, ROTULO, LUZ, PUNTO, REGION = range(1, 9)


def punto(s, o):
    i32(s, o, "x", "y")


def grafico(s, o):
    u16(s, o, "tipo")
    tipo = o.get("tipo")
    if tipo == FIGURA:
        s.numero(o, "ancho_pies", "f")
        s.numero(o, "alto_pies", "f")
        s.crudo(o, "vista", 4)
        u16(s, o, "figura")
        i32(s, o, "x0", "y0", "x", "y")  # Lugar anterior y actual.
        s.crudo(o, "color", 4)
    elif tipo == BANDA:
        u16(s, o, "estilo")
        txt(s, o, "velocidad", "largo")
        u8(s, o, "a", "b", "banda", "acumula", "transversal")
        s.lista(o, "puntos", punto)
        s.crudo(o, "color", 11)
    elif tipo == MEDIDOR:
        i32(s, o, "x", "y", "x2", "y2")
        s.crudo(o, "color", 25)
    elif tipo == CONTADOR:
        s.crudo(o, "fuente", 60)
        s.crudo(o, "color", 16)
        i32(s, o, "x", "y", "x2", "y2")
        s.crudo(o, "fin", 3)
    elif tipo == ROTULO:
        s.crudo(o, "fuente", 60)
        txt(s, o, "texto")
        s.crudo(o, "color", 10)
        i32(s, o, "x", "y", "x2", "y2")
        s.crudo(o, "marco", 12)
        u16(s, o, "letras", "c", "d", "e")
    elif tipo in (LUZ, PUNTO):
        punto(s, o)
    elif tipo == REGION:
        i32(s, o, "x", "y", "x2", "y2")
    else:
        raise FormatError(f"Gráfico {tipo} no reconocido")


def con_medidas(s, o):
    """Un gráfico de entidad con su largo y ancho, o uno de recurso con sus dos textos."""
    u16(s, o, "hay")
    if o.get("hay"):
        grafico(s, o)
    txt(s, o, "largo_real", "ancho_real")


# Lógica y catálogos ---------------------------------------------------------

def par(s, o):
    txt(s, o, "a", "b")


def macro(s, o):
    txt(s, o, "nombre")
    s.lineas(o, "texto")
    u16(s, o, "pregunta")
    if o.get("pregunta"):
        txt(s, o, "parametro", "mensaje")
        u16(s, o, "p1")
        txt(s, o, "minimo", "maximo")
        u16(s, o, "p2")
    u8(s, o, "fin")


def escenario(s, o):
    txt(s, o, "nombre")
    s.lista(o, "valores", lambda s, f: (u16(s, f, "i"), txt(s, f, "valor")))
    u8(s, o, "activo")


def archivo(s, o):
    txt(s, o, "id")
    s.cadena(o, "nombre", libre=True)
    s.cadena(o, "mensaje", libre=True)
    opcional(s, o, "notas")
    u16(s, o, "tipo")
    s.crudo(o, "fecha", 16)
    if s.version > 57:
        s.crudo(o, "z", 4)


def arreglo(s, o):
    txt(s, o, "nombre")
    s.lista(o, "dimensiones", lambda s, f: i32(s, f, "n", "salto"))
    s.lineas(o, "notas")
    i32(s, o, "casillas")
    u16(s, o, "tipo")
    s.crudo(o, "fin", 33)


def subrutina(s, o):
    txt(s, o, "nombre")
    s.lineas(o, "logica")
    s.lista(o, "parametros", lambda s, f: (txt(s, f, "nombre"), u16(s, f, "tipo")))
    u16(s, o, "tipo")


def variable(s, o):
    txt(s, o, "nombre", "inicial")
    opcional(s, o, "notas")
    u16(s, o, "hay")
    if o.get("hay"):
        if s.lee:
            o["grafico"] = {}
        grafico(s, o["grafico"])
    u16(s, o, "tipo", "estadistica")


def atributo(s, o):
    txt(s, o, "nombre")
    opcional(s, o, "notas")
    u16(s, o, "clase", "tipo")


def tabla(s, o):
    txt(s, o, "nombre")
    s.lista(o, "filas", par)


def ciclo(s, o):
    """Filas (cantidad, hora)."""
    tabla(s, o)
    u8(s, o, "acumulada", "por_cantidad")


def distribucion(s, o):
    """Filas (porcentaje, valor)."""
    tabla(s, o)
    u8(s, o, "acumulada")
    u16(s, o, "tipo")


# Entidades, locaciones y arribos -----------------------------------------------

def entidad(s, o):
    txt(s, o, "nombre")
    s.crudo(o, "z", 6)
    txt(s, o, "velocidad")
    s.lista(o, "graficos", con_medidas)
    txt(s, o, "costo")
    u16(s, o, "a", "treinta", "indice", "b", "estadistica")


def paro_reloj(s, o):
    s.lineas(o, "logica")
    txt(s, o, "primera", "cada", "t", "prioridad")
    u8(s, o, "a", "b")


def paro_uso(s, o):
    s.lineas(o, "logica")
    txt(s, o, "primera", "cada", "t", "prioridad")
    u8(s, o, "a")


def paro_entradas(s, o):
    s.lineas(o, "logica")
    txt(s, o, "primera", "cada")
    u8(s, o, "a")


def preparacion(s, o):
    u16(s, o, "entidad", "clase", "previa", "clase_previa")
    s.lineas(o, "logica")
    u8(s, o, "a")


def desconocido(s, o):
    raise FormatError("Hay un tipo de falla que no se reconoce en este .mod")


def locacion(s, o):
    txt(s, o, "nombre")
    for clave, registro in (("preparaciones", preparacion), ("paros_reloj", paro_reloj), ("paros_uso", paro_uso),
                            ("paros_entradas", paro_entradas), ("otros", desconocido)):
        s.lista(o, clave, registro)
    opcional(s, o, "notas")
    u16(s, o, "hay")
    if o.get("hay"):
        s.lista(o, "graficos", grafico)
        i32(s, o, "x", "y")
        u16(s, o, "ancho", "alto", "k")
    txt(s, o, "capacidad")
    s.crudo(o, "z1", 4)
    txt(s, o, "costo")
    s.crudo(o, "z2", 6)
    u16(s, o, "costo_unidad", "unidades", "estadistica", "seleccion", "hijas", "salida", "entrada", "indice")


def arribo(s, o):
    u16(s, o, "entidad", "clase", "locacion")
    txt(s, o, "frecuencia", "ocurrencias", "cantidad", "primera")
    s.lineas(o, "logica")
    u16(s, o, "ciclo")
    s.crudo(o, "fin", 45)


# Redes, recursos y procesos -------------------------------------------------------

def nodo(s, o):
    txt(s, o, "nombre", "limite")
    s.crudo(o, "z", 8)
    i32(s, o, "x", "y")
    u16(s, o, "indice")


def tramo(s, o):
    u16(s, o, "desde", "hasta")
    txt(s, o, "factor", "distancia")
    u16(s, o, "z")
    s.lista(o, "puntos", punto)
    u8(s, o, "doble")


def entero(s, o):
    i32(s, o, "n")


def mapa(s, o):
    u16(s, o, "desde", "tramo")
    s.lista(o, "fijos", entero)
    s.lista(o, "destinos", entero)


def red(s, o):
    txt(s, o, "nombre")
    s.lista(o, "nodos", nodo)
    s.lista(o, "tramos", tramo)
    s.lista(o, "interfaces", lambda s, f: u16(s, f, "locacion", "nodo", "z"))
    s.lista(o, "mapa", mapa)
    u16(s, o, "grua")
    if o.get("grua"):
        raise FormatError(f"La red {o['nombre']} es de grúas y eso no está disponible")
    u8(s, o, "por_velocidad", "rebasa")
    s.crudo(o, "fin", 8)


def paro_recurso(s, o):
    s.lineas(o, "logica")
    txt(s, o, "primera", "cada", "unidades", "prioridad")
    u16(s, o, "nodo")
    u8(s, o, "a")


def paro_recurso_reloj(s, o):
    paro_recurso(s, o)
    u8(s, o, "b")


def recurso(s, o):
    u16(s, o, "red")
    txt(s, o, "nombre", "uno", "unidades")
    u16(s, o, "z1")
    s.lista(o, "paros_reloj", paro_recurso_reloj)
    s.lista(o, "paros_uso", paro_recurso)
    if o.get("red"):
        u16(s, o, "base", "descanso", "fuera")
    txt(s, o, "recoger", "dejar")
    u16(s, o, "z2")
    s.lista(o, "graficos", con_medidas)
    txt(s, o, "acelera", "frena", "cargado", "vacio")
    s.lista(o, "estacionar", lambda s, f: (u16(s, f, "nodo"), s.lista(f, "nodos", entero)))
    s.lista(o, "buscar", lambda s, f: (u16(s, f, "nodo"), s.lista(f, "locaciones", entero), u16(s, f, "tipo")))
    s.lista(o, "lugares", lambda s, f: (u16(s, f, "nodo"), i32(s, f, "x", "y")))
    s.crudo(o, "z3", 4)
    s.lista(o, "nodos", lambda s, f: (u16(s, f, "nodo"), s.lineas(f, "entrada"), s.lineas(f, "salida")))
    txt(s, o, "costo_hora")
    u16(s, o, "z4")
    txt(s, o, "costo_uso")
    u16(s, o, "costo_unidad", "busca", "estadistica")
    u8(s, o, "regresa", "elige")
    s.crudo(o, "fin", 8 if s.version > 30 else 6)


# Número de cada regla de ruta.
REGLAS = {1: "FIRST", 2: "MOST", 3: "TURN", 4: "JOIN", 5: "LOAD", 6: "SEND", 7: "FULL", 8: "ALT", 9: "PROB", 10: "IF",
          11: "RANDOM", 12: "LU", 13: "EMPTY", 14: "CONT", 15: "BACKUP", 16: "DEP"}


def ruta(s, o):
    u16(s, o, "destino")
    txt(s, o, "condicion", "destino_escrito")
    if s.version > 50:
        txt(s, o, "probabilidad")
    else:
        s.numero(o, "probabilidad", "d")
        o["probabilidad"] = f"{o['probabilidad']:g}"
    s.crudo(o, "z1", 6)
    txt(s, o, "prioridad")
    u16(s, o, "z2", "salida", "salida_clase")
    s.lista(o, "puntos", punto)
    s.lineas(o, "movimiento")
    txt(s, o, "cantidad")
    u8(s, o, "final")
    u16(s, o, "regla", "z3", "primera")


def proceso(s, o):
    u16(s, o, "entidad", "clase", "locacion")
    s.lineas(o, "logica")
    s.lista(o, "rutas", ruta)
    u16(s, o, "fin")


# Modelo completo --------------------------------------------------------------------

FECHAS = (1, 2)  # Modos de simulación con inicio y fin: por calendario y por semana.


def _cabeza(s, o):
    s.crudo(o, "firma", 4)
    if s.lee:
        s.version = struct.unpack("<f", o["firma"])[0]
        if not ANTIGUA < s.version < 58:
            raise FormatError("No es un modelo de ProModel, o es de una versión que no se conoce")
    s.crudo(o, "control", 16)
    txt(s, o, "titulo")
    s.lineas(o, "notas")
    txt(s, o, "duracion", "calentamiento")
    u8(s, o, "h1", "modo", "h2")
    if o.get("modo") in FECHAS:
        s.crudo(o, "fechas", 108)
    s.crudo(o, "h3", 5)
    txt(s, o, "salida", "biblioteca", "replicas")
    u16(s, o, "h4", "tiempo", "precision", "reloj")
    s.crudo(o, "h5", 21)
    u8(s, o, "distancia")
    s.crudo(o, "h6", 9)
    s.lineas(o, "inicial")
    s.lineas(o, "final")
    s.crudo(o, "h7", 53)
    txt(s, o, "h8")
    s.crudo(o, "h9", 4 if s.version > 30 else 2)
    if s.version > 30:
        s.crudo(o, "h10", 7)
        txt(s, o, "base")
    if s.version > 46:
        u8(s, o, "h11")
    if s.version > 54:
        u8(s, o, "h12")
        txt(s, o, "documento")
    if s.version > 57:
        s.crudo(o, "h13", 3)


def modelo(s, o):
    """Todo el archivo hasta los procesos. Después siguen el fondo, los turnos y los escenarios."""
    _cabeza(s, o)
    s.lista(o, "macros", macro)
    if s.version < 46:
        s.lista(o, "escenarios", escenario)
    for clave, registro in (
            ("archivos", archivo), ("arreglos", arreglo), ("subrutinas", subrutina),
            ("vistas", lambda s, f: (u16(s, f, "i"), i32(s, f, "n"), u8(s, f, "a"))), ("variables", variable), ("atributos", atributo),
            ("tablas", tabla), ("ciclos", ciclo), ("distribuciones", distribucion), ("entidades", entidad), ("locaciones", locacion),
            ("arribos", arribo), ("redes", red), ("recursos", recurso), ("procesos", proceso)):
        s.lista(o, clave, registro)


def leer(datos):
    """Diccionario con todo el modelo y la posición donde empieza la cola."""
    s, o = Lector(datos), {}
    modelo(s, o)
    if datos[s.pos:s.pos+4] != o["firma"]:
        raise FormatError("No se encontró la marca esperada al final de los procesos")
    return o, s.pos

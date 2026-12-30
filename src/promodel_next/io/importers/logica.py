"""Lógica de ProModel escrita como la lee esta app, sin cambiar lo que hace.

`limpiar` se usa al leer el archivo: quita comentarios e instrucciones que solo muestran algo y
declara las variables locales. Las distribuciones se traducen en la revisión.
"""
import re

# Instrucciones que no cambian el resultado de la simulación.
VISUALES = {"GRAPHIC", "DISPLAY", "PAUSE", "VIEW", "SOUND", "ANIMATE", "PROMPT", "REPORT", "LOG", "TRACE", "BACKGROUND"}
ORDENADAS = ("TURN", "RANDOM", "MOST", "LU")  # Reglas que se escriben igual en todas las rutas del grupo.
LOCAL = re.compile(r"(?i)^(INT|INTEGER|REAL)\s+([^\W\d]\w*)\s*(=\s*.+)?$")


def _sin_comentarios(texto):
    """Quita // , # y /* */ fuera de comillas."""
    patron = re.compile(r'"[^"]*"|/\*.*?\*/|//[^\n]*|\#[^\n]*', re.S)
    return patron.sub(lambda m: m[0] if m[0].startswith('"') else "\n" if "\n" in m[0] else "", texto)


def limpiar(texto, locales, omitidas):
    """Texto limpio. Anota las variables locales y las instrucciones visuales que se quitaron."""
    lineas = []
    for linea in _sin_comentarios(texto).split("\n"):
        previo = ""
        # Una instrucción puede venir en el mismo renglón que su condición.
        m = re.match(r"(?is)^(.*\b(?:THEN|ELSE|BEGIN)\s+)(\S.*)$", linea)
        if m and not re.match(r"(?i)(IF|BEGIN)\b", m[2]):
            previo, linea = m[1], m[2]
        cuerpo = linea.strip()
        orden = re.match(r"[A-Za-z]*", cuerpo)[0].upper()
        if orden in VISUALES and not re.match(r"[A-Za-z]+\s*=", cuerpo):
            omitidas.add(orden)
            anterior = previo or next((l for l in reversed(lineas) if l.strip()), "")
            if re.search(r"(?i)\b(THEN|ELSE)\s*$", anterior):
                lineas.append(f"{previo}BEGIN END")  # La condición necesita una instrucción.
            elif previo.strip():
                lineas.append(previo.rstrip())
            continue
        local = LOCAL.match(cuerpo)
        if local:
            tipo = "Real" if local[1].upper() == "REAL" else "Entera"
            nombre = next((n for n in locales if n.casefold() == local[2].casefold()), local[2])
            if locales.setdefault(nombre, tipo) != tipo:
                locales[nombre] = "Real"
            # Una local empieza de nuevo cada vez que se ejecuta la lógica.
            linea = f"{nombre} {local[3] or '= 0'}"
        if previo or linea.strip():
            lineas.append((previo+linea).rstrip())
    return "\n".join(lineas)


def azar(texto):
    """RAND(x) da un número entre 0 y x."""
    return re.sub(r"(?i)\bRAND\s*\(\s*([\d.]*)\s*\)", lambda m: f"U(0, {m[1] or 1})", texto)


def regla(texto, primera, sola):
    """Regla de ruta equivalente. Lanza ValueError si esta app no la tiene."""
    texto = " ".join(texto.split())
    if not texto:
        return ""
    numero = re.fullmatch(r"(\d*\.\d+|1)(?:\s+(\d+))?", texto)
    if numero:
        nombre, cantidad = "PROB", numero[2]
    elif re.match(r"(?i)IF\b", texto):
        m = re.fullmatch(r"(.+?)(?:\s*,\s*(\d+))?", texto)
        nombre, cantidad, texto = "IF", m[2], m[1]
    else:
        m = re.fullmatch(r"([A-Za-z]+)(?:\s+(\d+))?", texto)
        nombre, cantidad = (m[1].upper(), m[2]) if m else (texto, None)
    if cantidad not in (None, "1"):
        raise ValueError(f"la regla «{texto}» divide una entidad en {cantidad} y eso todavía no está disponible.")
    if nombre == "PROB":
        return f"PROB {float(numero[1])*100:.10g}%"
    if nombre == "IF":
        return "IF "+texto[2:].strip()
    nombre = {"LONGEST": "LU", "LONGEST UNOCCUPIED": "LU"}.get(nombre, nombre)
    if nombre in ("FIRST", "ALT") or sola and nombre in ORDENADAS:
        return "FIRST 1" if primera else "ALT"
    if nombre in (*ORDENADAS, "ELSE", "JOIN", "LOAD", "SEND"):
        return nombre
    raise ValueError(f"la regla de ruta «{texto}» no está disponible. Usa FIRST 1 y ALT, PROB, TURN, RANDOM, MOST, LU o IF.")

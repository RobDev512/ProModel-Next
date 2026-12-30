"""Lógica de ProModel escrita como la lee esta app, sin cambiar lo que hace.

`limpiar` se usa al leer el archivo: quita comentarios e instrucciones que solo muestran algo y
declara las variables locales. Las distribuciones se traducen en la revisión.
"""
import re

# Instrucciones que no cambian el resultado de la simulación.
VISUALES = {"GRAPHIC", "DISPLAY", "PAUSE", "VIEW", "SOUND", "ANIMATE", "PROMPT", "REPORT", "LOG", "TRACE", "BACKGROUND",
            "WRITE", "XWRITE", "WRITELINE", "RESET", "CLOSE", "STOP"}
ORDENADAS = ("TURN", "RANDOM", "MOST", "LU")  # Reglas que se escriben igual en todas las rutas del grupo.
LOCAL = re.compile(r"(?i)^(INT|INTEGER|REAL)\s+([^\W\d]\w*)\s*(=\s*.+)?$")


def _sin_comentarios(texto):
    """Quita // , # y /* */ fuera de comillas."""
    patron = re.compile(r'"[^"]*"|/\*.*?\*/|//[^\n]*|\#[^\n]*', re.S)
    return patron.sub(lambda m: m[0] if m[0].startswith('"') else "\n" if "\n" in m[0] else "", texto)


UNIDAD = {"sec": "seg", "secs": "seg", "second": "seg", "seconds": "seg", "mins": "min", "minute": "min", "minutes": "min",
          "hrs": "hr", "hour": "hr", "hours": "hr", "day": "d", "days": "d"}
EN_INGLES = "|".join(sorted(UNIDAD, key=len, reverse=True))


def unidades(texto):
    """Unidades de tiempo de ProModel como se escriben aquí: 5 sec, CLOCK(day), y '2:30:' que son 2 h y 30 min."""
    texto = re.sub(rf"(?i)(?<=[\w)\]])(\s+|(?<=[\d)]))({EN_INGLES})(?=\s*(?:$|[);\n]|THEN\b))", lambda m: " "+UNIDAD[m[2].lower()], texto)
    texto = re.sub(rf"(?i)(\bCLOCK\s*\(\s*)({EN_INGLES})(\s*\))", lambda m: m[1]+UNIDAD[m[2].lower()]+m[3], texto)
    return re.sub(r"""['"](\d*):(\d*)(?::(\d*\.?\d*))?['"]""",
                  lambda m: f"{int(m[1] or 0)*60+int(m[2] or 0)+float(m[3] or 0)/60:.10g} min", texto)


def _unir_lineas(texto):
    """Una instrucción puede seguir en el renglón de abajo: USE Operario / FOR 5 min."""
    texto = re.sub(r"[ \t]*\n\s*(?=(?:FOR|AS|TO|AND|OR|IFF)\b)", " ", texto, flags=re.I)
    return re.sub(r"(?i)((?<!\w)(?:AND|OR)|,)[ \t]*\n\s*", r"\1 ", texto)


def _instruccion(linea, omitidas):
    """Una instrucción suelta con la escritura de esta app."""
    m = re.fullmatch(r"(?i)(INC|DEC)\s*\((.*)\)", linea) or re.fullmatch(r"(?i)(MOVE)\s+(FOR\b.*)", linea)
    if m:
        linea = f"{m[1]} {m[2].strip()}"
    m = re.fullmatch(r"(?i)(JOINTLY\s+)?(GET|USE)\s+(.+?)(?:\s+FOR\s+(.+))?", linea)
    if m and (m[2].upper() == "USE") == bool(m[4]) and re.search(r"(?i),|\sAND\s", m[3]):
        # Un número después de la coma es la prioridad.
        pedidos = [re.sub(r"\s*,\s*\d+\s*(?:,\s*\d+)?\s*$", "", x).strip() for x in re.split(r"(?i)\s+AND\s+", m[3])]
        if any("," in x for x in pedidos):
            return linea
        if re.search(r",\s*\d", m[3]):
            omitidas.add("prioridad")
        if len(pedidos) == 1:
            return f"{m[2]} {pedidos[0]}"+(f" FOR {m[4]}" if m[4] else "")
        pasos = [f"GET {x}" for x in pedidos]
        if m[4]:
            pasos += [f"WAIT {m[4]}", *(f"FREE {x}" for x in pedidos)]
        return f"BEGIN {'; '.join(pasos)} END"
    return linea


def limpiar(texto, locales, omitidas):
    """Texto limpio. Anota las variables locales y las instrucciones visuales que se quitaron."""
    lineas = []
    texto = re.sub(r"(?i)(?<!\w)(MOVE\s+WITH\s+\w+)\s*,\s*\d+(?:\s*,\s*\d+)?", lambda m: omitidas.add("prioridad") or m[1], texto)
    for linea in unidades(_unir_lineas(_sin_comentarios(texto))).split("\n"):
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
        local = LOCAL.match(cuerpo) if locales is not None else None  # Una subrutina o una macro las declara igual que aquí.
        if local:
            tipo = "Real" if local[1].upper() == "REAL" else "Entera"
            nombre = next((n for n in locales if n.casefold() == local[2].casefold()), local[2])
            if locales.setdefault(nombre, tipo) != tipo:
                locales[nombre] = "Real"
            # Una local empieza de nuevo cada vez que se ejecuta la lógica.
            linea = f"{nombre} {local[3] or '= 0'}"
        else:
            nueva = _instruccion(cuerpo, omitidas)
            linea = linea if nueva == cuerpo else nueva
        if previo or linea.strip():
            lineas.append((previo+linea).rstrip())
    texto = "\n".join(lineas)
    if not re.search(r"(?i)(?<!\w)(?:THEN|ELSE|DO)(?!\w)", texto):
        texto = re.sub(r"(?m)^BEGIN (GET .*) END$", lambda m: m[1].replace("; ", "\n"), texto)
    return texto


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

"""Manual de usuario: un solo texto, ayuda/manual.md, para la ventana de ayuda y el PDF.

Lee el Markdown que usa el manual: títulos, párrafos, listas, tablas, notas, código e imágenes.
Un comentario <!-- id: nombre --> antes de un título permite abrir ese capítulo.
"""
import hashlib
import html
import re
import sys
import unicodedata
from pathlib import Path

CARPETA = Path(__file__).resolve().parents[1]/"ayuda"
ENLACE = re.compile(r"\[([^\]]+)\]\(([^)\s]+)\)")


def carpeta_ejemplos():
    if getattr(sys, "frozen", False):
        return Path(sys._MEIPASS)/"examples"
    return Path(__file__).resolve().parents[3]/"examples"


def ejemplo(nombre):
    """Ruta de un ejemplo incluido. El nombre viene de un enlace del manual."""
    if not re.fullmatch(r"\w+", nombre):
        raise ValueError("Ejemplo inválido.")
    return carpeta_ejemplos()/f"{nombre}.pmnext"


def leer():
    return (CARPETA/"manual.md").read_text(encoding="utf-8")


def huella():
    """Identifica el texto del manual, sin depender del tipo de salto de línea."""
    return hashlib.sha256(leer().replace("\r\n", "\n").encode()).hexdigest()[:12]


def capitulos(texto):
    """Lista de (id, título, texto) en orden."""
    partes = re.split(r"<!-- id: ([\w-]+) -->\n## (.+)\n", texto)
    return [(partes[i], partes[i+1].strip(), partes[i+2]) for i in range(1, len(partes), 3)]


def sin_acentos(texto):
    """Minúsculas sin acentos, con la misma cantidad de caracteres para conservar las posiciones."""
    return "".join(unicodedata.normalize("NFD", c)[0].lower()[:1] or c for c in texto)


def _linea(texto):
    """Negritas, código y enlaces dentro de una línea."""
    salida = []
    for trozo in re.split(r"(`[^`]+`)", texto):
        if trozo.startswith("`") and len(trozo) > 2:
            salida.append(f"<code>{html.escape(trozo[1:-1])}</code>")
            continue
        trozo = html.escape(trozo, quote=False)
        trozo = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", trozo)
        salida.append(ENLACE.sub(r'<a href="\2">\1</a>', trozo))
    return "".join(salida)


def _tabla(filas):
    celdas = [[c.strip() for c in re.split(r"(?<!\\)\|", f.strip()[1:-1])] for f in filas]
    cabeza, cuerpo = celdas[0], celdas[2:]
    salida = ['<table width="100%" cellspacing="0"><tr>', *(f'<th align="left">{_linea(c)}</th>' for c in cabeza), "</tr>"]
    for fila in cuerpo:
        salida += ["<tr>", *(f"<td>{_linea(c)}</td>" for c in fila), "</tr>"]
    return "".join(salida)+"</table>"


def a_html(texto, ancho=720, saltos=()):
    """HTML del manual. `ancho` es el de las imágenes y `saltos`, los títulos que empiezan página."""
    salida, lineas, i, siguiente = [], texto.split("\n"), 0, ""
    while i < len(lineas):
        linea = lineas[i]
        if not linea.strip():
            i += 1
        elif m := re.fullmatch(r"<!-- id: ([\w-]+) -->", linea):
            siguiente, i = m[1], i+1
        elif m := re.match(r"(#{1,3}) (.+)", linea):
            nivel, nombre = len(m[1]), m[2].strip()
            corte = ' style="page-break-before:always"' if nombre in saltos else ""
            ancla = f'<a name="{siguiente}"></a>' if siguiente else ""
            salida.append(f"<h{nivel}{corte}>{ancla}{_linea(nombre)}</h{nivel}>")
            siguiente, i = "", i+1
        elif linea.startswith("```"):
            fin = lineas.index("```", i+1)
            salida.append(f'<table class="codigo" width="100%" cellspacing="0"><tr><td><pre>{html.escape(chr(10).join(lineas[i+1:fin]))}</pre></td></tr></table>')
            i = fin+1
        elif m := re.fullmatch(r"!\[([^\]]*)\]\(([^)]+)\)", linea):
            salida.append(f'<p class="imagen"><img src="{m[2]}" width="{ancho}"></p><p class="pie">{_linea(m[1])}</p>')
            i += 1
        else:
            tipo = next((t for t, inicio in (("|", r"\|"), (">", r"> "), ("-", r"- "), ("1", r"\d+\. ")) if re.match(inicio, linea)), "")
            patron = {"|": r"\|", ">": r"> ", "-": r"- ", "1": r"\d+\. ", "": r"(?!\||> |- |\d+\. |#|```|!\[|<!--)\S"}[tipo]
            grupo = []
            while i < len(lineas) and re.match(patron, lineas[i]):
                grupo.append(lineas[i])
                i += 1
            if tipo == "|":
                salida.append(_tabla(grupo))
            elif tipo == ">":
                salida.append('<table class="nota" width="100%" cellspacing="0"><tr><td>'+_linea(" ".join(g[2:] for g in grupo))+"</td></tr></table>")
            elif tipo:
                marca = "ul" if tipo == "-" else "ol"
                salida.append(f"<{marca}>"+"".join(f"<li>{_linea(re.sub(patron, '', g, count=1))}</li>" for g in grupo)+f"</{marca}>")
            else:
                salida.append(f"<p>{_linea(' '.join(grupo))}</p>")
    return "\n".join(salida)


def estilo(colores, pt=10.5):
    """Hoja de estilos con la paleta del tema. Letra en puntos y espacios en píxeles, como los admite Qt."""
    c = colores
    return f"""
        body, p, li, td, th {{ font-family:"Segoe UI"; font-size:{pt}pt; color:{c['text']}; }}
        p {{ margin-top:0px; margin-bottom:11px; line-height:125%; }}
        li {{ margin-bottom:5px; line-height:120%; }}
        ul, ol {{ margin-top:0px; margin-bottom:13px; }}
        h1 {{ font-size:{pt*2.1:.1f}pt; color:{c['accent']}; margin-top:0px; margin-bottom:14px; }}
        h2 {{ font-size:{pt*1.65:.1f}pt; color:{c['accent']}; margin-top:34px; margin-bottom:12px; }}
        h3 {{ font-size:{pt*1.2:.1f}pt; color:{c['text']}; margin-top:20px; margin-bottom:8px; }}
        a {{ color:{c['accent']}; text-decoration:none; }}
        code, pre {{ font-family:Consolas, "DejaVu Sans Mono", monospace; font-size:{pt*.95:.1f}pt; color:{c['accent']}; }}
        pre {{ margin:0px; }}
        table {{ border-collapse:collapse; margin-top:4px; margin-bottom:18px; }}
        th {{ background-color:{c['surface_alt']}; padding:7px 9px; border:1px solid {c['border']}; }}
        td {{ padding:6px 9px; border:1px solid {c['border']}; }}
        table.codigo td, table.nota td {{ background-color:{c['surface_alt']}; padding:11px 13px; }}
        p.imagen {{ margin-top:6px; margin-bottom:4px; line-height:100%; }}
        p.pie {{ color:{c['muted']}; font-size:{pt*.88:.1f}pt; margin-bottom:18px; }}
    """

"""Libros .xlsx sencillos con la biblioteca estándar: encabezados, números, porcentajes y anchos."""
import math
import os
import re
import tempfile
from pathlib import Path
from xml.sax.saxutils import escape
from zipfile import ZIP_DEFLATED, ZipFile

MAIN = "http://schemas.openxmlformats.org/spreadsheetml/2006/main"
REL = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"
PACK = "http://schemas.openxmlformats.org/package/2006"
HEAD = '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n'
FILAS = 1_048_576


class Porcentaje(float):
    """Fracción que Excel muestra como porcentaje."""


class Titulo(str):
    """Texto que se muestra como encabezado aunque no sea la primera fila."""


def columna(i):
    texto = ""
    i += 1
    while i:
        i, resto = divmod(i-1, 26)
        texto = chr(65+resto)+texto
    return texto


def _celda(ref, valor, encabezado):
    if valor is None or valor == "":
        return ""
    if isinstance(valor, bool):
        valor = "Sí" if valor else "No"
    if isinstance(valor, (int, float)) and math.isfinite(valor):
        estilo = 2 if isinstance(valor, Porcentaje) else 3 if isinstance(valor, float) else 0
        return f'<c r="{ref}" s="{estilo}"><v>{float(valor)!r}</v></c>' if isinstance(valor, float) else f'<c r="{ref}"><v>{valor}</v></c>'
    # XML no admite caracteres de control; el texto en línea nunca se evalúa como fórmula.
    texto = escape(re.sub(r"[\x00-\x08\x0b\x0c\x0e-\x1f\ufffe\uffff]", "", str(valor))[:32767])
    estilo = 1 if encabezado or isinstance(valor, Titulo) else 0
    return f'<c r="{ref}" t="inlineStr" s="{estilo}"><is><t xml:space="preserve">{texto}</t></is></c>'


def _hoja(filas, activa):
    anchos, cuerpo = [], []
    for i, fila in enumerate(filas[:FILAS], 1):
        celdas = "".join(_celda(f"{columna(j)}{i}", v, i == 1) for j, v in enumerate(fila))
        cuerpo.append(f'<row r="{i}">{celdas}</row>')
        for j, v in enumerate(fila):
            largo = 10 if isinstance(v, float) else len(str(v or ""))
            if j == len(anchos):
                anchos.append(9)
            anchos[j] = max(anchos[j], min(55, largo+3))
    columnas = "".join(f'<col min="{j}" max="{j}" width="{a}" customWidth="1"/>' for j, a in enumerate(anchos, 1))
    return (f'{HEAD}<worksheet xmlns="{MAIN}"><sheetViews><sheetView workbookViewId="0"{" tabSelected=" + chr(34) + "1" + chr(34) if activa else ""}>'
            '<pane ySplit="1" topLeftCell="A2" activePane="bottomLeft" state="frozen"/></sheetView></sheetViews>'
            f'{"<cols>"+columnas+"</cols>" if columnas else ""}<sheetData>{"".join(cuerpo)}</sheetData></worksheet>')


def nombres_validos(nombres):
    """Excel admite 31 caracteres, sin algunos signos y sin repetir."""
    usados, salida = set(), []
    for nombre in nombres:
        base = re.sub(r"[\[\]:*?/\\]", " ", nombre).strip("' ")[:31] or "Hoja"
        final, n = base, 2
        while final.casefold() in usados:
            sufijo = f" {n}"
            final, n = base[:31-len(sufijo)]+sufijo, n+1
        usados.add(final.casefold())
        salida.append(final)
    return salida


def guardar(ruta, hojas):
    """Escribe [(nombre, filas), ...]. Reemplaza el archivo solo si todo salió bien."""
    ruta = Path(ruta)
    nombres = nombres_validos([n for n, _ in hojas])
    tipos = "".join(f'<Override PartName="/xl/worksheets/sheet{i}.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml"/>'
                    for i in range(1, len(hojas)+1))
    partes = {
        "[Content_Types].xml": f'{HEAD}<Types xmlns="{PACK}/content-types"><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
            '<Default Extension="xml" ContentType="application/xml"/><Override PartName="/xl/workbook.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet.main+xml"/>'
            f'<Override PartName="/xl/styles.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.styles+xml"/>{tipos}</Types>',
        "_rels/.rels": f'{HEAD}<Relationships xmlns="{PACK}/relationships"><Relationship Id="rId1" Type="{REL}/officeDocument" Target="xl/workbook.xml"/></Relationships>',
        "xl/workbook.xml": f'{HEAD}<workbook xmlns="{MAIN}" xmlns:r="{REL}"><sheets>' + "".join(
            f'<sheet name="{escape(n, {chr(34): "&quot;"})}" sheetId="{i}" r:id="rId{i}"/>' for i, n in enumerate(nombres, 1)) + '</sheets></workbook>',
        "xl/_rels/workbook.xml.rels": f'{HEAD}<Relationships xmlns="{PACK}/relationships">' + "".join(
            f'<Relationship Id="rId{i}" Type="{REL}/worksheet" Target="worksheets/sheet{i}.xml"/>' for i in range(1, len(hojas)+1)) +
            f'<Relationship Id="rId{len(hojas)+1}" Type="{REL}/styles" Target="styles.xml"/></Relationships>',
        "xl/styles.xml": f'{HEAD}<styleSheet xmlns="{MAIN}"><fonts count="2"><font><sz val="11"/><name val="Calibri"/></font>'
            '<font><b/><color rgb="FFFFFFFF"/><sz val="11"/><name val="Calibri"/></font></fonts>'
            '<fills count="3"><fill><patternFill patternType="none"/></fill><fill><patternFill patternType="gray125"/></fill>'
            '<fill><patternFill patternType="solid"><fgColor rgb="FF1F4E79"/><bgColor indexed="64"/></patternFill></fill></fills>'
            '<borders count="1"><border><left/><right/><top/><bottom/><diagonal/></border></borders>'
            '<cellStyleXfs count="1"><xf numFmtId="0" fontId="0" fillId="0" borderId="0"/></cellStyleXfs>'
            '<cellXfs count="4"><xf numFmtId="0" fontId="0" fillId="0" borderId="0" xfId="0"/>'
            '<xf numFmtId="0" fontId="1" fillId="2" borderId="0" xfId="0" applyFont="1" applyFill="1"/>'
            '<xf numFmtId="10" fontId="0" fillId="0" borderId="0" xfId="0" applyNumberFormat="1"/>'
            '<xf numFmtId="4" fontId="0" fillId="0" borderId="0" xfId="0" applyNumberFormat="1"/></cellXfs>'
            '<cellStyles count="1"><cellStyle name="Normal" xfId="0" builtinId="0"/></cellStyles></styleSheet>',
    }
    for i, (_, filas) in enumerate(hojas, 1):
        partes[f"xl/worksheets/sheet{i}.xml"] = _hoja(list(filas), i == 1)
    temporal = None
    try:
        with tempfile.NamedTemporaryFile(dir=ruta.parent, prefix=f".{ruta.stem}_", suffix=".tmp", delete=False) as archivo:
            temporal = Path(archivo.name)
            with ZipFile(archivo, "w", ZIP_DEFLATED) as zipf:
                for nombre, texto in partes.items():
                    zipf.writestr(nombre, texto)
        os.replace(temporal, ruta)
    finally:
        if temporal is not None and temporal.exists():
            temporal.unlink()

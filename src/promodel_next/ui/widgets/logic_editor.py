"""Editor de varias líneas para Operación y Lógica de arribo (Motor 15)."""
import re

from PySide6.QtCore import Qt
from PySide6.QtGui import QColor, QFontDatabase, QFontMetrics, QSyntaxHighlighter, QTextCharFormat
from PySide6.QtWidgets import (QDialog, QHBoxLayout, QLabel, QMenu, QPlainTextEdit, QPushButton, QVBoxLayout)

from ...models.simbolos import CONSULTAS, DISTRIBUCIONES, FUNCIONES
from .distribution_picker import is_dark
from .gallery import Selector

STRUCTURE = "IF THEN ELSE BEGIN END AND OR NOT MOD WHILE DO UNTIL RETURN"
COMMANDS = ("WAIT USE GET FREE FOR INC DEC ACCUM GROUP UNGROUP COMBINE SPLIT CREATE RENAME JOIN LOAD UNLOAD SEND ORDER AS TO "
            "PERMANENT INT REAL MOVE")
# Menú Más: título, plantilla y parte que se debe completar.
MORE = (
    ("Juntar y separar", (
        ("Agrupar en otra entidad", "GROUP 4 AS entidad", "entidad"), ("Deshacer el grupo", "UNGROUP", ""),
        ("Combinar para siempre", "COMBINE 2 AS entidad", "entidad"), ("Dividir en piezas", "SPLIT 3 AS entidad", "entidad"),
        ("Crear piezas adicionales", "CREATE 1 AS entidad", "entidad"), ("Cambiar de nombre", "RENAME AS entidad", "entidad"))),
    ("Pedir piezas", (
        ("Ensamblar con otra entidad", "JOIN 1 entidad", "entidad"), ("Cargar piezas", "LOAD 6", "6"), ("Descargar", "UNLOAD", ""),
        ("Enviar piezas que esperan", "SEND 1 entidad TO locación", "entidad"), ("Pedir piezas nuevas", "ORDER 1 entidad TO locación", "entidad"))),
    ("Esperar y repetir", (
        ("Esperar una condición", "WAIT UNTIL condición", "condición"), ("Repetir mientras", "WHILE condición DO BEGIN\n    \nEND", "condición"),
        ("Repetir hasta", "DO BEGIN\n    \nEND UNTIL condición", "condición"), ("Variable local", "INT Vueltas = 0", "Vueltas"),
        ("Avanzar por el transportador", "MOVE", ""))),
)
INDENT = "    "


def words(names):
    return rf"(?<!\w)(?:{'|'.join(map(re.escape, names))})(?!\w)" if names else r"(?!)"


class Colors(QSyntaxHighlighter):
    def __init__(self, document, project, dark):
        super().__init__(document)
        palette = (("#c4b5fd", "#7dd3fc", "#5eead4", "#fcd34d", "#fdba74") if dark
                   else ("#6d28d9", "#0369a1", "#0f766e", "#a16207", "#c2410c"))
        names = [*project.variables, *project.atributos, *project.arreglos, *project.macros]
        self.rules = []
        for pattern, color, bold in ((words(STRUCTURE.split()), palette[0], True),
                                     (words(COMMANDS.split()), palette[1], True),
                                     (words([*FUNCIONES, *CONSULTAS, *DISTRIBUCIONES, *project.subrutinas, *project.distribuciones]) + r"(?=\s*\()", palette[2], False),
                                     (words(names), palette[3], False),
                                     (words(list(project.recursos)), palette[4], False)):
            style = QTextCharFormat()
            style.setForeground(QColor(color))
            if bold:
                style.setFontWeight(600)
            self.rules.append((re.compile(pattern, re.I), style))

    def highlightBlock(self, text):
        for pattern, style in self.rules:
            for match in pattern.finditer(text):
                # Qt cuenta en UTF-16; el texto del lenguaje no usa caracteres fuera de ese plano.
                self.setFormat(match.start(), match.end() - match.start(), style)


class CodeEdit(QPlainTextEdit):
    """Conserva la sangría al pulsar Intro; Tab inserta cuatro espacios."""

    def keyPressEvent(self, event):
        if event.key() in (Qt.Key_Return, Qt.Key_Enter) and event.modifiers() == Qt.NoModifier:
            cursor = self.textCursor()
            line = cursor.block().text()[:cursor.positionInBlock()]
            indent = line[:len(line) - len(line.lstrip())]
            if re.search(r"(?:(?<!\w)BEGIN|\{)\s*$", line, re.I):
                indent += INDENT
            cursor.insertText("\n" + indent)
            self.setTextCursor(cursor)
            self.ensureCursorVisible()
            return
        if event.key() == Qt.Key_Tab and event.modifiers() == Qt.NoModifier:
            self.insertPlainText(INDENT)
            return
        super().keyPressEvent(event)


class LogicEditor(QDialog):
    def __init__(self, parent, project, text, arrival=False):
        super().__init__(parent)
        self.project, self.arrival = project, arrival
        self.setWindowTitle("Lógica del arribo" if arrival else "Operación")
        self.resize(860, 520)
        self.setMinimumSize(780, 380)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(18, 16, 18, 16)
        layout.setSpacing(10)
        hint = QLabel(self.hint())
        hint.setWordWrap(True)
        layout.addWidget(hint)
        self.header(layout)

        bar = QHBoxLayout()
        bar.setSpacing(6)
        templates = [("Condición", "IF condición THEN BEGIN\n    \nEND ELSE BEGIN\n    \nEND", "condición"),
                     ("Contar", "INC variable", "variable")]
        if not arrival:
            templates[:0] = [("Esperar", "WAIT 5 min", "5 min"), ("Usar recurso", "USE recurso FOR 5 min", "recurso"),
                             ("Tomar y liberar", "GET recurso\nWAIT 5 min\nFREE recurso", "recurso"),
                             ("Juntar", "ACCUM 4", "4")]
        self.templates = {}
        for title, code, focus in templates:
            button = QPushButton(title)
            button.setAutoDefault(False)
            button.setToolTip(code)
            button.setObjectName("templateButton")
            button.setStyleSheet("QPushButton#templateButton {padding:7px 11px;}")
            button.clicked.connect(lambda _=False, c=code, f=focus: self.insert_template(c, f))
            self.templates[title] = button
            bar.addWidget(button)
        self.more = QPushButton("Más")
        self.more.setAutoDefault(False)
        self.more.setObjectName("templateButton")
        self.more.setStyleSheet("QPushButton#templateButton {padding:7px 11px;}")
        menu = QMenu(self.more)
        for section, items in MORE:
            if arrival and section != "Esperar y repetir":
                continue
            sub = menu.addMenu(section) if not arrival else menu
            for title, code, focus in items:
                if arrival and code.startswith(("WAIT", "MOVE")):
                    continue
                action = sub.addAction(title)
                action.setToolTip(code)
                action.triggered.connect(lambda _=False, c=code, f=focus: self.insert_template(c, f))
        self.more.setMenu(menu)
        bar.addWidget(self.more)
        bar.addStretch()
        self.names = Selector()
        self.names.setMinimumWidth(170)
        self.names.addItems(["Insertar nombre", *project.variables, *project.atributos,
                             *(f"{n}[{', '.join('1' for _ in d['dimensiones'])}]" for n, d in project.arreglos.items()),
                             *(f"{n}({', '.join(p for p, _ in d['parametros'])})" for n, d in project.subrutinas.items()),
                             *project.macros, *(f"{n}()" for n in project.distribuciones),
                             *([] if arrival else (self.quoted(e["nombre"]) for e in project.entidades)),
                             *([] if arrival else project.recursos),
                             *(self.contents(l["nombre"]) for l in project.locaciones), "CLOCK()"])
        self.names.currentIndexChanged.connect(self.insert_name)
        bar.addWidget(self.names)
        layout.addLayout(bar)

        self.editor = CodeEdit()
        self.editor.setObjectName("logicCode")
        font = QFontDatabase.systemFont(QFontDatabase.FixedFont)
        if "Consolas" in QFontDatabase.families():  # en Windows, Qt propone Courier New
            font.setFamily("Consolas")
        font.setPointSizeF(max(10.5, self.font().pointSizeF() + 1))
        # La hoja de estilos general fija la fuente; se repite aquí para que gane.
        self.editor.setStyleSheet(f'QPlainTextEdit#logicCode {{font-family:"{font.family()}";font-size:{font.pointSizeF():g}pt;}}')
        self.editor.setTabStopDistance(QFontMetrics(font).horizontalAdvance(INDENT))
        self.editor.setLineWrapMode(QPlainTextEdit.NoWrap)
        self.colors = Colors(self.editor.document(), project, is_dark(self))
        layout.addWidget(self.editor, 1)

        self.status = QLabel()
        self.status.setObjectName("logicStatus")
        self.status.setTextFormat(Qt.PlainText)
        self.status.setWordWrap(True)
        self.status.setAlignment(Qt.AlignLeft | Qt.AlignTop)
        self.status.setMinimumHeight(2 * self.status.fontMetrics().lineSpacing() + 4)
        layout.addWidget(self.status)
        buttons = QHBoxLayout()
        buttons.addStretch()
        cancel = QPushButton("Cancelar")
        cancel.setAutoDefault(False)
        cancel.clicked.connect(self.reject)
        self.accept_button = QPushButton("Aplicar")
        self.accept_button.setAutoDefault(False)
        self.accept_button.setToolTip("Ctrl+Intro")
        self.accept_button.setShortcut("Ctrl+Return")
        self.accept_button.clicked.connect(self.accept)
        buttons.addWidget(cancel)
        buttons.addWidget(self.accept_button)
        layout.addLayout(buttons)
        self.editor.textChanged.connect(self.check)
        # Una instrucción por línea, salvo que la persona ya haya dado formato o use bloques.
        self.editor.setPlainText(text if "\n" in text or re.search(words(["IF", "WHILE", "DO"]), text, re.I)
                                 else re.sub(r"\s*;\s*", "\n", text).strip())
        self.check()
        self.editor.setFocus()

    def header(self, layout):
        """Una ficha derivada agrega aquí sus campos."""

    def hint(self):
        return ("Asignaciones que se ejecutan al llegar cada pieza, sin consumir tiempo." if self.arrival else
                "Instrucciones que ejecuta cada pieza en la locación, en orden.")

    @staticmethod
    def quoted(name):
        return name if re.fullmatch(r"[^\W\d]\w*", name) else f'"{name}"'

    @staticmethod
    def contents(name):
        return f"CONTENTS({name})" if re.fullmatch(r"[^\W\d]\w*", name) else f'CONTENTS("{name}")'

    def text(self):
        return "\n".join(line.rstrip() for line in self.editor.toPlainText().splitlines()).strip()

    def check(self):
        from ...motor.simulador import revisar_textos
        text = self.text()
        problem = revisar_textos(self.project, **{"logica" if self.arrival else "operacion": text})
        self.status.setText(f"Así no se podrá simular. {problem}" if problem else
                            "Sintaxis correcta." if text else "Sin instrucciones.")
        color = "#d97706" if problem else "#0d9488" if text else "#64748b"
        self.status.setStyleSheet(f"QLabel#logicStatus {{color:{color};}}")

    def insert_template(self, code, focus):
        cursor = self.editor.textCursor()
        cursor.beginEditBlock()
        line = cursor.block().text()
        if line.strip():
            cursor.movePosition(cursor.MoveOperation.EndOfBlock)
            indent = line[:len(line) - len(line.lstrip())]
            cursor.insertText("\n" + indent)
        else:
            indent = line
            cursor.movePosition(cursor.MoveOperation.EndOfBlock)
        start = cursor.position()
        cursor.insertText(code.replace("\n", "\n" + indent))
        cursor.endEditBlock()
        # Deja seleccionada la parte que se debe completar.
        at = start + code.index(focus)
        cursor.setPosition(at)
        cursor.setPosition(at + len(focus), cursor.MoveMode.KeepAnchor)
        self.editor.setTextCursor(cursor)
        self.editor.setFocus()

    def insert_name(self, index):
        if index > 0:
            self.editor.insertPlainText(self.names.itemText(index))
            self.names.setCurrentIndex(0)
            self.editor.setFocus()


def open_editor(parent, project, field, arrival):
    dialog = LogicEditor(parent, project, field.text(), arrival)
    if dialog.exec() == QDialog.Accepted:
        field.setText(dialog.text())
        field.setCursorPosition(0)
    dialog.deleteLater()

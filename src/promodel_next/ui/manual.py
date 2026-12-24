"""Ayuda › Manual: el mismo texto dentro de la app y en PDF."""
from pathlib import Path

from PySide6.QtCore import QMarginsF, QPointF, QRectF, QSignalBlocker, Qt, QUrl, Signal
from PySide6.QtGui import (QColor, QDesktopServices, QFont, QIcon, QImage, QKeySequence, QPageLayout, QPageSize, QPainter, QPdfWriter,
                           QPen, QPixmap, QPolygonF, QTextCursor, QTextDocument, QTextTable)
from PySide6.QtWidgets import (QDialog, QFileDialog, QHBoxLayout, QLabel, QLineEdit, QListWidget, QListWidgetItem,
                               QMessageBox, QPushButton, QTextBrowser, QVBoxLayout)

from .carpetas import en_carpeta
from .. import APP_NAME, APP_VERSION
from ..io import manual
from .theme import PALETTES

# Capítulo que abre F1 en cada sección del menú, en el mismo orden.
SECCIONES = ("inicio", "ventana", "lienzo", "locaciones", "locaciones", "arribos", "procesos", "recursos", "redes",
             "turnos", "variables", "simulacion", "resultados", "escenarios")
ANCHO = 700
LATERAL = 286


def imagen(ruta, oscuro):
    """Captura del manual. Cada una tiene una versión para el tema oscuro."""
    archivo = manual.CARPETA/ruta
    otra = archivo.with_name(f"{archivo.stem}-oscuro{archivo.suffix}")
    return QImage(str(otra if oscuro and otra.is_file() else archivo))


def arrow(side, color):
    """Flecha para pasar de página."""
    pixmap = QPixmap(40, 40)
    pixmap.fill(Qt.GlobalColor.transparent)
    painter = QPainter(pixmap)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)
    painter.setPen(QPen(QColor(color), 4, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap, Qt.PenJoinStyle.RoundJoin))
    tip, tail = (8, 32) if side == "left" else (32, 8)
    back = tip+(11 if side == "left" else -11)
    painter.drawLine(QPointF(tail, 20), QPointF(tip, 20))
    painter.drawPolyline(QPolygonF([QPointF(back, 9), QPointF(tip, 20), QPointF(back, 31)]))
    painter.end()
    return QIcon(pixmap)


class Pagina(QTextBrowser):
    oscuro = True

    def loadResource(self, tipo, url):
        if tipo != QTextDocument.ResourceType.ImageResource or not url.isRelative():
            return None  # El manual solo usa sus propias imágenes.
        dibujo = imagen(url.toString(), self.oscuro)
        escala = self.devicePixelRatioF()
        if not dibujo.isNull():
            dibujo = dibujo.scaledToWidth(round(ANCHO*escala), Qt.TransformationMode.SmoothTransformation)
            dibujo.setDevicePixelRatio(escala)
        return dibujo


class ManualWindow(QDialog):
    """Un capítulo por página, con índice, buscador y flechas."""
    example_requested = Signal(str)

    def __init__(self, parent=None, theme="dark"):
        super().__init__(parent)
        self.setWindowFlags(Qt.WindowType.Window | Qt.WindowType.WindowMinMaxButtonsHint | Qt.WindowType.WindowCloseButtonHint)
        self.setWindowTitle(f"Manual de {APP_NAME}")
        self.resize(1140, 780)
        self.setMinimumSize(760, 480)
        texto = manual.leer()
        self.capitulos = manual.capitulos(texto)
        # La primera página incluye la presentación del manual.
        presentacion = texto.partition("<!-- id: ")[0]
        self.paginas = [(presentacion if not i else "")+f"## {nombre}\n{cuerpo}"
                        for i, (_, nombre, cuerpo) in enumerate(self.capitulos)]
        self.planas = []
        for pagina in self.paginas:
            document = QTextDocument()
            # Sin imágenes, pero con el mismo número de caracteres.
            document.setHtml(manual.a_html(pagina, 1))
            self.planas.append(manual.sin_acentos(document.toPlainText()))
        self.actual, self.shown = -1, None
        layout = QHBoxLayout(self)
        layout.setContentsMargins(14, 14, 14, 14)
        layout.setSpacing(14)
        side = QVBoxLayout()
        side.setSpacing(10)
        self.search = QLineEdit()
        self.search.setPlaceholderText("Buscar en el manual")
        self.search.setClearButtonEnabled(True)
        self.search.setAccessibleName("Buscar en el manual")
        self.search.setToolTip("Enter busca la siguiente coincidencia y Shift+Enter, la anterior.")
        self.search.textChanged.connect(self.filter)
        self.search.setFixedWidth(LATERAL)
        side.addWidget(self.search)
        self.index = QListWidget()
        self.index.setObjectName("navigation")
        self.index.setFixedWidth(LATERAL)
        self.index.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.index.setAccessibleName("Capítulos")
        for clave, nombre, _ in self.capitulos:
            item = QListWidgetItem(nombre)
            item.setData(Qt.ItemDataRole.UserRole, clave)
            self.index.addItem(item)
        self.index.currentRowChanged.connect(self.choose)
        side.addWidget(self.index, 1)
        self.found = QLabel()
        self.found.setObjectName("tableSummary")
        self.found.setWordWrap(True)
        self.found.setFixedWidth(LATERAL)
        side.addWidget(self.found)
        self.save = QPushButton("Guardar en PDF…")
        self.save.setAutoDefault(False)
        self.save.clicked.connect(self.export)
        side.addWidget(self.save)
        layout.addLayout(side)
        reader = QVBoxLayout()
        reader.setSpacing(10)
        self.page = Pagina()
        self.page.setOpenLinks(False)
        self.page.anchorClicked.connect(self.follow)
        reader.addWidget(self.page, 1)
        turn = QHBoxLayout()
        self.previous, self.next = QPushButton(), QPushButton()
        self.count = QLabel()
        self.count.setObjectName("tableSummary")
        for button, step, key in ((self.previous, -1, "Alt+Left"), (self.next, 1, "Alt+Right")):
            button.setAutoDefault(False)
            button.setShortcut(QKeySequence(key))
            button.clicked.connect(lambda _=False, s=step: self.show_page(self.actual+s))
        self.next.setLayoutDirection(Qt.LayoutDirection.RightToLeft)  # La flecha va a la derecha del texto.
        turn.addWidget(self.previous)
        turn.addStretch()
        turn.addWidget(self.count)
        turn.addStretch()
        turn.addWidget(self.next)
        reader.addLayout(turn)
        layout.addLayout(reader, 1)
        self.set_theme(theme)
        self.show_page(0)

    def set_theme(self, theme):
        self.theme = theme
        self.page.oscuro = theme != "light"
        for button, icon in ((self.previous, "left"), (self.next, "right")):
            button.setIcon(arrow(icon, PALETTES.get(theme, PALETTES["dark"])["text"]))
        if self.actual >= 0:
            value = self.page.verticalScrollBar().value()
            self.render_page()
            self.page.verticalScrollBar().setValue(value)

    # ==================== PÁGINAS ====================

    def render_page(self):
        document = QTextDocument(self.page)
        document.setDocumentMargin(26)
        document.setDefaultStyleSheet(manual.estilo(PALETTES.get(self.theme, PALETTES["dark"])))
        document.setHtml(manual.a_html(self.paginas[self.actual], ANCHO))
        self.page.setDocument(document)
        if self.shown is not None:
            self.shown.deleteLater()
        self.shown = document

    def show_page(self, number):
        if not 0 <= number < len(self.paginas):
            return
        if number != self.actual:
            self.actual = number
            self.render_page()
        self.page.verticalScrollBar().setValue(0)
        with QSignalBlocker(self.index):
            self.index.setCurrentRow(number)
        self.index.scrollToItem(self.index.item(number))
        for button, other in ((self.previous, number-1), (self.next, number+1)):
            exists = 0 <= other < len(self.capitulos)
            button.setVisible(exists)
            if exists:
                name = self.capitulos[other][1]
                button.setText(f" {name} ")
                button.setAccessibleName(f"Página {'anterior' if other < number else 'siguiente'}: {name}")
                button.setToolTip(f"Página {'anterior (Alt+←)' if other < number else 'siguiente (Alt+→)'}")
        self.count.setText(f"Página {number+1} de {len(self.paginas)}")

    def choose(self, row):
        """Clic en el índice. Con una búsqueda activa va a la primera coincidencia de ese capítulo."""
        if row < 0:
            return
        self.show_page(row)
        wanted = self.wanted()
        if wanted:
            self.mark(row, self.planas[row].find(wanted))

    def open(self, clave="inicio"):
        """Muestra la ventana en un capítulo."""
        self.search.clear()
        self.show()
        self.raise_()
        self.activateWindow()
        self.show_page(next(i for i, c in enumerate(self.capitulos) if c[0] == clave))

    def follow(self, url):
        text = url.toString()
        if text.startswith("ejemplo:"):
            self.example_requested.emit(text.partition(":")[2])
        elif text.startswith("https://"):
            QDesktopServices.openUrl(url)

    # ==================== BÚSQUEDA ====================

    def wanted(self):
        return manual.sin_acentos(self.search.text().strip())

    def places(self):
        """Todas las coincidencias, como (página, posición)."""
        wanted, places = self.wanted(), []
        for number, plain in enumerate(self.planas):
            at = plain.find(wanted) if wanted else -1
            while at >= 0:
                places.append((number, at))
                at = plain.find(wanted, at+len(wanted))
        return places

    def filter(self, _):
        """Deja en el índice los capítulos que contienen el texto, sin distinguir acentos."""
        wanted, places = self.wanted(), self.places()
        pages = {number for number, _ in places}
        for row in range(self.index.count()):
            self.index.item(row).setHidden(bool(wanted) and row not in pages)
        cursor = self.page.textCursor()
        cursor.clearSelection()
        self.page.setTextCursor(cursor)
        if not wanted:
            self.found.clear()
        elif places:
            self.mark(*places[0])
        else:
            self.found.setText("Sin coincidencias. Prueba con otra palabra.")

    def find(self, back=False):
        places = self.places()
        if not places:
            return False
        cursor = self.page.textCursor()
        if back:
            here = self.actual, cursor.selectionStart()
            place = next((p for p in reversed(places) if p < here), places[-1])
        else:
            here = self.actual, cursor.selectionEnd()
            place = next((p for p in places if p >= here), places[0])
        self.mark(*place)
        return True

    def mark(self, number, place):
        if number != self.actual:
            self.show_page(number)
        cursor = self.page.textCursor()
        cursor.setPosition(place)
        cursor.setPosition(place+len(self.wanted()), QTextCursor.MoveMode.KeepAnchor)
        self.page.setTextCursor(cursor)
        self.page.ensureCursorVisible()
        places = self.places()
        self.found.setText(f"Coincidencia {places.index((number, place))+1} de {len(places)}. Enter busca la siguiente.")

    def keyPressEvent(self, event):
        if event.key() in (Qt.Key.Key_Return, Qt.Key.Key_Enter) and self.search.hasFocus():
            self.find(back=bool(event.modifiers() & Qt.KeyboardModifier.ShiftModifier))
            return
        if event.key() == Qt.Key.Key_F and event.modifiers() == Qt.KeyboardModifier.ControlModifier:
            self.search.setFocus()
            self.search.selectAll()
            return
        if event.key() == Qt.Key.Key_Escape and self.search.text():
            self.search.clear()
            return
        super().keyPressEvent(event)

    # ==================== PDF ====================

    def export(self):
        path, _ = QFileDialog.getSaveFileName(self, "Guardar manual", en_carpeta(f"Manual de {APP_NAME} {APP_VERSION}.pdf"), "PDF (*.pdf)")
        if not path:
            return
        path = Path(path)
        if path.suffix.lower() != ".pdf":
            path = path.with_name(path.name+".pdf")
        try:
            pages = write_pdf(path)
        except OSError as error:
            QMessageBox.warning(self, "No se pudo guardar el manual", str(error))
            return
        self.found.setText(f"Manual guardado: {pages} páginas.")


def write_pdf(path):
    """Escribe el manual en PDF, tamaño carta, con índice y número de página. Devuelve las páginas."""
    writer = QPdfWriter(str(path))
    writer.setResolution(300)
    writer.setPageLayout(QPageLayout(QPageSize(QPageSize.PageSizeId.Letter), QPageLayout.Orientation.Portrait,
                                     QMarginsF(0, 0, 0, 0), QPageLayout.Unit.Point))
    writer.setTitle(f"Manual de {APP_NAME} {APP_VERSION}")
    # La huella permite saber si un PDF guardado corresponde al texto actual.
    writer.setCreator(f"{APP_NAME} {APP_VERSION} {manual.huella()}")
    inch = writer.resolution()
    paper = QRectF(0, 0, writer.width(), writer.height())
    body = paper.adjusted(.85*inch, .8*inch, -.85*inch, -.9*inch)
    texto = manual.leer()
    capitulos = manual.capitulos(texto)
    nombres = {nombre for _, nombre, _ in capitulos}
    # El índice va después de la presentación y antes del primer capítulo.
    marca = f"<!-- id: {capitulos[0][0]} -->"
    inicio, resto = texto.split(marca, 1)
    pages, breaks = dict.fromkeys(nombres, 0), {capitulos[0][1]}
    colors = dict(PALETTES["light"], background="#FFFFFF")

    def compose():
        rows = "".join(f'<tr><td style="border:0;padding:3pt 0">{nombre}</td>'
                       f'<td align="right" style="border:0;padding:3pt 0">{pages[nombre]}</td></tr>' for _, nombre, _ in capitulos)
        document = QTextDocument()
        document.setDocumentMargin(0)
        document.setDefaultFont(QFont("Segoe UI", 10))
        document.documentLayout().setPaintDevice(writer)
        document.setDefaultStyleSheet(manual.estilo(colors, 10))
        width = round(body.width()/inch*96*.84)
        for source in {m for m in manual.re.findall(r"\]\((img/[^)]+)\)", texto)}:
            document.addResource(QTextDocument.ResourceType.ImageResource, QUrl(source), imagen(source, False))
        document.setHtml(manual.a_html(inicio)+f"<p>Versión {APP_VERSION}</p><h3>Contenido</h3>"
                         f'<table width="100%" cellspacing="0">{rows}</table>'
                         + manual.a_html(marca+resto, width, breaks))
        document.setPageSize(body.size())
        return document

    def headings(document):
        block, layout = document.begin(), document.documentLayout()
        while block.isValid():
            level = block.blockFormat().headingLevel()
            following = block.next()
            if level in (2, 3) and block.text().strip():
                # Lo que sigue al título: su primera línea debe quedar en la misma página.
                end = layout.blockBoundingRect(following)
                if following.isValid() and following.layout().lineCount():
                    end = following.layout().lineAt(0).naturalTextRect().translated(end.topLeft())
                yield level, block.text().replace("\ufffc", "").strip(), layout.blockBoundingRect(block), end
            block = following

    def torn(document):
        """Título de la primera tabla con una fila partida entre dos páginas."""
        layout, title = document.documentLayout(), None
        block = document.begin()
        while block.isValid():
            if block.blockFormat().headingLevel() in (2, 3):
                title = block.text().replace("\ufffc", "").strip()
            table = QTextCursor(block).currentTable()
            if isinstance(table, QTextTable) and title not in breaks and title != "Contenido":
                rect = layout.blockBoundingRect(block)
                if int(rect.top()//body.height()) != int((rect.bottom()-1)//body.height()):
                    return title
            block = block.next()
        return None

    for _ in range(40):
        document = compose()
        height = body.height()
        # Un título no se queda solo al final de la página: empieza la siguiente.
        late = next((name for level, name, rect, after in headings(document) if name not in breaks and name != "Contenido"
                     and (rect.top() % height > height*(.80 if level == 2 else .86)
                          or int(rect.top()//height) != int((after.bottom()-1)//height))), None)
        late = late or torn(document)
        if late:
            breaks.add(late)
            continue
        real = {name: int(rect.top()//height)+1 for level, name, rect, _ in headings(document) if level == 2}
        if real == pages:
            break
        pages = real
    total = document.pageCount()
    painter = QPainter()
    if not painter.begin(writer):
        raise OSError(f"No se pudo escribir en {path}. Revisa la carpeta y que el archivo no esté abierto.")
    try:
        for number in range(total):
            if number:
                writer.newPage()
            painter.save()
            painter.translate(body.left(), body.top()-number*body.height())
            # Sin los últimos píxeles, donde asomaba el borde de una imagen de la página siguiente.
            document.drawContents(painter, QRectF(0, number*body.height(), body.width(), body.height()-4))
            painter.restore()
            painter.setFont(QFont("Segoe UI", 8))
            painter.setPen(QColor(colors["muted"]))
            foot = QRectF(body.left(), body.bottom()+.28*inch, body.width(), .25*inch)
            painter.drawText(foot, Qt.AlignmentFlag.AlignLeft, f"{APP_NAME} {APP_VERSION}")
            painter.drawText(foot, Qt.AlignmentFlag.AlignRight, f"{number+1} de {total}")
    finally:
        painter.end()
    return total

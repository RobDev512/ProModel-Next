import hashlib
import os
import re
import subprocess
import sys
from math import ceil, hypot, isfinite
from pathlib import Path

from PySide6.QtCore import QTimer, QRectF, Qt, QSettings, QSize
from PySide6.QtGui import QAction, QKeySequence

from PySide6.QtWidgets import (
    QApplication,
    QLineEdit,
    QMainWindow,
    QWidget,
    QLabel,
    QPushButton,
    QListWidget,
    QStackedWidget,
    QHBoxLayout,
    QVBoxLayout,
    QToolBar,
    QStyle,
    QFileDialog,
    QMessageBox,
)

from . import carpetas
from .carpetas import en_carpeta
from .. import APP_NAME, APP_VERSION, APP_STATUS
from ..models.project import Project
from ..io.project_file import save_project, load_project
from ..io.exportar_mod import exportar
from ..io.importers.promodel import importar_promodel
from ..io.manual import ejemplo

from .theme import get_theme
from .icons import make_icon
from .updates import Lookup, UpdateNotice
from .widgets.sidebar import Sidebar

from .widgets.window_chrome import (
    FramelessMainWindow,
    WindowHeader,
)
from .. import avisos
from ..io import versiones
from ..io.versiones import REPOSITORIO
from ..io.recuperacion import Copia, abrir, descartar, pendientes
from .pages.project_pages import OverviewPage, TablePage, titulo
from .pages.workspace_page import WorkspacePage


def window_minimum(pixels, available, millimeters):
    """Estimate a 14.5-inch diagonal using Qt logical pixels and monitor dimensions."""
    diagonal = hypot(millimeters.width(), millimeters.height()) / 25.4
    if not (isfinite(diagonal) and 5 <= diagonal <= 150 and min(millimeters.width(), millimeters.height()) > 0):
        diagonal = hypot(pixels.width(), pixels.height()) / 96
    factor = 14.5 / diagonal
    width = ceil(pixels.width() * factor)
    height = ceil(pixels.height() * factor)
    # Allow room to move the title bar on small displays.
    limit = min(1, max(1, available.width()-48) / width,
                max(1, available.height()-48) / height)
    # Robert fijó 800 de alto; solo baja si la pantalla no tiene ese espacio.
    lowest = 800 if available.height() >= 800 else 640
    return QSize(min(available.width(), max(950, int(width * limit))),
                 min(available.height(), max(lowest, int(height * limit))))


def file_digest(path):
    """Huella del archivo, o None si no se puede leer."""
    try:
        return hashlib.sha256(Path(path).read_bytes()).hexdigest()
    except OSError:
        return None


class MainWindow(FramelessMainWindow):

    def __init__(self):
        super().__init__()

        self.project = None
        self.project_path = None
        self.disk_digest = None
        self.dirty = False

        self.settings = QSettings(
            "ProModelNext",
            "ProModelNext",
        )

        carpetas.ultima = self.settings.value("folder", None)
        self.theme_mode = self.settings.value(
            "theme",
            "dark",
            type=str,
        )

        self.recent_projects = self.settings.value(
            "recent_projects",
            [],
            type=list,
        )

        self._sizing_screen = None
        self._screen_hooked = False
        self.recovery = Copia()
        self.autosave_timer = QTimer(self)
        self.autosave_timer.setInterval(60_000)
        self.autosave_timer.timeout.connect(self.autosave)
        self.resize(1280, 800)
        self.create_actions()
        self.window_header = WindowHeader(self)
        self.setMenuWidget(self.window_header)

        self.app_menu_bar = self.window_header.menu_bar

        self.create_menus()
        self.create_toolbar()
        self.create_workspace()

        self.status_label = QLabel("Sin proyecto abierto")
        self.statusBar().addPermanentWidget(self.status_label)

        self.apply_theme()
        self.update_recent_menu()
        self.refresh_project()

    # ==================================================
    # ACCIONES
    # ==================================================

    def make_action(self, text, icon, callback, shortcut=None):

        action = QAction(
            self.style().standardIcon(icon),
            text,
            self,
        )

        action.triggered.connect(callback)

        if shortcut:
            action.setShortcut(shortcut)

        return action

    def create_actions(self):

        icons = QStyle.StandardPixmap

        self.new_action = self.make_action(
            "Nuevo modelo",
            icons.SP_FileIcon,
            self.new_project,
            QKeySequence.StandardKey.New,
        )

        self.open_action = self.make_action(
            "Abrir modelo",
            icons.SP_DialogOpenButton,
            self.open_project,
            QKeySequence.StandardKey.Open,
        )

        self.import_action = self.make_action(
            "Importar ProModel",
            icons.SP_ArrowDown,
            self.import_project,
            "Ctrl+I",
        )

        self.save_action = self.make_action(
            "Guardar",
            icons.SP_DialogSaveButton,
            self.save_current_project,
            QKeySequence.StandardKey.Save,
        )

        self.save_as_action = self.make_action(
            "Guardar como",
            icons.SP_DialogSaveButton,
            self.save_project_as,
            "Ctrl+Shift+S",
        )

        self.close_action = self.make_action(
            "Cerrar modelo",
            icons.SP_DialogCloseButton,
            self.close_project,
            "Ctrl+W",
        )

        self.run_action = self.make_action(
            "Ejecutar simulación",
            icons.SP_MediaPlay,
            self.run_simulation,
            "F5",
        )

        self.new_action.setIcon(make_icon("new"))
        self.open_action.setIcon(make_icon("open"))
        self.import_action.setIcon(make_icon("import"))
        self.save_action.setIcon(make_icon("save"))
        self.save_as_action.setIcon(make_icon("save_as"))
        self.close_action.setIcon(make_icon("close"))
        self.run_action.setIcon(make_icon("play"))

        self.run_action.setEnabled(False)

    # ==================================================
    # MENÚS
    # ==================================================

    def create_menus(self):

        archivo = self.app_menu_bar.addMenu("Archivo")

        archivo.addAction(self.new_action)
        archivo.addAction(self.open_action)
        archivo.addAction(self.import_action)
        self.review_action = QAction("Revisar importación…", self)
        self.review_action.setToolTip("Convierte lo importado de ProModel y permite simularlo.")
        self.review_action.setVisible(False)
        self.review_action.triggered.connect(self.review_import)
        archivo.addAction(self.review_action)
        self.export_action = QAction("Exportar a ProModel…", self)
        self.export_action.setShortcut(QKeySequence("Ctrl+E"))
        self.export_action.setToolTip("Escribe el modelo como archivo .mod de ProModel 2016. Allá se abre y se simula, pero no se puede editar.")
        self.export_action.triggered.connect(self.export_project)
        archivo.addAction(self.export_action)

        self.recent_menu = archivo.addMenu("Proyectos recientes")

        archivo.addSeparator()
        self.new_window_action = QAction("Nueva ventana", self)
        self.new_window_action.setShortcut(QKeySequence("Ctrl+Shift+N"))
        self.new_window_action.triggered.connect(lambda: self.open_window())
        self.other_window_action = QAction("Abrir en otra ventana…", self)
        self.other_window_action.setShortcut(QKeySequence("Ctrl+Shift+O"))
        self.other_window_action.triggered.connect(self.open_in_other_window)
        archivo.addActions([self.new_window_action, self.other_window_action])

        archivo.addSeparator()

        archivo.addAction(self.save_action)
        archivo.addAction(self.save_as_action)
        archivo.addAction(self.close_action)

        archivo.addSeparator()
        self.autosave_action = QAction("Guardado automático", self)
        self.autosave_action.setCheckable(True)
        self.autosave_action.setChecked(self.settings.value("autosave", True, type=bool))
        self.autosave_action.setToolTip("Cada minuto guarda una copia aparte, para recuperarla si la app se cierra de golpe. Tu archivo no cambia hasta que guardas.")
        self.autosave_action.toggled.connect(self.set_autosave)
        archivo.addAction(self.autosave_action)
        archivo.setToolTipsVisible(True)

        archivo.addSeparator()

        salir = QAction("Salir", self)
        salir.triggered.connect(self.close)
        archivo.addAction(salir)

        construir = self.app_menu_bar.addMenu("Construir")

        workspace_action = QAction(
            "Lienzo gráfico",
            self,
        )

        workspace_action.triggered.connect(
            lambda: self.navigation.setCurrentRow(2)
        )

        construir.addAction(workspace_action)
        # Entradas de menú que solo tienen sentido con un modelo abierto.
        self.model_actions = [workspace_action]
        construir.addSeparator()

        modules = [
            ("Información del modelo", 1),
            ("Entidades", 2),
            ("Locaciones", 3),
            ("Arribos", 4),
            ("Procesos", 5),
            ("Recursos", 6),
            ("Redes de caminos", 7),
            ("Turnos y fallas", 8),
            ("Variables y lógica", 9),
        ]

        for text, index in modules:

            action = QAction(text, self)

            action.triggered.connect(
                lambda checked=False, i=index:
                    self.navigation.setCurrentRow(i + 1 if i >= 2 else i)
            )

            construir.addAction(action)
            self.model_actions.append(action)

        simulacion = self.app_menu_bar.addMenu("Simulación")

        self.run_action.setShortcuts([QKeySequence("F5"), QKeySequence("F10")])
        simulacion.addAction(self.run_action)
        self.save_run = QAction("Guardar y ejecutar", self)
        self.save_run.triggered.connect(self.save_and_run)
        simulacion.addAction(self.save_run)

        options = QAction("Configuración", self)

        options.triggered.connect(
            lambda: self.navigation.setCurrentRow(self.stack.indexOf(self.simulation))
        )

        simulacion.addAction(options)
        self.model_actions.append(options)
        scenarios = QAction("Escenarios", self)
        scenarios.triggered.connect(lambda: self.navigation.setCurrentRow(self.stack.indexOf(self.scenarios)))
        simulacion.addAction(scenarios)
        self.model_actions.append(scenarios)

        ver = self.app_menu_bar.addMenu("Ver")

        self.theme_action = QAction("Cambiar tema", self)
        self.theme_action.triggered.connect(self.toggle_theme)

        ver.addAction(self.theme_action)
        self.sidebar_action = QAction("Contraer o expandir la barra lateral", self)
        self.sidebar_action.setShortcut(QKeySequence("Ctrl+B"))
        self.sidebar_action.triggered.connect(lambda: self.sidebar.set_collapsed(not self.sidebar.collapsed))
        ver.addAction(self.sidebar_action)
        self.monitor_action = QAction("Mover a la siguiente pantalla", self)
        self.monitor_action.setShortcut(QKeySequence("Ctrl+Shift+M"))
        self.monitor_action.triggered.connect(self.next_screen)
        ver.addAction(self.monitor_action)
        ver.aboutToShow.connect(self.update_monitor_action)
        QApplication.instance().screenAdded.connect(self.update_monitor_action)
        QApplication.instance().screenRemoved.connect(self.update_monitor_action)
        self.update_monitor_action()

        ayuda = self.app_menu_bar.addMenu("Ayuda")

        self.manual_window = None
        self.manual_action = QAction("Manual", self)
        self.manual_action.setShortcut(QKeySequence("F1"))
        self.manual_action.triggered.connect(self.show_manual)
        ayuda.addAction(self.manual_action)
        ayuda.addSeparator()
        updates = QAction("Buscar actualizaciones…", self)
        updates.triggered.connect(self.check_updates)
        ayuda.addAction(updates)
        self.notice_action = QAction("Avisar de versiones nuevas al abrir", self)
        self.notice_action.setCheckable(True)
        self.notice_action.setChecked(self.settings.value("update_notice", True, type=bool))
        self.notice_action.setToolTip("Al abrir, pregunta a GitHub si hay una versión nueva. No envía datos de tus modelos.")
        self.notice_action.toggled.connect(lambda on: self.settings.setValue("update_notice", on))
        self.task_action = QAction("Avisar también con la app cerrada", self)
        self.task_action.setCheckable(True)
        self.task_action.setChecked(self.settings.value("update_task", False, type=bool))
        self.task_action.setToolTip("Una vez al día, Windows revisa si hay una versión nueva y te muestra una notificación.")
        self.task_action.setVisible(avisos.disponible())
        self.task_action.triggered.connect(self.set_update_task)
        ayuda.addActions([self.notice_action, self.task_action])
        ayuda.setToolTipsVisible(True)
        ayuda.addSeparator()
        about = QAction("Acerca de ProModel Next", self)
        about.triggered.connect(self.show_about)

        ayuda.addAction(about)

    # ==================================================
    # BARRA DE HERRAMIENTAS
    # ==================================================

    def update_monitor_action(self):
        self.monitor_action.setEnabled(len(QApplication.screens()) > 1)

    def showEvent(self, event):
        super().showEvent(event)
        handle = self.windowHandle()
        if handle and not self._screen_hooked:
            handle.screenChanged.connect(self.sync_monitor)
            self._screen_hooked = True
            if self.autosave_action.isChecked():
                self.autosave_timer.start()
        self.sync_monitor(self.screen())

    def sync_monitor(self, screen):
        if not screen:
            return
        if self._sizing_screen is not screen:
            if self._sizing_screen is not None:
                try:
                    self._sizing_screen.availableGeometryChanged.disconnect(self.refresh_minimum)
                    self._sizing_screen.physicalSizeChanged.disconnect(self.refresh_minimum)
                except RuntimeError:
                    pass
            self._sizing_screen = screen
            screen.availableGeometryChanged.connect(self.refresh_minimum)
            screen.physicalSizeChanged.connect(self.refresh_minimum)
        self.refresh_minimum()

    def refresh_minimum(self):
        screen = self._sizing_screen
        area = screen.availableGeometry()
        minimum = window_minimum(screen.size(), area.size(), screen.physicalSize())
        self.setMinimumSize(minimum)
        if not self.isMaximized() and not self.isMinimized():
            self.resize(self.size().boundedTo(area.size()).expandedTo(minimum))

    def next_screen(self):
        screens = QApplication.screens()
        if len(screens) < 2:
            return
        target = screens[(screens.index(self.screen()) + 1) % len(screens)]
        maximized = self.isMaximized()
        if maximized:
            self.showNormal()
        self.setMinimumSize(0, 0)
        area = target.availableGeometry()
        rect = self.geometry()
        rect.setSize(rect.size().boundedTo(area.size()))
        rect.moveCenter(area.center())
        self.setGeometry(rect)
        if self.screen() is not target:
            self.windowHandle().setScreen(target)
        self.sync_monitor(target)
        if maximized:
            self.showMaximized()

    def create_toolbar(self):

        toolbar = QToolBar("Herramientas principales", self)

        toolbar.setMovable(False)
        toolbar.setIconSize(QSize(22, 22))

        toolbar.setObjectName("mainTools")
        toolbar.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonIconOnly)

        toolbar.addAction(self.new_action)
        toolbar.addAction(self.open_action)
        toolbar.addAction(self.import_action)

        toolbar.addSeparator()

        toolbar.addAction(self.save_action)
        toolbar.addAction(self.save_as_action)

        toolbar.addSeparator()

        toolbar.addAction(self.run_action)

        for action in toolbar.actions():
            button = toolbar.widgetForAction(action)
            if not action.isSeparator():
                # Sin texto, el nombre y el atajo quedan en la ayuda emergente.
                keys = action.shortcut().toString(QKeySequence.SequenceFormat.NativeText)
                action.setToolTip(f"{action.text()} ({keys})" if keys else action.text())
                button.setAccessibleName(action.text())
        self.toolbar = toolbar
        self.addToolBar(toolbar)

    # ==================================================
    # ESPACIO DE TRABAJO
    # ==================================================

    def create_workspace(self):

        container = QWidget()
        container.setObjectName("workspace")
        layout = QHBoxLayout(container)

        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)

        self.sidebar = Sidebar()
        self.sidebar.toggled.connect(self.remember_sidebar)
        self.navigation = self.sidebar.navigation

        self.navigation.addItems([
            "Inicio",
            "Modelo",
            "Entidades",
            "Locaciones",
            "Arribos",
            "Procesos",
            "Recursos",
            "Redes de caminos",
            "Turnos y fallas",
            "Variables y lógica",
            "Simulación",
            "Resultados",
            "Escenarios",
        ])

        navigation_icons = [
            "home",
            "model",
            "entities",
            "locations",
            "arrivals",
            "processes",
            "resources",
            "paths",
            "shifts",
            "variables",
            "play",
            "results",
            "scenarios",
        ]

        for index, name in enumerate(navigation_icons):
            self.navigation.item(index).setIcon(
                make_icon(name)
            )

        self.stack = QStackedWidget()

        self.stack.addWidget(self.create_home_page())

        self.overview = OverviewPage()
        self.overview.changed.connect(self.edit_metadata)

        self.stack.addWidget(self.overview)

        self.table_pages = {}

        for key in (
            "entidades",
            "locaciones",
            "arribos",
            "procesos",
        ):

            page = TablePage(key)

            self.table_pages[key] = page
            self.stack.addWidget(page)

        from .pages.resources import Resources
        self.resources = Resources()
        self.resources.changed.connect(self.on_catalog_changed)
        self.stack.addWidget(self.resources)
        from .pages.networks import NetworksPage
        self.networks = NetworksPage(titulo("Redes de caminos"), self.location_spots)
        self.networks.changed.connect(self.on_catalog_changed)
        self.stack.addWidget(self.networks)
        from .pages.shifts import ShiftsPage
        self.shifts = ShiftsPage(titulo("Turnos y fallas"))
        self.shifts.changed.connect(self.on_catalog_changed)
        self.stack.addWidget(self.shifts)
        from .pages.symbols import SymbolsPage
        self.symbols = SymbolsPage(titulo("Variables y lógica"))
        self.symbols.changed.connect(self.on_catalog_changed)
        self.stack.addWidget(self.symbols)

        from .pages.simulation import SimulationPage, ResultsPage
        self.simulation = SimulationPage()
        self.results = ResultsPage()
        self.simulation.start.clicked.connect(self.run_simulation)
        self.simulation.review.clicked.connect(self.review_import)
        self.simulation.clock_changed.connect(self.change_clock)
        self.overview.review.clicked.connect(self.review_import)
        self.stack.addWidget(self.simulation)
        self.stack.addWidget(self.results)
        from .pages.scenarios import ScenariosPage
        self.scenarios = ScenariosPage(titulo("Escenarios"))
        self.scenarios.changed.connect(self.on_scenarios_changed)
        self.scenarios.run_requested.connect(self.run_scenarios)
        self.stack.addWidget(self.scenarios)
        self.workspace_page = WorkspacePage()

        for key in ("locaciones", "entidades"):
            self.table_pages[key].record_changed.connect(self.on_cell_changed)
        for key in ("arribos", "procesos"):
            self.table_pages[key].cell_changed.connect(self.flow_cell_changed)
            self.table_pages[key].record_changed.connect(self.on_catalog_changed)
        for shortcut in self.workspace_page.history_keys:
            shortcut.setParent(self)
            shortcut.setContext(Qt.WindowShortcut)
        self.workspace_page.catalog_changed.connect(self.on_catalog_changed)
        self.workspace_page.positions_changed.connect(
            self.mark_layout_dirty
        )

        self.stack.insertWidget(
            2,
            self.workspace_page,
        )

        self.navigation.insertItem(
            2,
            "Lienzo gráfico",
        )

        self.navigation.item(2).setIcon(
            make_icon("processes")
        )

        self.navigation.currentRowChanged.connect(
            self.stack.setCurrentIndex
        )

        self.navigation.setCurrentRow(0)

        self.sidebar.set_collapsed(self.settings.value("sidebar_collapsed", False, type=bool))
        self.notice = UpdateNotice()
        self.notice.opened.connect(self.check_updates)
        self.notice.skipped.connect(lambda version: self.settings.setValue("update_skip", version))
        content = QVBoxLayout()
        content.setSpacing(0)
        content.addWidget(self.notice)
        content.addWidget(self.stack, 1)
        layout.addWidget(self.sidebar)
        layout.addLayout(content, 1)

        self.setCentralWidget(container)

    def create_home_page(self):
        from .pages.home import HomePage
        self.home = HomePage(titulo(""), self.new_action, self.open_action, self.import_action,
                             self.run_action, self.close_action)
        self.home.open_recent.connect(self.open_native_path)
        self.home.forget_recent.connect(self.forget_recent_project)
        self.home.clear_recents.connect(self.clear_recent_projects)
        self.home.go_to.connect(lambda row: self.navigation.setCurrentRow(row))
        return self.home

    def refresh_home(self):
        """Inicio cambia con el modelo y las demás secciones requieren uno abierto."""
        self.home.load(self.project, self.project_path, self.dirty, self.recent_projects)
        for action in self.model_actions:
            action.setEnabled(self.project is not None)
        for row in range(1, self.navigation.count()):
            item = self.navigation.item(row)
            enabled = Qt.ItemFlag.ItemIsEnabled | Qt.ItemFlag.ItemIsSelectable
            flags = item.flags() | enabled if self.project is not None else item.flags() & ~enabled
            if flags != item.flags():
                item.setFlags(flags)
        self.sidebar.refresh_tips()

    def location_spots(self):
        """Rectángulo de cada locación en el lienzo gráfico."""
        page = self.workspace_page
        return {row["id"]: QRectF(node.pos().x(), node.pos().y(), node.body.width(), node.body.height())
                for i, row in enumerate(self.project.locaciones if self.project else ())
                if (node := page.nodes.get(("location", i))) is not None}

    def create_placeholder(self, text):

        page = QWidget()
        layout = QVBoxLayout(page)

        layout.setContentsMargins(24, 24, 24, 24)

        layout.addWidget(titulo(text))

        message = QLabel(
            "Este módulo se implementará en una próxima "
            "versión de ProModel Next."
        )

        message.setWordWrap(True)

        layout.addWidget(message)
        layout.addStretch()

        return page

    # ==================================================
    # ADMINISTRACIÓN DE PROYECTOS
    # ==================================================

    def set_project(self, project, path=None, dirty=False):

        self.results.clear()
        self.simulation.reset(project)
        self.project = project

        self.project_path = (
            Path(path) if path is not None else None
        )
        self.disk_digest = file_digest(path) if path is not None else None

        self.dirty = dirty
        self.drop_recovery()

        self.refresh_project()

        self.navigation.setCurrentRow(
            1 if project is not None else 0
        )

    def new_project(self):

        if not self.confirm_unsaved():
            return

        self.set_project(
            Project(),
            dirty=True,
        )

        self.statusBar().showMessage(
            "Nuevo modelo creado",
            4000,
        )

    def open_project(self):

        path, _ = QFileDialog.getOpenFileName(
            self,
            "Abrir proyecto",
            en_carpeta(),
            "ProModel Next (*.pmnext)",
        )

        if path:
            self.open_native_path(path)

    def open_window(self, path=None):
        """Abre otra ventana en un proceso propio: una corrida o un fallo no afecta a las demás."""
        environment = None
        if getattr(sys, "frozen", False):
            command, folder = [sys.executable, "--otra-ventana"], Path(sys.executable).parent
            # Pide al ejecutable que arranque como una instancia nueva, no como parte de esta.
            environment = {**os.environ, "PYINSTALLER_RESET_ENVIRONMENT": "1"}
        else:
            package = __package__.rpartition(".")[0]
            command = [sys.executable, "-m", package, "--otra-ventana"]
            folder = Path(__file__).resolve().parents[package.count(".") + 2]
        if path:
            command.append(str(path))
        try:
            subprocess.Popen(command, cwd=folder, env=environment,
                             stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                             creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        except OSError as exc:
            self.show_error("No se pudo abrir otra ventana", exc)
            return
        self.statusBar().showMessage("Abriendo otra ventana…", 4000)

    def open_in_other_window(self):
        path, _ = QFileDialog.getOpenFileName(self, "Abrir en otra ventana", en_carpeta(), "ProModel Next (*.pmnext)")
        if path:
            self.open_window(path)

    def changed_outside(self, path):
        """El archivo abierto cambió en disco después de cargarlo o guardarlo aquí."""
        if self.disk_digest is None or Path(path) != self.project_path:
            return False
        current = file_digest(path)
        return current is not None and current != self.disk_digest

    def open_native_path(self, path):

        try:

            project = load_project(path)

        except Exception as exc:

            self.show_error("No se pudo abrir el proyecto", exc)
            return

        if not self.confirm_unsaved():
            return

        self.set_project(
            project,
            path=path,
            dirty=False,
        )

        self.add_recent_project(path)

        self.statusBar().showMessage(
            "Proyecto abierto correctamente",
            4000,
        )

    def import_project(self):

        path, _ = QFileDialog.getOpenFileName(
            self,
            "Importar modelo de ProModel",
            en_carpeta(),
            "Modelos de ProModel (*.mod *.txt);;"
            "Archivos MOD (*.mod);;"
            "Exportaciones TXT (*.txt)",
        )

        if not path:
            return
        self.remember_folder(path)

        try:

            project = importar_promodel(path)

        except Exception as exc:

            self.show_error("Error de importación", exc)
            return

        if not self.confirm_unsaved():
            return

        self.set_project(
            project,
            path=None,
            dirty=True,
        )

        self.review_import()

    def export_project(self):
        """Escribe el modelo abierto como .mod y dice qué cambia en ProModel."""
        if self.project is None or not self.finish_cell_edit():
            return
        try:
            page = self.simulation
            for field in (page.duration, page.warm, page.count):
                field.commit_text()
            scale, total, warm = page.unit.currentData(), page.duration.value(), page.warm.value()
            data, notes = exportar(self.project, (total*scale, min(warm, total-1)*scale, page.count.value()))
        except ValueError as exc:
            self.show_error("Todavía no se puede exportar", f"{exc}\n\nCorrige el modelo hasta que se pueda simular con F5 y vuelve a exportarlo.")
            return
        name = self.project_path.stem if self.project_path else self.project.nombre
        path, _ = QFileDialog.getSaveFileName(self, "Exportar a ProModel", en_carpeta(re.sub(r'[<>:"/\\|?*]', " ", name).strip()+".mod"),
                                              "Modelos de ProModel (*.mod)")
        if not path:
            return
        path = Path(path)
        if path.suffix.lower() != ".mod":
            path = path.with_name(path.name+".mod")
        self.remember_folder(path)
        try:
            path.write_bytes(data)
        except OSError as exc:
            self.show_error("No se pudo guardar el archivo", exc)
            return
        box = QMessageBox(QMessageBox.Icon.Information, "Exportar a ProModel", f"{path.name} está listo para ProModel 2016.", parent=self)
        box.setInformativeText("\n\n".join(f"• {note}" for note in (
            "ProModel lo abre y lo simula, pero no deja editarlo: solo permite cambiar los archivos que guardó él mismo.", *notes)))
        box.exec()

    def change_clock(self, value):
        """La precisión del reloj pertenece al modelo: cambia los resultados y se guarda con él."""
        if self.project is not None and self.project.precision_reloj != value:
            self.project.precision_reloj = value
            self.on_catalog_changed()

    def review_import(self):
        """Muestra qué se convirtió de ProModel y, si la persona lo acepta, permite simular."""
        from .pages.import_review import ImportReview, approve
        if self.project is None or not self.project.importacion_parcial or not self.finish_cell_edit():
            return
        dialog = ImportReview(self, self.project)
        accepted = dialog.exec()
        review = dialog.review
        dialog.deleteLater()
        if not accepted or not review.lista:
            return
        approve(self.project, review)
        self.simulation.reset(self.project)
        self.on_catalog_changed()
        self.workspace_page.history_sync()
        self.statusBar().showMessage("Importación revisada. Ya puedes simular con F5.", 6000)

    def save_current_project(self):
        if not self.finish_cell_edit():
            return False

        if self.project is None:
            return False

        if self.project_path is None:
            return self.save_project_as()

        return self.write_project(self.project_path)

    def save_project_as(self):
        if not self.finish_cell_edit():
            return False

        if self.project is None:
            return False

        suggested_name = (
            str(self.project_path)
            if self.project_path
            else en_carpeta("Modelo.pmnext")
        )

        path, _ = QFileDialog.getSaveFileName(
            self,
            "Guardar proyecto como",
            suggested_name,
            "ProModel Next (*.pmnext)",
        )

        if not path:
            return False

        path = Path(path)

        if not path.suffix:

            path = path.with_suffix(".pmnext")

            if path.exists():

                answer = QMessageBox.question(
                    self,
                    "Confirmar reemplazo",
                    f"El archivo {path.name} ya existe. "
                    "¿Quieres reemplazarlo?",
                    QMessageBox.StandardButton.Yes
                    | QMessageBox.StandardButton.No,
                    QMessageBox.StandardButton.No,
                )

                if answer != QMessageBox.StandardButton.Yes:
                    return False

        return self.write_project(path)

    def write_project(self, path):
        if self.changed_outside(path) and QMessageBox.question(
                self, "El archivo cambió",
                f"{Path(path).name} se modificó en otra ventana o programa después de abrirlo aquí.\n\n"
                "Si continúas, esos cambios se perderán. Para conservar ambos, elige No y usa Guardar como.\n\n"
                "¿Quieres reemplazarlo?",
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
                QMessageBox.StandardButton.No) != QMessageBox.StandardButton.Yes:
            return False

        try:

            saved_path = save_project(
                self.project,
                path,
            )

        except Exception as exc:

            self.show_error("Error al guardar", exc)
            return False

        self.project_path = Path(saved_path)
        self.disk_digest = file_digest(saved_path)
        self.dirty = False
        self.drop_recovery()

        self.add_recent_project(saved_path)
        self.update_window_state()

        self.statusBar().showMessage(
            "Proyecto guardado correctamente",
            4000,
        )

        return True

    # ==================================================
    # GUARDADO AUTOMÁTICO Y RECUPERACIÓN
    # ==================================================

    def set_autosave(self, on):
        self.settings.setValue("autosave", on)
        if on:
            self.autosave_timer.start()
        else:
            self.autosave_timer.stop()
            self.drop_recovery()

    def autosave(self):
        """Guarda la copia de recuperación. Devuelve False si no hacía falta o no se pudo."""
        if self.project is None or not self.dirty:
            return False
        try:
            self.recovery.guardar(self.project, self.project_path)
        except (OSError, ValueError):
            self.statusBar().showMessage("No se pudo guardar la copia de recuperación", 4000)
            return False
        return True

    def drop_recovery(self):
        try:
            self.recovery.borrar()
        except OSError:
            pass  # Se ofrecerá al abrir de nuevo; no debe impedir guardar ni cerrar.

    def offer_recovery(self):
        """Pregunta por las copias de sesiones que se cerraron de golpe."""
        for copy in pendientes():
            box = QMessageBox(self)
            box.setIcon(QMessageBox.Icon.Question)
            box.setWindowTitle("Recuperar modelo")
            box.setTextFormat(Qt.TextFormat.PlainText)
            box.setText(f"ProModel Next se cerró con cambios sin guardar en «{copy['nombre']}».")
            box.setInformativeText(f"Hay una copia del {copy['fecha']:%d/%m/%Y a las %H:%M}. ¿Quieres recuperarla?")
            restore = box.addButton("Recuperar", QMessageBox.ButtonRole.AcceptRole)
            discard = box.addButton("Descartar copia", QMessageBox.ButtonRole.DestructiveRole)
            later = box.addButton("Más tarde", QMessageBox.ButtonRole.RejectRole)
            box.setDefaultButton(restore)
            box.setEscapeButton(later)
            box.exec()
            pressed = box.clickedButton()
            box.deleteLater()
            if pressed is discard:
                descartar(copy)
            elif pressed is restore and self.restore(copy):
                return

    def restore(self, copy):
        try:
            project = abrir(copy)
        except Exception as error:
            self.show_error("No se pudo recuperar el modelo", error)
            return False
        path = Path(copy["ruta"]) if copy["ruta"] else None
        # Si el archivo cambió después de la copia, se recupera como modelo sin guardar para no pisarlo.
        if path is not None and (not path.is_file() or path.stat().st_mtime > copy["fecha"].timestamp()+1):
            path = None
        self.set_project(project, path=path, dirty=True)
        if self.autosave():
            descartar(copy)
        self.statusBar().showMessage("Modelo recuperado. Guárdalo para conservarlo.", 8000)
        return True

    def show_manual(self):
        """Abre el manual en el capítulo de la sección actual."""
        from .manual import SECCIONES, ManualWindow
        if self.manual_window is None:
            # Sin ventana padre: así no tapa siempre al modelo y cada una se trae al frente por su cuenta.
            self.manual_window = ManualWindow(None, self.theme_mode)
            self.destroyed.connect(self.manual_window.deleteLater)
            self.manual_window.example_requested.connect(self.open_example)
        self.manual_window.open(SECCIONES[max(0, self.navigation.currentRow())])

    def open_example(self, name):
        """Abre un ejemplo del manual como copia sin archivo: Guardar pide un nombre y el original no cambia."""
        try:
            project = load_project(ejemplo(name))
        except Exception as error:
            self.show_error("No se pudo abrir el ejemplo", error)
            return
        if not self.confirm_unsaved():
            return
        self.set_project(project)
        self.raise_()
        self.activateWindow()
        self.statusBar().showMessage(f"Ejemplo {name} abierto como copia. Ejecuta con F5.", 6000)

    def remember_sidebar(self, collapsed):
        self.settings.setValue("sidebar_collapsed", collapsed)

    def look_for_updates(self, api=versiones.API):
        """Al abrir la app: pregunta en silencio y solo avisa si hay algo nuevo."""
        if self.notice_action.isChecked():
            self.lookup = Lookup(self, self.settings, api)
            self.lookup.found.connect(self.notice.offer)
            self.lookup.start()

    def set_update_task(self, on):
        """Activa o quita la revisión diaria de Windows."""
        if not avisos.cambiar(on, self.settings):
            self.task_action.setChecked(not on)
            QMessageBox.warning(self, "Avisos", "Windows no permitió cambiar los avisos con la app cerrada. Puedes seguir usando los avisos al abrirla.")

    def check_updates(self):
        from .updates import UpdateDialog
        dialog = UpdateDialog(self)
        dialog.check()
        dialog.exec()
        dialog.deleteLater()

    def close_project(self):

        if not self.confirm_unsaved():
            return

        self.set_project(None)

    # ==================================================
    # CAMBIOS SIN GUARDAR
    # ==================================================

    def on_cell_changed(self):
        self.results.check(self.project)
        # Mantener intacta la tabla activa para conservar foco y navegación.
        self.mark_layout_dirty()
        self.workspace_page.set_project(self.project)
        for key in ("arribos", "procesos"):
            self.table_pages[key].set_project(self.project)

    def flow_cell_changed(self):
        self.mark_layout_dirty()
        self.workspace_page.set_project(self.project)
        self.results.check(self.project)

    def finish_cell_edit(self):
        editor = QApplication.focusWidget()
        if isinstance(editor, QLineEdit) and self.shifts.isAncestorOf(editor):
            editor.clearFocus()  # Guarda el horario que se estaba escribiendo.
        for table in (self.resources.table, self.symbols.variables.table, self.symbols.attributes.table, self.shifts.assign.failures, self.scenarios.define.table):
            if editor and table.viewport().isAncestorOf(editor):
                table.setFocus()
        for key in ("locaciones", "entidades", "arribos", "procesos"):
            table = self.table_pages[key].table
            if editor is not None and table.viewport().isAncestorOf(editor):
                table.setFocus()
            page = self.table_pages[key]
            if page.warning is not None:
                return False
            if page.locked is not None:
                page.unlock()
        return True

    def on_catalog_changed(self):
        self.results.check(self.project)
        self.dirty = True
        self.refresh_project()

    def on_scenarios_changed(self):
        # Los escenarios no cambian el modelo base: sus resultados siguen valiendo.
        self.scenarios.set_project(self.project)
        self.workspace_page.history_sync()
        self.mark_layout_dirty()

    def mark_layout_dirty(self):

        if self.project is None:
            return

        self.dirty = True

        self.update_window_state()

    def edit_metadata(self, name, description):

        if self.project is None:
            return
        if not name.strip():
            name = self.project.nombre  # Sin nombre no se podría guardar ni recuperar.

        if (
            self.project.nombre == name
            and self.project.descripcion == description
        ):
            return

        self.project.nombre = name
        self.project.descripcion = description
        self.workspace_page.history_sync()

        self.dirty = True

        self.update_window_state()

    def confirm_unsaved(self):
        if not self.finish_cell_edit():
            return False

        if self.project is None or not self.dirty:
            return True

        answer = QMessageBox.warning(
            self,
            "Cambios sin guardar",
            "El modelo actual tiene cambios sin guardar.\n\n"
            "¿Quieres guardarlos antes de continuar?",
            QMessageBox.StandardButton.Save
            | QMessageBox.StandardButton.Discard
            | QMessageBox.StandardButton.Cancel,
            QMessageBox.StandardButton.Save,
        )

        if answer == QMessageBox.StandardButton.Save:
            return self.save_current_project()

        if answer == QMessageBox.StandardButton.Discard:
            return True

        return False

    def closeEvent(self, event):

        if self._closing_after_animation:

            event.accept()
            return

        if self._transition_kind is not None:

            event.ignore()
            return

        if self.confirm_unsaved():

            self.settings.setValue(
                "window_geometry",
                self.saveGeometry(),
            )

            self.settings.sync()
            self.autosave_timer.stop()
            self.drop_recovery()
            if self.manual_window is not None:
                self.manual_window.close()

            self.animate_close(event)

        else:
            event.ignore()

    # ==================================================
    # PROYECTOS RECIENTES
    # ==================================================

    def remember_folder(self, path):
        """Los cuadros de abrir y guardar vuelven a la carpeta de la última elección, también al reabrir la app."""
        self.settings.setValue("folder", carpetas.recordar(path))

    def add_recent_project(self, path):

        self.remember_folder(path)
        path = str(Path(path).resolve())
        # Otra ventana pudo agregar modelos a la lista compartida.
        self.settings.sync()
        self.recent_projects = self.settings.value("recent_projects", [], type=list)

        self.recent_projects = [
            item
            for item in self.recent_projects
            if item != path
        ]

        self.recent_projects.insert(0, path)

        self.recent_projects = self.recent_projects[:10]

        self.settings.setValue(
            "recent_projects",
            self.recent_projects,
        )

        self.update_recent_menu()

    def update_recent_menu(self):

        self.recent_menu.clear()

        if not self.recent_projects:

            empty = self.recent_menu.addAction(
                "No hay proyectos recientes"
            )

            empty.setEnabled(False)
            return

        for path in self.recent_projects:

            action = self.recent_menu.addAction(
                Path(path).name
            )

            action.setToolTip(path)
            action.setEnabled(Path(path).is_file())

            action.triggered.connect(
                lambda checked=False, p=path:
                    self.open_native_path(p)
            )

        self.recent_menu.addSeparator()

        clear = self.recent_menu.addAction("Limpiar historial")

        clear.triggered.connect(self.clear_recent_projects)

    def forget_recent_project(self, path):
        """Quita un modelo de la lista. El archivo no se modifica."""
        self.settings.sync()
        self.recent_projects = [item for item in self.settings.value("recent_projects", [], type=list)
                                if item != path]
        self.settings.setValue("recent_projects", self.recent_projects)
        self.update_recent_menu()
        self.refresh_home()

    def clear_recent_projects(self):

        self.recent_projects = []

        self.settings.setValue(
            "recent_projects",
            [],
        )

        self.update_recent_menu()
        self.refresh_home()

    # ==================================================
    # ESTADO Y ACTUALIZACIÓN VISUAL
    # ==================================================

    def refresh_project(self):

        self.overview.set_project(self.project)
        self.resources.set_project(self.project)
        self.symbols.set_project(self.project)
        self.shifts.set_project(self.project)

        self.workspace_page.set_project(
            self.project
        )

        self.simulation.load_clock(self.project.precision_reloj if self.project else "")
        self.networks.set_project(self.project)
        self.scenarios.set_project(self.project)
        for page in self.table_pages.values():
            page.set_project(self.project)

        self.update_window_state()

    def update_window_state(self):

        active = self.project is not None

        ready = active and not self.project.importacion_parcial
        pending = active and not ready
        self.review_action.setVisible(pending)
        self.export_action.setEnabled(self.project is not None and not pending)
        self.simulation.review.setVisible(pending)
        self.save_run.setEnabled(ready)
        self.run_action.setEnabled(ready)
        self.simulation.start.setEnabled(ready)
        self.results.check(self.project)
        self.scenarios.check()
        self.save_action.setEnabled(active)
        self.save_as_action.setEnabled(active)
        self.close_action.setEnabled(active)

        if active:

            name = self.project.nombre or "Modelo sin título"

            if self.dirty:
                name += " *"

            self.setWindowTitle(f"{APP_NAME} — {name}")

            if self.project.importacion_parcial:

                self.status_label.setText(
                    "Importado de ProModel | Falta revisarlo para simular"
                )

            else:

                self.status_label.setText(
                    "Cambios sin guardar"
                    if self.dirty
                    else "Proyecto guardado" if self.project_path is not None
                    else "Modelo sin guardar en un archivo"
                )

        else:

            self.setWindowTitle(
                f"{APP_NAME} — {APP_VERSION}"
            )

            self.status_label.setText(
                "Sin proyecto abierto"
            )

        self.refresh_home()

    # ==================================================
    # TEMAS Y DIÁLOGOS
    # ==================================================

    def apply_theme(self):

        app = QApplication.instance()
        stylesheet = get_theme(self.theme_mode)
        if app.styleSheet() != stylesheet:
            app.setStyleSheet(stylesheet)

        self.networks.set_theme(self.theme_mode)
        self.workspace_page.set_theme(
            self.theme_mode
        )

        self.window_header.title_bar.refresh_brand()
        if self.manual_window is not None:
            self.manual_window.set_theme(self.theme_mode)

        self.theme_action.setText(
            "Activar tema claro"
            if self.theme_mode == "dark"
            else "Activar tema oscuro"
        )

    def toggle_theme(self):

        self.theme_mode = (
            "light"
            if self.theme_mode == "dark"
            else "dark"
        )

        self.settings.setValue(
            "theme",
            self.theme_mode,
        )

        self.apply_theme()

    def show_error(self, title, error):

        QMessageBox.critical(
            self,
            title,
            str(error),
        )

    def save_and_run(self):
        if self.run_action.isEnabled() and self.save_current_project():
            self.run_simulation()

    def run_simulation(self):

        if not self.run_action.isEnabled() or not self.finish_cell_edit():
            return
        self.navigation.setCurrentRow(self.stack.indexOf(self.simulation))
        self.run_action.setEnabled(False)
        self.simulation.start.setEnabled(False)
        try:
            if self.simulation.execute(self.project, self.results) and self.simulation.open_results.isChecked():
                self.navigation.setCurrentRow(self.stack.indexOf(self.results))
        finally:
            self.update_window_state()

    def run_scenarios(self):
        if self.scenarios.run.isEnabled() and self.finish_cell_edit():
            self.scenarios.run.setEnabled(False)
            try:
                self.simulation.experiment(self.project, self.scenarios)
            finally:
                self.update_window_state()

    def show_about(self):

        QMessageBox.about(
            self,
            f"Acerca de {APP_NAME}",
            f"{APP_NAME}\n"
            f"Versión: {APP_VERSION}\n"
            f"Estado: {APP_STATUS}\n\n"
            "Simulador independiente de eventos discretos.\n"
            "Proyecto personal desarrollado en Python y PySide6.\n\n"
            "Copyright © 2026 Robert (RobDev512).\n"
            "Software libre con licencia GPLv3, sin ninguna garantía.\n"
            f"Código y licencia: github.com/{REPOSITORIO}",
        )

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QMainWindow, QWidget, QFrame, QLabel, QPushButton,
    QVBoxLayout, QHBoxLayout, QStackedWidget,
    QButtonGroup, QMessageBox
)

from .. import APP_NAME, APP_VERSION, APP_STATUS
from .theme import get_theme


class MainWindow(QMainWindow):

    def __init__(self):
        super().__init__()

        # ==================== CONFIGURACIÓN ====================

        self.dark_mode = True

        self.setWindowTitle(f"{APP_NAME} - {APP_VERSION}")
        self.resize(1280, 800)
        self.setMinimumSize(960, 600)

        self.modules = [
            "Inicio",
            "Entidades",
            "Locaciones",
            "Arribos",
            "Procesos",
            "Recursos",
            "Redes de caminos",
            "Variables y atributos",
            "Simulación",
            "Resultados"
        ]

        self.create_menu()
        self.create_interface()
        self.apply_theme()

        self.statusBar().showMessage("Listo | Sin modelo abierto")

    # ==================== MENÚ PRINCIPAL ====================

    def create_menu(self):
        menu = self.menuBar()

        archivo = menu.addMenu("Archivo")
        nuevo = archivo.addAction("Nuevo modelo")
        abrir = archivo.addAction("Abrir modelo")
        guardar = archivo.addAction("Guardar modelo")

        nuevo.setEnabled(False)
        abrir.setEnabled(False)
        guardar.setEnabled(False)

        archivo.addSeparator()
        archivo.addAction("Salir", self.close)

        construir = menu.addMenu("Construir")

        for index in range(1, 8):
            construir.addAction(
                self.modules[index],
                lambda checked=False, i=index: self.change_page(i)
            )

        simulacion = menu.addMenu("Simulación")
        simulacion.addAction(
            "Configuración", lambda: self.change_page(8)
        )
        simulacion.addAction(
            "Resultados", lambda: self.change_page(9)
        )

        ver = menu.addMenu("Ver")
        ver.addAction("Cambiar tema", self.toggle_theme)

        ayuda = menu.addMenu("Ayuda")
        ayuda.addAction("Acerca de", self.show_about)

    # ==================== INTERFAZ PRINCIPAL ====================

    def create_interface(self):
        central = QWidget()
        self.setCentralWidget(central)

        main_layout = QHBoxLayout(central)
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.setSpacing(0)

        # Barra lateral

        sidebar = QFrame()
        sidebar.setObjectName("sidebar")
        sidebar.setFixedWidth(225)

        sidebar_layout = QVBoxLayout(sidebar)
        sidebar_layout.setContentsMargins(12, 20, 12, 16)
        sidebar_layout.setSpacing(5)

        brand = QLabel("ProModel Next")
        brand.setStyleSheet("font-size: 21px; font-weight: 700;")
        sidebar_layout.addWidget(brand)

        version = QLabel(f"v{APP_VERSION} | {APP_STATUS}")
        version.setObjectName("secondary")
        sidebar_layout.addWidget(version)

        sidebar_layout.addSpacing(25)

        section = QLabel("ESPACIO DE TRABAJO")
        section.setObjectName("secondary")
        sidebar_layout.addWidget(section)

        self.navigation = QButtonGroup(self)
        self.navigation.setExclusive(True)

        for index, module in enumerate(self.modules):
            button = QPushButton(module)
            button.setObjectName("navigation")
            button.setCheckable(True)

            self.navigation.addButton(button, index)
            sidebar_layout.addWidget(button)

        self.navigation.idClicked.connect(self.change_page)
        self.navigation.button(0).setChecked(True)

        sidebar_layout.addStretch()

        self.theme_button = QPushButton("Cambiar a modo claro")
        self.theme_button.clicked.connect(self.toggle_theme)
        sidebar_layout.addWidget(self.theme_button)

        main_layout.addWidget(sidebar)

        # Área de contenido

        content = QWidget()
        content_layout = QVBoxLayout(content)
        content_layout.setContentsMargins(24, 20, 24, 20)
        content_layout.setSpacing(16)

        topbar = QFrame()
        topbar.setObjectName("topbar")

        topbar_layout = QHBoxLayout(topbar)

        self.page_title = QLabel("Inicio")
        self.page_title.setObjectName("pageTitle")

        topbar_layout.addWidget(self.page_title)
        topbar_layout.addStretch()

        run_button = QPushButton("Ejecutar simulación")
        run_button.setObjectName("primary")
        run_button.setEnabled(False)

        topbar_layout.addWidget(run_button)
        content_layout.addWidget(topbar)

        # Páginas de trabajo

        self.pages = QStackedWidget()
        self.pages.addWidget(self.create_home_page())

        for module in self.modules[1:]:
            self.pages.addWidget(self.create_module_page(module))

        content_layout.addWidget(self.pages, 1)
        main_layout.addWidget(content, 1)

    # ==================== PÁGINA DE INICIO ====================

    def create_home_page(self):
        page = QWidget()
        layout = QVBoxLayout(page)

        layout.addStretch()

        hero = QFrame()
        hero.setObjectName("hero")
        hero.setMaximumWidth(650)

        hero_layout = QVBoxLayout(hero)
        hero_layout.setContentsMargins(40, 45, 40, 45)
        hero_layout.setSpacing(16)

        title = QLabel(APP_NAME)
        title.setObjectName("title")
        title.setAlignment(Qt.AlignmentFlag.AlignCenter)

        subtitle = QLabel(
            "La siguiente generación de la simulación."
        )
        subtitle.setObjectName("secondary")
        subtitle.setAlignment(Qt.AlignmentFlag.AlignCenter)

        description = QLabel(
            "Construye, simula y analiza modelos de eventos discretos "
            "en un entorno moderno e independiente."
        )
        description.setWordWrap(True)
        description.setAlignment(Qt.AlignmentFlag.AlignCenter)

        hero_layout.addWidget(title)
        hero_layout.addWidget(subtitle)
        hero_layout.addWidget(description)
        hero_layout.addSpacing(20)

        nuevo = QPushButton("Nuevo modelo")
        nuevo.setObjectName("primary")
        nuevo.setEnabled(False)

        abrir = QPushButton("Abrir modelo")
        abrir.setEnabled(False)

        hero_layout.addWidget(nuevo)
        hero_layout.addWidget(abrir)

        info = QLabel(f"Versión {APP_VERSION} - {APP_STATUS}")
        info.setObjectName("secondary")
        info.setAlignment(Qt.AlignmentFlag.AlignCenter)

        hero_layout.addWidget(info)

        layout.addWidget(hero, alignment=Qt.AlignmentFlag.AlignCenter)
        layout.addStretch()

        return page

    # ==================== MÓDULOS ====================

    def create_module_page(self, name):
        page = QWidget()
        layout = QVBoxLayout(page)

        layout.addStretch()

        title = QLabel(name)
        title.setObjectName("title")
        title.setAlignment(Qt.AlignmentFlag.AlignCenter)

        description = QLabel(
            "Este módulo se implementará en las siguientes etapas."
        )
        description.setObjectName("secondary")
        description.setAlignment(Qt.AlignmentFlag.AlignCenter)

        layout.addWidget(title)
        layout.addWidget(description)
        layout.addStretch()

        return page

    # ==================== NAVEGACIÓN ====================

    def change_page(self, index):
        self.pages.setCurrentIndex(index)
        self.navigation.button(index).setChecked(True)
        self.page_title.setText(self.modules[index])

        self.statusBar().showMessage(
            f"Listo | {self.modules[index]}"
        )

    # ==================== TEMAS ====================

    def apply_theme(self):
        self.setStyleSheet(get_theme(self.dark_mode))

    def toggle_theme(self):
        self.dark_mode = not self.dark_mode
        self.apply_theme()

        if self.dark_mode:
            self.theme_button.setText("Cambiar a modo claro")
        else:
            self.theme_button.setText("Cambiar a modo oscuro")

    # ==================== INFORMACIÓN ====================

    def show_about(self):
        QMessageBox.about(
            self,
            f"Acerca de {APP_NAME}",
            f"{APP_NAME}\n"
            f"Versión {APP_VERSION} - {APP_STATUS}\n\n"
            "Simulador independiente de eventos discretos.\n"
            "Proyecto gratuito de escritorio.\n\n"
            "No es una actualización oficial de ProModel."
        )
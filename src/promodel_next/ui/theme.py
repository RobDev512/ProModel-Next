def get_theme(dark=True):
    # ==================== PALETA DE COLORES ====================

    if dark:
        background = "#0F172A"
        panel = "#182234"
        surface = "#1E293B"
        border = "#334155"
        text = "#F1F5F9"
        secondary = "#94A3B8"
        hover = "#334155"
        selected = "#253E65"
    else:
        background = "#F1F5F9"
        panel = "#FFFFFF"
        surface = "#E2E8F0"
        border = "#CBD5E1"
        text = "#0F172A"
        secondary = "#64748B"
        hover = "#E2E8F0"
        selected = "#DBEAFE"

    # ==================== ESTILOS ====================

    return f"""
        QMainWindow, QWidget {{
            background-color: {background};
            color: {text};
            font-family: "Segoe UI";
            font-size: 13px;
        }}

        QFrame#sidebar {{
            background-color: {panel};
            border-right: 1px solid {border};
        }}

        QFrame#hero, QFrame#topbar {{
            background-color: {panel};
            border: 1px solid {border};
            border-radius: 10px;
        }}

        QMenuBar, QMenu, QStatusBar {{
            background-color: {panel};
            color: {text};
        }}

        QMenuBar::item:selected, QMenu::item:selected {{
            background-color: {hover};
        }}

        QLabel {{
            background: transparent;
        }}

        QLabel#title {{
            font-size: 32px;
            font-weight: 700;
        }}

        QLabel#pageTitle {{
            font-size: 23px;
            font-weight: 600;
        }}

        QLabel#secondary {{
            color: {secondary};
        }}

        QPushButton {{
            background-color: {surface};
            color: {text};
            border: 1px solid {border};
            border-radius: 7px;
            padding: 10px 16px;
        }}

        QPushButton:hover {{
            background-color: {hover};
        }}

        QPushButton#primary {{
            background-color: #2563EB;
            color: white;
            border: none;
            font-weight: 600;
        }}

        QPushButton#primary:hover {{
            background-color: #1D4ED8;
        }}

        QPushButton#navigation {{
            background: transparent;
            border: none;
            text-align: left;
            padding: 12px 16px;
        }}

        QPushButton#navigation:hover {{
            background-color: {hover};
        }}

        QPushButton#navigation:checked {{
            background-color: {selected};
            font-weight: 600;
        }}

        QPushButton:disabled {{
            color: {secondary};
        }}
    """
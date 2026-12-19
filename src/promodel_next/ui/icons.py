from PySide6.QtCore import QByteArray, Qt
from PySide6.QtGui import QIcon, QPixmap, QPainter
from PySide6.QtSvg import QSvgRenderer


ICONS = {
    "catalog_add": '<path d="M12 4v16M4 12h16"/>',
    "new": """
        <path d="M14 2H6a2 2 0 0 0-2 2v16
                 a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8Z"/>
        <path d="M14 2v6h6M12 11v7M8.5 14.5h7"/>
    """,

    "open": """
        <path d="M3 7V5a2 2 0 0 1 2-2h5l3 3h6
                 a2 2 0 0 1 2 2v2"/>
        <path d="M3 9h19l-3 11H3Z"/>
    """,

    "import": """
        <path d="M12 3v12M7 10l5 5 5-5"/>
        <path d="M4 15v5h16v-5"/>
    """,

    "save": """
        <path d="M4 3h13l4 4v14H3V3Z"/>
        <path d="M7 3v6h10V3M7 21v-8h10v8"/>
    """,

    "save_as": """
        <rect x="3" y="3" width="15" height="18" rx="2"/>
        <path d="M7 3v6h7V3M7 21v-7h7"/>
        <path d="M16 15l5-5 2 2-5 5-3 1Z"/>
    """,

    "close": """
        <path d="M6 6l12 12M18 6L6 18"/>
    """,

    "home": """
        <path d="m3 10 9-8 9 8"/>
        <path d="M5 9v12h14V9M9 21v-8h6v8"/>
    """,

    "model": """
        <rect x="3" y="3" width="7" height="7" rx="1"/>
        <rect x="14" y="3" width="7" height="7" rx="1"/>
        <rect x="3" y="14" width="7" height="7" rx="1"/>
        <rect x="14" y="14" width="7" height="7" rx="1"/>
    """,

    "entities": """
        <path d="m12 2 9 5v10l-9 5-9-5V7Z"/>
        <path d="m3 7 9 5 9-5M12 12v10"/>
    """,

    "locations": """
        <path d="M20 10c0 6-8 12-8 12S4 16 4 10
                 a8 8 0 0 1 16 0Z"/>
        <circle cx="12" cy="10" r="3"/>
    """,

    "arrivals": """
        <path d="M14 3h7v18h-7"/>
        <path d="M3 12h13M10 6l6 6-6 6"/>
    """,

    "processes": """
        <rect x="2" y="8" width="6" height="8" rx="1"/>
        <rect x="16" y="2" width="6" height="7" rx="1"/>
        <rect x="16" y="15" width="6" height="7" rx="1"/>
        <path d="M8 12h4V5.5h4M12 12v6.5h4"/>
    """,

    "resources": """
        <circle cx="9" cy="7" r="3"/>
        <path d="M3 21v-3a6 6 0 0 1 12 0v3"/>
        <path d="M16 4a3 3 0 0 1 0 6M17 13a6 6 0 0 1 4 6v2"/>
    """,

    "paths": """
        <circle cx="4" cy="5" r="2"/>
        <circle cx="20" cy="19" r="2"/>
        <path d="M6 5h10a4 4 0 0 1 0 8H8
                 a3 3 0 0 0 0 6h10"/>
    """,

    "variables": """
        <path d="M8 3H6a2 2 0 0 0-2 2v4l-2 3 2 3v4
                 a2 2 0 0 0 2 2h2"/>
        <path d="M16 3h2a2 2 0 0 1 2 2v4l2 3-2 3v4
                 a2 2 0 0 1-2 2h-2"/>
        <path d="m9 9 6 6M15 9l-6 6"/>
    """,

    "play": """
        <path d="m7 3 15 9L7 21Z"/>
    """,

    "results": """
        <path d="M3 3v18h19M7 17v-5M12 17V8M17 17V4"/>
    """,
}


def make_icon(name, color="#60A5FA"):

    content = ICONS.get(name)

    if content is None:
        return QIcon()

    svg = f"""
    <svg xmlns="http://www.w3.org/2000/svg"
         width="24"
         height="24"
         viewBox="0 0 24 24"
         fill="none"
         stroke="{color}"
         stroke-width="1.7"
         stroke-linecap="round"
         stroke-linejoin="round">
        {content}
    </svg>
    """

    renderer = QSvgRenderer(
        QByteArray(svg.encode("utf-8"))
    )

    pixmap = QPixmap(48, 48)
    pixmap.fill(Qt.GlobalColor.transparent)

    painter = QPainter(pixmap)

    renderer.render(painter)

    painter.end()

    pixmap.setDevicePixelRatio(2.0)

    return QIcon(pixmap)

from PySide6.QtCore import QByteArray, Qt
from PySide6.QtGui import QIcon, QPixmap, QPainter
from PySide6.QtSvg import QSvgRenderer


ICONS = {
    "sidebar": '<rect x="3" y="4" width="18" height="16" rx="3"/><path d="M9.5 4v16"/>',
    "edit": '<path d="M4 20l1-5L16 4l4 4L9 19Z M13.5 6.5l4 4"/>',
    "ruler": '<path d="M3 16L16 3l5 5L8 21Z M7 12l2 2M10 9l3 3M13 6l2 2"/>',
    "speed": """
        <path d="M4.6 18a9 9 0 1 1 14.8 0"/>
        <path d="M12 14l4-5"/>
        <circle cx="12" cy="14" r="1.4"/>
    """,
    "pause": '<path d="M8 5v14M16 5v14" stroke-width="4"/>',
    "step": '<path d="M5 5l10 7-10 7ZM19 5v14"/>',
    "pan_cross": '<path d="M12 2v20M2 12h20M8 6l4-4 4 4M8 18l4 4 4-4M6 8l-4 4 4 4M18 8l4 4-4 4"/>',
    "fit_view": '<path d="M3 9V3h6M15 3h6v6M21 15v6h-6M9 21H3v-6"/>',
    "hand": '<path d="M7 13V5a1.5 1.5 0 0 1 3 0v6-8a1.5 1.5 0 0 1 3 0v8-6a1.5 1.5 0 0 1 3 0v7-4a1.5 1.5 0 0 1 3 0v7c0 9-10 9-13 4l-4-6q-1-3 2-2l3 3Z"/>',
    "gallery": '<rect x="2" y="4" width="20" height="16" rx="3"/><circle cx="8" cy="9" r="2"/><path d="m3 18 5-5 3 3 5-6 6 7"/>',
    "graph_edit": '<path d="M4 3l15 10-7 1-3 7Z"/>',
    "graph_point": '<rect x="4" y="4" width="16" height="16" rx="2"/><path d="m8 8 8 8m0-8-8 8"/>',
    "graph_count": '<rect x="2" y="5" width="20" height="14" rx="2"/><path d="M7 9h3v6H7Zm7 0h3v6h-3Z"/>',
    "graph_belt": '<rect x="2" y="7" width="20" height="10" rx="3"/><path d="M7 7v10m5-10v10m5-10v10"/>',
    "graph_label": '<path d="M4 5h16M12 5v15M8 20h8"/>',
    "graph_state": '<circle cx="12" cy="12" r="7"/><path d="M12 2v2m0 16v2M2 12h2m16 0h2"/>',
    "graph_region": '<path stroke-dasharray="3 3" d="M3 3h18v18H3Z"/>',
    "bucket": '<path d="M3 13L13 3l8 8-10 10Z M6 2l8 8M4 13h15"/><path fill="#38bdf8" d="M20 15q-4 6 0 6t0-6Z"/>',
    "eraser": '<path d="M3 14L14 3l7 7-10 11H9Z M8 9l7 7M10 21h11"/><path fill="#f48999" d="M3 14l5-5 7 7-5 5H9Z"/>',
    "graph_color": '<path d="M12 3c-5 6-8 9-8 13a8 5 0 0 0 16 0c0-4-3-7-8-13Z"/>',
    "graph_reset": '<path d="M4 10a8 8 0 1 1 1 8M4 3v7h7"/>',
    "undo": '<path d="M9 14 4 9l5-5M4 9h10.5a5.5 5.5 0 0 1 0 11H11"/>',
    "redo": '<path d="m15 14 5-5-5-5M20 9H9.5a5.5 5.5 0 0 0 0 11H13"/>',
    "check": '<path d="M4 12.5l5 5L20 6.5"/>',
    "eye": '<path d="M2 12s3.5-7 10-7 10 7 10 7-3.5 7-10 7S2 12 2 12Z"/><circle cx="12" cy="12" r="3"/>',
    "minus": '<path d="M5 12h14"/>',
    "plus": '<path d="M12 5v14M5 12h14"/>',
    "graph_delete": '<path d="M3 6h18M9 6V3h6v3M6 6l1 15h10l1-15M10 10v7m4-7v7"/>',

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

    "scenarios": """
        <path d="M4 20V10M10 20V4M16 20v-7"/>
        <path d="M2 20h20M20 17v-3M20 9v-1"/>
    """,

    "cycle": """
        <path d="M4 12a8 8 0 0 1 14-5l2 2"/>
        <path d="M20 4v5h-5"/>
        <path d="M20 12a8 8 0 0 1-14 5l-2-2"/>
        <path d="M4 20v-5h5"/>
    """,

    "shifts": """
        <circle cx="12" cy="12" r="9"/>
        <path d="M12 7v5l3.5 2"/>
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

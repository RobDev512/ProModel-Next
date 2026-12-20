from PySide6.QtCore import QByteArray, Qt
from PySide6.QtGui import QIcon, QPixmap, QPainter
from PySide6.QtSvg import QSvgRenderer


def brand_svg(mode="dark"):

    if mode == "light":

        primary = "#2563EB"
        secondary = "#6366F1"
        arrow = "#334155"

    else:

        primary = "#60A5FA"
        secondary = "#818CF8"
        arrow = "#E2E8F0"

    return f"""
    <svg xmlns="http://www.w3.org/2000/svg"
         width="100"
         height="100"
         viewBox="0 0 100 100">

        <g fill="none"
           stroke-width="5"
           stroke-linejoin="round"
           stroke-linecap="round">

            <path d="M12 65 V24 L45 8 V49 Z"
                  stroke="{primary}"/>

            <path d="M45 49 L79 32 V73 L45 88 Z"
                  stroke="{secondary}"/>

            <path d="M58 9 H88 V39 M88 9 L55 42"
                  stroke="{arrow}"/>

        </g>

    </svg>
    """


def brand_pixmap(size=128, mode="dark", dpr=1.0):

    pixels = max(1, round(size * dpr))

    pixmap = QPixmap(pixels, pixels)

    pixmap.fill(
        Qt.GlobalColor.transparent
    )

    renderer = QSvgRenderer(
        QByteArray(
            brand_svg(mode).encode("utf-8")
        )
    )

    painter = QPainter(pixmap)

    painter.setRenderHint(
        QPainter.RenderHint.Antialiasing,
        True,
    )

    renderer.render(painter)

    painter.end()

    pixmap.setDevicePixelRatio(dpr)

    return pixmap


def brand_icon(mode="dark"):

    icon = QIcon()

    for size in (16, 24, 32, 48, 64, 128, 256):

        icon.addPixmap(
            brand_pixmap(size, mode)
        )

    return icon

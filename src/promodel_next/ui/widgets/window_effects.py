from PySide6.QtCore import (
    Qt,
    QEvent,
    QRectF,
    QTimer,
    QEasingCurve,
    QPropertyAnimation,
    QAbstractAnimation,
)

from PySide6.QtGui import (
    QPainterPath,
    QRegion,
)

from PySide6.QtWidgets import (
    QMainWindow,
    QListWidget,
    QAbstractItemView,
)


# ==================================================
# CONFIGURACION DE EFECTOS
# ==================================================

CORNER_RADIUS = 14

MINIMIZE_DURATION = 160
RESTORE_DURATION = 200
CLOSE_DURATION = 180

MAXIMIZE_OUT_DURATION = 90
MAXIMIZE_IN_DURATION = 160

SCROLL_DURATION = 220
SCROLL_DISTANCE = 105


# ==================================================
# VENTANA ANIMADA
# ==================================================

class AnimatedWindow(QMainWindow):

    def __init__(self):
        super().__init__()

        self._transition_kind = None
        self._closing_after_animation = False
        self._fade_callback = None

        self._opacity_animation = QPropertyAnimation(
            self,
            b"windowOpacity",
            self,
        )

        self._opacity_animation.setEasingCurve(
            QEasingCurve.Type.OutCubic
        )

        self._opacity_animation.finished.connect(
            self._finish_fade
        )

    # ==============================================
    # ESQUINAS REDONDEADAS
    # ==============================================

    def update_window_corners(self):

        import sys

        if not self.isVisible() or self.isMinimized():
            return

        rectangular = (
            self.isMaximized()
            or self.isFullScreen()
        )

        # Eliminar la mascara artificial.
        if not self.mask().isEmpty():
            self.clearMask()

        if sys.platform == "win32":

            try:

                import ctypes
                from ctypes import wintypes

                DWMWA_WINDOW_CORNER_PREFERENCE = 33

                DWMWCP_DONOTROUND = 1
                DWMWCP_ROUND = 2

                preference = ctypes.c_int(
                    DWMWCP_DONOTROUND
                    if rectangular
                    else DWMWCP_ROUND
                )

                dwm = ctypes.WinDLL("dwmapi")

                set_attribute = dwm.DwmSetWindowAttribute

                set_attribute.argtypes = [
                    wintypes.HWND,
                    wintypes.DWORD,
                    ctypes.c_void_p,
                    wintypes.DWORD,
                ]

                set_attribute.restype = ctypes.c_long

                result = set_attribute(
                    int(self.winId()),
                    DWMWA_WINDOW_CORNER_PREFERENCE,
                    ctypes.byref(preference),
                    ctypes.sizeof(preference),
                )

                if result == 0:
                    return

            except (OSError, AttributeError):
                pass

        # Alternativa para sistemas que no admitan
        # las esquinas nativas de Windows 11.

        if rectangular:
            return

        path = QPainterPath()

        path.addRoundedRect(
            QRectF(self.rect()),
            CORNER_RADIUS,
            CORNER_RADIUS,
        )

        self.setMask(
            QRegion(
                path.toFillPolygon().toPolygon()
            )
        )

    def resizeEvent(self, event):

        super().resizeEvent(event)

        self.update_window_corners()

    def showEvent(self, event):

        super().showEvent(event)

        self.update_window_corners()

    # ==============================================
    # SISTEMA DE ANIMACIONES
    # ==============================================

    def _fade(self, target, duration, callback=None):

        self._opacity_animation.stop()

        self._fade_callback = callback

        self._opacity_animation.setDuration(duration)

        self._opacity_animation.setStartValue(
            self.windowOpacity()
        )

        self._opacity_animation.setEndValue(target)

        self._opacity_animation.start()

    def _finish_fade(self):

        callback = self._fade_callback

        self._fade_callback = None

        if callback is not None:
            callback()

    def _finish_transition(self):

        self.setWindowOpacity(1.0)

        self._transition_kind = None

        self.update_window_corners()

    # ==============================================
    # MINIMIZAR
    # ==============================================

    def animate_minimize(self):

        if self._transition_kind is not None:
            return

        if self.isMinimized():
            return

        self._transition_kind = "minimize"

        self._fade(
            0.0,
            MINIMIZE_DURATION,
            self._complete_minimize,
        )

    def _complete_minimize(self):

        self.showMinimized()

        self._finish_transition()

    # ==============================================
    # RESTAURAR DESDE LA BARRA DE TAREAS
    # ==============================================

    def _animate_restore(self):

        if self.isMinimized():

            self._finish_transition()
            return

        self._fade(
            1.0,
            RESTORE_DURATION,
            self._finish_transition,
        )

    # ==============================================
    # MAXIMIZAR Y RESTAURAR
    # ==============================================

    def animate_toggle_maximize(self):

        if self._transition_kind is not None:
            return

        maximize = not self.isMaximized()

        self._transition_kind = "maximize"

        self._fade(
            0.48,
            MAXIMIZE_OUT_DURATION,
            lambda: self._complete_maximize(maximize),
        )

    def _complete_maximize(self, maximize):

        if maximize:
            self.showMaximized()

        else:
            self.showNormal()

        self.update_window_corners()

        self._fade(
            1.0,
            MAXIMIZE_IN_DURATION,
            self._finish_transition,
        )

    # ==============================================
    # DETECTAR CAMBIOS DE ESTADO
    # ==============================================

    def changeEvent(self, event):

        super().changeEvent(event)

        if event.type() != QEvent.Type.WindowStateChange:
            return

        self.update_window_corners()

        if not hasattr(self, "_transition_kind"):
            return

        was_minimized = bool(
            event.oldState()
            & Qt.WindowState.WindowMinimized
        )

        if (
            was_minimized
            and not self.isMinimized()
            and self._transition_kind is None
        ):

            self._transition_kind = "restore"

            self.setWindowOpacity(0.0)

            QTimer.singleShot(
                0,
                self._animate_restore,
            )

    # ==============================================
    # CERRAR VENTANA
    # ==============================================

    def animate_close(self, event):

        event.ignore()

        if self._transition_kind is not None:
            return

        self._transition_kind = "close"

        self._fade(
            0.0,
            CLOSE_DURATION,
            self._complete_close,
        )

    def _complete_close(self):

        self._closing_after_animation = True

        self.close()


# ==================================================
# LISTA DE NAVEGACION CON SCROLL SUAVE
# ==================================================

class SmoothNavigationList(QListWidget):

    def __init__(self, parent=None):

        super().__init__(parent)

        self.setVerticalScrollMode(
            QAbstractItemView.ScrollMode.ScrollPerPixel
        )

        self.scrollbar = self.verticalScrollBar()

        self.scroll_animation = QPropertyAnimation(
            self.scrollbar,
            b"value",
            self,
        )

        self.scroll_animation.setDuration(
            SCROLL_DURATION
        )

        self.scroll_animation.setEasingCurve(
            QEasingCurve.Type.OutCubic
        )

        self.scrollbar.sliderPressed.connect(
            self.scroll_animation.stop
        )

    def wheelEvent(self, event):

        if self.scrollbar.maximum() <= self.scrollbar.minimum():

            super().wheelEvent(event)
            return

        pixels = event.pixelDelta().y()

        # Los paneles tactiles ya generan desplazamientos
        # pequenos y continuos.

        if pixels != 0:

            self.scroll_animation.stop()

            self.scrollbar.setValue(
                self.scrollbar.value() - pixels
            )

            event.accept()
            return

        delta = event.angleDelta().y()

        if delta == 0:

            super().wheelEvent(event)
            return

        running = (
            self.scroll_animation.state()
            == QAbstractAnimation.State.Running
        )

        if running:

            target = int(
                self.scroll_animation.endValue()
            )

        else:

            target = self.scrollbar.value()

        distance = round(
            delta / 120 * SCROLL_DISTANCE
        )

        target -= distance

        target = max(
            self.scrollbar.minimum(),
            min(
                self.scrollbar.maximum(),
                target,
            ),
        )

        current = self.scrollbar.value()

        self.scroll_animation.stop()

        self.scroll_animation.setStartValue(current)

        self.scroll_animation.setEndValue(target)

        self.scroll_animation.start()

        event.accept()

    def keyPressEvent(self, event):

        self.scroll_animation.stop()

        super().keyPressEvent(event)

    def mousePressEvent(self, event):

        self.scroll_animation.stop()

        super().mousePressEvent(event)

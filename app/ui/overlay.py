"""
Módulo del Overlay principal
"""

import ctypes
import sys
from ctypes import wintypes

from PyQt6.QtCore import QEasingCurve, QPoint, QPropertyAnimation, QRect, QTimer, Qt
from PyQt6.QtGui import QCursor, QFont, QGuiApplication
from PyQt6.QtWidgets import QLabel, QVBoxLayout, QWidget

from app.config import Config
from app.services.dollar_service import DollarService
from app.services.weather_service import WeatherService
from app.telemetry.stats_collector import StatsCollector
from app.ui.alerts import TelemetryAlertController

_IS_WINDOWS = sys.platform == "win32"
_SAFE_POSITION_MARGIN = 20
_MIN_VISIBLE_SIZE = 20

if _IS_WINDOWS:
    _user32 = ctypes.windll.user32
    _GWL_EXSTYLE = -20
    _WS_EX_TRANSPARENT = 0x00000020
    _HWND_TOPMOST = wintypes.HWND(-1)
    _SWP_NOSIZE = 0x0001
    _SWP_NOMOVE = 0x0002
    _SWP_NOZORDER = 0x0004
    _SWP_NOACTIVATE = 0x0010
    _SWP_FRAMECHANGED = 0x0020
    _SWP_FLAGS = (
        _SWP_NOSIZE | _SWP_NOMOVE | _SWP_NOZORDER | _SWP_NOACTIVATE | _SWP_FRAMECHANGED
    )
    _SWP_TOPMOST_FLAGS = _SWP_NOSIZE | _SWP_NOMOVE | _SWP_NOACTIVATE

    if hasattr(_user32, "GetWindowLongPtrW"):
        _GetWindowLongPtr = _user32.GetWindowLongPtrW
        _SetWindowLongPtr = _user32.SetWindowLongPtrW
    else:
        _GetWindowLongPtr = _user32.GetWindowLongW
        _SetWindowLongPtr = _user32.SetWindowLongW

    _LONG_PTR = ctypes.c_longlong if ctypes.sizeof(ctypes.c_void_p) == 8 else ctypes.c_long
    _GetWindowLongPtr.argtypes = [wintypes.HWND, ctypes.c_int]
    _GetWindowLongPtr.restype = _LONG_PTR
    _SetWindowLongPtr.argtypes = [wintypes.HWND, ctypes.c_int, _LONG_PTR]
    _SetWindowLongPtr.restype = _LONG_PTR
    _SetWindowPos = _user32.SetWindowPos
    _SetWindowPos.argtypes = [
        wintypes.HWND,
        wintypes.HWND,
        ctypes.c_int,
        ctypes.c_int,
        ctypes.c_int,
        ctypes.c_int,
        ctypes.c_uint,
    ]
    _SetWindowPos.restype = wintypes.BOOL


class StatsOverlay(QWidget):
    def __init__(self, config: Config):
        super().__init__()

        self.config = config

        self.setWindowTitle("VisualStats")
        self.setWindowFlags(
            Qt.WindowType.FramelessWindowHint
            | Qt.WindowType.WindowStaysOnTopHint
            | Qt.WindowType.Tool
        )
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)

        self.normal_opacity = self.config.get("normal_opacity", 0.9)
        self.hover_opacity = self.config.get("hover_opacity", 0.1)
        self.transition_duration = int(self.config.get("transition_duration", 300))
        self.is_click_through = False
        self.current_target_opacity = self.normal_opacity
        self.lock_position = self.config.get("lock_position", False)
        self.base_font_color = self.config.get("font_color", "#00FF00")
        self._blink_visible = True
        self.last_stats = self._empty_stats()
        self._set_click_through(self.lock_position)

        self.opacity_animation = QPropertyAnimation(self, b"windowOpacity")
        self.opacity_animation.setDuration(self.transition_duration)
        self.opacity_animation.setEasingCurve(QEasingCurve.Type.InOutQuad)

        self.dragging = False
        self.drag_position = QPoint()

        self.stats = StatsCollector()
        self.alert_controller = TelemetryAlertController(self.config.get("alerts", {}))

        self.weather = WeatherService(
            lat=self.config.get("weather_lat", WeatherService.DEFAULT_LAT),
            lon=self.config.get("weather_lon", WeatherService.DEFAULT_LON),
            city=self.config.get("weather_city", WeatherService.DEFAULT_CITY),
        )
        self.dollar = DollarService()

        self.setup_ui()

        self.timer = QTimer(self)
        self.timer.timeout.connect(self.update_stats)
        self.timer.start(1000)

        self.blink_timer = QTimer(self)
        self.blink_timer.timeout.connect(self._on_blink_tick)
        self.blink_timer.start(500)

        self.mouse_timer = QTimer(self)
        self.mouse_timer.timeout.connect(self.check_mouse_position)
        self.mouse_timer.start(50)

        self.topmost_timer = None
        if _IS_WINDOWS:
            self.topmost_timer = QTimer(self)
            self.topmost_timer.timeout.connect(self._ensure_topmost)
            self.topmost_timer.start(2000)

        self.restore_saved_position()
        self.setWindowOpacity(self.normal_opacity)

        self.update_stats()

    def _empty_stats(self) -> dict:
        return {
            "cpu_temp": None,
            "cpu_usage": None,
            "gpu_temp": None,
            "gpu_usage": None,
            "ram": None,
            "fps": None,
        }

    def showEvent(self, event):
        super().showEvent(event)
        QTimer.singleShot(0, self._ensure_topmost)

    def _get_overlay_rect_at(self, x: int, y: int) -> QRect:
        size = self.size()
        if size.isEmpty():
            size = self.sizeHint()
        return QRect(x, y, max(size.width(), 1), max(size.height(), 1))

    def _is_position_visible(self, x: int, y: int) -> bool:
        overlay_rect = self._get_overlay_rect_at(x, y)
        for screen in QGuiApplication.screens():
            visible_rect = screen.availableGeometry().intersected(overlay_rect)
            if (
                visible_rect.width() >= _MIN_VISIBLE_SIZE
                and visible_rect.height() >= _MIN_VISIBLE_SIZE
            ):
                return True
        return False

    def _safe_primary_position(self) -> QPoint:
        screen = QGuiApplication.primaryScreen()
        if screen is None and QGuiApplication.screens():
            screen = QGuiApplication.screens()[0]
        if screen is None:
            return QPoint(_SAFE_POSITION_MARGIN, _SAFE_POSITION_MARGIN)

        geometry = screen.availableGeometry()
        return QPoint(
            geometry.left() + _SAFE_POSITION_MARGIN,
            geometry.top() + _SAFE_POSITION_MARGIN,
        )

    def restore_saved_position(self):
        """Restaura la posición guardada o usa una posición segura si quedó fuera de pantalla."""
        x, y = self.config.get_position()
        if self._is_position_visible(x, y):
            self.move(x, y)
            return

        self.reset_position_to_primary(show_overlay=False)
        print("[Overlay] Posición guardada fuera de pantalla. Se restableció al monitor principal.")

    def reset_position_to_primary(self, show_overlay: bool = True):
        """Mueve el overlay a una posición segura en el monitor principal y la guarda."""
        pos = self._safe_primary_position()
        self.move(pos)
        self.config.set_position(pos.x(), pos.y())
        if show_overlay:
            self.show()
            self.raise_()
            self._ensure_topmost()

    def animate_opacity(self, target_opacity: float):
        """Anima la opacidad hacia el valor objetivo"""
        if self.current_target_opacity == target_opacity:
            return

        self.current_target_opacity = target_opacity
        self.opacity_animation.stop()
        self.opacity_animation.setStartValue(self.windowOpacity())
        self.opacity_animation.setEndValue(target_opacity)
        self.opacity_animation.start()

    def setup_ui(self):
        """Configura la interfaz del overlay"""
        layout = QVBoxLayout()
        layout.setContentsMargins(15, 10, 15, 10)
        layout.setSpacing(2)

        font_size = self.config.get("font_size", 11)
        font = QFont("Consolas", font_size, QFont.Weight.Bold)

        self.labels = {}
        stats_config = [
            ("gpu", "GPU"),
            ("cpu", "CPU"),
            ("fps", "FPS"),
            ("ram", "RAM"),
            ("weather", ""),
            ("dollar", ""),
        ]

        for key, name in stats_config:
            label = QLabel(f"{name}: --")
            label.setFont(font)
            label.setStyleSheet(f"color: {self.base_font_color};")
            if key in {"gpu", "cpu", "fps", "ram"}:
                label.setTextFormat(Qt.TextFormat.RichText)
            layout.addWidget(label)
            self.labels[key] = label

        self.setLayout(layout)
        self.setStyleSheet(
            """
            QWidget {
                background-color: rgba(0, 0, 0, 180);
                border-radius: 5px;
            }
            """
        )
        self.adjustSize()

    def _format_field(self, value, width, fmt):
        if value is None:
            return "--".rjust(width)
        return f"{value:{fmt}}"

    def _render_telemetry(self, stats: dict | None = None):
        if stats is None:
            stats = self.last_stats

        gpu_temp = self._format_field(stats["gpu_temp"], 3, ">3.0f")
        gpu_usage = self._format_field(stats["gpu_usage"], 3, ">3.0f")
        self.labels["gpu"].setText(
            self.alert_controller.render_segments(
                [
                    (None, "GPU  "),
                    ("gpu_temp", f"{gpu_temp}°C"),
                    (None, "  "),
                    ("gpu_usage", f"{gpu_usage}%"),
                ],
                self.base_font_color,
                self._blink_visible,
            )
        )

        cpu_temp = self._format_field(stats["cpu_temp"], 3, ">3.0f")
        cpu_usage = self._format_field(stats["cpu_usage"], 3, ">3.0f")
        self.labels["cpu"].setText(
            self.alert_controller.render_segments(
                [
                    (None, "CPU  "),
                    ("cpu_temp", f"{cpu_temp}°C"),
                    (None, "  "),
                    ("cpu_usage", f"{cpu_usage}%"),
                ],
                self.base_font_color,
                self._blink_visible,
            )
        )

        fps_value = stats["fps"]
        fps_text = f"{fps_value:>3.0f}" if fps_value is not None and fps_value > 0 else " --"
        self.labels["fps"].setText(
            self.alert_controller.render_segments(
                [
                    (None, "FPS  "),
                    ("fps", fps_text),
                ],
                self.base_font_color,
                self._blink_visible,
            )
        )

        ram = self._format_field(stats["ram"], 5, ">5.1f")
        self.labels["ram"].setText(
            self.alert_controller.render_segments(
                [
                    (None, "RAM  "),
                    ("ram", f"{ram}%"),
                ],
                self.base_font_color,
                self._blink_visible,
            )
        )

    def _render_non_telemetry(self):
        self.labels["weather"].setText(self.weather.get_display_string())
        self.labels["dollar"].setText(self.dollar.get_display_string())

    def _render_all(self):
        self._render_telemetry(self.last_stats)
        self._render_non_telemetry()

    def update_stats(self):
        """Actualiza las estadísticas en pantalla"""
        stats = self.stats.get_all_stats()
        self.last_stats = stats
        self.alert_controller.evaluate(stats)
        self._render_all()

    def _on_blink_tick(self):
        self._blink_visible = not self._blink_visible
        if self.alert_controller.has_active_blinking_alerts():
            self._render_telemetry()

    def _apply_win32_click_through(self, enabled: bool):
        if not _IS_WINDOWS:
            return
        try:
            hwnd = int(self.winId())
            if not hwnd:
                return
            exstyle = _GetWindowLongPtr(hwnd, _GWL_EXSTYLE)
            if enabled:
                exstyle |= _WS_EX_TRANSPARENT
            else:
                exstyle &= ~_WS_EX_TRANSPARENT
            _SetWindowLongPtr(hwnd, _GWL_EXSTYLE, exstyle)
            _SetWindowPos(hwnd, 0, 0, 0, 0, 0, _SWP_FLAGS)
        except Exception:
            return

    def _ensure_topmost(self):
        if not _IS_WINDOWS:
            return
        if not self.isVisible():
            return
        try:
            hwnd = int(self.winId())
            if not hwnd:
                return
            _SetWindowPos(hwnd, _HWND_TOPMOST, 0, 0, 0, 0, _SWP_TOPMOST_FLAGS)
        except Exception:
            return

    def _set_click_through(self, enabled: bool):
        if self.is_click_through == enabled:
            return
        self.is_click_through = enabled
        self.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents, enabled)
        self._apply_win32_click_through(enabled)

    def check_mouse_position(self):
        """Verifica si el mouse está sobre el overlay"""
        if self.dragging:
            return

        if not self.lock_position:
            self._set_click_through(False)
            self.animate_opacity(self.normal_opacity)
            return

        self._set_click_through(True)
        cursor_pos = QCursor.pos()
        widget_rect = self.geometry()
        mouse_over = widget_rect.contains(cursor_pos)

        if mouse_over:
            self.animate_opacity(self.hover_opacity)
        else:
            self.animate_opacity(self.normal_opacity)

    def mousePressEvent(self, event):
        """Permite arrastrar la ventana con click izquierdo"""
        if event.button() == Qt.MouseButton.LeftButton:
            if self.lock_position:
                event.ignore()
                return
            self.dragging = True
            self.drag_position = event.globalPosition().toPoint() - self.frameGeometry().topLeft()
            event.accept()
            return
        event.ignore()

    def mouseMoveEvent(self, event):
        """Mueve la ventana al arrastrar"""
        if self.dragging:
            self.move(event.globalPosition().toPoint() - self.drag_position)
            event.accept()

    def mouseReleaseEvent(self, event):
        """Termina el arrastre"""
        if event.button() == Qt.MouseButton.LeftButton:
            if self.dragging:
                pos = self.pos()
                self.config.set_position(pos.x(), pos.y())
            self.dragging = False
            event.accept()

    def apply_settings(self, settings: dict):
        """Aplica los cambios de configuración"""
        self.normal_opacity = settings.get("normal_opacity", 0.9)
        self.hover_opacity = settings.get("hover_opacity", 0.1)

        self.lock_position = settings.get("lock_position", False)
        self._set_click_through(self.lock_position)

        self.labels["gpu"].setVisible(settings.get("show_gpu", True))
        self.labels["cpu"].setVisible(settings.get("show_cpu", True))
        self.labels["fps"].setVisible(settings.get("show_fps", True))
        self.labels["ram"].setVisible(settings.get("show_ram", True))
        self.labels["weather"].setVisible(settings.get("show_weather", True))
        self.labels["dollar"].setVisible(settings.get("show_dollar", True))

        if "weather_lat" in settings and "weather_lon" in settings and "weather_city" in settings:
            self.weather.update_location(
                settings["weather_lat"],
                settings["weather_lon"],
                settings["weather_city"],
            )

        font_size = settings.get("font_size", 11)
        self.base_font_color = settings.get("font_color", "#00FF00")
        font = QFont("Consolas", font_size, QFont.Weight.Bold)

        for label in self.labels.values():
            label.setFont(font)
            label.setStyleSheet(f"color: {self.base_font_color};")

        self.alert_controller.set_alerts_config(settings.get("alerts", self.config.get("alerts", {})))

        self.adjustSize()
        self.setWindowOpacity(self.normal_opacity)
        self._render_all()

    def load_visibility_settings(self):
        """Carga la visibilidad y estilos desde la configuración"""
        self.apply_settings(self.config.data)

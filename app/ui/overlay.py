"""
Módulo del Overlay principal
"""

import ctypes
import sys
from ctypes import wintypes

from PyQt6.QtWidgets import QWidget, QVBoxLayout, QLabel
from PyQt6.QtCore import Qt, QTimer, QPoint, QPropertyAnimation, QEasingCurve
from PyQt6.QtGui import QFont, QCursor

from app.telemetry.stats_collector import StatsCollector
from app.config import Config
from app.services.weather_service import WeatherService
from app.services.dollar_service import DollarService

_IS_WINDOWS = sys.platform == "win32"

if _IS_WINDOWS:
    _user32 = ctypes.windll.user32
    _GWL_EXSTYLE = -20
    _WS_EX_TRANSPARENT = 0x00000020
    _SWP_NOSIZE = 0x0001
    _SWP_NOMOVE = 0x0002
    _SWP_NOZORDER = 0x0004
    _SWP_NOACTIVATE = 0x0010
    _SWP_FRAMECHANGED = 0x0020
    _SWP_FLAGS = (
        _SWP_NOSIZE | _SWP_NOMOVE | _SWP_NOZORDER | _SWP_NOACTIVATE | _SWP_FRAMECHANGED
    )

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
        
        # Configuración persistente (debe ir primero)
        self.config = config
        
        # Configuración de la ventana
        self.setWindowTitle("VisualStats")
        self.setWindowFlags(
            Qt.WindowType.FramelessWindowHint |      # Sin bordes
            Qt.WindowType.WindowStaysOnTopHint |     # Siempre encima
            Qt.WindowType.Tool                        # No aparece en taskbar
        )
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)  # Fondo transparente
        
        # Estado del overlay
        self.normal_opacity = self.config.get("normal_opacity", 0.9)
        self.hover_opacity = self.config.get("hover_opacity", 0.1)
        self.transition_duration = int(self.config.get("transition_duration", 300))
        self.is_click_through = False
        self.current_target_opacity = self.normal_opacity
        self.lock_position = self.config.get("lock_position", False)
        self._set_click_through(self.lock_position)
        
        # Animación de opacidad
        self.opacity_animation = QPropertyAnimation(self, b"windowOpacity")
        self.opacity_animation.setDuration(self.transition_duration)
        self.opacity_animation.setEasingCurve(QEasingCurve.Type.InOutQuad)
        
        # Para arrastrar la ventana
        self.dragging = False
        self.drag_position = QPoint()
        
        # Recolector de estadísticas
        self.stats = StatsCollector()
        
        # Servicio de clima
        self.weather = WeatherService(
            lat=self.config.get("weather_lat", WeatherService.DEFAULT_LAT),
            lon=self.config.get("weather_lon", WeatherService.DEFAULT_LON),
            city=self.config.get("weather_city", WeatherService.DEFAULT_CITY),
        )
        
        # Servicio de dólar
        self.dollar = DollarService()
        
        # Crear la interfaz
        self.setup_ui()
        
        # Timer para actualizar stats cada segundo
        self.timer = QTimer()
        self.timer.timeout.connect(self.update_stats)
        self.timer.start(1000)  # 1000ms = 1 segundo
        
        # Timer para detectar el mouse (cada 50ms para mejor respuesta)
        self.mouse_timer = QTimer()
        self.mouse_timer.timeout.connect(self.check_mouse_position)
        self.mouse_timer.start(50)
        
        # Posición inicial - cargar desde configuración
        saved_pos = self.config.get_position()
        self.move(saved_pos[0], saved_pos[1])
        self.setWindowOpacity(self.normal_opacity)
        
        # Primera actualización
        self.update_stats()
    
    def animate_opacity(self, target_opacity: float):
        """Anima la opacidad hacia el valor objetivo"""
        if self.current_target_opacity == target_opacity:
            return  # Ya estamos animando hacia ese valor
        
        self.current_target_opacity = target_opacity
        
        # Detener animación anterior si existe
        self.opacity_animation.stop()
        
        # Configurar nueva animación
        self.opacity_animation.setStartValue(self.windowOpacity())
        self.opacity_animation.setEndValue(target_opacity)
        self.opacity_animation.start()
    
    def setup_ui(self):
        """Configura la interfaz del overlay"""
        layout = QVBoxLayout()
        layout.setContentsMargins(15, 10, 15, 10)
        layout.setSpacing(2)
        
        # Estilo de fuente desde configuración
        font_size = self.config.get("font_size", 11)
        font_color = self.config.get("font_color", "#00FF00")
        font = QFont("Consolas", font_size, QFont.Weight.Bold)
        
        # Labels para cada estadística
        self.labels = {}
        
        stats_config = [
            ("gpu", "GPU"),
            ("cpu", "CPU"),
            ("fps", "FPS"),
            ("ram", "RAM"),
            ("weather", ""),  # El clima tiene su propio formato
            ("dollar", ""),   # El dólar tiene su propio formato
        ]
        
        for key, name in stats_config:
            label = QLabel(f"{name}: --")
            label.setFont(font)
            label.setStyleSheet(f"color: {font_color};")  # Color configurable
            layout.addWidget(label)
            self.labels[key] = label
        
        self.setLayout(layout)
        
        # Estilo del contenedor
        self.setStyleSheet("""
            QWidget {
                background-color: rgba(0, 0, 0, 180);
                border-radius: 5px;
            }
        """)
        
        # Ajustar tamaño al contenido
        self.adjustSize()
    
    def update_stats(self):
        """Actualiza las estadísticas en pantalla"""
        stats = self.stats.get_all_stats()

        def format_field(value, width, fmt):
            if value is None:
                return "--".rjust(width)
            return f"{value:{fmt}}"
        
        # GPU: temperatura y uso
        gpu_temp = format_field(stats["gpu_temp"], 3, ">3.0f")
        gpu_usage = format_field(stats["gpu_usage"], 3, ">3.0f")
        self.labels["gpu"].setText(f"GPU  {gpu_temp}°C  {gpu_usage}%")
        # CPU: temperatura y uso
        cpu_temp = format_field(stats["cpu_temp"], 3, ">3.0f")
        cpu_usage = format_field(stats["cpu_usage"], 3, ">3.0f")
        self.labels["cpu"].setText(f"CPU  {cpu_temp}°C  {cpu_usage}%")
        # FPS (mostrar -- si no hay juego)
        fps = stats["fps"]
        if fps is not None and fps > 0:
            self.labels["fps"].setText(f"FPS  {fps:>3.0f}")
        else:
            self.labels["fps"].setText(f"FPS   --")
        # RAM
        ram = format_field(stats["ram"], 5, ">5.1f")
        self.labels["ram"].setText(f"RAM  {ram}%")
        # Clima
        self.labels["weather"].setText(self.weather.get_display_string())
        # Dólar Blue
        self.labels["dollar"].setText(self.dollar.get_display_string())

    def _apply_win32_click_through(self, enabled: bool):
        if not _IS_WINDOWS:
            return
        try:
            hwnd = int(self.winId())
            if not hwnd:
                return
            # Force native click-through so underlying windows receive mouse input.
            exstyle = _GetWindowLongPtr(hwnd, _GWL_EXSTYLE)
            if enabled:
                exstyle |= _WS_EX_TRANSPARENT
            else:
                exstyle &= ~_WS_EX_TRANSPARENT
            _SetWindowLongPtr(hwnd, _GWL_EXSTYLE, exstyle)
            _SetWindowPos(hwnd, 0, 0, 0, 0, 0, _SWP_FLAGS)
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
        # Si estamos arrastrando, no cambiar nada
        if self.dragging:
            return
        
        # Si la posición NO está bloqueada, no hacer nada (modo edición)
        if not self.lock_position:
            # Asegurar que esté visible y clickeable
            self._set_click_through(False)
            self.animate_opacity(self.normal_opacity)
            return
        
        # Modo bloqueado: comportamiento normal (transparencia al hover)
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
            # Si está bloqueada la posición, no permitir arrastrar
            if self.lock_position:
                event.ignore()
                return
            # Iniciar arrastre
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
                # Guardar la nueva posición
                pos = self.pos()
                self.config.set_position(pos.x(), pos.y())
            self.dragging = False
            event.accept()
    
    def apply_settings(self, settings: dict):
        """Aplica los cambios de configuración"""
        # Actualizar opacidad
        self.normal_opacity = settings.get("normal_opacity", 0.9)
        self.hover_opacity = settings.get("hover_opacity", 0.1)
        
        # Actualizar bloqueo de posición
        self.lock_position = settings.get("lock_position", False)
        self._set_click_through(self.lock_position)
        
        # Actualizar visibilidad de elementos
        self.labels["gpu"].setVisible(settings.get("show_gpu", True))
        self.labels["cpu"].setVisible(settings.get("show_cpu", True))
        self.labels["fps"].setVisible(settings.get("show_fps", True))
        self.labels["ram"].setVisible(settings.get("show_ram", True))
        self.labels["weather"].setVisible(settings.get("show_weather", True))
        self.labels["dollar"].setVisible(settings.get("show_dollar", True))

        # Actualizar ubicación del clima si cambió
        if "weather_lat" in settings and "weather_lon" in settings and "weather_city" in settings:
            self.weather.update_location(
                settings["weather_lat"],
                settings["weather_lon"],
                settings["weather_city"],
            )
        
        # Actualizar fuente y color
        font_size = settings.get("font_size", 11)
        font_color = settings.get("font_color", "#00FF00")
        font = QFont("Consolas", font_size, QFont.Weight.Bold)
        
        for label in self.labels.values():
            label.setFont(font)
            label.setStyleSheet(f"color: {font_color};")
        
        # Ajustar tamaño del widget al nuevo contenido
        self.adjustSize()
        
        # Forzar actualización de opacidad
        self.setWindowOpacity(self.normal_opacity)
    
    def load_visibility_settings(self):
        """Carga la visibilidad y estilos desde la configuración"""
        self.labels["gpu"].setVisible(self.config.get("show_gpu", True))
        self.labels["cpu"].setVisible(self.config.get("show_cpu", True))
        self.labels["fps"].setVisible(self.config.get("show_fps", True))
        self.labels["ram"].setVisible(self.config.get("show_ram", True))
        self.labels["weather"].setVisible(self.config.get("show_weather", True))
        self.labels["dollar"].setVisible(self.config.get("show_dollar", True))
        
        # Cargar fuente y color
        font_size = self.config.get("font_size", 11)
        font_color = self.config.get("font_color", "#00FF00")
        font = QFont("Consolas", font_size, QFont.Weight.Bold)
        
        for label in self.labels.values():
            label.setFont(font)
            label.setStyleSheet(f"color: {font_color};")
        
        # Ajustar tamaño
        self.adjustSize()

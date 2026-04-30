"""
Módulo del System Tray y menú de configuración
"""

from PyQt6.QtWidgets import (
    QSystemTrayIcon, QMenu, QDialog, QVBoxLayout, QHBoxLayout,
    QLabel, QLineEdit, QSlider, QCheckBox, QPushButton, QGroupBox,
    QMessageBox, QComboBox, QSpinBox, QColorDialog, QWidget,
    QDoubleSpinBox, QFileDialog, QScrollArea, QFrame, QToolButton
)
from PyQt6.QtCore import Qt, pyqtSignal, QObject, QTimer, QThread
from PyQt6.QtGui import QIcon, QPixmap, QPainter, QColor, QAction

import os
import sys
import time
import winreg
import requests
import ctypes
from ctypes import wintypes

from app.__version__ import __version__
from app.ui.alerts import (
    ALERT_LEVEL_LABELS,
    ALERT_LEVEL_NAMES,
    ALERT_METRICS,
    COMPARISON_LABELS,
    SOUND_MODE_LABELS,
    normalize_alerts_config,
    validate_alerts_config,
)


# Constantes de Windows para eventos de energía
WM_POWERBROADCAST = 0x0218
PBT_APMSUSPEND = 0x0004
PBT_APMRESUMEAUTOMATIC = 0x0012
PBT_APMRESUMESUSPEND = 0x0007


class PowerEventMonitor(QWidget):
    """
    Ventana oculta que recibe eventos de energía de Windows.
    Detecta suspensión y reanudación del sistema.
    """
    suspend_detected = pyqtSignal()
    resume_detected = pyqtSignal()

    def __init__(self, parent=None):
        super().__init__(parent)
        # Ventana invisible
        self.setWindowFlags(Qt.WindowType.Tool | Qt.WindowType.FramelessWindowHint)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.setFixedSize(1, 1)
        self.move(-100, -100)
        # No llamamos show/hide aquí - la ventana se registra igual

    def nativeEvent(self, eventType, message):
        """Intercepta eventos nativos de Windows"""
        try:
            if eventType == b"windows_generic_MSG":
                # En PyQt6, message es un sip.voidptr
                msg = ctypes.wintypes.MSG.from_address(int(message))
                if msg.message == WM_POWERBROADCAST:
                    if msg.wParam == PBT_APMSUSPEND:
                        print("[PowerMonitor] Sistema entrando en suspensión")
                        self.suspend_detected.emit()
                    elif msg.wParam in (PBT_APMRESUMEAUTOMATIC, PBT_APMRESUMESUSPEND):
                        print("[PowerMonitor] Sistema reanudado")
                        self.resume_detected.emit()
        except Exception as e:
            print(f"[PowerMonitor] Error procesando evento: {e}")
        return super().nativeEvent(eventType, message)


def manage_startup_registry(enable: bool):
    """Agrega o elimina la aplicación del registro para iniciar con Windows.
    Solo funciona desde el ejecutable compilado.
    """
    # Solo funciona desde ejecutable compilado
    if not getattr(sys, 'frozen', False):
        print("Inicio con Windows solo disponible desde el ejecutable compilado")
        return False
    
    try:
        exe_path = sys.executable
        if " " in exe_path and not exe_path.startswith('"'):
            exe_path = f'"{exe_path}"'
        reg_path = r"Software\Microsoft\Windows\CurrentVersion\Run"
        app_name = "VisualStats"
        
        key = winreg.OpenKey(winreg.HKEY_CURRENT_USER, reg_path, 0, winreg.KEY_SET_VALUE)
        
        if enable:
            winreg.SetValueEx(key, app_name, 0, winreg.REG_SZ, exe_path)
        else:
            try:
                winreg.DeleteValue(key, app_name)
            except FileNotFoundError:
                pass
        
        winreg.CloseKey(key)
        return True
    except Exception as e:
        print(f"Error al modificar Registro: {e}")
        return False


def get_icon_path():
    """Obtiene la ruta del ícono, considerando si está compilado o no"""
    if getattr(sys, 'frozen', False):
        # Ejecutable compilado (onefile: usar _MEIPASS)
        base_path = getattr(sys, "_MEIPASS", os.path.dirname(sys.executable))
    else:
        # Ejecutando desde Python
        base_path = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    
    return os.path.join(base_path, "assets", "icon.ico")


def create_default_icon():
    """Crea un ícono simple si no hay uno disponible"""
    pixmap = QPixmap(64, 64)
    pixmap.fill(Qt.GlobalColor.transparent)
    
    painter = QPainter(pixmap)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)
    
    # Fondo verde
    painter.setBrush(QColor(0, 255, 0))
    painter.setPen(QColor(0, 200, 0))
    painter.drawRoundedRect(4, 4, 56, 56, 10, 10)
    
    # Letra V
    painter.setPen(QColor(0, 0, 0))
    font = painter.font()
    font.setPointSize(32)
    font.setBold(True)
    painter.setFont(font)
    painter.drawText(pixmap.rect(), Qt.AlignmentFlag.AlignCenter, "V")
    
    painter.end()
    return QIcon(pixmap)


def fetch_city_results(query: str) -> list[dict]:
    url = "https://geocoding-api.open-meteo.com/v1/search"
    params = {
        "name": query,
        "count": 10,
        "language": "es",
        "format": "json",
    }
    response = requests.get(url, params=params, timeout=10)
    response.raise_for_status()
    data = response.json()
    results = data.get("results", []) or []
    cleaned = []
    for item in results:
        if "name" not in item or "latitude" not in item or "longitude" not in item:
            continue
        cleaned.append({
            "name": item.get("name"),
            "latitude": float(item.get("latitude")),
            "longitude": float(item.get("longitude")),
            "country": item.get("country", ""),
            "country_code": item.get("country_code", ""),
            "admin1": item.get("admin1", ""),
        })
    return cleaned


class CitySearchWorker(QObject):
    finished = pyqtSignal(int, list, object, object, bool)
    error = pyqtSignal(int, str, bool)

    def __init__(
        self,
        request_id: int,
        query: str,
        preferred_lat: float | None = None,
        preferred_lon: float | None = None,
        show_errors: bool = True,
    ):
        super().__init__()
        self.request_id = request_id
        self.query = query
        self.preferred_lat = preferred_lat
        self.preferred_lon = preferred_lon
        self.show_errors = show_errors

    def run(self):
        try:
            results = fetch_city_results(self.query)
        except Exception as exc:
            self.error.emit(self.request_id, str(exc), self.show_errors)
            return
        self.finished.emit(
            self.request_id,
            results,
            self.preferred_lat,
            self.preferred_lon,
            self.show_errors,
        )


class SettingsDialog(QDialog):
    """Diálogo de configuración"""

    settings_changed = pyqtSignal(dict)

    def __init__(self, config, parent=None):
        super().__init__(parent)
        self.config = config
        self.setWindowTitle(f"VisualStats v{__version__} - Configuración")
        self.setMinimumWidth(560)
        self.resize(640, 820)
        self._search_request_id = 0
        self._active_city_searches = {}
        self._fallback_city_data = None
        self._alert_editors = {}
        self.setup_ui()
        self.load_settings()

    def setup_ui(self):
        root_layout = QVBoxLayout()
        scroll_area = QScrollArea()
        scroll_area.setWidgetResizable(True)
        scroll_area.setFrameShape(QFrame.Shape.NoFrame)

        content_widget = QWidget()
        layout = QVBoxLayout()

        # === Grupo: Ubicación ===
        location_group = QGroupBox("Ubicación (Clima)")
        location_layout = QVBoxLayout()

        search_layout = QHBoxLayout()
        search_layout.addWidget(QLabel("Buscar:"))
        self.city_search_input = QLineEdit()
        self.city_search_input.setPlaceholderText("Ej: Martínez")
        self.city_search_input.returnPressed.connect(self.search_city)
        self.city_search_btn = QPushButton("Buscar")
        self.city_search_btn.clicked.connect(self.search_city)
        search_layout.addWidget(self.city_search_input)
        search_layout.addWidget(self.city_search_btn)
        location_layout.addLayout(search_layout)

        city_layout = QHBoxLayout()
        city_layout.addWidget(QLabel("Ciudad:"))
        self.city_select = QComboBox()
        self.city_select.setEnabled(False)
        self.city_select.currentIndexChanged.connect(self.on_city_selected)
        city_layout.addWidget(self.city_select)
        location_layout.addLayout(city_layout)
        
        coords_layout = QHBoxLayout()
        coords_layout.addWidget(QLabel("Latitud:"))
        self.lat_input = QLineEdit()
        self.lat_input.setPlaceholderText("-34.4921")
        self.lat_input.setReadOnly(True)
        coords_layout.addWidget(self.lat_input)
        coords_layout.addWidget(QLabel("Longitud:"))
        self.lon_input = QLineEdit()
        self.lon_input.setPlaceholderText("-58.5077")
        self.lon_input.setReadOnly(True)
        coords_layout.addWidget(self.lon_input)
        location_layout.addLayout(coords_layout)

        location_group.setLayout(location_layout)
        layout.addWidget(location_group)

        # === Grupo: Elementos visibles ===
        elements_group = QGroupBox("Elementos a mostrar")
        elements_layout = QVBoxLayout()

        self.show_gpu = QCheckBox("GPU (temperatura y uso)")
        self.show_cpu = QCheckBox("CPU (temperatura y uso)")
        self.show_fps = QCheckBox("FPS")
        self.show_ram = QCheckBox("RAM")
        self.show_weather = QCheckBox("Clima")
        self.show_dollar = QCheckBox("Dólar Blue")

        self.show_gpu.setToolTip("GPU: temperatura y uso via MSI Afterburner (MAHM).")
        self.show_cpu.setToolTip("CPU: uso via sistema (psutil), temperatura via MSI Afterburner.")
        self.show_fps.setToolTip("FPS: via RTSS (preferido) o MSI Afterburner si falta RTSS.")
        self.show_ram.setToolTip("RAM: uso de memoria via sistema (psutil).")
        self.show_weather.setToolTip("Clima: datos de Open-Meteo.")
        self.show_dollar.setToolTip("Dólar Blue: cotización desde DolarApi.")

        elements_layout.addWidget(self.show_gpu)
        elements_layout.addWidget(self.show_cpu)
        elements_layout.addWidget(self.show_fps)
        elements_layout.addWidget(self.show_ram)
        elements_layout.addWidget(self.show_weather)
        elements_layout.addWidget(self.show_dollar)

        elements_group.setLayout(elements_layout)
        layout.addWidget(elements_group)

        # === Grupo: Apariencia ===
        appearance_group = QGroupBox("Apariencia")
        appearance_layout = QVBoxLayout()

        opacity_layout = QHBoxLayout()
        opacity_layout.addWidget(QLabel("Opacidad normal:"))
        self.opacity_slider = QSlider(Qt.Orientation.Horizontal)
        self.opacity_slider.setMinimum(10)
        self.opacity_slider.setMaximum(100)
        self.opacity_slider.setValue(90)
        self.opacity_label = QLabel("90%")
        self.opacity_slider.valueChanged.connect(
            lambda v: self.opacity_label.setText(f"{v}%")
        )
        opacity_layout.addWidget(self.opacity_slider)
        opacity_layout.addWidget(self.opacity_label)
        appearance_layout.addLayout(opacity_layout)

        hover_layout = QHBoxLayout()
        hover_layout.addWidget(QLabel("Opacidad hover:"))
        self.hover_slider = QSlider(Qt.Orientation.Horizontal)
        self.hover_slider.setMinimum(0)
        self.hover_slider.setMaximum(50)
        self.hover_slider.setValue(10)
        self.hover_label = QLabel("10%")
        self.hover_slider.valueChanged.connect(
            lambda v: self.hover_label.setText(f"{v}%")
        )
        hover_layout.addWidget(self.hover_slider)
        hover_layout.addWidget(self.hover_label)
        appearance_layout.addLayout(hover_layout)

        font_size_layout = QHBoxLayout()
        font_size_layout.addWidget(QLabel("Tamaño de fuente:"))
        self.font_size_spin = QSpinBox()
        self.font_size_spin.setMinimum(8)
        self.font_size_spin.setMaximum(24)
        self.font_size_spin.setValue(11)
        self.font_size_spin.setSuffix(" pt")
        font_size_layout.addWidget(self.font_size_spin)
        font_size_layout.addStretch()
        appearance_layout.addLayout(font_size_layout)

        color_layout = QHBoxLayout()
        color_layout.addWidget(QLabel("Color del texto:"))
        self.color_btn = QPushButton()
        self.color_btn.setFixedSize(60, 25)
        self.current_color = "#00FF00"
        self.color_btn.setStyleSheet(f"background-color: {self.current_color}; border: 1px solid #ccc;")
        self.color_btn.clicked.connect(self.choose_color)
        color_layout.addWidget(self.color_btn)

        self.color_presets = QComboBox()
        self.color_presets.addItems(["Personalizado", "Verde", "Blanco", "Amarillo", "Cyan", "Rojo"])
        self.color_presets.currentTextChanged.connect(self.apply_color_preset)
        color_layout.addWidget(self.color_presets)
        color_layout.addStretch()
        appearance_layout.addLayout(color_layout)

        appearance_group.setLayout(appearance_layout)
        layout.addWidget(appearance_group)

        alerts_group = self._build_alerts_group()
        layout.addWidget(alerts_group)

        # === Grupo: Sistema ===
        system_group = QGroupBox("Sistema")
        system_layout = QVBoxLayout()

        self.start_with_windows = QCheckBox("Iniciar con Windows")
        self.lock_position = QCheckBox("Bloquear posición")

        system_layout.addWidget(self.start_with_windows)
        system_layout.addWidget(self.lock_position)

        system_group.setLayout(system_layout)
        layout.addWidget(system_group)

        layout.addStretch()
        content_widget.setLayout(layout)
        scroll_area.setWidget(content_widget)
        root_layout.addWidget(scroll_area)

        buttons_layout = QHBoxLayout()

        save_btn = QPushButton("Guardar")
        save_btn.clicked.connect(self.save_settings)
        cancel_btn = QPushButton("Cancelar")
        cancel_btn.clicked.connect(self.reject)

        buttons_layout.addStretch()
        buttons_layout.addWidget(save_btn)
        buttons_layout.addWidget(cancel_btn)

        root_layout.addLayout(buttons_layout)
        self.setLayout(root_layout)

    def _build_alerts_group(self):
        alerts_group = QGroupBox("Alertas y límites")
        alerts_layout = QVBoxLayout()

        self.alerts_toggle_button = QToolButton()
        self.alerts_toggle_button.setText("Mostrar opciones de alertas")
        self.alerts_toggle_button.setCheckable(True)
        self.alerts_toggle_button.setChecked(False)
        self.alerts_toggle_button.setArrowType(Qt.ArrowType.RightArrow)
        self.alerts_toggle_button.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonTextBesideIcon)
        self.alerts_toggle_button.toggled.connect(self._set_alerts_expanded)
        alerts_layout.addWidget(self.alerts_toggle_button)

        self.alerts_content = QWidget()
        alerts_content_layout = QVBoxLayout()
        alerts_content_layout.setContentsMargins(0, 0, 0, 0)

        note = QLabel(
            "Aplica a GPU temp/uso, CPU temp/uso, RAM y FPS. "
            "Nivel 2 tiene prioridad y su sonido puede repetirse cada 10 segundos."
        )
        note.setWordWrap(True)
        alerts_content_layout.addWidget(note)

        for spec in ALERT_METRICS:
            alerts_content_layout.addWidget(self._create_metric_alert_group(spec))

        self.alerts_content.setLayout(alerts_content_layout)
        self.alerts_content.setVisible(False)
        alerts_layout.addWidget(self.alerts_content)
        alerts_group.setLayout(alerts_layout)
        return alerts_group

    def _set_alerts_expanded(self, expanded: bool):
        self.alerts_content.setVisible(expanded)
        self.alerts_toggle_button.setText(
            "Ocultar opciones de alertas" if expanded else "Mostrar opciones de alertas"
        )
        self.alerts_toggle_button.setArrowType(
            Qt.ArrowType.DownArrow if expanded else Qt.ArrowType.RightArrow
        )

    def _create_metric_alert_group(self, spec: dict):
        metric_key = spec["key"]
        metric_group = QGroupBox(spec["title"])
        metric_layout = QVBoxLayout()
        self._alert_editors[metric_key] = {}

        for level_name in ALERT_LEVEL_NAMES:
            editor_group = QGroupBox(ALERT_LEVEL_LABELS[level_name])
            editor_group.setCheckable(True)
            editor_group.setChecked(False)

            editor_layout = QVBoxLayout()

            threshold_layout = QHBoxLayout()
            threshold_layout.addWidget(QLabel("Comparación:"))
            comparison_combo = QComboBox()
            for comparison_key, label in COMPARISON_LABELS.items():
                comparison_combo.addItem(label, comparison_key)
            threshold_layout.addWidget(comparison_combo)

            threshold_layout.addWidget(QLabel("Umbral:"))
            threshold_spin = QDoubleSpinBox()
            threshold_spin.setDecimals(spec["decimals"])
            threshold_spin.setMinimum(spec["minimum"])
            threshold_spin.setMaximum(spec["maximum"])
            threshold_spin.setSingleStep(spec["step"])
            threshold_spin.setSuffix(spec["unit_suffix"])
            threshold_spin.setKeyboardTracking(False)
            threshold_layout.addWidget(threshold_spin)
            threshold_layout.addStretch()
            editor_layout.addLayout(threshold_layout)

            visual_layout = QHBoxLayout()
            visual_layout.addWidget(QLabel("Color:"))
            color_button = QPushButton()
            color_button.setFixedSize(60, 25)
            color_button.clicked.connect(
                lambda _checked=False, key=metric_key, level=level_name: self._choose_alert_color(key, level)
            )
            visual_layout.addWidget(color_button)
            blink_check = QCheckBox("Titilar")
            visual_layout.addWidget(blink_check)
            visual_layout.addStretch()
            editor_layout.addLayout(visual_layout)

            sound_layout = QHBoxLayout()
            sound_layout.addWidget(QLabel("Sonido:"))
            sound_combo = QComboBox()
            for sound_key, label in SOUND_MODE_LABELS.items():
                sound_combo.addItem(label, sound_key)
            sound_layout.addWidget(sound_combo)
            sound_layout.addStretch()
            editor_layout.addLayout(sound_layout)

            wav_layout = QHBoxLayout()
            wav_layout.addWidget(QLabel("Archivo WAV:"))
            wav_path_input = QLineEdit()
            wav_path_input.setPlaceholderText("Selecciona un archivo .wav")
            wav_layout.addWidget(wav_path_input)
            wav_button = QPushButton("Examinar...")
            wav_button.clicked.connect(
                lambda _checked=False, key=metric_key, level=level_name: self._browse_alert_wav(key, level)
            )
            wav_layout.addWidget(wav_button)
            editor_layout.addLayout(wav_layout)

            editor_group.setLayout(editor_layout)
            editor_group.toggled.connect(
                lambda _checked, key=metric_key, level=level_name: self._update_wav_controls(key, level)
            )
            sound_combo.currentIndexChanged.connect(
                lambda _index, key=metric_key, level=level_name: self._update_wav_controls(key, level)
            )

            self._alert_editors[metric_key][level_name] = {
                "group": editor_group,
                "comparison": comparison_combo,
                "threshold": threshold_spin,
                "color_button": color_button,
                "blink": blink_check,
                "sound_mode": sound_combo,
                "wav_path": wav_path_input,
                "wav_button": wav_button,
            }
            metric_layout.addWidget(editor_group)

        metric_group.setLayout(metric_layout)
        return metric_group

    def _set_alert_button_color(self, button: QPushButton, color: str):
        button.setProperty("alert_color", color)
        button.setStyleSheet(f"background-color: {color}; border: 1px solid #ccc;")

    def _set_combo_data(self, combo: QComboBox, value):
        for index in range(combo.count()):
            if combo.itemData(index) == value:
                combo.setCurrentIndex(index)
                return

    def _choose_alert_color(self, metric_key: str, level_name: str):
        editor = self._alert_editors[metric_key][level_name]
        current_color = editor["color_button"].property("alert_color") or "#FFFFFF"
        color = QColorDialog.getColor(
            QColor(current_color),
            self,
            f"Seleccionar color - {metric_key} {ALERT_LEVEL_LABELS[level_name]}",
        )
        if color.isValid():
            self._set_alert_button_color(editor["color_button"], color.name().upper())

    def _browse_alert_wav(self, metric_key: str, level_name: str):
        editor = self._alert_editors[metric_key][level_name]
        current_path = editor["wav_path"].text().strip()
        selected_path, _ = QFileDialog.getOpenFileName(
            self,
            "Seleccionar archivo WAV",
            current_path or "",
            "Archivos WAV (*.wav)",
        )
        if selected_path:
            editor["wav_path"].setText(selected_path)

    def _update_wav_controls(self, metric_key: str, level_name: str):
        editor = self._alert_editors[metric_key][level_name]
        enabled = editor["group"].isChecked() and editor["sound_mode"].currentData() == "wav"
        editor["wav_path"].setEnabled(enabled)
        editor["wav_button"].setEnabled(enabled)

    def _collect_alert_settings(self) -> dict:
        alerts = {}
        for spec in ALERT_METRICS:
            metric_key = spec["key"]
            alerts[metric_key] = {}
            for level_name in ALERT_LEVEL_NAMES:
                editor = self._alert_editors[metric_key][level_name]
                alerts[metric_key][level_name] = {
                    "enabled": editor["group"].isChecked(),
                    "comparison": editor["comparison"].currentData(),
                    "threshold": editor["threshold"].value(),
                    "color": editor["color_button"].property("alert_color") or "#FFFFFF",
                    "blink": editor["blink"].isChecked(),
                    "sound_mode": editor["sound_mode"].currentData(),
                    "wav_path": editor["wav_path"].text().strip(),
                }
        return alerts

    def _load_alert_settings(self, alerts_config):
        normalized = normalize_alerts_config(alerts_config)
        for spec in ALERT_METRICS:
            metric_key = spec["key"]
            for level_name in ALERT_LEVEL_NAMES:
                level_settings = normalized[metric_key][level_name]
                editor = self._alert_editors[metric_key][level_name]
                editor["group"].setChecked(level_settings["enabled"])
                self._set_combo_data(editor["comparison"], level_settings["comparison"])
                editor["threshold"].setValue(level_settings["threshold"])
                self._set_alert_button_color(editor["color_button"], level_settings["color"])
                editor["blink"].setChecked(level_settings["blink"])
                self._set_combo_data(editor["sound_mode"], level_settings["sound_mode"])
                editor["wav_path"].setText(level_settings["wav_path"])
                self._update_wav_controls(metric_key, level_name)

    def _format_city_result(self, result: dict) -> str:
        name = result.get("name", "")
        admin1 = result.get("admin1", "")
        country_code = result.get("country_code", "")
        country = result.get("country", "")
        parts = [name]
        if admin1:
            parts.append(admin1)
        if country_code:
            parts.append(country_code)
        elif country:
            parts.append(country)
        return ", ".join(parts)

    def _set_search_busy(self, busy: bool):
        self.city_search_btn.setEnabled(not busy)
        self.city_search_input.setEnabled(not busy)
        self.city_search_btn.setText("Buscando..." if busy else "Buscar")

    def _cleanup_city_search(self, request_id: int):
        self._active_city_searches.pop(request_id, None)

    def _start_city_search(
        self,
        query: str,
        preferred_lat: float | None = None,
        preferred_lon: float | None = None,
        show_errors: bool = True,
    ):
        self._search_request_id += 1
        request_id = self._search_request_id
        self._set_search_busy(True)

        worker = CitySearchWorker(
            request_id=request_id,
            query=query,
            preferred_lat=preferred_lat,
            preferred_lon=preferred_lon,
            show_errors=show_errors,
        )
        thread = QThread(self)
        worker.moveToThread(thread)
        thread.started.connect(worker.run)
        worker.finished.connect(self._on_city_search_finished)
        worker.error.connect(self._on_city_search_error)
        worker.finished.connect(thread.quit)
        worker.error.connect(thread.quit)
        worker.finished.connect(worker.deleteLater)
        worker.error.connect(worker.deleteLater)
        thread.finished.connect(thread.deleteLater)
        self._active_city_searches[request_id] = (thread, worker)
        thread.start()

    def _on_city_search_finished(
        self,
        request_id: int,
        results: list[dict],
        preferred_lat: float | None,
        preferred_lon: float | None,
        show_errors: bool,
    ):
        if request_id != self._search_request_id:
            self._cleanup_city_search(request_id)
            return
        self._set_search_busy(False)
        self._apply_city_results(results, preferred_lat, preferred_lon, show_errors)
        self._cleanup_city_search(request_id)

    def _on_city_search_error(self, request_id: int, message: str, show_errors: bool):
        if request_id != self._search_request_id:
            self._cleanup_city_search(request_id)
            return
        self._set_search_busy(False)
        self._apply_city_results([], show_errors=show_errors, error_message=message)
        self._cleanup_city_search(request_id)

    def _apply_city_results(
        self,
        results: list[dict],
        preferred_lat: float | None = None,
        preferred_lon: float | None = None,
        show_errors: bool = True,
        error_message: str | None = None,
    ) -> bool:
        if error_message or not results:
            self.city_select.blockSignals(True)
            self.city_select.clear()
            self.city_select.blockSignals(False)
            self.city_select.setEnabled(False)
            if show_errors:
                if error_message:
                    QMessageBox.warning(self, "Error", f"No se pudo buscar la ciudad: {error_message}")
                else:
                    QMessageBox.information(
                        self,
                        "Sin resultados",
                        "No se encontraron ciudades con ese nombre.",
                    )
            return False

        self.city_select.blockSignals(True)
        self.city_select.clear()
        for result in results:
            self.city_select.addItem(self._format_city_result(result), result)
        self.city_select.setEnabled(True)

        index = 0
        if preferred_lat is not None and preferred_lon is not None:
            for i, result in enumerate(results):
                if (
                    abs(result["latitude"] - preferred_lat) < 0.01
                    and abs(result["longitude"] - preferred_lon) < 0.01
                ):
                    index = i
                    break
        self.city_select.setCurrentIndex(index)
        self.city_select.blockSignals(False)
        self._apply_city_selection_data()
        return True

    def _apply_city_selection_data(self):
        data = self.city_select.currentData(Qt.ItemDataRole.UserRole)
        if not data:
            return
        self.lat_input.setText(f"{data['latitude']:.4f}")
        self.lon_input.setText(f"{data['longitude']:.4f}")
        self._fallback_city_data = {
            "name": data.get("name", ""),
            "latitude": data.get("latitude"),
            "longitude": data.get("longitude"),
        }

    def search_city(self):
        query = self.city_search_input.text().strip()
        if not query:
            QMessageBox.information(self, "Ciudad", "Escribe un nombre de ciudad para buscar.")
            return
        self._start_city_search(query)

    def on_city_selected(self, _index: int):
        self._apply_city_selection_data()
    
    def load_settings(self):
        """Carga la configuración actual"""
        saved_city = self.config.get("weather_city", "Martínez")
        saved_lat = self.config.get("weather_lat", -34.4921)
        saved_lon = self.config.get("weather_lon", -58.5077)
        self.city_search_input.setText(saved_city)
        self.lat_input.setText(str(saved_lat))
        self.lon_input.setText(str(saved_lon))
        self._fallback_city_data = {
            "name": saved_city,
            "latitude": saved_lat,
            "longitude": saved_lon,
        }
        if saved_city:
            self._start_city_search(saved_city, saved_lat, saved_lon, show_errors=False)
        else:
            self.city_select.setEnabled(False)

        self.show_gpu.setChecked(self.config.get("show_gpu", True))
        self.show_cpu.setChecked(self.config.get("show_cpu", True))
        self.show_fps.setChecked(self.config.get("show_fps", True))
        self.show_ram.setChecked(self.config.get("show_ram", True))
        self.show_weather.setChecked(self.config.get("show_weather", True))
        self.show_dollar.setChecked(self.config.get("show_dollar", True))

        opacity = int(self.config.get("normal_opacity", 0.9) * 100)
        self.opacity_slider.setValue(opacity)
        self.opacity_label.setText(f"{opacity}%")

        hover = int(self.config.get("hover_opacity", 0.1) * 100)
        self.hover_slider.setValue(hover)
        self.hover_label.setText(f"{hover}%")

        try:
            key = winreg.OpenKey(
                winreg.HKEY_CURRENT_USER,
                r"Software\Microsoft\Windows\CurrentVersion\Run",
                0,
                winreg.KEY_READ,
            )
            try:
                winreg.QueryValueEx(key, "VisualStats")
                self.start_with_windows.setChecked(True)
            except FileNotFoundError:
                self.start_with_windows.setChecked(False)
            winreg.CloseKey(key)
        except Exception:
            self.start_with_windows.setChecked(self.config.get("start_with_windows", False))

        self.lock_position.setChecked(self.config.get("lock_position", False))
        self.font_size_spin.setValue(self.config.get("font_size", 11))
        self.current_color = self.config.get("font_color", "#00FF00")
        self.color_btn.setStyleSheet(f"background-color: {self.current_color}; border: 1px solid #ccc;")

        color_presets_map = {
            "#00FF00": "Verde",
            "#FFFFFF": "Blanco",
            "#FFFF00": "Amarillo",
            "#00FFFF": "Cyan",
            "#FF0000": "Rojo",
        }
        preset = color_presets_map.get(self.current_color.upper(), "Personalizado")
        self.color_presets.blockSignals(True)
        self.color_presets.setCurrentText(preset)
        self.color_presets.blockSignals(False)

        self._load_alert_settings(self.config.get("alerts", {}))

    def choose_color(self):
        """Abre el diálogo de selección de color"""
        color = QColorDialog.getColor(QColor(self.current_color), self, "Seleccionar color del texto")
        if color.isValid():
            self.current_color = color.name()
            self.color_btn.setStyleSheet(f"background-color: {self.current_color}; border: 1px solid #ccc;")
            self.color_presets.blockSignals(True)
            self.color_presets.setCurrentText("Personalizado")
            self.color_presets.blockSignals(False)

    def apply_color_preset(self, preset_name):
        """Aplica un color predefinido"""
        presets = {
            "Verde": "#00FF00",
            "Blanco": "#FFFFFF",
            "Amarillo": "#FFFF00",
            "Cyan": "#00FFFF",
            "Rojo": "#FF0000",
        }
        if preset_name in presets:
            self.current_color = presets[preset_name]
            self.color_btn.setStyleSheet(f"background-color: {self.current_color}; border: 1px solid #ccc;")

    def _get_city_data_for_save(self) -> dict | None:
        city_data = self.city_select.currentData(Qt.ItemDataRole.UserRole)
        if city_data:
            return city_data
        if self._fallback_city_data:
            return self._fallback_city_data
        try:
            lat = float(self.lat_input.text())
            lon = float(self.lon_input.text())
        except ValueError:
            return None
        name = self.city_search_input.text().strip() or self.config.get("weather_city", "")
        if not name:
            name = "Ciudad"
        return {
            "name": name,
            "latitude": lat,
            "longitude": lon,
        }
    
    def save_settings(self):
        """Guarda la configuración"""
        city_data = self._get_city_data_for_save()
        if not city_data:
            QMessageBox.warning(self, "Error", "Selecciona una ciudad valida desde la busqueda.")
            return

        lat = city_data["latitude"]
        lon = city_data["longitude"]
        city_name = city_data["name"]
        alerts, alert_errors = validate_alerts_config(self._collect_alert_settings())
        if alert_errors:
            QMessageBox.warning(self, "Alertas", "\n".join(alert_errors))
            return

        start_with_windows = self.start_with_windows.isChecked()
        if getattr(sys, 'frozen', False):
            if not manage_startup_registry(start_with_windows):
                QMessageBox.warning(self, "Advertencia", "No se pudo modificar la configuración de inicio con Windows")

        settings = {
            "weather_city": city_name,
            "weather_lat": lat,
            "weather_lon": lon,
            "show_gpu": self.show_gpu.isChecked(),
            "show_cpu": self.show_cpu.isChecked(),
            "show_fps": self.show_fps.isChecked(),
            "show_ram": self.show_ram.isChecked(),
            "show_weather": self.show_weather.isChecked(),
            "show_dollar": self.show_dollar.isChecked(),
            "normal_opacity": self.opacity_slider.value() / 100,
            "hover_opacity": self.hover_slider.value() / 100,
            "font_size": self.font_size_spin.value(),
            "font_color": self.current_color,
            "alerts": alerts,
            "start_with_windows": start_with_windows,
            "lock_position": self.lock_position.isChecked(),
        }

        self.settings_changed.emit(settings)
        self.accept()


class TrayIcon(QSystemTrayIcon):
    """Ícono en el system tray con menú"""
    
    def __init__(self, overlay, config, parent=None):
        super().__init__(parent)
        self.overlay = overlay
        self.config = config
        
        # Crear ícono (intentar cargar desde archivo, fallback a generado)
        icon_path = get_icon_path()
        if os.path.exists(icon_path):
            self.setIcon(QIcon(icon_path))
        else:
            self.setIcon(create_default_icon())
        self.setToolTip("VisualStats")
        
        # Crear menú
        self.menu = QMenu()
        self.setup_menu()
        self.setContextMenu(self.menu)
        
        # Click en el ícono
        self.activated.connect(self.on_activated)
        
        # Mostrar
        self.show()

        # Monitor de eventos de energía (suspensión/reanudación)
        self._power_monitor = PowerEventMonitor()
        self._power_monitor.suspend_detected.connect(self._on_suspend)
        self._power_monitor.resume_detected.connect(self._on_resume)
        self._is_suspended = False
        self._resume_grace_until = 0.0  # Timestamp hasta cuando ignorar desconexiones
        self._grace_period_seconds = 60.0  # Segundos de gracia después de despertar
        self._suspend_gap_seconds = 20.0  # Detecta reanudación si hay un gap grande entre checks
        self._last_status_check_ts = 0.0

        # Monitorear estado de Afterburner para alertas
        self._last_afterburner_status = None
        self._pending_afterburner_status = None
        self._pending_status_count = 0
        self._debounce_checks_required = 3
        self._last_notification_ts = 0.0
        self._notification_cooldown_seconds = 600.0
        self.status_timer = QTimer(self)
        self.status_timer.timeout.connect(self.check_afterburner_status)
        self.status_timer.start(2000)
        self.check_afterburner_status()
    
    def setup_menu(self):
        """Configura el menú del tray"""
        # Mostrar/Ocultar overlay
        self.toggle_action = QAction("Ocultar Overlay", self.menu)
        self.toggle_action.triggered.connect(self.toggle_overlay)
        self.menu.addAction(self.toggle_action)
        
        self.menu.addSeparator()
        
        # Configuración
        config_action = QAction("⚙️ Configuración...", self.menu)
        config_action.triggered.connect(self.show_settings)
        self.menu.addAction(config_action)

        reset_position_action = QAction("Resetear posición", self.menu)
        reset_position_action.triggered.connect(self.reset_overlay_position)
        self.menu.addAction(reset_position_action)
        
        self.menu.addSeparator()
        
        # Acerca de
        about_action = QAction("ℹ️ Acerca de", self.menu)
        about_action.triggered.connect(self.show_about)
        self.menu.addAction(about_action)
        
        self.menu.addSeparator()
        
        # Cerrar
        quit_action = QAction("❌ Cerrar", self.menu)
        quit_action.triggered.connect(self.quit_app)
        self.menu.addAction(quit_action)

    def _on_suspend(self):
        """Llamado cuando Windows entra en suspensión"""
        self._is_suspended = True
        # Limpiar el estado para evitar notificaciones duplicadas al despertar
        self._last_afterburner_status = None
        self._pending_afterburner_status = None
        self._pending_status_count = 0
        self._last_status_check_ts = 0.0

    def _on_resume(self):
        """Llamado cuando Windows se reanuda de la suspensión"""
        self._is_suspended = False
        # Establecer período de gracia para que Afterburner tenga tiempo de reconectarse
        self._enter_grace_period("resume")

    def _enter_grace_period(self, reason: str):
        """Inicia un período de gracia y resetea el estado de notificaciones"""
        self._resume_grace_until = time.time() + self._grace_period_seconds
        self._pending_afterburner_status = None
        self._pending_status_count = 0
        self._last_afterburner_status = None
        print(
            f"[TrayIcon] Período de gracia de {self._grace_period_seconds}s "
            f"({reason})"
        )

    def _in_grace_period(self) -> bool:
        """Retorna True si estamos en el período de gracia post-reanudación"""
        return time.time() < self._resume_grace_until

    def check_afterburner_status(self):
        now = time.time()
        if self._last_status_check_ts > 0:
            gap = now - self._last_status_check_ts
            if gap >= self._suspend_gap_seconds:
                # Probable suspensión/reanudación sin evento de Windows
                self._enter_grace_period("gap")
                self._last_status_check_ts = now
                return
        self._last_status_check_ts = now

        status = getattr(self.overlay.stats, "status", None)
        if status is None:
            return
        
        # Ignorar cambios de estado durante suspensión o período de gracia
        if self._is_suspended or self._in_grace_period():
            return
        
        if status != self._pending_afterburner_status:
            self._pending_afterburner_status = status
            self._pending_status_count = 1
            return
        self._pending_status_count += 1
        if self._pending_status_count < self._debounce_checks_required:
            return

        if status == self._last_afterburner_status:
            return
        self._last_afterburner_status = status

        if status in ("disconnected", "incomplete"):
            if now - self._last_notification_ts < self._notification_cooldown_seconds:
                return
            self._last_notification_ts = now
            if status == "disconnected":
                self.showMessage(
                    "VisualStats",
                    "MSI Afterburner no esta en ejecucion. Temperaturas y GPU se mostraran como --.",
                    QSystemTrayIcon.MessageIcon.Warning,
                    5000,
                )
            else:
                self.showMessage(
                    "VisualStats",
                    "MSI Afterburner no entrega todos los sensores. Algunas lecturas se mostraran como --.",
                    QSystemTrayIcon.MessageIcon.Warning,
                    5000,
                )
    
    def on_activated(self, reason):
        """Maneja clics en el ícono"""
        if reason == QSystemTrayIcon.ActivationReason.Trigger:
            # Click izquierdo - mostrar menú
            self.menu.popup(self.geometry().center())
    
    def toggle_overlay(self):
        """Muestra/oculta el overlay"""
        if self.overlay.isVisible():
            self.overlay.hide()
            self.toggle_action.setText("Mostrar Overlay")
        else:
            self.overlay.show()
            self.toggle_action.setText("Ocultar Overlay")
    
    def show_settings(self):
        """Muestra el diálogo de configuración"""
        dialog = SettingsDialog(self.config)
        dialog.settings_changed.connect(self.apply_settings)
        dialog.exec()
    
    def apply_settings(self, settings: dict):
        """Aplica la configuración"""
        # Guardar en config
        for key, value in settings.items():
            self.config.set(key, value)
        self.config.save()
        
        # Aplicar cambios al overlay
        self.overlay.apply_settings(settings)

    def reset_overlay_position(self):
        """Mueve el overlay a una posición visible en el monitor principal."""
        self.overlay.reset_position_to_primary()
        self.toggle_action.setText("Ocultar Overlay")
        self.showMessage(
            "VisualStats",
            "El overlay se movio al monitor principal.",
            QSystemTrayIcon.MessageIcon.Information,
            3000,
        )
    
    def show_about(self):
        """Muestra información de la aplicación"""
        QMessageBox.about(
            None,
            "Acerca de VisualStats",
            f"<h2>VisualStats v{__version__}</h2>"
            "<p>Overlay de estadísticas del sistema</p>"
            "<p><b>Características:</b></p>"
            "<ul>"
            "<li>CPU y GPU (temperatura y uso)</li>"
            "<li>RAM y FPS</li>"
            "<li>Clima en tiempo real</li>"
            "<li>Cotización Dólar Blue</li>"
            "</ul>"
            "<p>Desarrollado con Python + PyQt6</p>"
            "<p><small>CPU/GPU temp requiere MSI Afterburner y FPS requiere RTSS.</small></p>"
            "<p><small>Destildar 'Bloquear posición' para mover el overlay</small></p>"
        )
    
    def quit_app(self):
        """Cierra la aplicación"""
        from PyQt6.QtWidgets import QApplication
        QApplication.quit()

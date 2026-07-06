"""
Módulo de configuración para VisualStats
Guarda y carga preferencias del usuario
"""

from copy import deepcopy
import json
import os
import tempfile
from pathlib import Path

from app.ui.alerts import build_default_alerts_config, normalize_alerts_config


class Config:
    """Maneja la configuración persistente de la aplicación"""
    
    def __init__(self):
        # Ubicación del archivo de configuración en AppData (persistente)
        appdata = os.environ.get('APPDATA', os.path.expanduser('~'))
        self.config_dir = Path(appdata) / "VisualStats"
        self.config_dir.mkdir(parents=True, exist_ok=True)
        self.config_file = self.config_dir / "config.json"
        
        # Valores por defecto
        self.defaults = {
            "position_x": 50,
            "position_y": 50,
            "normal_opacity": 0.9,
            "hover_opacity": 0.1,
            "transition_duration": 300,
            # Elementos visibles
            "show_gpu": True,
            "show_cpu": True,
            "show_fps": True,
            "show_ram": True,
            "show_weather": True,
            "show_dollar": True,
            # Ubicación clima
            "weather_city": "Martínez",
            "weather_lat": -34.4921,
            "weather_lon": -58.5077,
            # Apariencia
            "font_size": 11,
            "font_color": "#00FF00",
            # Sistema
            "start_with_windows": False,
            "lock_position": False,
            # Alertas por métrica
            "alerts": build_default_alerts_config(),
        }
        
        # Cargar configuración
        self.data = self._load()
    
    def _load(self) -> dict:
        """Carga la configuración desde el archivo"""
        if self.config_file.exists():
            try:
                with open(self.config_file, 'r', encoding='utf-8') as f:
                    loaded = json.load(f)
                    return self._merge_with_defaults(self.defaults, loaded)
            except Exception as e:
                print(f"Error cargando configuración: {e}")
        return deepcopy(self.defaults)

    def _merge_with_defaults(self, default_value, loaded_value, key: str | None = None):
        if isinstance(default_value, dict):
            if key == "alerts" or default_value is self.defaults.get("alerts"):
                return normalize_alerts_config(loaded_value)

            merged = deepcopy(default_value)
            if not isinstance(loaded_value, dict):
                return merged

            for child_key, child_default in default_value.items():
                merged[child_key] = self._merge_with_defaults(
                    child_default,
                    loaded_value.get(child_key),
                    child_key,
                )

            for child_key, value in loaded_value.items():
                if child_key not in merged:
                    merged[child_key] = value
            return merged

        return self._normalize_scalar(key, default_value, loaded_value)

    def _normalize_scalar(self, key: str | None, default_value, loaded_value):
        if loaded_value is None:
            return deepcopy(default_value)
        if isinstance(default_value, bool):
            return loaded_value if isinstance(loaded_value, bool) else deepcopy(default_value)
        if key in {"position_x", "position_y"}:
            return self._normalize_int(loaded_value, default_value, -100000, 100000)
        if key == "transition_duration":
            return self._normalize_int(loaded_value, default_value, 0, 5000)
        if key == "font_size":
            return self._normalize_int(loaded_value, default_value, 8, 24)
        if key == "normal_opacity":
            return self._normalize_float(loaded_value, default_value, 0.1, 1.0)
        if key == "hover_opacity":
            return self._normalize_float(loaded_value, default_value, 0.0, 0.5)
        if key == "weather_lat":
            return self._normalize_float(loaded_value, default_value, -90.0, 90.0)
        if key == "weather_lon":
            return self._normalize_float(loaded_value, default_value, -180.0, 180.0)
        if key == "font_color":
            return self._normalize_color(loaded_value, default_value)
        if key == "weather_city":
            if isinstance(loaded_value, str) and loaded_value.strip():
                return loaded_value.strip()
            return deepcopy(default_value)
        return loaded_value if isinstance(loaded_value, type(default_value)) else deepcopy(default_value)

    def _normalize_int(self, value, fallback: int, minimum: int, maximum: int) -> int:
        if isinstance(value, bool):
            return fallback
        try:
            normalized = int(value)
        except (TypeError, ValueError):
            return fallback
        if minimum <= normalized <= maximum:
            return normalized
        return fallback

    def _normalize_float(self, value, fallback: float, minimum: float, maximum: float) -> float:
        if isinstance(value, bool):
            return fallback
        try:
            normalized = float(value)
        except (TypeError, ValueError):
            return fallback
        if minimum <= normalized <= maximum:
            return normalized
        return fallback

    def _normalize_color(self, value, fallback: str) -> str:
        if isinstance(value, str):
            color = value.strip().upper()
            if len(color) == 7 and color.startswith("#"):
                if all(char in "0123456789ABCDEF" for char in color[1:]):
                    return color
        return fallback
    
    def save(self):
        """Guarda la configuración en el archivo"""
        temp_path = None
        try:
            self.config_dir.mkdir(parents=True, exist_ok=True)
            with tempfile.NamedTemporaryFile(
                "w",
                encoding="utf-8",
                dir=self.config_dir,
                prefix="config.",
                suffix=".tmp",
                delete=False,
            ) as f:
                temp_path = Path(f.name)
                json.dump(self.data, f, indent=2)
                f.write("\n")
                f.flush()
                os.fsync(f.fileno())
            os.replace(temp_path, self.config_file)
        except Exception as e:
            print(f"Error guardando configuración: {e}")
            if temp_path is not None:
                try:
                    Path(temp_path).unlink(missing_ok=True)
                except Exception:
                    pass
    
    def get(self, key: str, default=None):
        """Obtiene un valor de configuración"""
        return self.data.get(key, default if default is not None else self.defaults.get(key))
    
    def set(self, key: str, value):
        """Establece un valor de configuración"""
        if key == "alerts":
            self.data[key] = normalize_alerts_config(value)
            return
        self.data[key] = value
    
    def set_position(self, x: int, y: int):
        """Guarda la posición de la ventana"""
        self.data["position_x"] = x
        self.data["position_y"] = y
        self.save()
    
    def get_position(self) -> tuple:
        """Obtiene la posición guardada"""
        return (self.data["position_x"], self.data["position_y"])

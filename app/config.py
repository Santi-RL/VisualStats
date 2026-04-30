"""
Módulo de configuración para VisualStats
Guarda y carga preferencias del usuario
"""

from copy import deepcopy
import json
import os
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

    def _merge_with_defaults(self, default_value, loaded_value):
        if isinstance(default_value, dict):
            if default_value is self.defaults.get("alerts"):
                return normalize_alerts_config(loaded_value)

            merged = deepcopy(default_value)
            if not isinstance(loaded_value, dict):
                return merged

            for key, child_default in default_value.items():
                if key == "alerts":
                    merged[key] = normalize_alerts_config(loaded_value.get(key))
                else:
                    merged[key] = self._merge_with_defaults(child_default, loaded_value.get(key))

            for key, value in loaded_value.items():
                if key not in merged:
                    merged[key] = value
            return merged

        return loaded_value if loaded_value is not None else deepcopy(default_value)
    
    def save(self):
        """Guarda la configuración en el archivo"""
        try:
            with open(self.config_file, 'w', encoding='utf-8') as f:
                json.dump(self.data, f, indent=2)
        except Exception as e:
            print(f"Error guardando configuración: {e}")
    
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

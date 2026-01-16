"""
Módulo para obtener datos del clima
Usa la API gratuita de Open-Meteo (no requiere API key)
"""

import requests
from typing import Optional
import threading
import time


class WeatherService:
    """Servicio para obtener el clima de una ubicación"""
    
    # Coordenadas de Martínez, Buenos Aires
    DEFAULT_LAT = -34.4921
    DEFAULT_LON = -58.5077
    DEFAULT_CITY = "Martínez"
    
    def __init__(self, lat: float = None, lon: float = None, city: str = None):
        self.lat = lat if lat is not None else self.DEFAULT_LAT
        self.lon = lon if lon is not None else self.DEFAULT_LON
        self.city = city if city is not None else self.DEFAULT_CITY
        
        # Cache del clima
        self.current_temp: Optional[float] = None
        self.weather_code: Optional[int] = None
        self.last_update: float = 0
        self.update_interval = 600  # 10 minutos en segundos
        
        # Iniciar actualización en background
        self._start_background_update()

    def update_location(self, lat: float, lon: float, city: str):
        """Actualiza la ubicación y refresca el clima"""
        self.lat = lat
        self.lon = lon
        self.city = city
        self._fetch_weather()
    
    def _start_background_update(self):
        """Inicia un thread para actualizar el clima periódicamente"""
        def update_loop():
            while True:
                self._fetch_weather()
                time.sleep(self.update_interval)
        
        thread = threading.Thread(target=update_loop, daemon=True)
        thread.start()
        
        # Primera actualización inmediata
        threading.Thread(target=self._fetch_weather, daemon=True).start()
    
    def _fetch_weather(self):
        """Obtiene el clima desde la API"""
        try:
            url = (
                f"https://api.open-meteo.com/v1/forecast"
                f"?latitude={self.lat}"
                f"&longitude={self.lon}"
                f"&current=temperature_2m,weather_code"
                f"&timezone=America/Argentina/Buenos_Aires"
            )
            
            response = requests.get(url, timeout=10)
            response.raise_for_status()
            data = response.json()
            
            if "current" in data:
                self.current_temp = data["current"]["temperature_2m"]
                self.weather_code = data["current"]["weather_code"]
                self.last_update = time.time()
                print(f"✓ Clima actualizado: {self.current_temp}°C en {self.city}")
        except Exception as e:
            print(f"✗ Error obteniendo clima: {e}")
    
    def get_temperature(self) -> Optional[float]:
        """Retorna la temperatura actual en Celsius"""
        return self.current_temp
    
    def get_weather_icon(self) -> str:
        """Retorna un emoji según el código de clima"""
        if self.weather_code is None:
            return "🌡️"
        
        # Códigos WMO (World Meteorological Organization)
        code = self.weather_code
        
        if code == 0:
            return "☀️"  # Despejado
        elif code in [1, 2, 3]:
            return "⛅"  # Parcialmente nublado
        elif code in [45, 48]:
            return "🌫️"  # Niebla
        elif code in [51, 53, 55, 56, 57]:
            return "🌧️"  # Llovizna
        elif code in [61, 63, 65, 66, 67]:
            return "🌧️"  # Lluvia
        elif code in [71, 73, 75, 77]:
            return "❄️"  # Nieve
        elif code in [80, 81, 82]:
            return "🌦️"  # Chaparrones
        elif code in [85, 86]:
            return "🌨️"  # Nieve
        elif code in [95, 96, 99]:
            return "⛈️"  # Tormenta
        else:
            return "🌡️"
    
    def get_weather_description(self) -> str:
        """Retorna una descripción del clima"""
        if self.weather_code is None:
            return "..."
        
        code = self.weather_code
        descriptions = {
            0: "Despejado",
            1: "Mayormente despejado",
            2: "Parcialmente nublado",
            3: "Nublado",
            45: "Niebla",
            48: "Niebla helada",
            51: "Llovizna leve",
            53: "Llovizna",
            55: "Llovizna intensa",
            61: "Lluvia leve",
            63: "Lluvia",
            65: "Lluvia intensa",
            71: "Nieve leve",
            73: "Nieve",
            75: "Nieve intensa",
            80: "Chaparrón leve",
            81: "Chaparrón",
            82: "Chaparrón intenso",
            95: "Tormenta",
            96: "Tormenta con granizo",
            99: "Tormenta fuerte",
        }
        return descriptions.get(code, "Desconocido")
    
    def get_display_string(self) -> str:
        """Retorna string formateado para mostrar en el overlay"""
        if self.current_temp is None:
            return "🌡️  --°C"
        
        icon = self.get_weather_icon()
        temp = round(self.current_temp)
        return f"{icon} {temp:>3}°C"

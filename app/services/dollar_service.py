"""
Módulo para obtener cotización del dólar
Usa la API gratuita de DolarApi.com
"""

import requests
from typing import Optional
import threading
import time


class DollarService:
    """Servicio para obtener cotización del dólar blue"""
    
    API_URL = "https://dolarapi.com/v1/dolares/blue"
    
    def __init__(self):
        # Cache de cotización
        self.compra: Optional[float] = None
        self.venta: Optional[float] = None
        self.last_update: float = 0
        self.update_interval = 300  # 5 minutos en segundos
        
        # Iniciar actualización en background
        self._start_background_update()
    
    def _start_background_update(self):
        """Inicia un thread para actualizar la cotización periódicamente"""
        def update_loop():
            while True:
                self._fetch_dollar()
                time.sleep(self.update_interval)
        
        thread = threading.Thread(target=update_loop, daemon=True)
        thread.start()
        
        # Primera actualización inmediata
        threading.Thread(target=self._fetch_dollar, daemon=True).start()
    
    def _fetch_dollar(self):
        """Obtiene la cotización desde la API"""
        try:
            response = requests.get(self.API_URL, timeout=10)
            response.raise_for_status()
            data = response.json()
            
            self.compra = float(data["compra"])
            self.venta = float(data["venta"])
            self.last_update = time.time()
            
            promedio = self.get_promedio()
            print(f"✓ Dólar Blue actualizado: {self.compra}/{self.venta}/{promedio}")
        except Exception as e:
            print(f"✗ Error obteniendo dólar: {e}")
    
    def get_compra(self) -> Optional[float]:
        """Retorna el valor de compra"""
        return self.compra
    
    def get_venta(self) -> Optional[float]:
        """Retorna el valor de venta"""
        return self.venta
    
    def get_promedio(self) -> Optional[float]:
        """Retorna el promedio entre compra y venta"""
        if self.compra is not None and self.venta is not None:
            return round((self.compra + self.venta) / 2, 1)
        return None
    
    def get_display_string(self) -> str:
        """Retorna string formateado para mostrar en el overlay"""
        if self.compra is None or self.venta is None:
            return "USD  --/--/--"
        
        compra = int(self.compra)
        venta = int(self.venta)
        promedio = int(self.get_promedio())
        
        return f"USD  {compra}/{venta}/{promedio}"

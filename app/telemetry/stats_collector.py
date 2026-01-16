"""
Módulo para recolectar estadísticas del sistema

Fuentes:
1. MSI Afterburner (temperaturas, uso GPU)
2. RTSS (FPS)
3. psutil (uso CPU y RAM)
"""

# Para leer de MSI Afterburner
import time
import psutil

try:
    from .afterburner_reader import AfterburnerReader
    AFTERBURNER_AVAILABLE = True
except ImportError:
    AFTERBURNER_AVAILABLE = False

try:
    from .rtss_reader import RTSSReader
    RTSS_AVAILABLE = True
except ImportError:
    RTSS_AVAILABLE = False


class StatsCollector:
    STATUS_OK = "ok"
    STATUS_DISCONNECTED = "disconnected"
    STATUS_INCOMPLETE = "incomplete"

    def __init__(self):
        # Inicializar CPU percent (primera llamada siempre da 0)
        psutil.cpu_percent(interval=None)

        # Intentar conectar a MSI Afterburner primero
        self.afterburner = None
        if AFTERBURNER_AVAILABLE:
            self.afterburner = AfterburnerReader()
            if not self.afterburner.connected:
                self.afterburner = None
        # Intentar conectar a RTSS para FPS
        self.rtss = None
        if RTSS_AVAILABLE:
            self.rtss = RTSSReader()
            if not self.rtss.connected:
                self.rtss = None
        self.status = self.STATUS_DISCONNECTED
        self._last_connect_attempt = 0.0
        self._reconnect_interval = 5.0
        self._last_rtss_connect_attempt = 0.0
        self._rtss_reconnect_interval = 5.0

    def _ensure_afterburner(self) -> bool:
        if self.afterburner is not None and self.afterburner.connected:
            return True
        now = time.time()
        if now - self._last_connect_attempt < self._reconnect_interval:
            return False
        self._last_connect_attempt = now
        if AFTERBURNER_AVAILABLE:
            reader = AfterburnerReader()
            if reader.connected:
                self.afterburner = reader
                return True
        self.afterburner = None
        return False

    def _afterburner_connected(self) -> bool:
        return self._ensure_afterburner()

    def _ensure_rtss(self) -> bool:
        if self.rtss is not None and self.rtss.connected:
            return True
        now = time.time()
        if now - self._last_rtss_connect_attempt < self._rtss_reconnect_interval:
            return False
        self._last_rtss_connect_attempt = now
        if RTSS_AVAILABLE:
            reader = RTSSReader()
            if reader.connected:
                self.rtss = reader
                return True
        self.rtss = None
        return False

    def _rtss_connected(self) -> bool:
        return self._ensure_rtss()
    
    def get_cpu_temp(self) -> float | None:
        """Obtiene la temperatura del CPU"""
        if self._afterburner_connected():
            temp = self.afterburner.get_cpu_temp()
            if temp is not None and temp > 0:
                return temp
        return None
    
    def get_gpu_temp(self) -> float | None:
        """Obtiene la temperatura de la GPU"""
        if self._afterburner_connected():
            temp = self.afterburner.get_gpu_temp()
            if temp is not None and temp > 0:
                return temp
        return None
    
    def get_gpu_usage(self) -> float | None:
        """Obtiene el porcentaje de uso de la GPU"""
        if self._afterburner_connected():
            usage = self.afterburner.get_gpu_usage()
            if usage is not None and usage >= 0:
                return usage
        return None
    
    def get_ram_usage(self) -> float | None:
        """Obtiene el porcentaje de uso de RAM"""
        ram = psutil.virtual_memory().percent
        return round(ram, 1)
    
    def get_cpu_usage(self) -> float | None:
        """Obtiene el porcentaje de uso de CPU"""
        usage = psutil.cpu_percent()
        return usage
    
    def get_fps(self) -> float | None:
        """Obtiene los FPS (preferentemente desde RTSS)"""
        if self._rtss_connected():
            return self.rtss.get_fps()
        if self._afterburner_connected():
            fps = self.afterburner.get_framerate()
            if fps is not None and fps > 0:
                return fps
        return None
    
    def _update_status(self, stats: dict):
        if not self._afterburner_connected():
            self.status = self.STATUS_DISCONNECTED
            return
        required_keys = ("cpu_temp", "gpu_temp", "gpu_usage")
        if any(stats.get(key) is None for key in required_keys):
            self.status = self.STATUS_INCOMPLETE
            return
        self.status = self.STATUS_OK

    def get_all_stats(self) -> dict:
        """Retorna todas las estadísticas"""
        stats = {
            "cpu_temp": self.get_cpu_temp(),
            "cpu_usage": self.get_cpu_usage(),
            "gpu_temp": self.get_gpu_temp(),
            "gpu_usage": self.get_gpu_usage(),
            "ram": self.get_ram_usage(),
            "fps": self.get_fps(),
        }
        self._update_status(stats)
        return stats

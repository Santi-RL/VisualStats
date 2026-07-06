"""
Lector de datos de MSI Afterburner mediante Memoria Compartida (MAHM)

MSI Afterburner expone sus estadísticas a través de un archivo de memoria
compartida llamado "MAHMSharedMemory" que podemos leer directamente.
"""

import ctypes
import math
import time
from ctypes import Structure, c_uint32, c_float, c_char, sizeof, WinError
from ctypes import wintypes
import struct


# Constantes de Windows
FILE_MAP_READ = 0x0004
FLOAT32_MAX = 3.402823466e38

# Cargar kernel32.dll
kernel32 = ctypes.windll.kernel32

# Funciones de Windows para memoria compartida
OpenFileMappingW = kernel32.OpenFileMappingW
OpenFileMappingW.argtypes = [wintypes.DWORD, wintypes.BOOL, wintypes.LPCWSTR]
OpenFileMappingW.restype = wintypes.HANDLE

MapViewOfFile = kernel32.MapViewOfFile
MapViewOfFile.argtypes = [wintypes.HANDLE, wintypes.DWORD, wintypes.DWORD, wintypes.DWORD, ctypes.c_size_t]
MapViewOfFile.restype = ctypes.c_void_p

UnmapViewOfFile = kernel32.UnmapViewOfFile
UnmapViewOfFile.argtypes = [ctypes.c_void_p]
UnmapViewOfFile.restype = wintypes.BOOL

CloseHandle = kernel32.CloseHandle
CloseHandle.argtypes = [wintypes.HANDLE]
CloseHandle.restype = wintypes.BOOL


# Estructuras de datos de MAHM (MSI Afterburner Hardware Monitor)
class MAHM_SHARED_MEMORY_HEADER(Structure):
    """Header del bloque de memoria compartida de Afterburner"""
    _pack_ = 1
    _fields_ = [
        ("dwSignature", c_uint32),           # 'MAHM' signature
        ("dwVersion", c_uint32),             # Version
        ("dwHeaderSize", c_uint32),          # Header size
        ("dwNumEntries", c_uint32),          # Number of entries
        ("dwEntrySize", c_uint32),           # Size of each entry
        ("time", c_uint32),                  # Timestamp
    ]


class MAHM_SHARED_MEMORY_ENTRY(Structure):
    """Entrada individual de sensor en Afterburner"""
    _pack_ = 1
    _fields_ = [
        ("szSrcName", c_char * 260),         # Source name (GPU, CPU, etc.)
        ("szSrcUnits", c_char * 260),        # Units (°C, %, MHz, etc.)
        ("szLocalizedSrcName", c_char * 260),  # Localized name
        ("szLocalizedSrcUnits", c_char * 260), # Localized units
        ("szRecommendedFormat", c_char * 260), # Recommended format
        ("data", c_float),                   # Current value
        ("minLimit", c_float),               # Minimum limit
        ("maxLimit", c_float),               # Maximum limit
        ("dwFlags", c_uint32),               # Flags
    ]


class AfterburnerReader:
    """Lee datos de MSI Afterburner desde memoria compartida"""

    MAHM_SIGNATURE = 0x4D41484D  # 'MAHM' en little-endian
    SHARED_MEMORY_NAME = "MAHMSharedMemory"
    STALE_TIMEOUT = 3.0
    SHARED_MEMORY_SIZE = 1024 * 1024  # 1 MB debería ser suficiente
    MAX_SENSOR_ENTRIES = 1024
    MIN_HEADER_SIZE = sizeof(MAHM_SHARED_MEMORY_HEADER)
    MIN_ENTRY_SIZE = sizeof(MAHM_SHARED_MEMORY_ENTRY)

    def __init__(self):
        self.map_handle = None
        self.map_view = None
        self.connected = False
        self._last_header_time = None
        self._last_update_monotonic = None
        self._try_connect()

    def _try_connect(self):
        """Intenta conectar a la memoria compartida de Afterburner"""
        try:
            # Abrir el file mapping existente
            self.map_handle = OpenFileMappingW(FILE_MAP_READ, False, self.SHARED_MEMORY_NAME)

            if not self.map_handle:
                error = ctypes.get_last_error()
                print(f"✗ No se pudo abrir MSI Afterburner (error {error})")
                print("  Asegurate de que MSI Afterburner esté corriendo")
                return

            # Mapear la vista del archivo
            self.map_view = MapViewOfFile(self.map_handle, FILE_MAP_READ, 0, 0, 0)

            if not self.map_view:
                print("✗ No se pudo mapear memoria de Afterburner")
                CloseHandle(self.map_handle)
                self.map_handle = None
                return

            # Leer y verificar header
            header = MAHM_SHARED_MEMORY_HEADER.from_address(self.map_view)

            if header.dwSignature == self.MAHM_SIGNATURE:
                self.connected = True
                self._last_header_time = header.time
                self._last_update_monotonic = time.monotonic()
                print("✓ Conectado a MSI Afterburner")
            else:
                print("✗ Afterburner: Firma inválida")
                self._cleanup()

        except Exception as e:
            print(f"✗ Error conectando a MSI Afterburner: {e}")
            self._cleanup()

    def _cleanup(self):
        """Limpia recursos"""
        if self.map_view:
            UnmapViewOfFile(self.map_view)
            self.map_view = None
        if self.map_handle:
            CloseHandle(self.map_handle)
            self.map_handle = None
        self.connected = False
        self._last_header_time = None
        self._last_update_monotonic = None

    def _disconnect(self, reason: str):
        if self.connected:
            print(f"! MSI Afterburner desconectado ({reason})")
        self._cleanup()

    def _check_stale(self, header_time: int) -> bool:
        now = time.monotonic()
        if self._last_header_time is None:
            self._last_header_time = header_time
            self._last_update_monotonic = now
            return False
        if header_time != self._last_header_time:
            self._last_header_time = header_time
            self._last_update_monotonic = now
            return False
        if self._last_update_monotonic is None:
            self._last_update_monotonic = now
            return False
        if now - self._last_update_monotonic > self.STALE_TIMEOUT:
            self._disconnect("datos sin actualizar")
            return True
        return False

    def _validate_header(self, header: MAHM_SHARED_MEMORY_HEADER) -> bool:
        if header.dwHeaderSize < self.MIN_HEADER_SIZE:
            self._disconnect("header demasiado chico")
            return False
        if header.dwHeaderSize > self.SHARED_MEMORY_SIZE:
            self._disconnect("header fuera de rango")
            return False
        if header.dwEntrySize < self.MIN_ENTRY_SIZE:
            self._disconnect("entrada demasiado chica")
            return False
        if header.dwEntrySize > self.SHARED_MEMORY_SIZE:
            self._disconnect("entrada fuera de rango")
            return False
        if header.dwNumEntries > self.MAX_SENSOR_ENTRIES:
            self._disconnect("cantidad de sensores fuera de rango")
            return False
        entries_bytes = header.dwNumEntries * header.dwEntrySize
        if header.dwHeaderSize + entries_bytes > self.SHARED_MEMORY_SIZE:
            self._disconnect("tabla de sensores fuera de rango")
            return False
        return True

    def get_entries(self) -> list:
        """Obtiene todas las entradas de sensores"""
        if not self.connected or not self.map_view:
            return []

        entries = []
        try:
            # Leer header
            header = MAHM_SHARED_MEMORY_HEADER.from_address(self.map_view)
            if header.dwSignature != self.MAHM_SIGNATURE:
                self._disconnect("firma invalida")
                return []
            if self._check_stale(header.time):
                return []
            if not self._validate_header(header):
                return []

            # Leer cada entrada
            for i in range(header.dwNumEntries):
                offset = self.map_view + header.dwHeaderSize + (i * header.dwEntrySize)
                entry = MAHM_SHARED_MEMORY_ENTRY.from_address(offset)

                entries.append({
                    "name": entry.szSrcName.decode('utf-8', errors='ignore').strip('\x00'),
                    "value": entry.data,
                    "units": entry.szSrcUnits.decode('utf-8', errors='ignore').strip('\x00'),
                })
        except Exception as e:
            print(f"Error leyendo entradas: {e}")

        return entries

    def get_value(self, name_contains: str) -> float | None:
        """Busca un sensor por nombre parcial y retorna su valor"""
        entries = self.get_entries()
        name_lower = name_contains.lower()

        for entry in entries:
            if name_lower in entry["name"].lower():
                return entry["value"]
        return None

    def get_gpu_temp(self) -> float | None:
        """Obtiene temperatura de GPU"""
        # Buscar "GPU temperature" o similar
        val = self.get_value("GPU temperature")
        if val is not None:
            return val
        val = self.get_value("GPU temp")
        return val

    def get_cpu_temp(self) -> float | None:
        """Obtiene temperatura de CPU"""
        val = self.get_value("CPU temperature")
        if val is not None:
            return val
        val = self.get_value("CPU temp")
        return val

    def get_gpu_usage(self) -> float | None:
        """Obtiene uso de GPU"""
        val = self.get_value("GPU usage")
        return val

    def get_cpu_usage(self) -> float | None:
        """Obtiene uso de CPU"""
        val = self.get_value("CPU usage")
        return val

    def get_ram_usage(self) -> float | None:
        """Obtiene uso de RAM"""
        val = self.get_value("RAM usage")
        return val

    def get_framerate(self) -> float | None:
        """Obtiene FPS del juego actual (si hay uno corriendo)"""
        val = self.get_value("Framerate")
        if val is None:
            return None
        if not math.isfinite(val):
            return None
        if val >= FLOAT32_MAX * 0.99:
            return None
        if val <= 0:
            return None
        return val

    def get_all_stats(self) -> dict:
        """Obtiene todas las estadísticas principales"""
        return {
            "gpu_temp": self.get_gpu_temp(),
            "cpu_temp": self.get_cpu_temp(),
            "gpu_usage": self.get_gpu_usage(),
            "cpu_usage": self.get_cpu_usage(),
            "ram": self.get_ram_usage(),
            "fps": self.get_framerate(),
        }

    def list_all_sensors(self):
        """Lista todos los sensores disponibles (útil para debug)"""
        entries = self.get_entries()
        print(f"\n{'='*60}")
        print(f"Sensores disponibles en MSI Afterburner ({len(entries)} total):")
        print(f"{'='*60}")
        for entry in entries:
            print(f"  {entry['name']}: {entry['value']:.1f} {entry['units']}")
        print(f"{'='*60}\n")

    def __del__(self):
        """Cierra la conexión"""
        self._cleanup()

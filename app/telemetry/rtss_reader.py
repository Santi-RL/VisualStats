"""
RTSS shared memory reader for FPS.
"""

import ctypes
import math
import struct
from ctypes import wintypes


# Windows constants
FILE_MAP_READ = 0x0004

# RTSS shared memory constants
RTSS_SIGNATURE = 0x52545353  # 'RTSS' as DWORD (little-endian bytes: 'SSTR')
RTSS_SHARED_MEMORY_NAME = "RTSSSharedMemoryV2"
RTSS_HEADER_SIZE = 72

# App entry layout constants
APP_NAME_SIZE = 260
APP_ENTRY_MIN_SIZE = 284
APP_ENTRY_PID_OFFSET = 0
APP_ENTRY_NAME_OFFSET = 4
APP_ENTRY_FLAGS_OFFSET = APP_ENTRY_NAME_OFFSET + APP_NAME_SIZE
APP_ENTRY_TIME0_OFFSET = APP_ENTRY_FLAGS_OFFSET + 4
APP_ENTRY_TIME1_OFFSET = APP_ENTRY_TIME0_OFFSET + 4
APP_ENTRY_FRAMES_OFFSET = APP_ENTRY_TIME1_OFFSET + 4
APP_ENTRY_FRAMETIME_OFFSET = APP_ENTRY_FRAMES_OFFSET + 4

EXCLUDED_APP_NAMES = {
    "desktopoverlayhost.exe",
}

MAX_REASONABLE_FPS = 10000.0
RTSS_SHARED_MEMORY_SIZE = 1024 * 1024
RTSS_MAX_APP_ENTRIES = 1024


# Load kernel32.dll
kernel32 = ctypes.windll.kernel32

# Shared memory functions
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


class RTSSReader:
    """Read FPS from RTSS shared memory."""

    def __init__(self):
        self.map_handle = None
        self.map_view = None
        self.connected = False
        self._try_connect()

    def _try_connect(self):
        try:
            self.map_handle = OpenFileMappingW(FILE_MAP_READ, False, RTSS_SHARED_MEMORY_NAME)
            if not self.map_handle:
                print("? No se pudo abrir RTSS (no esta en ejecucion)")
                return

            self.map_view = MapViewOfFile(self.map_handle, FILE_MAP_READ, 0, 0, 0)
            if not self.map_view:
                print("? No se pudo mapear memoria de RTSS")
                CloseHandle(self.map_handle)
                self.map_handle = None
                return

            if not self._valid_signature():
                print("? RTSS: firma invalida")
                self._cleanup()
                return

            self.connected = True
            print("V Conectado a RTSS")
        except Exception as exc:
            print(f"? Error conectando a RTSS: {exc}")
            self._cleanup()

    def _cleanup(self):
        if self.map_view:
            UnmapViewOfFile(self.map_view)
            self.map_view = None
        if self.map_handle:
            CloseHandle(self.map_handle)
            self.map_handle = None
        self.connected = False

    def _disconnect(self, reason: str):
        if self.connected:
            print(f"! RTSS desconectado ({reason})")
        self._cleanup()

    def _valid_signature(self) -> bool:
        if not self.map_view:
            return False
        data = ctypes.string_at(self.map_view, 4)
        signature = struct.unpack_from("<I", data, 0)[0]
        return signature == RTSS_SIGNATURE

    def _read_header(self) -> dict | None:
        if not self.connected or not self.map_view:
            return None
        data = ctypes.string_at(self.map_view, RTSS_HEADER_SIZE)
        signature = struct.unpack_from("<I", data, 0)[0]
        if signature != RTSS_SIGNATURE:
            self._disconnect("firma invalida")
            return None

        version = struct.unpack_from("<I", data, 4)[0]
        app_entry_size = struct.unpack_from("<I", data, 8)[0]
        app_arr_offset = struct.unpack_from("<I", data, 12)[0]
        app_arr_size = struct.unpack_from("<I", data, 16)[0]
        last_foreground_pid = struct.unpack_from("<I", data, 68)[0]

        return {
            "version": version,
            "app_entry_size": app_entry_size,
            "app_arr_offset": app_arr_offset,
            "app_arr_size": app_arr_size,
            "last_foreground_pid": last_foreground_pid,
        }

    def _validate_header(self, header: dict) -> bool:
        entry_size = header["app_entry_size"]
        app_arr_offset = header["app_arr_offset"]
        app_arr_size = header["app_arr_size"]
        if entry_size < APP_ENTRY_MIN_SIZE:
            self._disconnect("entrada demasiado chica")
            return False
        if entry_size > RTSS_SHARED_MEMORY_SIZE:
            self._disconnect("entrada fuera de rango")
            return False
        if app_arr_offset < RTSS_HEADER_SIZE or app_arr_offset > RTSS_SHARED_MEMORY_SIZE:
            self._disconnect("offset de aplicaciones fuera de rango")
            return False
        if app_arr_size > RTSS_MAX_APP_ENTRIES:
            self._disconnect("cantidad de aplicaciones fuera de rango")
            return False
        entries_bytes = app_arr_size * entry_size
        if app_arr_offset + entries_bytes > RTSS_SHARED_MEMORY_SIZE:
            self._disconnect("tabla de aplicaciones fuera de rango")
            return False
        return True

    def _decode_name(self, raw: bytes) -> str:
        name = raw.split(b"\x00", 1)[0]
        return name.decode("utf-8", errors="ignore").strip().lower()

    def _calc_fps(self, time0: int, time1: int, frames: int, frame_time: int) -> float | None:
        if time0 == 0:
            return None
        if frame_time:
            fps = 1000000.0 / frame_time
        elif time1 > time0 and frames > 0:
            fps = 1000.0 * frames / (time1 - time0)
        else:
            return None
        if not math.isfinite(fps) or fps <= 0 or fps > MAX_REASONABLE_FPS:
            return None
        return fps

    def _read_app_entry(self, entry_ptr: int, entry_size: int) -> dict | None:
        if entry_size < APP_ENTRY_MIN_SIZE:
            return None
        data = ctypes.string_at(entry_ptr, APP_ENTRY_MIN_SIZE)
        pid = struct.unpack_from("<I", data, APP_ENTRY_PID_OFFSET)[0]
        if pid == 0:
            return None
        name_raw = data[APP_ENTRY_NAME_OFFSET:APP_ENTRY_NAME_OFFSET + APP_NAME_SIZE]
        name = self._decode_name(name_raw)
        if not name:
            return None
        time0 = struct.unpack_from("<I", data, APP_ENTRY_TIME0_OFFSET)[0]
        time1 = struct.unpack_from("<I", data, APP_ENTRY_TIME1_OFFSET)[0]
        frames = struct.unpack_from("<I", data, APP_ENTRY_FRAMES_OFFSET)[0]
        frame_time = struct.unpack_from("<I", data, APP_ENTRY_FRAMETIME_OFFSET)[0]
        fps = self._calc_fps(time0, time1, frames, frame_time)
        if fps is None:
            return None
        return {
            "pid": pid,
            "name": name,
            "fps": fps,
            "time1": time1,
        }

    def get_fps(self) -> float | None:
        header = self._read_header()
        if not header:
            return None
        if not self._validate_header(header):
            return None

        entry_size = header["app_entry_size"]
        if entry_size <= 0:
            return None

        app_arr_size = header["app_arr_size"]
        if app_arr_size <= 0:
            return None

        candidates = []
        for i in range(app_arr_size):
            entry_offset = header["app_arr_offset"] + (i * entry_size)
            entry = self._read_app_entry(self.map_view + entry_offset, entry_size)
            if not entry:
                continue
            if entry["name"] in EXCLUDED_APP_NAMES:
                continue
            candidates.append(entry)

        if not candidates:
            return None

        foreground_pid = header["last_foreground_pid"]
        if foreground_pid:
            for entry in candidates:
                if entry["pid"] == foreground_pid:
                    return entry["fps"]

        best = max(candidates, key=lambda item: (item["time1"], item["fps"]))
        return best["fps"]

    def __del__(self):
        self._cleanup()

# Project Log

## v0.9.4 (2026-01-16)

- En modo bloquear posicion, el overlay deja pasar todo el input del mouse (hover y clicks).

## v0.9.3 (2026-01-16)

- Al bloquear posicion, el overlay deja pasar clicks siempre y mantiene la transparencia hover.

## v0.9.2 (2026-01-16)

- Ajustado el inicio con Windows para evitar rutas sin comillas.
- Busqueda de ciudad asincronica y guardado sin bloqueo ante fallos de red.
- Preset de color "Verde" unificado y duracion de transicion configurable.
- Eliminados bloques de prueba en servicios y telemetria.

## v0.9.1 (2026-01-16)

- Mejorada la transparencia hover del overlay evitando parpadeos al activar click-through.

## v0.9.0 (2026-01-15)

### Primera versión pre-release
- Overlay funcional con CPU, GPU, RAM, FPS
- Servicios de clima (Open-Meteo) y dólar blue (DolarApi)
- Configuración persistente en %APPDATA%\VisualStats
- System tray con menú de configuración
- Inicio con Windows (pendiente de verificar)

### Cambios de estructura
- Renombrada carpeta `visualstats/` a `app/` para mayor claridad
- Agregado `app/__version__.py` como fuente única de versión
- Agregado `.gitignore` para excluir artefactos de build
- Eliminadas carpetas `__pycache__`

### Características técnicas
- Lector RTSS shared memory para FPS (sin Desktop Overlay Host)
- Lector MAHM shared memory para Afterburner
- Detección de datos obsoletos en Afterburner
- Reconexión automática a fuentes de datos

---

## Pre-release history

### 2026-01-15 (desarrollo inicial)
- Added RTSS shared memory FPS reader and removed Desktop Overlay Host dependency.
- Added Afterburner stale-data detection with disconnect log.
- Filtered invalid FPS sentinel values from MAHM.
- Reorganized source into a visualstats package with ui, telemetry, and services.
- Build scripts now use VisualStats.spec.
- Removed unused artifacts (libs, build, dist, __pycache__, config.json).

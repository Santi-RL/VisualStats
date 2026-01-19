# Registro de Cambios

## v0.9.5 (2026-01-19)

- Agregado monitor de eventos de energía de Windows (suspensión/reanudación).
- La notificación de Afterburner desconectado ya no aparece cuando Windows entra/sale de suspensión.
- Período de gracia de 10 segundos después de despertar para permitir reconexión automática.

## v0.9.4 (2026-01-16)

- En modo bloquear posición, el overlay deja pasar todo el input del mouse (hover y clicks).

## v0.9.3 (2026-01-16)

- Al bloquear posición, el overlay deja pasar clicks siempre y mantiene la transparencia hover.

## v0.9.2 (2026-01-16)

- Ajustado el inicio con Windows para evitar rutas sin comillas.
- Búsqueda de ciudad asincrónica y guardado sin bloqueo ante fallos de red.
- Preset de color "Verde" unificado y duración de transición configurable.
- Eliminados bloques de prueba en servicios y telemetría.

## v0.9.1 (2026-01-16)

- Mejorada la transparencia hover del overlay evitando parpadeos al activar click-through.

## v0.9.0 (2026-01-15)

### Primera versión pre-release
- Overlay funcional con CPU, GPU, RAM, FPS.
- Servicios de clima (Open-Meteo) y dólar blue (DolarApi).
- Configuración persistente en %APPDATA%\VisualStats.
- System tray con menú de configuración.
- Inicio con Windows (pendiente de verificar).

### Cambios de estructura
- Renombrada carpeta `visualstats/` a `app/` para mayor claridad.
- Agregado `app/__version__.py` como fuente única de versión.
- Agregado `.gitignore` para excluir artefactos de build.
- Eliminadas carpetas `__pycache__`.

### Características técnicas
- Lector RTSS shared memory para FPS (sin Desktop Overlay Host).
- Lector MAHM shared memory para Afterburner.
- Detección de datos obsoletos en Afterburner.
- Reconexión automática a fuentes de datos.

---

## Historial pre-release

### 2026-01-15 (desarrollo inicial)
- Agregado lector RTSS shared memory para FPS y eliminada la dependencia de Desktop Overlay Host.
- Agregada detección de datos obsoletos en Afterburner con registro de desconexión.
- Filtrados valores inválidos de FPS de MAHM.
- Reorganizado el código fuente en un paquete con ui, telemetry y services.
- Scripts de build ahora usan VisualStats.spec.
- Eliminados artefactos no utilizados (libs, build, dist, __pycache__, config.json).

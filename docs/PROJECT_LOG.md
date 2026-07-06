# Registro de Cambios

## v0.10.3 (2026-07-06)

- Corregida la persistencia de configuración para escribir `config.json` de forma atómica y evitar archivos truncados ante fallos.
- Agregada validación de escalares cargados desde configuración para posición, opacidades, fuente, color, banderas y coordenadas.
- Las alertas de FPS ahora ignoran valores no positivos, alineándose con el renderizado de `"--"`.
- Agregada validación defensiva de headers, tamaños, offsets y conteos en lectores MAHM y RTSS antes de leer entradas de memoria compartida.
- Evitado I/O de red síncrono al cambiar ubicación de clima y eliminadas requests iniciales duplicadas en servicios de clima y dólar.
- Documentado `.clawpatch/` como estado local de auditoría y agregado a `.gitignore` para evitar versionar reportes y metadatos de revisión.
## v0.10.2 (2026-04-30)

- Actualizada la guía `AGENTS.md` con stack, dependencias, verificación, telemetría, servicios externos, build, releases y criterios de trabajo para agentes.
- La sección "Alertas y límites" de la configuración ahora abre colapsada y puede desplegarse solo cuando se necesita editarla.

## v0.10.1 (2026-04-30)

- Agregada acción "Resetear posición" en el menú del system tray para mover el overlay a una posición segura del monitor principal.
- El overlay ahora valida al iniciar si la posición guardada sigue visible en alguna pantalla actual y se recupera automáticamente si quedó fuera de pantalla.

## v0.10.0 (2026-03-16)

- Agregado sistema de alertas por métrica para GPU temp/uso, CPU temp/uso, RAM y FPS.
- Cada métrica ahora soporta dos niveles configurables con umbral, dirección (`>=` / `<=`), color, titilar y sonido.
- Renderizado del overlay actualizado para aplicar alertas por fragmento sin colorear toda la línea.
- Nuevo helper de alertas para evaluación de reglas, prioridad de niveles y arbitraje de sonido crítico.
- Configuración ampliada con alertas persistentes y migración compatible para `config.json` existentes.
- Diálogo de configuración convertido a vista con scroll e incorporadas secciones de alertas por métrica.
- Soporte de sonido con beep del sistema o archivo WAV configurable, con fallback a beep si el WAV falla o falta.

## v0.9.7 (2026-02-05)

- Antispam de notificaciones de Afterburner al reanudar (período de gracia extendido, debounce y cooldown).
- Detección de suspensión/reanudación por gap de tiempo entre chequeos.

## v0.9.6 (2026-01-23)

- Tooltips por métrica con fuente de datos y aclaración breve en "Acerca de".
- Ícono global para ventanas configurado desde assets.
- Ícono del tray en modo compilado usa assets/icon.ico empaquetado.
- Reconstruido icon.ico con tamaños 16/32/64/128/256 para Windows.

## v0.9.5 (2026-01-19)

- Agregado monitor de eventos de energía de Windows (suspensión/reanudación).
- La notificación de Afterburner desconectado ya no aparece cuando Windows entra/sale de suspensión.
- Período de gracia de 10 segundos después de despertar para permitir reconexión automática.
- Reforzado el modo "siempre encima" con SetWindowPos (topmost) y re-aplicación periódica.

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

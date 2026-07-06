# Guía de agentes de VisualStats

## Instrucciones compartidas
- Este proyecto vive en `C:\Users\SANTI\Documents\Proyectos\VisualStats`.
- Antes de trabajar, revisar también `C:\Users\SANTI\Documents\Proyectos\AGENTS.md`.
- Si hay conflicto entre instrucciones, este `AGENTS.md` local tiene prioridad para VisualStats.

## Idioma y calidad
- Responder al usuario en español, salvo que pida explícitamente inglés.
- En textos de usuario, interfaz, documentación, changelog, README, PDFs o materiales finales en español, usar español profesional completo: tildes, `ñ`, signos de apertura (`¿`, `¡`) y puntuación correcta.
- No normalizar a ASCII textos finales en español. La política ASCII aplica solo a código, identificadores técnicos, comandos, rutas, nombres de archivo o formatos donde Unicode pueda causar problemas reales.
- Antes de entregar artefactos en español, revisar que no queden palabras sin tilde por normalización ASCII, especialmente: dirección, ejecución, gestión, evaluación, práctica, comunicación, regulación, presión, estándar, autonomía, decisión, líder, clínico, psicológico, semáforo, mañana.

## Flujo de trabajo de IA
- Antes de cualquier cambio que cree, mueva o elimine archivos, consultar `docs/PROJECT_STRUCTURE.md`.
- Si el cambio altera la estructura del proyecto, pedir aprobación al usuario; si se aplica, actualizar `docs/PROJECT_STRUCTURE.md`.
- Antes de cualquier cambio importante, revisar `docs/PROJECT_LOG.md`.
- Después de cambios importantes, actualizar `docs/PROJECT_LOG.md`.
- Para cambios medianos, preguntar al usuario si quiere registrarlos en `docs/PROJECT_LOG.md`.
- Saltar el log para cambios insignificantes como typos internos, comentarios menores o ajustes que no afecten comportamiento, estructura, build ni documentación operativa.

## Criterios de importancia
- Importante: cambios de comportamiento del overlay, telemetría, memoria compartida, APIs externas, persistencia de configuración, esquema de `config.json`, inicio con Windows, alertas, build, releases, estructura del proyecto o guía operativa para agentes.
- Mediano: retoques de UI/copy, mejoras de documentación no críticas, refactors locales sin cambio funcional, limpieza de código con bajo riesgo.
- Insignificante: correcciones ortográficas menores, comentarios aclaratorios o cambios puramente cosméticos sin impacto operativo.

## Resumen del proyecto
- VisualStats es un overlay de escritorio para Windows, escrito en Python + PyQt6, que reemplaza Desktop Overlay Host.
- Muestra estadísticas en vivo de CPU, GPU, RAM y FPS, más clima y cotización del dólar blue.
- Está pensado como una aplicación liviana, siempre encima, con system tray, configuración persistente y comportamiento tolerante a fallos.

## Objetivos funcionales
- Reemplazar Desktop Overlay Host con un overlay propio, liviano y siempre visible.
- Usar MSI Afterburner mediante memoria compartida MAHM para temperaturas de CPU/GPU y uso de GPU.
- Usar RTSS mediante memoria compartida para FPS, sin depender de Desktop Overlay Host.
- Usar `psutil` para uso de CPU y RAM.
- Mantener la UI responsiva y mostrar `"--"` cuando una fuente de datos falta, falla o devuelve datos inválidos.

## Stack y dependencias
- Plataforma objetivo: Windows 10/11 de 64 bits.
- Runtime de desarrollo: Python 3.10+ dentro de `.venv`.
- UI: `PyQt6`.
- Métricas del sistema: `psutil`.
- HTTP: `requests`.
- Build: `PyInstaller` usando `VisualStats.spec`.
- Integraciones Win32: `ctypes`, `winreg`, memoria compartida, estilos de ventana y eventos de energía.
- Dependencias externas de usuario: MSI Afterburner y RivaTuner Statistics Server (RTSS).
- No hay `requirements.txt`, `pyproject.toml` ni suite automatizada de tests en el estado actual. No inventar comandos de test que no existan.
- Instalación mínima para desarrollo o build, si hay que recrear el entorno:

```powershell
py -3.10 -m venv .venv
.\.venv\Scripts\python.exe -m pip install PyQt6 psutil requests pyinstaller
```

## Ejecución y verificación
- Ejecutar en desarrollo siempre desde el venv:

```powershell
.\.venv\Scripts\python.exe main.py
```

- Ejecutar como administrador:

```powershell
.\run_admin.bat
```

- Verificación rápida de sintaxis para cambios Python:

```powershell
.\.venv\Scripts\python.exe -m compileall -q main.py app
```

- Verificación manual recomendada para cambios de UI o runtime:
  - iniciar la app desde el venv;
  - confirmar que aparece el overlay y el ícono del system tray;
  - abrir configuración desde el tray;
  - mostrar/ocultar el overlay;
  - bloquear/desbloquear posición y validar click-through;
  - usar “Resetear posición” si se tocó posicionamiento;
  - confirmar que fuentes faltantes se renderizan como `"--"`;
  - si MSI Afterburner/RTSS están activos, validar temperaturas, uso GPU y FPS.

## Comportamiento en runtime
- El overlay actualiza telemetría cada 1 segundo con `QTimer`.
- El titileo de alertas usa un timer de 500 ms.
- La posición bloqueada activa click-through para que el mouse atraviese el overlay.
- El overlay refuerza `topmost` periódicamente en Windows.
- La posición guardada se valida al iniciar; si quedó fuera de pantalla, se restaura al monitor principal.
- Afterburner con datos obsoletos se desconecta y registra el evento en consola.
- RTSS excluye `desktopoverlayhost.exe` y prefiere la app en foreground; si no hay foreground válido, usa el candidato más reciente.
- La UI no debe bloquearse por red, sensores, sleeps largos ni llamadas potencialmente lentas.

## Archivos clave
- `main.py`: entrypoint; crea `QApplication`, carga `Config`, muestra `StatsOverlay` y registra `TrayIcon`.
- `app/__version__.py`: versión única del proyecto. Es la fuente de verdad aunque README u otros textos queden desactualizados.
- `app/config.py`: configuración persistente en `%APPDATA%\VisualStats\config.json`, defaults y migración compatible.
- `app/ui/overlay.py`: ventana del overlay, layout, timers, renderizado, click-through, topmost, posición segura y aplicación de settings.
- `app/ui/tray_icon.py`: system tray, diálogo de configuración, búsqueda de ciudad, inicio con Windows, monitor de suspensión/reanudación y notificaciones.
- `app/ui/alerts.py`: reglas de alertas por métrica, normalización/validación, renderizado por segmento, titileo y sonido.
- `app/telemetry/stats_collector.py`: agregador de estadísticas, reconexión a Afterburner/RTSS y estado `ok` / `disconnected` / `incomplete`.
- `app/telemetry/afterburner_reader.py`: lector MAHM, validación de firma, lectura de sensores, desconexión por datos obsoletos y limpieza de handles.
- `app/telemetry/rtss_reader.py`: lector RTSS, parsing de entradas por proceso, cálculo de FPS y filtros de valores inválidos.
- `app/services/weather_service.py`: Open-Meteo forecast, cache en memoria y refresco en background cada 10 minutos.
- `app/services/dollar_service.py`: DolarApi dólar blue, cache en memoria y refresco en background cada 5 minutos.
- `assets/`: íconos fuente y `icon.ico` empaquetado.
- `screenshots/`: capturas usadas por README.
- `docs/PROJECT_LOG.md`: historial de cambios.
- `docs/PROJECT_STRUCTURE.md`: estructura esperada y reglas de ubicación.
- `build.ps1` / `build.bat`: build no interactiva.
- `VisualStats.spec`: configuración de PyInstaller; incluye `assets/icon.ico`.

## Configuración persistente
- La configuración vive en `%APPDATA%\VisualStats\config.json`.
- Al agregar claves nuevas, agregarlas primero a `Config.defaults`.
- Mantener migración compatible: configuraciones antiguas deben mezclarse con defaults y conservar claves desconocidas cuando sea razonable.
- Validar y normalizar estructuras anidadas, especialmente `alerts`.
- No romper configuraciones existentes por cambios de nombre de clave sin migración.
- No guardar secretos; actualmente no hay API keys.

## UI y threading
- Los widgets de PyQt deben modificarse desde el hilo principal.
- Para llamadas de red iniciadas desde la UI, usar `QThread`/worker como en la búsqueda de ciudad.
- Los servicios de clima y dólar ya usan threads daemon para refrescos periódicos; no llamar APIs externas dentro del ciclo de render de 1 segundo.
- Mantener textos visibles de la app en español correcto.
- Mantener el overlay compacto, legible y tolerante a valores faltantes.

## Telemetría y sensores
- No reintroducir dependencia de Desktop Overlay Host.
- Para MAHM y RTSS, validar firma, tamaños, límites razonables y valores no finitos antes de exponer métricas.
- Cerrar siempre handles y vistas de memoria compartida al desconectar o destruir lectores.
- Si una fuente no está disponible, devolver `None` y dejar que el overlay muestre `"--"`.
- CPU usage y RAM usage vienen de `psutil`; CPU temp depende de MSI Afterburner.
- FPS debe preferir RTSS y usar Afterburner solo como fallback.

## Servicios externos
- Open-Meteo no requiere API key. Forecast actual usa `temperature_2m` y `weather_code` con timezone `America/Argentina/Buenos_Aires`.
- La búsqueda de ciudad usa `https://geocoding-api.open-meteo.com/v1/search`.
- DolarApi usa `https://dolarapi.com/v1/dolares/blue`.
- Mantener timeouts explícitos en requests HTTP.
- En errores de red, registrar y conservar el último valor cacheado si existe; no bloquear ni cerrar la app.

## Alertas
- Las alertas aplican a `gpu_temp`, `gpu_usage`, `cpu_temp`, `cpu_usage`, `ram` y `fps`.
- Cada métrica tiene `level1` y `level2`; nivel 2 tiene mayor prioridad.
- Comparaciones soportadas: `gte` y `lte`.
- Sonidos soportados: `none`, `beep`, `wav`.
- Si un WAV falla, debe haber fallback a beep y reporte sin spam.
- Si se cambian métricas o reglas, actualizar `ALERT_METRICS`, defaults, normalización, validación, UI y renderizado juntos.

## Inicio con Windows y permisos
- `start_with_windows` modifica `HKCU\Software\Microsoft\Windows\CurrentVersion\Run`.
- El registro solo se modifica desde ejecutable compilado (`sys.frozen`); en desarrollo se informa y no se aplica.
- Comillar rutas de ejecutable con espacios.
- `run_admin.bat` usa elevación para mejorar compatibilidad con juegos/sensores y topmost.

## Versionado
- Usar Semantic Versioning: `MAJOR.MINOR.PATCH`.
- `MAJOR`: breaking changes o reescrituras importantes.
- `MINOR`: features nuevas compatibles hacia atrás.
- `PATCH`: bug fixes.
- La versión vive en `app/__version__.py`; no usar README ni nombre de release como fuente de verdad.
- Actualizar versión antes de cada build estable.
- Las entradas de `docs/PROJECT_LOG.md` deben agruparse bajo encabezados de versión, por ejemplo `## v1.0.0`.

## Build y releases
- Build:

```powershell
.\build.ps1
```

- Alternativa:

```powershell
.\build.bat
```

- `build.ps1` lee la versión desde `app/__version__.py`, corre `python -m PyInstaller VisualStats.spec --noconfirm`, renombra `dist\VisualStats.exe` a `dist\VisualStats-X.X.X.exe` y copia a `releases\VisualStats-X.X.X.exe`.
- `build.ps1` mantiene como máximo 3 ejecutables en `releases/`, ordenados por fecha de modificación.
- Antes de una build estable:
  1. actualizar `app/__version__.py`;
  2. actualizar `docs/PROJECT_LOG.md`;
  3. correr `.\build.ps1`;
  4. verificar `dist\VisualStats-X.X.X.exe`;
  5. verificar `releases\VisualStats-X.X.X.exe` si el archivo no estaba en uso.
- Releases estables se guardan en `releases/` con nombre `VisualStats-X.X.X.exe`.
- Patches como `X.X.1`, `X.X.2` pueden sobrescribirse cuando corresponda.
- Al publicar un nuevo minor/major, limpiar patch releases antiguos si exceden la política de últimos 3 estables.

## Estructura y artefactos locales
- Ubicar UI y comportamiento de ventanas en `app/ui`.
- Ubicar reglas y renderizado de alertas en `app/ui/alerts.py`.
- Ubicar lectores de hardware/FPS en `app/telemetry`.
- Ubicar servicios de red en `app/services`.
- Mantener configuración en `app/config.py`.
- Mantener versión en `app/__version__.py`.
- Guardar íconos e imágenes en `assets/`.
- Guardar capturas de documentación en `screenshots/`.
- Guardar documentación en `docs/`.
- No commitear `build/`, `dist/`, `__pycache__/` ni `.venv/`.
- `releases/` sí contiene ejecutables estables del proyecto, con máximo 3.

## Herramientas de revisión y seguridad
- Usar `security-best-practices` solo ante pedido explícito de revisión de seguridad o cuando cambios de código toquen persistencia de configuración, rutas de filesystem, servicios de red, APIs externas, telemetría de procesos/sistema o datos de usuario.
- Usar `autoreview` como cierre para cambios de código no triviales después de correr la verificación local relevante. Verificar cada hallazgo contra el código real antes de aplicar fixes.
- Omitir estas herramientas para cambios solo de documentación o housekeeping de releases, salvo pedido explícito del usuario.
- Usar `clawpatch` global (`C:\Users\SANTI\AppData\Roaming\npm\clawpatch.cmd`) solo para auditorías deliberadas de mantenimiento/backlog. Revisar también la política compartida en `C:\Users\SANTI\Documents\Proyectos\AGENTS.md`.
- Flujo base de `clawpatch`: `clawpatch status`, `clawpatch map`, `clawpatch review --limit <n>` y `clawpatch report`.
- `clawpatch fix --finding <id>` requiere worktree limpio y confirmación explícita.

## Troubleshooting esperado
- Si GPU/CPU temp o GPU usage muestran `"--"`, comprobar que MSI Afterburner esté corriendo y tenga sensores habilitados en Monitoring.
- Si FPS muestra `"--"`, comprobar que RTSS esté corriendo, que la app/juego esté detectada y que haya una entrada válida en la memoria compartida.
- Si clima o dólar muestran `"--"`, revisar conexión a internet o disponibilidad de APIs.
- Si el overlay no queda encima de juegos, probar ejecución como administrador.
- Si el overlay queda fuera de pantalla, usar “Resetear posición” desde el system tray.
- Si una notificación de Afterburner aparece al reanudar Windows, revisar períodos de gracia, debounce y cooldown en `TrayIcon`.

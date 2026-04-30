# VisualStats Agents Guide

## AI workflow (read first)
- Before any change that creates, moves, or deletes files, consult docs/PROJECT_STRUCTURE.md.
- If the change would alter the structure, ask the user first; if approved and applied, update docs/PROJECT_STRUCTURE.md.
- Before any important change, review docs/PROJECT_LOG.md.
- After changes: always update docs/PROJECT_LOG.md for important changes, skip insignificant changes, and ask the user for medium-importance changes.

## Project summary
VisualStats is a Windows PyQt6 desktop overlay that replaces Desktop Overlay Host. It shows live system stats (CPU, GPU, RAM, FPS) plus weather and USD blue exchange info.

## Goals
- Replace Desktop Overlay Host with a lightweight always-on-top overlay.
- Use MSI Afterburner (MAHM shared memory) for CPU/GPU temps and GPU usage.
- Use RTSS shared memory for FPS (no Desktop Overlay Host required).
- Use psutil for CPU and RAM usage.
- Keep UI responsive and fail safe (show "--" when data is missing).

## Runtime behavior
- Overlay updates once per second.
- Afterburner stale data triggers disconnect and console log.
- RTSS FPS excludes DesktopOverlayHost and prefers the foreground app.

## Key files (what each one does)
- main.py: entrypoint, creates overlay and tray icon.
- app/config.py: persistent config in %APPDATA%\VisualStats\config.json.
- app/ui/overlay.py: overlay window, layout, and update loop.
- app/ui/tray_icon.py: tray icon, settings dialog, and notifications.
- app/telemetry/afterburner_reader.py: MAHM shared memory reader.
- app/telemetry/rtss_reader.py: RTSS shared memory FPS reader.
- app/telemetry/stats_collector.py: aggregates all stats and reconnection logic.
- app/services/weather_service.py: Open-Meteo weather fetch + cache.
- app/services/dollar_service.py: DolarApi USD blue fetch + cache.

## Docs
- docs/PROJECT_LOG.md: change log for changes, fixes, and optimizations.
- docs/PROJECT_STRUCTURE.md: structure rules and file placement guidance.

## Language
- Always respond to the user in Spanish unless they explicitly request English.

## Versioning
- Use Semantic Versioning: MAJOR.MINOR.PATCH (e.g., 1.0.0)
  - MAJOR: breaking changes or major rewrites
  - MINOR: new features, backwards compatible
  - PATCH: bug fixes only
- Version is stored in app/__version__.py (single source of truth)
- Update version before each stable build
- PROJECT_LOG.md entries must be grouped under version headers (e.g., ## v1.0.0)

## Build/run
- Run (dev, siempre desde venv): .\.venv\Scripts\python.exe main.py
- Run as admin: run_admin.bat
- Build: build.ps1 or build.bat (uses VisualStats.spec)

## Build process
1. Update version in app/__version__.py
2. Update docs/PROJECT_LOG.md with changes under the new version header
3. Run build.ps1 (or build.bat)
4. Output: dist/VisualStats-X.X.X.exe
5. Keep only the last 3 stable releases in releases/ folder
6. Delete patch versions when a new minor/major is released

## Releases folder
- Store stable releases in releases/ folder (create if needed)
- Keep maximum 3 stable versions
- Naming: VisualStats-X.X.X.exe
- Patches (X.X.1, X.X.2) can be overwritten

## Notes
- Requires MSI Afterburner + RTSS for full metrics.
- Missing sources are rendered as "--".

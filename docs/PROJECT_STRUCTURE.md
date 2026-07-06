# Project Structure

This layout keeps responsibilities separated and makes new files easy to place.

## Directory layout
- AGENTS.md
- .gitignore
- .clawpatch/
  - (local clawpatch audit state, not committed)
- docs/
  - PROJECT_LOG.md
  - PROJECT_STRUCTURE.md
- app/
  - __init__.py
  - __version__.py
  - config.py
  - ui/
    - alerts.py
    - overlay.py
    - tray_icon.py
  - telemetry/
    - afterburner_reader.py
    - rtss_reader.py
    - stats_collector.py
  - services/
    - weather_service.py
    - dollar_service.py
- assets/
  - icon.ico
  - (source PNG files)
- releases/
  - (stable .exe files, max 3)
- main.py
- build.ps1
- build.bat
- run_admin.bat
- VisualStats.spec

## Placement rules
- UI and window behavior goes in app/ui.
- Alert rules, alert evaluation, and alert rendering helpers go in app/ui.
- Hardware and FPS readers go in app/telemetry.
- Network-backed info (weather, USD) goes in app/services.
- App config logic stays in app/config.py.
- Version info stays in app/__version__.py (single source of truth).
- Icons and images go in assets/.
- Docs go in docs/.
- Stable releases go in releases/ (keep max 3).
- Build outputs (build/, dist/, __pycache__/ ) are local artifacts and should not be committed.
- .venv is local to each machine.
- .clawpatch is local clawpatch audit state and should not be committed.

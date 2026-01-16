@echo off
:: Script para ejecutar VisualStats como Administrador
:: (Necesario para leer temperaturas reales del CPU)

cd /d "%~dp0"
powershell -Command "Start-Process -FilePath '.venv\Scripts\python.exe' -ArgumentList 'main.py' -Verb RunAs"

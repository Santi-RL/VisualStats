@echo off
REM Script para compilar VisualStats

echo.
echo ==========================================
echo Compilando VisualStats...
echo ==========================================
echo.

REM Activar el entorno virtual
call .venv\Scripts\activate.bat

REM Compilar
pyinstaller VisualStats.spec

echo.
echo ==========================================
echo ¡Compilación completada!
echo El ejecutable está en: dist\VisualStats.exe
echo ==========================================
echo.

pause

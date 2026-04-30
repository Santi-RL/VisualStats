@echo off
REM Wrapper simple para la build no interactiva

powershell -ExecutionPolicy Bypass -File "%~dp0build.ps1"
exit /b %errorlevel%

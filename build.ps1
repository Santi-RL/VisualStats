# Script para compilar VisualStats automáticamente

Write-Host "==========================================" -ForegroundColor Green
Write-Host "Compilando VisualStats..." -ForegroundColor Green
Write-Host "==========================================" -ForegroundColor Green

# Activar el entorno virtual
& .\.venv\Scripts\Activate.ps1

# Leer versión desde app/__version__.py
$versionFile = Get-Content "app/__version__.py" -Raw
if ($versionFile -match '__version__\s*=\s*"([^"]+)"') {
    $version = $matches[1]
} else {
    Write-Host "Error: No se pudo leer la versión desde app/__version__.py" -ForegroundColor Red
    Read-Host "Presiona Enter para cerrar"
    exit 1
}

Write-Host "Versión detectada: $version" -ForegroundColor Cyan

# Compilar
pyinstaller VisualStats.spec

# Renombrar ejecutable con versión
$oldPath = "dist\VisualStats.exe"
$newPath = "dist\VisualStats-$version.exe"

if (Test-Path $oldPath) {
    if (Test-Path $newPath) {
        Remove-Item $newPath -Force
    }
    Rename-Item -Path $oldPath -NewName "VisualStats-$version.exe"
    Write-Host ""
    Write-Host "==========================================" -ForegroundColor Green
    Write-Host "¡Compilación completada!" -ForegroundColor Green
    Write-Host "El ejecutable está en: $newPath" -ForegroundColor Green
    Write-Host "==========================================" -ForegroundColor Green
} else {
    Write-Host "Error: No se encontró el ejecutable compilado" -ForegroundColor Red
}

# Esperar a que el usuario presione una tecla antes de cerrar
Read-Host "Presiona Enter para cerrar"

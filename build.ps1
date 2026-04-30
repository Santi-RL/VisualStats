# Script para compilar VisualStats de forma no interactiva.

$ErrorActionPreference = "Stop"

$pythonExe = ".\.venv\Scripts\python.exe"
$specFile = "VisualStats.spec"
$versionFilePath = "app\__version__.py"
$distDir = "dist"
$releasesDir = "releases"

Write-Host "==========================================" -ForegroundColor Green
Write-Host "Compilando VisualStats..." -ForegroundColor Green
Write-Host "==========================================" -ForegroundColor Green

if (!(Test-Path $pythonExe)) {
    throw "No se encontró $pythonExe"
}

if (!(Test-Path $specFile)) {
    throw "No se encontró $specFile"
}

$versionFile = Get-Content $versionFilePath -Raw
if ($versionFile -match '__version__\s*=\s*"([^"]+)"') {
    $version = $matches[1]
} else {
    throw "No se pudo leer la versión desde $versionFilePath"
}

$sourceExe = Join-Path $distDir "VisualStats.exe"
$versionedExeName = "VisualStats-$version.exe"
$versionedExePath = Join-Path $distDir $versionedExeName
$releaseExePath = Join-Path $releasesDir $versionedExeName

Write-Host "Versión detectada: $version" -ForegroundColor Cyan

& $pythonExe -m PyInstaller $specFile --noconfirm

if (!(Test-Path $sourceExe)) {
    throw "No se encontró el ejecutable compilado en $sourceExe"
}

if (Test-Path $versionedExePath) {
    Remove-Item $versionedExePath -Force
}

Rename-Item -Path $sourceExe -NewName $versionedExeName

if (!(Test-Path $releasesDir)) {
    New-Item -ItemType Directory -Path $releasesDir | Out-Null
}

$releaseCopyOk = $true
try {
    Copy-Item -Path $versionedExePath -Destination $releaseExePath -Force
} catch {
    $releaseCopyOk = $false
    Write-Warning "No se pudo actualizar $releaseExePath porque el archivo está en uso. La build en dist quedó lista."
}

$releaseFiles = Get-ChildItem $releasesDir -Filter "VisualStats-*.exe" | Sort-Object LastWriteTime -Descending
if ($releaseFiles.Count -gt 3) {
    $releaseFiles | Select-Object -Skip 3 | Remove-Item -Force
}

Write-Host ""
Write-Host "==========================================" -ForegroundColor Green
Write-Host "¡Compilación completada!" -ForegroundColor Green
Write-Host "Dist: $versionedExePath" -ForegroundColor Green
if ($releaseCopyOk) {
    Write-Host "Release: $releaseExePath" -ForegroundColor Green
} else {
    Write-Host "Release: pendiente (archivo en uso)" -ForegroundColor Yellow
}
Write-Host "==========================================" -ForegroundColor Green

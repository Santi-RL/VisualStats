# VisualStats

<p align="center">
  <img src="assets/Icono128x128.png" alt="VisualStats Logo" width="128" height="128">
</p>

<p align="center">
  <strong>Overlay de escritorio para Windows que muestra estadísticas del sistema en tiempo real</strong>
</p>

<p align="center">
  <img src="https://img.shields.io/badge/version-0.9.4-blue.svg" alt="Version">
  <img src="https://img.shields.io/badge/platform-Windows-lightgrey.svg" alt="Platform">
  <img src="https://img.shields.io/badge/python-3.10+-green.svg" alt="Python">
  <img src="https://img.shields.io/badge/license-MIT-orange.svg" alt="License">
</p>

---

## 📋 Descripción

VisualStats es un overlay ligero y siempre visible para Windows que muestra información del sistema en tiempo real:

- **🎮 GPU**: Temperatura y uso (vía MSI Afterburner)
- **🖥️ CPU**: Temperatura y uso
- **📊 FPS**: Frames por segundo del juego/aplicación activa (vía RTSS)
- **💾 RAM**: Uso de memoria
- **🌤️ Clima**: Temperatura y condición actual de tu ubicación
- **💵 Dólar Blue**: Cotización actual del dólar blue (Argentina)

## ✨ Características

- 🪟 **Siempre visible**: Se mantiene encima de todas las ventanas
- 🎨 **Transparente**: Fondo translúcido que no interfiere con tu trabajo
- 🖱️ **Click-through**: Al bloquear posición, los clicks pasan a través del overlay
- ⚡ **Bajo consumo**: Actualización cada segundo sin impacto en el rendimiento
- 💾 **Configuración persistente**: Guarda tu posición, colores y preferencias
- 🔧 **Personalizable**: Color, tamaño de fuente, opacidad y elementos visibles
- 📍 **Arrastrable**: Posiciónalo donde quieras en tu pantalla

## 📸 Capturas

<p align="center">
  <img src="screenshots/overlay-preview.png" alt="Vista del overlay" width="300">
</p>

<p align="center">
  <img src="screenshots/settings-preview.png" alt="Configuración" width="400">
</p>

## 🔧 Requisitos

### Software requerido

| Software | Descripción | Descarga |
|----------|-------------|----------|
| **MSI Afterburner** | Necesario para métricas de GPU y temperatura de CPU | [Descargar](https://www.msi.com/Landing/afterburner/graphics-cards) |
| **RTSS** | RivaTuner Statistics Server (incluido con Afterburner) | Se instala junto con Afterburner |

### Configuración de MSI Afterburner

1. Abre MSI Afterburner
2. Ve a **Settings** (⚙️) → **Monitoring**
3. Activa las casillas para:
   - GPU temperature
   - GPU usage
   - CPU temperature
   - CPU usage
4. Asegúrate de que estén marcadas como **"Show in On-Screen Display"**

### Sistema

- Windows 10/11 (64-bit)
- Python 3.10+ (solo para desarrollo)

## 🚀 Instalación

### Opción 1: Ejecutable (Recomendado)

1. Descarga la última versión desde [Releases](https://github.com/Santi-RL/VisualStats/releases)
2. Ejecuta `VisualStats-X.X.X.exe`
3. (Opcional) Ejecuta como administrador para mejores permisos

### Opción 2: Desde el código fuente

```bash
# Clonar el repositorio
git clone https://github.com/Santi-RL/VisualStats.git
cd VisualStats

# Crear entorno virtual (opcional pero recomendado)
python -m venv .venv
.venv\Scripts\activate

# Instalar dependencias
pip install PyQt6 psutil requests

# Ejecutar
python main.py
```

## 📖 Uso

### Controles básicos

| Acción | Resultado |
|--------|-----------|
| **Click derecho en el overlay** | Abre menú contextual |
| **Arrastrar** | Mueve el overlay (si no está bloqueado) |
| **Click en el icono del tray** | Muestra/oculta el overlay |

### Menú del System Tray

- **Mostrar/Ocultar**: Alterna la visibilidad del overlay
- **Bloquear posición**: Fija el overlay y activa click-through
- **Elementos visibles**: Elige qué estadísticas mostrar
- **Configuración**: Ajusta colores, opacidad, ubicación del clima
- **Iniciar con Windows**: Ejecuta automáticamente al iniciar sesión
- **Salir**: Cierra la aplicación

### Configuración

La configuración se guarda automáticamente en:
```
%APPDATA%\VisualStats\config.json
```

## 🏗️ Estructura del proyecto

```
VisualStats/
├── main.py                 # Punto de entrada
├── app/
│   ├── config.py          # Configuración persistente
│   ├── ui/
│   │   ├── overlay.py     # Ventana del overlay
│   │   └── tray_icon.py   # Icono del system tray
│   ├── telemetry/
│   │   ├── afterburner_reader.py  # Lectura de MAHM shared memory
│   │   ├── rtss_reader.py         # Lectura de RTSS shared memory
│   │   └── stats_collector.py     # Agregador de estadísticas
│   └── services/
│       ├── weather_service.py     # API de clima (Open-Meteo)
│       └── dollar_service.py      # API de dólar (DolarApi)
├── assets/                 # Iconos
├── docs/                   # Documentación
└── build.ps1              # Script de compilación
```

## 🔨 Compilación

Para generar el ejecutable:

```powershell
# PowerShell
.\build.ps1

# O con batch
build.bat
```

El ejecutable se generará en `dist/VisualStats-X.X.X.exe`

### Requisitos para compilar

```bash
pip install pyinstaller PyQt6 psutil requests
```

## 🐛 Solución de problemas

### El overlay muestra "--" en algunas métricas

- **GPU/CPU temp**: Verifica que MSI Afterburner esté ejecutándose
- **FPS**: Verifica que RTSS esté ejecutándose y la aplicación esté en la lista de RTSS
- **Clima/Dólar**: Verifica tu conexión a internet

### El overlay no aparece encima de los juegos

- Ejecuta VisualStats como **administrador**
- Usa `run_admin.bat` incluido en el proyecto

### El FPS siempre muestra "--"

1. Abre RTSS (RivaTuner Statistics Server)
2. Asegúrate de que la aplicación/juego esté en la lista
3. Verifica que "Show On-Screen Display" esté habilitado para esa aplicación

## 📝 Changelog

Consulta [PROJECT_LOG.md](docs/PROJECT_LOG.md) para ver el historial de cambios.

## 🤝 Contribuir

Las contribuciones son bienvenidas. Por favor:

1. Haz fork del proyecto
2. Crea una rama para tu feature (`git checkout -b feature/nueva-caracteristica`)
3. Haz commit de tus cambios (`git commit -m 'Agrega nueva característica'`)
4. Push a la rama (`git push origin feature/nueva-caracteristica`)
5. Abre un Pull Request

## 📄 Licencia

Este proyecto está bajo la Licencia MIT. Ver el archivo [LICENSE](LICENSE) para más detalles.

## 👤 Autor

**Santi-RL**

- GitHub: [@Santi-RL](https://github.com/Santi-RL)

## 🙏 Agradecimientos

- [MSI Afterburner](https://www.msi.com/Landing/afterburner) por las métricas de hardware
- [RivaTuner Statistics Server](https://www.guru3d.com/files-details/rtss-rivatuner-statistics-server-download.html) por el contador de FPS
- [Open-Meteo](https://open-meteo.com/) por la API de clima gratuita
- [DolarApi](https://dolarapi.com/) por la API de cotización del dólar

---

<p align="center">
  Hecho con ❤️ en Argentina
</p>

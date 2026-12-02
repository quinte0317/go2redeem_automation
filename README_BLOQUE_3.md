# Go2Redeem Automation — Bloque 3: navegador y motor de descarga

## Objetivo

Añadir la infraestructura de Playwright para abrir Chromium y descargar un archivo cuando una acción explícita de la página lo desencadene. Este bloque todavía NO inicia sesión ni navega por las secciones privadas: esos pasos requieren inspeccionar la interfaz autorizada para identificar selectores reales y estables.

## Archivos nuevos

- `src/browser/__init__.py`: expone las funciones principales del paquete.
- `src/browser/browser_manager.py`: inicia y cierra Playwright, Chromium, contexto y pestaña; configura descargas y timeout.
- `src/browser/downloader.py`: espera una descarga disparada por un Locator, comprueba extensión y tamaño, evita sobrescribir archivos y guarda mediante un nombre temporal antes de finalizar.
- `tests/test_browser_manager.py`: pruebas del ciclo de vida del navegador mediante dobles de prueba.
- `tests/test_downloader.py`: pruebas del flujo de descarga sin depender de un sitio real.

## Configuración añadida

- `DOWNLOAD_DIRECTORY=data/downloads`
- `GO2REDEEM_LOGIN_URL=https://backoffice.go2redeem.com/#!/login`
- `BROWSER_HEADLESS=false`
- `BROWSER_SLOW_MO_MS=100`
- `BROWSER_TIMEOUT_MS=30000`

La configuración de desarrollo muestra el navegador y ralentiza ligeramente las acciones. Para producción, cuando esté estabilizado, se podrá configurar `BROWSER_HEADLESS=true`.

## Instalación en Windows / PowerShell

Desde la carpeta raíz `go2redeem_automation`:

```powershell
py -m pip install -r requirements.txt
py -m playwright install chromium
```

La segunda orden descarga el navegador Chromium que Playwright controla. No instala ni modifica Chrome normal.

## Pruebas

```powershell
py -m unittest discover -s tests -v
```

Las pruebas nuevas usan objetos simulados; no acceden a Go2Redeem ni requieren credenciales.

## Uso técnico de BrowserManager

```python
from browser.browser_manager import BrowserManager
from config import settings

with BrowserManager(
    headless=settings.browser_headless,
    slow_mo_ms=settings.browser_slow_mo_ms,
    timeout_ms=settings.browser_timeout_ms,
) as browser:
    page = browser.open_page(settings.go2redeem_login_url)
    print(page.title())
```

Este ejemplo solo abre la página de login. No envía credenciales ni interactúa con controles.

## Uso técnico del descargador

```python
from pathlib import Path
from browser.downloader import download_from_click

# `download_button` debe ser un Locator identificado al inspeccionar
# la interfaz autorizada. No se debe inventar el selector.
result = download_from_click(
    page,
    download_button,
    Path("data/downloads"),
    expected_extension=".txt",
)
print(result.path, result.size_bytes)
```

## Seguridad y alcance

- No guardar credenciales en el código ni en logs.
- No sortear CAPTCHA, MFA ni controles de acceso.
- Usar únicamente una cuenta y un flujo autorizados por la empresa.
- No se ha conectado este bloque a `main.py`: primero se validará la apertura del navegador y después se inspeccionará la pantalla real para construir el login y la navegación con selectores correctos.

## Prueba manual de apertura de la página

Después de instalar Chromium, desde la raíz del proyecto ejecuta:

```powershell
py src/browser_smoke_test.py
```

Se abrirá una ventana visible (por defecto en este entorno de desarrollo), navegará a la URL configurada y mostrará el título y la dirección final. Revisa la página y pulsa Enter en PowerShell para cerrar el navegador. Esta prueba no inicia sesión ni descarga datos.

Si la ventana no aparece, comprueba que `BROWSER_HEADLESS=false` esté en tu `.env`, o deja la variable sin definir: el valor predeterminado de desarrollo es `false`.


"""Prueba independiente del inicio de sesión en Go2Redeem."""

import sys
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent
sys.path.insert(0, str(PROJECT_ROOT / "src"))

from config import settings
from browser.browser_manager import BrowserManager
from browser.login import login_to_go2redeem


def main():

    # Comprobar que existen las credenciales.
    if not settings.go2redeem_email:
        raise RuntimeError(
            "Falta GO2REDEEM_EMAIL en el archivo .env."
        )

    if not settings.go2redeem_password:
        raise RuntimeError(
            "Falta GO2REDEEM_PASSWORD en el archivo .env."
        )

    print("Iniciando prueba de acceso a Go2Redeem...")

    with BrowserManager(
        headless=settings.browser_headless,
        slow_mo_ms=settings.browser_slow_mo_ms,
        timeout_ms=settings.browser_timeout_ms,
    ) as browser:

        # Abrir la página de acceso.
        page = browser.open_page(
            settings.go2redeem_login_url
        )

        print("Página de inicio de sesión abierta.")

        # Intentar iniciar sesión.
        result = login_to_go2redeem(
            page=page,
            email=settings.go2redeem_email,
            password=settings.go2redeem_password,
            timeout_ms=settings.browser_timeout_ms,
        )

        if result:
            print(
                "El formulario de inicio de sesión ha desaparecido."
            )
            print(
                "Revisa visualmente que se haya abierto la zona privada."
            )

        # Mantener el navegador abierto para inspección.
        input(
            "\nPulsa ENTER para cerrar el navegador..."
        )


if __name__ == "__main__":
    main()

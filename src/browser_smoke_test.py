"""Prueba manual para comprobar que Playwright abre la página de login."""

from browser.browser_manager import BrowserManager
from config import settings


def main() -> None:
    print("Iniciando prueba del navegador...")
    print(f"URL configurada: {settings.go2redeem_login_url}")

    with BrowserManager(
        headless=settings.browser_headless,
        slow_mo_ms=settings.browser_slow_mo_ms,
        timeout_ms=settings.browser_timeout_ms,
    ) as browser:
        page = browser.open_page(settings.go2redeem_login_url)
        print(f"Título de la página: {page.title()}")
        print(f"URL abierta: {page.url}")
        print("El navegador está abierto correctamente.")
        input("Revisa la ventana del navegador. Pulsa Enter aquí para cerrarla...")

    print("Prueba del navegador finalizada.")


if __name__ == "__main__":
    main()

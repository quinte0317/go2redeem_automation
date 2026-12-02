"""Gestión del ciclo de vida de Chromium mediante Playwright síncrono.

Este módulo no conoce los selectores de Go2Redeem ni inicia sesión. Su única
responsabilidad es abrir y cerrar el navegador de forma controlada.
"""

from typing import Any
from urllib.parse import urlparse

from playwright.sync_api import Browser, BrowserContext, Page, Playwright, sync_playwright


class BrowserManager:
    """Abre Chromium con un contexto que permite gestionar descargas."""

    def __init__(
        self,
        *,
        headless: bool = True,
        slow_mo_ms: int = 0,
        timeout_ms: int = 30_000,
    ) -> None:
        if not isinstance(headless, bool):
            raise TypeError("headless debe ser True o False.")
        if slow_mo_ms < 0:
            raise ValueError("slow_mo_ms no puede ser negativo.")
        if timeout_ms <= 0:
            raise ValueError("timeout_ms debe ser mayor que cero.")

        self.headless = headless
        self.slow_mo_ms = slow_mo_ms
        self.timeout_ms = timeout_ms

        self._playwright: Playwright | None = None
        self._browser: Browser | None = None
        self._context: BrowserContext | None = None
        self._page: Page | None = None

    @property
    def page(self) -> Page:
        """Devuelve la página activa o informa si el navegador no está abierto."""
        if self._page is None:
            raise RuntimeError("El navegador no está iniciado. Llama primero a start().")
        return self._page

    def start(self) -> Page:
        """Inicia Playwright, Chromium, el contexto y una pestaña."""
        if self._page is not None:
            return self._page

        self._playwright = sync_playwright().start()
        try:
            self._browser = self._playwright.chromium.launch(
                headless=self.headless,
                slow_mo=self.slow_mo_ms,
            )
            self._context = self._browser.new_context(accept_downloads=True)
            self._page = self._context.new_page()
            self._page.set_default_timeout(self.timeout_ms)
            return self._page
        except Exception:
            self.close()
            raise

    def open_page(self, url: str) -> Page:
        """Abre una URL HTTP(S) en la pestaña activa.

        No realiza login ni intenta sortear controles de acceso.
        """
        parsed = urlparse(url)
        if parsed.scheme not in {"http", "https"} or not parsed.netloc:
            raise ValueError("La URL debe ser una dirección HTTP o HTTPS válida.")

        page = self.page
        page.goto(url, wait_until="domcontentloaded")
        return page

    def close(self) -> None:
        """Cierra los recursos en orden y permite llamar al método varias veces."""
        context = self._context
        browser = self._browser
        playwright = self._playwright
        self._page = None
        self._context = None
        self._browser = None
        self._playwright = None

        # Playwright se detiene con stop(); Browser y BrowserContext usan close().
        for resource, method_name in (
            (context, "close"),
            (browser, "close"),
            (playwright, "stop"),
        ):
            if resource is not None:
                try:
                    getattr(resource, method_name)()
                except Exception:
                    # Se intenta cerrar el resto aunque un recurso falle al cerrarse.
                    pass

    def __enter__(self) -> "BrowserManager":
        self.start()
        return self

    def __exit__(self, exc_type: Any, exc_value: Any, traceback: Any) -> None:
        self.close()

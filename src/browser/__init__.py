"""Herramientas de navegador para la automatización autorizada de Go2Redeem."""

from .browser_manager import BrowserManager
from .downloader import DownloadResult, download_from_click

__all__ = ["BrowserManager", "DownloadResult", "download_from_click"]

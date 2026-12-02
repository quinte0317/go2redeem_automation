import sys
import unittest
from pathlib import Path
from unittest.mock import patch

PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT / "src"))

from browser.browser_manager import BrowserManager


class FakePage:
    def __init__(self):
        self.default_timeout = None
        self.visited = None

    def set_default_timeout(self, timeout):
        self.default_timeout = timeout

    def goto(self, url, wait_until):
        self.visited = (url, wait_until)


class FakeContext:
    def __init__(self):
        self.page = FakePage()
        self.closed = False

    def new_page(self):
        return self.page

    def close(self):
        self.closed = True


class FakeBrowser:
    def __init__(self):
        self.context = FakeContext()
        self.closed = False
        self.launch_args = None

    def new_context(self, accept_downloads):
        self.accept_downloads = accept_downloads
        return self.context

    def close(self):
        self.closed = True


class FakeChromium:
    def __init__(self):
        self.browser = FakeBrowser()

    def launch(self, **kwargs):
        self.browser.launch_args = kwargs
        return self.browser


class FakePlaywright:
    def __init__(self):
        self.chromium = FakeChromium()
        self.stopped = False

    def stop(self):
        self.stopped = True


class FakePlaywrightStarter:
    def __init__(self, playwright):
        self.playwright = playwright

    def start(self):
        return self.playwright


class TestBrowserManager(unittest.TestCase):
    def test_start_configures_chromium_and_downloads(self):
        fake = FakePlaywright()
        manager = BrowserManager(headless=False, slow_mo_ms=25, timeout_ms=5000)
        with patch("browser.browser_manager.sync_playwright", return_value=FakePlaywrightStarter(fake)):
            page = manager.start()

        self.assertIs(page, fake.chromium.browser.context.page)
        self.assertEqual(page.default_timeout, 5000)
        self.assertEqual(fake.chromium.browser.launch_args, {"headless": False, "slow_mo": 25})
        self.assertTrue(fake.chromium.browser.accept_downloads)
        manager.close()
        self.assertTrue(fake.chromium.browser.context.closed)
        self.assertTrue(fake.chromium.browser.closed)
        self.assertTrue(fake.stopped)

    def test_start_is_idempotent(self):
        fake = FakePlaywright()
        manager = BrowserManager()
        with patch("browser.browser_manager.sync_playwright", return_value=FakePlaywrightStarter(fake)):
            first_page = manager.start()
            second_page = manager.start()
        self.assertIs(first_page, second_page)
        manager.close()

    def test_page_requires_started_browser(self):
        manager = BrowserManager()
        with self.assertRaises(RuntimeError):
            _ = manager.page

    def test_open_page_validates_url_and_navigates(self):
        fake = FakePlaywright()
        manager = BrowserManager()
        with patch("browser.browser_manager.sync_playwright", return_value=FakePlaywrightStarter(fake)):
            manager.start()
            with self.assertRaises(ValueError):
                manager.open_page("file:///tmp/test.html")
            page = manager.open_page("https://example.com")
        self.assertEqual(page.visited, ("https://example.com", "domcontentloaded"))
        manager.close()

    def test_invalid_timeout_is_rejected(self):
        with self.assertRaises(ValueError):
            BrowserManager(timeout_ms=0)


if __name__ == "__main__":
    unittest.main()

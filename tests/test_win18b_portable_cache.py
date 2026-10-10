import ast
import importlib
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[1]
SRC = (ROOT / 'app/windows_portable_launcher.py').read_text(encoding='utf-8')

class Win18bTests(unittest.TestCase):
    def test_launcher_parses(self):
        ast.parse(SRC)

    def test_cache_initialized_before_backend(self):
        self.assertLess(SRC.index('cache_setter(str(cache_dir))'), SRC.index('from app.backend.application import app'))

    def test_cache_uses_portable_root(self):
        self.assertIn('portable_root / "cache" / "yfinance"', SRC)
        self.assertIn('if portable_root is not None:', SRC)

    def test_no_nonexistent_cookie_setter(self):
        self.assertNotIn('set_cookie_cache_location', SRC)

    def test_real_yfinance_cache_api(self):
        yf_cache = importlib.import_module('yfinance.cache')
        self.assertTrue(callable(getattr(yf_cache, 'set_cache_location', None)),
                        'Brak yfinance.cache.set_cache_location w aktywnym venv')

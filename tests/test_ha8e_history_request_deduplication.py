import ast
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
COORDINATOR = ROOT / "integrations/home_assistant/custom_components/inwestor/coordinator.py"


class HA8eHistoryRequestDeduplicationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.source = COORDINATOR.read_text(encoding="utf-8")
        cls.tree = ast.parse(cls.source)

    def test_history_cache_is_keyed_by_market_ticker_tuple(self):
        self.assertIn(
            "dict[tuple[str, str], dict[str, Any]]",
            self.source,
        )
        self.assertIn("entity_instrument_keys", self.source)
        self.assertIn("instruments.setdefault(instrument_key, item)", self.source)

    def test_fetch_is_scheduled_per_unique_instrument(self):
        self.assertIn(
            "for instrument_key, item in instruments.items()",
            self.source,
        )
        self.assertIn(
            "self._fetch_history(semaphore, instrument_key, item)",
            self.source,
        )
        self.assertNotIn(
            "self._fetch_history(semaphore, key, item)",
            self.source,
        )

    def test_entity_history_is_read_from_shared_instrument_cache(self):
        self.assertIn(
            "instrument_key = entity_instrument_keys.get(key)",
            self.source,
        )
        self.assertIn(
            "history = self._history_cache.get(instrument_key)",
            self.source,
        )

    def test_component_source_compiles(self):
        compile(self.source, str(COORDINATOR), "exec")


if __name__ == "__main__":
    unittest.main()

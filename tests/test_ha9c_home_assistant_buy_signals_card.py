from __future__ import annotations

import json
from pathlib import Path
import py_compile
import unittest


ROOT = Path(__file__).resolve().parents[1]
COMPONENT = ROOT / "integrations" / "home_assistant" / "custom_components" / "inwestor"
CARD = ROOT / "integrations" / "home_assistant" / "lovelace" / "inwestor_buy_signals_card.yaml"


class HA9cHomeAssistantBuySignalsCardTests(unittest.TestCase):
    def test_buy_signals_endpoint_is_declared_and_read_with_get(self):
        const = (COMPONENT / "const.py").read_text(encoding="utf-8")
        coordinator = (COMPONENT / "coordinator.py").read_text(encoding="utf-8")
        self.assertIn('BUY_SIGNALS_ENDPOINT = "/api/v1/home-assistant/buy-signals"', const)
        self.assertIn("def buy_signals_endpoint(self)", coordinator)
        self.assertIn("await self._read_json(self.buy_signals_endpoint)", coordinator)
        self.assertNotIn("session.post(", coordinator)
        self.assertNotIn("session.put(", coordinator)
        self.assertNotIn("session.patch(", coordinator)
        self.assertNotIn("session.delete(", coordinator)

    def test_runtime_creates_one_stable_buy_signals_sensor_entity(self):
        coordinator = (COMPONENT / "coordinator.py").read_text(encoding="utf-8")
        self.assertIn('"entity_key": "inwestor_buy_signals"', coordinator)
        self.assertIn('"metric": "active_buy_signals"', coordinator)
        self.assertIn('"foundation": "HA9c"', coordinator)
        self.assertIn('entities["inwestor_buy_signals"] = _buy_signal_entity(buy_payload)', coordinator)

    def test_projection_only_copies_safe_ha9a_fields(self):
        coordinator = (COMPONENT / "coordinator.py").read_text(encoding="utf-8")
        start = coordinator.index("def _buy_signal_entity(")
        end = coordinator.index("def _is_history_entity", start)
        helper = coordinator[start:end]
        for field in ("ticker", "name", "market", "currency", "current_price", "quote_time", "signal"):
            self.assertIn(f'raw.get("{field}")', helper)
        for forbidden in ("buy1", "buy2", "buy3", "stop_loss", "take_profit", "fair_value", "target_weight", "notes"):
            self.assertNotIn(f'raw.get("{forbidden}")', helper)

    def test_card_uses_builtin_markdown_and_only_safe_sensor(self):
        text = CARD.read_text(encoding="utf-8")
        self.assertIn("type: markdown", text)
        self.assertIn("sensor.inwestor_buy_signals", text)
        self.assertIn("state_attr('sensor.inwestor_buy_signals', 'kup1')", text)
        self.assertIn("state_attr('sensor.inwestor_buy_signals', 'kup2')", text)
        self.assertIn("state_attr('sensor.inwestor_buy_signals', 'kup3')", text)
        for forbidden in ("buy1", "buy2", "buy3", "stop_loss", "take_profit", "fair_value", "target_weight", "notes"):
            self.assertNotIn(forbidden, text)

    def test_component_version_and_python_syntax(self):
        manifest = json.loads((COMPONENT / "manifest.json").read_text(encoding="utf-8"))
        version = tuple(int(part) for part in manifest["version"].split("."))
        self.assertGreaterEqual(version, (0, 2, 0))
        for name in ("__init__.py", "const.py", "coordinator.py", "sensor.py", "config_flow.py", "binary_sensor.py"):
            py_compile.compile(str(COMPONENT / name), doraise=True)


if __name__ == "__main__":
    unittest.main()

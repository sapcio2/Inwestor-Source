from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[1]

class HA9d2HomeAssistantMobilePushTests(unittest.TestCase):
    def test_const_has_event_endpoint(self):
        text = (ROOT / "integrations/home_assistant/custom_components/inwestor/const.py").read_text()
        self.assertIn('BUY_SIGNAL_EVENTS_ENDPOINT = "/api/v1/home-assistant/buy-signal-events"', text)

    def test_coordinator_uses_incremental_feed(self):
        text = (ROOT / "integrations/home_assistant/custom_components/inwestor/coordinator.py").read_text()
        self.assertIn('after_id=', text)
        self.assertIn('latest_event_id', text)
        self.assertIn('_buy_signal_event_cursor', text)
        self.assertIn('_buy_signal_event_initialized', text)

    def test_first_contact_baselines_without_replay(self):
        text = (ROOT / "integrations/home_assistant/custom_components/inwestor/coordinator.py").read_text()
        self.assertIn("if not self._buy_signal_event_initialized:", text)
        self.assertIn("self._buy_signal_event_initialized = True", text)
        self.assertIn("await self._persist_buy_signal_event_cursor()", text)

    def test_notify_service_is_existing_mobile_target(self):
        text = (ROOT / "integrations/home_assistant/custom_components/inwestor/coordinator.py").read_text()
        self.assertIn('"notify",', text)
        self.assertIn('"mobile_app_23078pnd5g"', text)


    def test_cursor_uses_durable_home_assistant_store(self):
        init_text = (ROOT / "integrations/home_assistant/custom_components/inwestor/__init__.py").read_text()
        coord_text = (ROOT / "integrations/home_assistant/custom_components/inwestor/coordinator.py").read_text()
        self.assertIn("from homeassistant.helpers.storage import Store", init_text)
        self.assertIn('Store(hass, 1, f"{DOMAIN}.buy_signal_event_cursor")', init_text)
        self.assertIn("await event_store.async_load()", init_text)
        self.assertIn("await store.async_save(payload)", coord_text)
        self.assertIn("await self._persist_buy_signal_event_cursor()", coord_text)

    def test_restart_loads_cursor_before_first_refresh(self):
        text = (ROOT / "integrations/home_assistant/custom_components/inwestor/__init__.py").read_text()
        load_pos = text.index("await event_store.async_load()")
        refresh_pos = text.index("await coordinator.async_config_entry_first_refresh()")
        self.assertLess(load_pos, refresh_pos)
        self.assertIn('entry_state.get("initialized")', text)

    def test_manifest_version_bumped(self):
        text = (ROOT / "integrations/home_assistant/custom_components/inwestor/manifest.json").read_text()
        version_text = text.split('"version": "', 1)[1].split('"', 1)[0]
        version = tuple(int(part) for part in version_text.split("."))
        self.assertGreaterEqual(version, (0, 3, 2))

    def test_first_contact_drains_full_historical_backlog(self):
        from pathlib import Path

        root = Path(__file__).resolve().parents[1]
        source = (
            root
            / "integrations"
            / "home_assistant"
            / "custom_components"
            / "inwestor"
            / "coordinator.py"
        ).read_text(encoding="utf-8")

        self.assertIn("page_limit = 100", source)
        self.assertIn("if not self._buy_signal_event_initialized:", source)
        self.assertIn("while True:", source)
        self.assertIn("?after_id={baseline_cursor}&limit={page_limit}", source)
        self.assertIn("if len(events) < page_limit:", source)
        self.assertIn("self._buy_signal_event_cursor = baseline_cursor", source)
        self.assertIn("await self._persist_buy_signal_event_cursor()", source)

if __name__ == '__main__':
    unittest.main()

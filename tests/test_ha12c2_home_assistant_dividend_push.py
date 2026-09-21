from pathlib import Path
import unittest
R=Path(__file__).resolve().parents[1]/"integrations/home_assistant/custom_components/inwestor"
class T(unittest.TestCase):
 @classmethod
 def setUpClass(c):
  c.k=(R/"const.py").read_text(); c.i=(R/"__init__.py").read_text(); c.c=(R/"coordinator.py").read_text(); c.m=(R/"manifest.json").read_text()
 def test_endpoint_version(self):
  self.assertIn('DIVIDEND_EVENTS_ENDPOINT = "/api/v1/home-assistant/dividend-events"',self.k); self.assertIn('"version": "0.3.13"',self.m)
 def test_store_before_refresh(self):
  self.assertIn('Store(hass, 1, f"{DOMAIN}.dividend_event_cursor")',self.i); self.assertLess(self.i.index("await dividend_event_store.async_load()"),self.i.index("await coordinator.async_config_entry_first_refresh()"))
 def test_silent_baseline(self):
  a=self.c.index("async def _process_dividend_events"); b=self.c.index("async def _persist_buy_signal_event_cursor",a); s=self.c[a:b]
  self.assertIn("self._dividend_event_cursor = baseline_cursor",s); self.assertIn("await self._persist_dividend_event_cursor()",s); self.assertIn("?after_id={baseline_cursor}&limit={page_limit}&notice_days=7",s)
 def test_push_after_baseline(self):
  a=self.c.index("async def _process_dividend_events"); b=self.c.index("async def _persist_buy_signal_event_cursor",a); s=self.c[a:b]
  self.assertIn('"mobile_app_23078pnd5g"',s); self.assertIn("💰 Inwestor 5.0 — dywidenda",s); self.assertLess(s.index("await self.hass.services.async_call"),s.index("self._dividend_event_cursor = event_id"))
 def test_isolated_loop(self):
  self.assertIn("await self._process_dividend_events()",self.c); self.assertIn("HA12c.2 dividend-events refresh failed",self.c)

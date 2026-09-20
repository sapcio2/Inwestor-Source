from pathlib import Path
import unittest
R=Path(__file__).resolve().parents[1]
C=R/"integrations/home_assistant/custom_components/inwestor"
class T(unittest.TestCase):
 def setUp(self):
  self.c=(C/"coordinator.py").read_text(); self.i=(C/"__init__.py").read_text(); self.k=(C/"const.py").read_text(); self.m=(C/"manifest.json").read_text()
 def test_version(self): import json; self.assertGreaterEqual(tuple(map(int,json.loads(self.m)["version"].split("."))),(0,3,8))
 def test_endpoint(self): self.assertIn("def report_events_endpoint(self)",self.c); self.assertIn("REPORT_EVENTS_ENDPOINT",self.k)
 def test_store(self): self.assertIn('f"{DOMAIN}.report_event_cursor"',self.i); self.assertIn("_persist_report_event_cursor",self.c)
 def test_silent_baseline(self):
  a=self.c.index("async def _process_report_events"); b=self.c.index("async def _persist_buy_signal_event_cursor",a); x=self.c[a:b]
  self.assertLess(x.index("return",x.index("self._report_event_initialized = True")),x.index("self.hass.services.async_call"))
 def test_buy_preserved(self): self.assertIn("_process_buy_signal_events",self.c); self.assertIn("buy_signal_event_cursor",self.i)
if __name__=="__main__": unittest.main()

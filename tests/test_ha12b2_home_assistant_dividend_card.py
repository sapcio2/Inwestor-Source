from pathlib import Path
import json
import unittest
R=Path(__file__).resolve().parents[1]
C=R/"integrations/home_assistant/custom_components/inwestor"
CARD=R/"integrations/home_assistant/lovelace/inwestor_dividend_calendar_card.yaml"
class HA12b2DividendCardTests(unittest.TestCase):
 def setUp(self):
  self.const=(C/"const.py").read_text(encoding="utf-8"); self.coord=(C/"coordinator.py").read_text(encoding="utf-8"); self.card=CARD.read_text(encoding="utf-8"); self.manifest=json.loads((C/"manifest.json").read_text(encoding="utf-8"))
 def test_version(self): self.assertGreaterEqual(tuple(map(int,self.manifest["version"].split("."))),(0,3,10))
 def test_endpoint_contract(self):
  self.assertIn('DIVIDEND_CALENDAR_ENDPOINT = "/api/v1/home-assistant/dividend-calendar"',self.const); self.assertIn("def dividend_calendar_endpoint(self)",self.coord); self.assertIn('f"{self.dividend_calendar_endpoint}?days=60"',self.coord)
 def test_safe_projection(self):
  self.assertIn("def _dividend_calendar_entity(",self.coord); self.assertIn('"entity_key": "inwestor_dividend_calendar"',self.coord)
  for field in ('"amount_per_share": number("amount_per_share")','"dividend_yield": number("dividend_yield")','"owned": bool(raw.get("owned"))','"expected_gross": number("expected_gross")'): self.assertIn(field,self.coord)
 def test_isolated_fetch_with_previous_value_fallback(self):
  self.assertIn('entities["inwestor_dividend_calendar"] = _dividend_calendar_entity(',self.coord); self.assertIn('previous_data.get("inwestor_dividend_calendar")',self.coord); self.assertNotIn("build_dividend_forecast(",self.coord)
 def test_card(self):
  self.assertIn("sensor.inwestor_5_0_inwestor_dywidendy",self.card); self.assertTrue("'items'" in self.card or "a.items" in self.card); self.assertIn("dividend_yield",self.card); self.assertIn("expected_gross",self.card); self.assertIn("owned",self.card)
if __name__=="__main__": unittest.main()

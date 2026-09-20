from pathlib import Path
import unittest
R=Path(__file__).resolve().parents[1]; C=R/"integrations/home_assistant/custom_components/inwestor"; CARD=R/"integrations/home_assistant/lovelace/inwestor_report_notifications_card.yaml"
class T(unittest.TestCase):
 def setUp(self):
  self.c=(C/"coordinator.py").read_text(); self.k=(C/"const.py").read_text(); self.m=(C/"manifest.json").read_text(); self.card=CARD.read_text()
 def test_version(self): import json; self.assertGreaterEqual(tuple(map(int,json.loads(self.m)["version"].split("."))),(0,3,8))
 def test_endpoint(self): self.assertIn('REPORT_NOTIFICATIONS_ENDPOINT = "/api/v1/home-assistant/report-notifications"',self.k); self.assertIn("def report_notifications_endpoint(self)",self.c)
 def test_projection(self): self.assertIn("def _report_notifications_entity(",self.c); self.assertIn('"entity_key":"inwestor_report_notifications"',self.c)
 def test_fetch(self): self.assertIn('entities["inwestor_report_notifications"] = _report_notifications_entity(report_payload)',self.c); self.assertNotIn("build_report_center(",self.c)
 def test_card(self): self.assertIn("sensor.inwestor_5_0_inwestor_raporty",self.card); self.assertIn("'upcoming'",self.card); self.assertIn("'results'",self.card)
if __name__=="__main__": unittest.main()

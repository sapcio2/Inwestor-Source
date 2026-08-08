import unittest
from unittest.mock import patch
from app.backend.composite_rating_ranking import rank_composite_rating_universe
class T(unittest.TestCase):
 def test_rank(self):
  def f(c,*,market,ticker):
   s=80 if ticker=="B" else 60; return {"score":s,"rating":"BUY","coverage_pct":100,"confidence_pct":80,"available_components":4,"total_components":4,"components":[{"name":"VALUATION","normalized_score":s}]}
  with patch("app.backend.composite_rating_ranking.composite_rating_service",side_effect=f): r=rank_composite_rating_universe(object(),[{"market":"GPW","ticker":"A"},{"market":"GPW","ticker":"B"}])
  self.assertEqual([x["ticker"] for x in r["items"]],["B","A"])
 def test_isolation(self):
  def f(c,*,market,ticker):
   if ticker=="BAD": raise RuntimeError("x")
   return {"score":70,"rating":"HOLD","coverage_pct":100,"confidence_pct":70,"available_components":4,"total_components":4,"components":[]}
  with patch("app.backend.composite_rating_ranking.composite_rating_service",side_effect=f): r=rank_composite_rating_universe(object(),[{"market":"GPW","ticker":"OK"},{"market":"GPW","ticker":"BAD"}])
  self.assertEqual(r["count"],1); self.assertEqual(r["error_count"],1)

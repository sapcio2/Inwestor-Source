import unittest
from pathlib import Path
class T(unittest.TestCase):
 def test_web(self):
  h=Path("app/frontend/index.html").read_text(); a=Path("app/frontend/app.js").read_text(); api=Path("app/frontend/api.js").read_text(); r=Path("app/frontend/composite_rating_priorities.js").read_text(); self.assertIn("Composite Rating — Priorytety",h); self.assertIn("getCompositeRatingPriorities",api); self.assertIn("loadCompositeRatingPriorities",a); [self.assertIn(x,r) for x in ("TOP PICK","WATCH","WAIT","AVOID")]

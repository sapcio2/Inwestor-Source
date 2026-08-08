import ast
from pathlib import Path
import unittest
from app.api.internal import InwestorAPI

class T(unittest.TestCase):
    def test_compatibility_alias_exists_as_direct_method(self):
        source=Path("app/api/internal.py").read_text()
        module=ast.parse(source)
        cls=next(x for x in module.body if isinstance(x,ast.ClassDef) and x.name=="InwestorAPI")
        names={x.name for x in cls.body if isinstance(x,(ast.FunctionDef,ast.AsyncFunctionDef))}
        self.assertIn("market_intelligence_composite_rating_ranking",names)
        self.assertTrue(hasattr(InwestorAPI,"market_intelligence_composite_rating_ranking"))

    def test_alias_forwards_to_new_method(self):
        api=object.__new__(InwestorAPI)
        called={}
        def fake(**kwargs):
            called.update(kwargs)
            return {"ok":True}
        api.composite_rating_ranking=fake
        result=api.market_intelligence_composite_rating_ranking(
            market="GPW",limit=50,min_coverage_pct=75
        )
        self.assertEqual(result,{"ok":True})
        self.assertEqual(called,{"market":"GPW","limit":50,"min_coverage_pct":75})

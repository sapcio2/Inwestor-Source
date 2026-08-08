import ast, unittest
from pathlib import Path
from app.api.internal import InwestorAPI
class T(unittest.TestCase):
    def test_direct_method_and_regression(self):
        m=ast.parse(Path("app/api/internal.py").read_text())
        c=next(x for x in m.body if isinstance(x,ast.ClassDef) and x.name=="InwestorAPI")
        names={x.name for x in c.body if isinstance(x,(ast.FunctionDef,ast.AsyncFunctionDef))}
        for n in ("dashboard_snapshot","composite_rating_action_queue","composite_rating_decision_details","close"):
            self.assertIn(n,names)
            self.assertTrue(hasattr(InwestorAPI,n))

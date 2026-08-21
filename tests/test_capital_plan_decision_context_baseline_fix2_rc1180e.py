from pathlib import Path
import unittest


class CapitalPlanDecisionContextBaselineFix2RC1180eTests(unittest.TestCase):
    def test_rc1180d_test_compiles(self):
        path = Path("tests/test_capital_plan_decision_context_rc1180d.py")
        source = path.read_text(encoding="utf-8")
        compile(source, str(path), "exec")

    def test_local_recommendation_read_is_allowed(self):
        js = Path("app/frontend/capital_plan.js").read_text(encoding="utf-8")
        self.assertIn(
            'const recommendation = String(decision?.recommendation || "")',
            js,
        )

    def test_real_decision_mutations_remain_forbidden(self):
        source = Path(
            "tests/test_capital_plan_decision_context_rc1180d.py"
        ).read_text(encoding="utf-8")

        self.assertNotIn(
            'for x in ("planned_amount_pln =","max_add_capacity_pln =",'
            '"priority_action =","recommendation =")',
            source,
        )

        self.assertIn('"decision.recommendation ="', source)
        self.assertIn("'decision[\"recommendation\"] ='", source)
        self.assertIn('"decision[\'recommendation\'] ="', source)

    def test_application_has_no_decision_or_allocation_mutation(self):
        js = Path("app/frontend/capital_plan.js").read_text(encoding="utf-8")

        for forbidden in (
            "planned_amount_pln =",
            "max_add_capacity_pln =",
            "decision.recommendation =",
            'decision["recommendation"] =',
            "decision['recommendation'] =",
            "recordCompositeDecisionRecheck",
            'method:"POST"',
            'method: "POST"',
        ):
            self.assertNotIn(forbidden, js)


if __name__ == "__main__":
    unittest.main()

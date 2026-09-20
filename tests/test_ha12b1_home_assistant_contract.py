from __future__ import annotations

import ast
from pathlib import Path
import unittest


class HA12b1HomeAssistantContractTests(unittest.TestCase):
    def test_dividend_calendar_projects_dividend_yield(self):
        path = Path("app/backend/routes/home_assistant.py")
        text = path.read_text(encoding="utf-8")
        self.assertIn('"dividend_yield": raw.get("dividend_yield")', text)
        self.assertIn('"amount_per_share": raw.get("amount_per_share")', text)
        self.assertIn('"expected_gross": raw.get("expected_gross")', text)

    def test_service_uses_fundamentals_as_canonical_source(self):
        text = Path("app/services/dividend_forecast.py").read_text(encoding="utf-8")
        self.assertIn("LEFT JOIN fundamentals f ON f.ticker = ce.ticker", text)
        self.assertIn("f.dividend_yield AS dividend_yield", text)
        self.assertIn('"dividend_yield": _num(event.get("dividend_yield"))', text)

    def test_modified_python_files_parse(self):
        for name in ("app/services/dividend_forecast.py", "app/backend/routes/home_assistant.py"):
            ast.parse(Path(name).read_text(encoding="utf-8"), filename=name)


if __name__ == "__main__":
    unittest.main()

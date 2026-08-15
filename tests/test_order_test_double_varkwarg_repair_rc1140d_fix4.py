from __future__ import annotations

import ast
from pathlib import Path
import re
import unittest


class OrderTestDoubleVarKwargRepairRC1140dFix4Tests(unittest.TestCase):
    TARGETS = (
        "tests/test_backend_authorization.py",
        "tests/test_backend_orders.py",
        "tests/test_backend_orders_websocket_events.py",
        "tests/test_backend_web_dashboard_summary.py",
    )

    def test_target_files_parse(self):
        for filename in self.TARGETS:
            path = Path(filename)
            if not path.exists():
                continue
            with self.subTest(filename=filename):
                ast.parse(path.read_text(encoding="utf-8"))

    def test_no_order_test_double_has_two_var_kwargs(self):
        rx = re.compile(
            r"def order_(?:list|get|create|update|execute|cancel|delete)"
            r"\((?P<args>[^\n()]*)\):"
        )

        for filename in self.TARGETS:
            path = Path(filename)
            if not path.exists():
                continue

            text = path.read_text(encoding="utf-8")
            for match in rx.finditer(text):
                args = match.group("args")
                count = len(
                    re.findall(r"\*\*[A-Za-z_][A-Za-z0-9_]*", args)
                )
                with self.subTest(filename=filename, signature=match.group(0)):
                    self.assertLessEqual(count, 1)


if __name__ == "__main__":
    unittest.main()

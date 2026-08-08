from pathlib import Path
import re
import unittest


class CashReserveRestPayloadRC170h4c6Fix21Tests(unittest.TestCase):
    def test_cash_reserve_sends_json_content_type_and_json_body(self):
        source = Path("app/frontend/api.js").read_text()
        match = re.search(
            r"function saveCashReserveSetting\(minCashReservePct\)\s*\{(.*?)\n\}",
            source,
            re.S,
        )
        self.assertIsNotNone(match)
        body = match.group(1)
        self.assertIn(
            'headers: { "Content-Type": "application/json" }',
            body,
        )
        self.assertIn(
            "body: JSON.stringify({ min_cash_reserve_pct: Number(minCashReservePct) })",
            body,
        )

    def test_request_json_does_not_serialize_body_implicitly(self):
        source = Path("app/frontend/api.js").read_text()
        request_match = re.search(
            r"async function requestJson\(path, options = \{\}\)\s*\{(.*?)\n\}",
            source,
            re.S,
        )
        self.assertIsNotNone(request_match)
        self.assertNotIn("JSON.stringify(options.body)", request_match.group(1))


if __name__ == "__main__":
    unittest.main()

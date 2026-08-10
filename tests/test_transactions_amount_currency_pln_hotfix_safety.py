import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
JS = (ROOT / "app/frontend/transactions.js").read_text(encoding="utf-8")


class TransactionsAmountCurrencyPLNHotfixSafetyTests(unittest.TestCase):
    def test_hotfix_does_not_recalculate_amount(self):
        expected = 'money(Math.abs(number(item.amount)), "PLN")'
        self.assertIn(expected, JS)

        line = next(
            line for line in JS.splitlines()
            if 'number(item.amount)' in line and 'money(' in line
        )

        # Amount ma być tylko formatowany, bez dodatkowego przeliczania FX.
        for forbidden in (
            "exchange",
            "fx_rate",
            "fxRate",
            "currency_rate",
            "currencyRate",
            "conversion",
            "convert",
        ):
            self.assertNotIn(forbidden, line.lower())

        self.assertNotIn("item.amount *", line)
        self.assertNotIn("item.amount /", line)
        self.assertNotIn("number(item.amount) *", line)
        self.assertNotIn("number(item.amount) /", line)

    def test_no_backend_or_storage_side_effects_in_render_block(self):
        start = JS.index("this.body.innerHTML = this.visibleItems")
        end = JS.index("escape(value)", start)
        block = JS[start:end]

        for forbidden in (
            "fetch(",
            "localStorage",
            "sessionStorage",
            "placeOrder(",
            "executeOrder(",
        ):
            self.assertNotIn(forbidden, block)


if __name__ == "__main__":
    unittest.main()

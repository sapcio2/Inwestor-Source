import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
JS = (ROOT / "app/frontend/transactions.js").read_text(encoding="utf-8")


class TransactionsAmountCurrencyPLNHotfixTests(unittest.TestCase):
    def test_price_remains_in_instrument_currency(self):
        self.assertIn(
            '<td class="numeric">${money(item.price, currency)}</td>',
            JS,
        )

    def test_amount_is_displayed_in_pln(self):
        self.assertIn(
            '<td class="numeric">${money(Math.abs(number(item.amount)), "PLN")}</td>',
            JS,
        )

    def test_fee_remains_in_instrument_currency(self):
        self.assertIn(
            '<td class="numeric">${money(Math.abs(number(item.fee)), currency)}</td>',
            JS,
        )

    def test_currency_column_remains_instrument_currency(self):
        self.assertIn(
            '<td>${this.escape(currency)}</td>',
            JS,
        )


if __name__ == "__main__":
    unittest.main()

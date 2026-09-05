from pathlib import Path
import unittest

class WebWatchlistChartPopupFoundationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.root = Path(__file__).resolve().parents[1]
        cls.frontend = cls.root / "app" / "frontend"

    def read(self, name):
        return (self.frontend / name).read_text(encoding="utf-8")

    def test_popup_module_is_loaded(self):
        self.assertIn("/static/watchlist_chart_popup.js", self.read("index.html"))

    def test_company_card_helpers_are_reused(self):
        company = self.read("company_card.js")
        popup = self.read("watchlist_chart_popup.js")
        self.assertIn("export function renderChart(root,data)", company)
        self.assertIn("loadCompanyCardData", company)
        self.assertIn("getCompanyCardPeriods", company)
        self.assertIn('from "./company_card.js"', popup)

    def test_clicking_ticker_or_name_opens_popup_but_edit_does_not(self):
        popup = self.read("watchlist_chart_popup.js")
        self.assertIn("cell.cellIndex > 1", popup)
        self.assertIn("[data-watchlist-edit]", popup)
        self.assertIn("openPopup(market, ticker)", popup)

    def test_private_watchlist_fields_are_available_in_web_popup(self):
        popup = self.read("watchlist_chart_popup.js")
        for field in ("buy1","buy2","buy3","stop_loss","take_profit","fair_value","margin_of_safety_pct","dividend_yield"):
            self.assertIn(field, popup)

    def test_history_and_technical_sections_exist(self):
        popup = self.read("watchlist_chart_popup.js")
        for marker in ("Historia ceny i średnie EMA","ANALIZA TECHNICZNA","EMA20","RSI14","Wsparcia","Opory"):
            self.assertIn(marker, popup)

    def test_styles_exist(self):
        css = self.read("styles.css")
        self.assertIn("WEB_WATCHLIST_CHART_POPUP_FOUNDATION", css)
        self.assertIn(".watchlist-chart-popup-card", css)

if __name__ == "__main__":
    unittest.main()

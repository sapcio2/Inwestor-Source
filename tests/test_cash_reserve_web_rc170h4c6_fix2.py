from pathlib import Path
import unittest


class CashReserveWebRC170h4c6Fix2Tests(unittest.TestCase):
    def test_backend_contract(self):
        routes = Path("app/backend/routes/portfolio.py").read_text()
        schemas = Path("app/backend/schemas.py").read_text()
        internal = Path("app/api/internal.py").read_text()

        self.assertIn('"/portfolio/cash-reserve"', routes)
        self.assertIn('operation_id="portfolio.cash_reserve.get"', routes)
        self.assertIn('operation_id="portfolio.cash_reserve.update"', routes)
        self.assertIn("CashReserveSettingResponse", schemas)
        self.assertIn("cash_reserve_setting_update", internal)

    def test_frontend_contract(self):
        html = Path("app/frontend/index.html").read_text()
        api = Path("app/frontend/api.js").read_text()
        app = Path("app/frontend/app.js").read_text()
        module = Path("app/frontend/cash_reserve_settings.js").read_text()

        self.assertIn('id="cash-reserve-form"', html)
        self.assertIn('id="cash-reserve-pct"', html)
        self.assertIn("/api/v1/portfolio/cash-reserve", api)
        self.assertIn("getCashReserveSetting", api)
        self.assertIn("saveCashReserveSetting", api)
        self.assertIn("CashReserveSettingsView", app)
        self.assertIn("class CashReserveSettingsView", module)


if __name__ == "__main__":
    unittest.main()

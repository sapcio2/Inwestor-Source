import unittest

from app.backend.advisor_cash_reserve_scope import (
    apply_user_cash_reserve_to_advisor,
)


class AIAdvisorUserCashReserveRC1170aFix3Tests(unittest.TestCase):
    def portfolio(self):
        return {
            "summary": {
                "value_pln": 149_808.06,
                "available_cash_pln": 15_332.52,
                "net_worth_pln": 165_140.58,
            },
            "cash": {"available": 15_332.52},
            "positions": [{"ticker": "PZU"}],
        }

    def snapshot(self):
        return {
            "ai_advisor": {
                "transaction_sizing": {
                    "status": "WATCH",
                    "available_cash": 15_332.52,
                    "standard_amount": 10_000.0,
                    "regime_adjusted_amount": 8_000.0,
                    "max_position_amount": 20_000.0,
                    "max_affordable_amount": 0.0,
                    "missing_cash_for_standard_amount": 10_000.0,
                    "standard_amount_usage_pct": 0.0,
                    "required_cash_buffer_amount": 24_771.09,
                    "missing_cash_to_start_purchase": 9_438.57,
                    "blocking_reason": "Wymagany bufor gotówki blokuje zakup.",
                    "summary": (
                        "Obecnie nie ma wolnej kwoty ponad wymagany bufor. "
                        "Do rozpoczęcia zakupu z zachowaniem bufora brakuje 9438.57 PLN."
                    ),
                },
                "action_plan_steps": {
                    "status": "WATCH",
                    "headline": "Plan oczekiwania",
                    "steps": [
                        {
                            "order": 1,
                            "title": "Odbuduj bufor gotówki",
                            "detail": "Do rozpoczęcia zakupu brakuje około 9438.57 PLN.",
                            "status": "PENDING",
                        },
                        {
                            "order": 2,
                            "title": "Utrzymuj minimalny bufor",
                            "detail": "Docelowa kwota bufora wynosi 24771.09 PLN.",
                            "status": "PENDING",
                        },
                    ],
                },
                "advisor_explainability": {
                    "headline": "Dlaczego warto poczekać?",
                    "primary_reason": "OPM ma dobrze potwierdzony sygnał",
                    "positive_reasons": [
                        {
                            "order": 1,
                            "code": "DECISION_ENGINE",
                            "title": "OPM ma dobrze potwierdzony sygnał",
                            "detail": "Pewność rekomendacji 100%.",
                            "impact": 95,
                            "tone": "POSITIVE",
                        }
                    ],
                    "caution_reasons": [
                        {
                            "order": 1,
                            "code": "TRANSACTION_SIZING",
                            "title": "Bufor gotówki nie pozwala teraz kupować",
                            "detail": (
                                "Do rozpoczęcia zakupu z zachowaniem bufora "
                                "brakuje około 9438.57 PLN."
                            ),
                            "impact": 90,
                            "tone": "CAUTION",
                        }
                    ],
                },
            }
        }

    def test_five_percent_setting_replaces_stale_fifteen_percent_buffer(self):
        result = apply_user_cash_reserve_to_advisor(
            self.snapshot(),
            portfolio=self.portfolio(),
            reserve_pct=5.0,
        )
        sizing = result["ai_advisor"]["transaction_sizing"]
        self.assertEqual(sizing["required_cash_buffer_amount"], 8257.03)
        self.assertEqual(sizing["missing_cash_to_start_purchase"], 0.0)
        self.assertEqual(sizing["max_affordable_amount"], 7075.49)

    def test_fix_does_not_promote_watch_to_buy_signal(self):
        result = apply_user_cash_reserve_to_advisor(
            self.snapshot(),
            portfolio=self.portfolio(),
            reserve_pct=5.0,
        )
        sizing = result["ai_advisor"]["transaction_sizing"]
        self.assertEqual(sizing["status"], "WATCH")
        self.assertIn("nie blokuje", sizing["blocking_reason"].lower())

    def test_action_plan_uses_users_reserve_amount(self):
        result = apply_user_cash_reserve_to_advisor(
            self.snapshot(),
            portfolio=self.portfolio(),
            reserve_pct=5.0,
        )
        steps = result["ai_advisor"]["action_plan_steps"]["steps"]
        self.assertEqual(steps[0]["title"], "Zapas gotówki jest zachowany")
        self.assertIn("5.00%", steps[0]["detail"])
        self.assertIn("8257.03 PLN", steps[1]["detail"])

    def test_satisfied_reserve_removes_stale_cash_caution_reason(self):
        result = apply_user_cash_reserve_to_advisor(
            self.snapshot(),
            portfolio=self.portfolio(),
            reserve_pct=5.0,
        )

        explainability = result["ai_advisor"]["advisor_explainability"]
        self.assertEqual(explainability["caution_reasons"], [])
        self.assertEqual(
            explainability["positive_reasons"][0]["title"],
            "OPM ma dobrze potwierdzony sygnał",
        )

    def test_unsatisfied_reserve_keeps_cash_caution_with_current_amount(self):
        portfolio = self.portfolio()
        portfolio["summary"]["available_cash_pln"] = 1_000.0
        portfolio["cash"]["available"] = 1_000.0

        result = apply_user_cash_reserve_to_advisor(
            self.snapshot(),
            portfolio=portfolio,
            reserve_pct=5.0,
        )

        caution = result["ai_advisor"]["advisor_explainability"]["caution_reasons"]
        self.assertEqual(len(caution), 1)
        self.assertEqual(
            caution[0]["title"],
            "Zapas gotówki ogranicza obecnie zakup",
        )
        self.assertIn("7257.03 PLN", caution[0]["detail"])
        self.assertNotIn("9438.57", caution[0]["detail"])

    def test_none_keeps_legacy_snapshot_unchanged(self):
        source = self.snapshot()
        result = apply_user_cash_reserve_to_advisor(
            source,
            portfolio=self.portfolio(),
            reserve_pct=None,
        )
        self.assertEqual(result, source)


if __name__ == "__main__":
    unittest.main()

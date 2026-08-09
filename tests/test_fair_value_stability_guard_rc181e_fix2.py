import unittest

from app.backend.composite_rating_service import (
    _fair_value_stability_guard_rc181e_fix2,
)


class FairValueStabilityFix2Tests(unittest.TestCase):
    def test_model_change_and_large_jump_caps_confidence(self):
        latest = {
            "proposed_fair_value": 15.15,
            "confidence_score": 95,
            "models_json": (
                '[{"model":"A","fair_value":12},'
                '{"model":"B","fair_value":14},'
                '{"model":"DCF","fair_value":18}]'
            ),
        }
        previous = {
            "proposed_fair_value": 9.16,
            "confidence_score": 78,
            "models_json": (
                '[{"model":"A","fair_value":8},'
                '{"model":"B","fair_value":9}]'
            ),
        }

        result = _fair_value_stability_guard_rc181e_fix2(
            latest,
            previous,
        )

        self.assertEqual(
            result["stability_status"],
            "UNSTABLE",
        )
        self.assertTrue(
            result["model_set_changed"]
        )
        self.assertLessEqual(
            result["effective_confidence_score"],
            55,
        )

    def test_opm_like_comparables_outlier_is_detected(self):
        latest = {
            "proposed_fair_value": 16.39,
            "confidence_score": 95,
            "models_json": (
                '[{"model":"EARNINGS_MULTIPLE","fair_value":12.78},'
                '{"model":"BOOK_VALUE","fair_value":14.17},'
                '{"model":"EV_EBITDA","fair_value":10.09},'
                '{"model":"FCF_YIELD","fair_value":16.55},'
                '{"model":"DCF","fair_value":17.70},'
                '{"model":"COMPARABLES","fair_value":25.67}]'
            ),
        }

        result = _fair_value_stability_guard_rc181e_fix2(
            latest,
            None,
        )

        self.assertEqual(
            result["stability_status"],
            "UNSTABLE",
        )
        self.assertEqual(
            result["outlier_model"],
            "COMPARABLES",
        )
        self.assertLess(
            result["effective_confidence_score"],
            95,
        )


if __name__ == "__main__":
    unittest.main()

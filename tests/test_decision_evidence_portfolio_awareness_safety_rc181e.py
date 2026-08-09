from pathlib import Path
import unittest


class PortfolioAwareEvidenceSafetyTests(unittest.TestCase):
    def test_helper_is_read_only(self):
        text = Path("app/api/internal.py").read_text(
            encoding="utf-8"
        )
        start = text.index(
            "# RC1.8.1e — Portfolio-Aware Decision Evidence"
        )
        end = text.index("class InwestorAPI:", start)
        section = text[start:end]

        for token in (
            "INSERT INTO",
            "UPDATE ",
            "DELETE FROM",
            ".commit(",
        ):
            self.assertNotIn(token, section)

    def test_helper_does_not_rewrite_investment_signal(self):
        text = Path("app/api/internal.py").read_text(
            encoding="utf-8"
        )
        start = text.index(
            "# RC1.8.1e — Portfolio-Aware Decision Evidence"
        )
        end = text.index("class InwestorAPI:", start)
        section = text[start:end]

        self.assertNotIn("priority_action =", section)
        self.assertNotIn("queue_action =", section)
        self.assertNotIn("investment_action =", section)


if __name__ == "__main__":
    unittest.main()

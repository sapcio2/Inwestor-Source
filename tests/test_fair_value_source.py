import unittest

from app.core.services import fair_value_source


class FairValueSourceTests(unittest.TestCase):

    def test_known(self):
        self.assertEqual(
            fair_value_source.normalize("manual"),
            fair_value_source.MANUAL,
        )

    def test_unknown(self):
        self.assertEqual(
            fair_value_source.normalize("abc"),
            fair_value_source.UNKNOWN,
        )

    def test_none(self):
        self.assertEqual(
            fair_value_source.normalize(None),
            fair_value_source.UNKNOWN,
        )


if __name__ == "__main__":
    unittest.main()

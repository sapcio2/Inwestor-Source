import unittest
from unittest.mock import patch

from app.api.internal import InwestorAPI


class CompositeRatingRankingInternalApiMethodFix1RC180gTests(unittest.TestCase):
    def test_new_method_uses_existing_connection_and_ranking_service(self):
        api = object.__new__(InwestorAPI)
        api.conn = object()

        targets = [{"market":"GPW","ticker":"PZU","name":"PZU"}]
        with patch(
            "app.api.internal.load_composite_rating_targets",
            return_value=targets,
        ) as load, patch(
            "app.api.internal.rank_composite_rating_universe",
            return_value={"items":[], "count":0},
        ) as rank:
            result = api.composite_rating_ranking(
                market="GPW",
                limit=50,
                min_coverage_pct=75,
            )

        self.assertEqual(result, {"items":[], "count":0})
        load.assert_called_once_with(api.conn, market="GPW")
        rank.assert_called_once_with(
            api.conn,
            targets,
            limit=50,
            min_coverage_pct=75,
        )


if __name__ == "__main__":
    unittest.main()

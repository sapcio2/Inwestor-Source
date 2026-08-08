from pathlib import Path
import re
import unittest
from unittest.mock import patch
from app.api.internal import InwestorAPI

class T(unittest.TestCase):
    def test_ranking_uses_connection_attribute(self):
        source=Path("app/api/internal.py").read_text()
        start=source.find("def composite_rating_ranking")
        end=source.find("\n    def ",start+10)
        fragment=source[start:end if end>=0 else len(source)]
        self.assertIn("self.connection",fragment)
        self.assertIsNone(re.search(r"\bself\.conn\b",fragment))

    def test_ranking_executes_with_runtime_connection(self):
        api=object.__new__(InwestorAPI)
        api.connection=object()
        targets=[{"market":"GPW","ticker":"PZU","name":"PZU"}]
        with patch("app.api.internal.load_composite_rating_targets",return_value=targets) as load, \
             patch("app.api.internal.rank_composite_rating_universe",return_value={"items":[],"count":0}) as rank:
            result=api.composite_rating_ranking(market="GPW",limit=50,min_coverage_pct=75)
        self.assertEqual(result,{"items":[],"count":0})
        load.assert_called_once_with(api.connection,market="GPW")
        rank.assert_called_once_with(api.connection,targets,limit=50,min_coverage_pct=75)

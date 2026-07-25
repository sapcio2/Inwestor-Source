import unittest
from types import SimpleNamespace
from unittest.mock import MagicMock

from app.core.services.watchlist_group_importer import (
    WatchlistGroupImporter,
)
from app.data.watchlist_groups import (
    get_group,
    get_group_names,
)
from app.data.watchlist_groups.models import (
    GroupCompany,
    GroupDefinition,
)


def existing_item(**overrides):
    data = {
        "ticker": "ALE",
        "name": "Allegro",
        "market": "GPW",
        "currency": "PLN",
        "group_name": "Kółka",
        "buy1": 44.0,
        "buy2": 42.0,
        "buy3": 38.0,
        "fair_value": 48.0,
        "fair_value_source": "MANUAL",
        "stop_loss": 35.0,
        "take_profit": 50.0,
        "target_weight": 8.0,
        "notes": "Nie nadpisuj",
        "enabled": False,
    }
    data.update(overrides)
    return SimpleNamespace(**data)


class WatchlistGroupRegistryTest(unittest.TestCase):
    def test_registry_contains_wig20(self):
        self.assertEqual(get_group_names(), ("WIG20",))
        self.assertEqual(get_group("wig20").name, "WIG20")
        self.assertEqual(len(get_group("WIG20").companies), 20)

    def test_unknown_group_raises_clear_error(self):
        with self.assertRaisesRegex(ValueError, "Nieznana grupa"):
            get_group("BRAK")


class WatchlistGroupImporterTest(unittest.TestCase):
    def setUp(self):
        self.service = MagicMock()
        self.importer = WatchlistGroupImporter(self.service)
        self.definition = GroupDefinition(
            name="WIG20",
            companies=(
                GroupCompany("ALE", "Allegro", "GPW", "PLN"),
            ),
        )

    def test_adds_missing_company(self):
        self.service.get_item.return_value = None

        result = self.importer.import_definition(self.definition)

        self.assertEqual(result.added, 1)
        self.assertEqual(result.updated, 0)
        self.assertEqual(result.skipped, 0)
        self.service.save_item.assert_called_once_with(
            ticker="ALE",
            name="Allegro",
            market="GPW",
            currency="PLN",
            group_name="WIG20",
            enabled=True,
        )

    def test_existing_company_keeps_investor_settings(self):
        self.service.get_item.return_value = existing_item()

        result = self.importer.import_definition(self.definition)

        self.assertEqual(result.added, 0)
        self.assertEqual(result.updated, 1)
        self.assertEqual(result.skipped, 0)

        saved = self.service.save_item.call_args.kwargs
        self.assertEqual(saved["group_name"], "WIG20")
        self.assertEqual(saved["buy1"], 44.0)
        self.assertEqual(saved["buy2"], 42.0)
        self.assertEqual(saved["buy3"], 38.0)
        self.assertEqual(saved["fair_value"], 48.0)
        self.assertEqual(saved["fair_value_source"], "MANUAL")
        self.assertEqual(saved["stop_loss"], 35.0)
        self.assertEqual(saved["take_profit"], 50.0)
        self.assertEqual(saved["target_weight"], 8.0)
        self.assertEqual(saved["notes"], "Nie nadpisuj")
        self.assertFalse(saved["enabled"])

    def test_fills_only_missing_catalog_fields(self):
        self.service.get_item.return_value = existing_item(
            name="",
            market="",
            currency="",
        )

        self.importer.import_definition(self.definition)

        saved = self.service.save_item.call_args.kwargs
        self.assertEqual(saved["name"], "Allegro")
        self.assertEqual(saved["market"], "GPW")
        self.assertEqual(saved["currency"], "PLN")

    def test_skips_already_matching_company(self):
        self.service.get_item.return_value = existing_item(
            group_name="WIG20",
        )

        result = self.importer.import_definition(self.definition)

        self.assertEqual(result.added, 0)
        self.assertEqual(result.updated, 0)
        self.assertEqual(result.skipped, 1)
        self.service.save_item.assert_not_called()

    def test_total_contains_all_processed_companies(self):
        self.service.get_item.side_effect = [
            None,
            existing_item(),
            existing_item(
                ticker="DNP",
                name="Dino",
                group_name="WIG20",
            ),
        ]
        definition = GroupDefinition(
            name="WIG20",
            companies=(
                GroupCompany("ALR", "Alior Bank", "GPW", "PLN"),
                GroupCompany("ALE", "Allegro", "GPW", "PLN"),
                GroupCompany("DNP", "Dino Polska", "GPW", "PLN"),
            ),
        )

        result = self.importer.import_definition(definition)

        self.assertEqual(result.total, 3)
        self.assertEqual(result.added, 1)
        self.assertEqual(result.updated, 1)
        self.assertEqual(result.skipped, 1)


if __name__ == "__main__":
    unittest.main()

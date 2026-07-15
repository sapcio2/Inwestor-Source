"""Testy BaseBuilder."""

import unittest

from app.intelligence.builders.base_builder import BaseBuilder


class DummyBuilder(BaseBuilder):
    def build(self):
        return []


class BaseBuilderTests(unittest.TestCase):
    def test_dummy_builder_returns_empty_list(self):
        builder = DummyBuilder()

        self.assertEqual(builder.build(), [])


if __name__ == "__main__":
    unittest.main()

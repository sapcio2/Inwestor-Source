from pathlib import Path
import ast
import json
import unittest

ROOT = Path(__file__).resolve().parents[1]
COORD = ROOT / "integrations/home_assistant/custom_components/inwestor/coordinator.py"
MANIFEST = ROOT / "integrations/home_assistant/custom_components/inwestor/manifest.json"


class HA9eFix1EventFormatterCallTests(unittest.TestCase):
    def _tree(self):
        return ast.parse(COORD.read_text())

    def _coordinator_class(self):
        tree = self._tree()
        return next(
            node
            for node in tree.body
            if isinstance(node, ast.ClassDef)
            and node.name == "InwestorCoordinator"
        )

    def test_event_formatter_is_module_level_helper(self):
        tree = self._tree()
        helpers = [
            node for node in tree.body
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef))
            and node.name == "_event_title_and_message"
        ]
        self.assertEqual(len(helpers), 1)

    def test_event_processor_calls_module_helper_not_self_method(self):
        coordinator = self._coordinator_class()
        method = next(
            node for node in coordinator.body
            if isinstance(node, ast.AsyncFunctionDef)
            and node.name == "_process_buy_signal_events"
        )

        direct_calls = []
        self_calls = []
        for node in ast.walk(method):
            if not isinstance(node, ast.Call):
                continue
            func = node.func
            if isinstance(func, ast.Name) and func.id == "_event_title_and_message":
                direct_calls.append(node)
            if (
                isinstance(func, ast.Attribute)
                and func.attr == "_event_title_and_message"
                and isinstance(func.value, ast.Name)
                and func.value.id == "self"
            ):
                self_calls.append(node)

        self.assertEqual(len(direct_calls), 1)
        self.assertEqual(self_calls, [])

    def test_notify_failure_is_contained_inside_event_processor(self):
        text = COORD.read_text()
        self.assertIn('await self.hass.services.async_call(', text)
        self.assertIn('except Exception:', text)
        self.assertIn(
            '"Inwestor HA9d.2: failed to send buy-signal event id=%s"',
            text,
        )

    def test_manifest_version_is_at_least_0_3_4(self):
        data = json.loads(MANIFEST.read_text())
        version = tuple(int(part) for part in str(data["version"]).split("."))
        self.assertGreaterEqual(version, (0, 3, 4))


if __name__ == "__main__":
    unittest.main()

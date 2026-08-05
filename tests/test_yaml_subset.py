import importlib.util
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "skills/strategy-research/scripts/sr_yaml.py"


def load():
    spec = importlib.util.spec_from_file_location("sr_yaml", SCRIPT)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class YamlSubsetTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.yaml = load()

    def test_parse_nested_mapping_and_sequence(self):
        text = """
registry_version: 1
active_idea_id: IDEA-001
ideas:
  - idea_id: IDEA-001
    title: MACD
    progress:
      research_actions_completed: 2
      blocked: false
    blockers: []
    tags:
      - a
      - b
  - idea_id: IDEA-002
    title: "Volume: Breakout"
"""
        data = self.yaml.parse_yaml(text)
        self.assertEqual(1, data["registry_version"])
        self.assertEqual("IDEA-001", data["active_idea_id"])
        self.assertEqual(2, len(data["ideas"]))
        self.assertEqual(2, data["ideas"][0]["progress"]["research_actions_completed"])
        self.assertFalse(data["ideas"][0]["progress"]["blocked"])
        self.assertEqual([], data["ideas"][0]["blockers"])
        self.assertEqual(["a", "b"], data["ideas"][0]["tags"])
        self.assertEqual("Volume: Breakout", data["ideas"][1]["title"])

    def test_scalars_and_comments(self):
        text = """
a: null
b: true
c: 42
d: plain text  # 注释
e: "quoted: value"
"""
        data = self.yaml.parse_yaml(text)
        self.assertIsNone(data["a"])
        self.assertIs(True, data["b"])
        self.assertEqual(42, data["c"])
        self.assertEqual("plain text", data["d"])
        self.assertEqual("quoted: value", data["e"])

    def test_round_trip(self):
        original = {
            "registry_version": 1,
            "active_idea_id": None,
            "ideas": [
                {
                    "idea_id": "IDEA-001",
                    "title": "MACD",
                    "progress": {"research_actions_completed": 0},
                    "tags": ["a", "b"],
                }
            ],
        }
        text = self.yaml.dump_yaml(original)
        self.assertEqual(original, self.yaml.parse_yaml(text))


if __name__ == "__main__":
    unittest.main()

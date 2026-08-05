import importlib.util
import sys
import tempfile
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SCRIPTS = ROOT / "skills/strategy-research/scripts"
sys.path.insert(0, str(SCRIPTS))


def load(name):
    spec = importlib.util.spec_from_file_location(name, SCRIPTS / f"{name}.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class RegistryFlowTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.init = load("init_registry")
        cls.new_idea = load("new_idea")
        cls.switch = load("switch_idea")
        cls.registry = load("validate_registry")
        cls.case = load("validate_case")

    def test_full_idea_lifecycle(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self.assertEqual(0, self.init.main(["--project", str(root)]))
            registry_path = root / "Docs/strategy-research/registry.yaml"
            self.assertTrue(registry_path.is_file())
            ok, errors = self.registry.validate_registry(registry_path)
            self.assertTrue(ok, errors)

            self.assertEqual(
                0,
                self.new_idea.main(
                    ["--project", str(root), "--title", "MACD Divergence", "--summary", "test"]
                ),
            )
            idea_dir = root / "Docs/strategy-research/ideas/IDEA-001-macd-divergence"
            self.assertTrue((idea_dir / "case.yaml").is_file())
            ok, errors = self.case.validate_case(idea_dir / "case.yaml")
            self.assertTrue(ok, errors)
            ok, errors = self.registry.validate_registry(registry_path)
            self.assertTrue(ok, errors)

            self.assertEqual(
                0,
                self.new_idea.main(
                    ["--project", str(root), "--title", "Funding Rate Mean Reversion"]
                ),
            )
            self.assertTrue(
                (root / "Docs/strategy-research/ideas/IDEA-002-funding-rate-mean-reversion/case.yaml").is_file()
            )
            ok, errors = self.registry.validate_registry(registry_path)
            self.assertTrue(ok, errors)

            self.assertEqual(0, self.switch.main(["--project", str(root), "IDEA-002"]))
            ok, errors = self.registry.validate_registry(registry_path)
            self.assertTrue(ok, errors)

    def test_new_idea_does_not_overwrite_active(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self.init.main(["--project", str(root)])
            self.new_idea.main(["--project", str(root), "--title", "First"])
            self.new_idea.main(["--project", str(root), "--title", "Second"])
            registry_path = root / "Docs/strategy-research/registry.yaml"
            data = load("sr_yaml").parse_yaml(registry_path.read_text(encoding="utf-8"))
            self.assertEqual("IDEA-001", data["active_idea_id"])
            self.assertEqual(2, len(data["ideas"]))


if __name__ == "__main__":
    unittest.main()

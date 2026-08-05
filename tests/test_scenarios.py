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


class ScenarioTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.init = load("init_registry")
        cls.new_idea = load("new_idea")
        cls.registry = load("validate_registry")
        cls.case = load("validate_case")
        cls.render = load("render_registry")
        cls.yaml = load("sr_yaml")

    def _fresh_project(self):
        tmp = tempfile.TemporaryDirectory()
        root = Path(tmp.name)
        self.init.main(["--project", str(root)])
        self.addCleanup(tmp.cleanup)
        return root

    def test_two_independent_ideas_coexist(self):
        root = self._fresh_project()
        self.new_idea.main(["--project", str(root), "--title", "Trend Follow"])
        self.new_idea.main(["--project", str(root), "--title", "Funding Arb"])
        registry_path = root / "Docs/strategy-research/registry.yaml"
        data = self.yaml.parse_yaml(registry_path.read_text(encoding="utf-8"))
        self.assertEqual(2, len(data["ideas"]))
        self.assertEqual("IDEA-001", data["active_idea_id"])
        ok, errors = self.registry.validate_registry(registry_path)
        self.assertTrue(ok, errors)

    def test_list_renders_stable_id_mapping(self):
        root = self._fresh_project()
        self.new_idea.main(["--project", str(root), "--title", "First"])
        self.new_idea.main(["--project", str(root), "--title", "Second"])
        registry_path = root / "Docs/strategy-research/registry.yaml"
        data = self.yaml.parse_yaml(registry_path.read_text(encoding="utf-8"))
        md = self.render.render_markdown(data)
        self.assertIn("一=IDEA-001", md)
        self.assertIn("二=IDEA-002", md)
        self.assertIn("IDEA-001", md.split("\n")[4])

    def test_closed_case_requires_closure_fields(self):
        root = self._fresh_project()
        self.new_idea.main(["--project", str(root), "--title", "Closed Later"])
        case_path = root / "Docs/strategy-research/ideas/IDEA-001-closed-later/case.yaml"
        case = self.yaml.parse_yaml(case_path.read_text(encoding="utf-8"))
        case["lifecycle"]["status"] = "closed"
        case_path.write_text(self.yaml.dump_yaml(case), encoding="utf-8")
        ok, errors = self.case.validate_case(case_path)
        self.assertFalse(ok)
        self.assertTrue(any("closure_result" in error for error in errors), errors)
        case["lifecycle"]["closure_result"] = "stopped_by_user"
        case["lifecycle"]["closed_at"] = "2026-08-05T12:00:00Z"
        case["case_hash"] = self.new_idea.hash_case(self.yaml.dump_yaml(case))
        case_path.write_text(self.yaml.dump_yaml(case), encoding="utf-8")
        ok, errors = self.case.validate_case(case_path)
        self.assertTrue(ok, errors)

    def test_registry_rejects_path_outside_docs(self):
        root = self._fresh_project()
        self.new_idea.main(["--project", str(root), "--title", "Bad Path"])
        registry_path = root / "Docs/strategy-research/registry.yaml"
        data = self.yaml.parse_yaml(registry_path.read_text(encoding="utf-8"))
        data["ideas"][0]["path"] = "../outside"
        registry_path.write_text(self.yaml.dump_yaml(data), encoding="utf-8")
        ok, errors = self.registry.validate_registry(registry_path)
        self.assertFalse(ok)
        self.assertTrue(any("path 必须在 Docs/strategy-research 下" in error for error in errors), errors)


if __name__ == "__main__":
    unittest.main()

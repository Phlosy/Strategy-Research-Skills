import importlib.util
import tempfile
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
FIXTURES = ROOT / "tests/fixtures"
MANIFEST = ROOT / "shared/references/role-source-manifest.json"


def load(name):
    spec = importlib.util.spec_from_file_location(
        name, ROOT / "shared" / "scripts" / f"{name}.py"
    )
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class RoleOpinionValidatorTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.validator = load("validate_role_opinions")
        cls.prepare = load("prepare_role_input")
        cls.manifest = cls.validator.load_manifest(MANIFEST)

    def test_valid_discussion_passes(self):
        ok, errors, _ = self.validator.validate_opinions(
            FIXTURES / "role-discussion-valid.md", FIXTURES / "role-ledger.jsonl", self.manifest
        )
        self.assertTrue(ok, errors)

    def test_invalid_discussion_fails_on_concept_and_ev(self):
        ok, errors, _ = self.validator.validate_opinions(
            FIXTURES / "role-discussion-invalid.md", FIXTURES / "role-ledger.jsonl", self.manifest
        )
        self.assertFalse(ok)
        self.assertTrue(any("最小基线对照" in error for error in errors), errors)
        self.assertTrue(any("EV-999" in error for error in errors), errors)

    def test_sections_are_split_by_role_header(self):
        text = (FIXTURES / "role-discussion-valid.md").read_text(encoding="utf-8")
        sections = self.validator.split_sections(text)
        self.assertEqual(["Marcus", "Quinn", "Nora"], [name for name, _ in sections])

    def test_prepare_role_input_creates_isolated_packs(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp)
            rc = self.prepare.main(
                [
                    "--case",
                    str(FIXTURES / "handoff-parent.md"),
                    "--ledger",
                    str(FIXTURES / "role-ledger.jsonl"),
                    "--out",
                    str(out),
                    "--roles",
                    "Quinn,Nora",
                ]
            )
            self.assertEqual(0, rc)
            for name in ("Quinn", "Nora"):
                pack = out / name / "input.md"
                self.assertTrue(pack.is_file(), pack)
                text = pack.read_text(encoding="utf-8")
                self.assertIn("来源范围", text)
                self.assertIn("强制要素", text)


if __name__ == "__main__":
    unittest.main()

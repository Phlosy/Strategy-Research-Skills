import importlib.util
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
FIXTURES = ROOT / "tests/fixtures"
LEDGER = FIXTURES / "role-ledger.jsonl"


def load(name):
    spec = importlib.util.spec_from_file_location(
        name, ROOT / "shared" / "scripts" / f"{name}.py"
    )
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class PivotValidatorTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.pivot = load("validate_pivot_proposal")

    def test_new_family_with_external_evidence_passes(self):
        ok, errors, _ = self.pivot.validate_pivot(
            FIXTURES / "pivot-proposal-valid.md", FIXTURES / "pivot-case.md", LEDGER
        )
        self.assertTrue(ok, errors)

    def test_same_family_with_two_evidences_passes(self):
        ok, errors, _ = self.pivot.validate_pivot(
            FIXTURES / "pivot-proposal-same-family.md", FIXTURES / "pivot-case.md", LEDGER
        )
        self.assertTrue(ok, errors)

    def test_no_external_evidence_fails(self):
        ok, errors, _ = self.pivot.validate_pivot(
            FIXTURES / "pivot-proposal-no-evidence.md", FIXTURES / "pivot-case.md", LEDGER
        )
        self.assertFalse(ok)
        self.assertTrue(any("未引用任何外部来源" in error for error in errors), errors)

    def test_family_hard_stop_requires_override(self):
        ok, errors, _ = self.pivot.validate_pivot(
            FIXTURES / "pivot-proposal-deadend.md", FIXTURES / "pivot-case-deadend.md", LEDGER
        )
        self.assertFalse(ok)
        self.assertTrue(any("硬停" in error for error in errors), errors)


if __name__ == "__main__":
    unittest.main()

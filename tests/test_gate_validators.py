import importlib.util
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
FIXTURES = ROOT / "tests/fixtures"


def load(name):
    spec = importlib.util.spec_from_file_location(
        name, ROOT / "shared" / "scripts" / f"{name}.py"
    )
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class GateValidatorTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.gates = load("validate_gates")
        cls.handoff = load("validate_handoff")

    def test_valid_preregistration_passes(self):
        ok, errors = self.gates.validate_preregistration(FIXTURES / "gate-valid-prereg.md")
        self.assertTrue(ok, errors)

    def test_unconfirmed_preregistration_fails(self):
        ok, errors = self.gates.validate_preregistration(FIXTURES / "gate-invalid-prereg.md")
        self.assertFalse(ok)
        self.assertTrue(any("user_confirmed_at" in error for error in errors), errors)

    def test_report_requires_single_locked_fold_evaluation(self):
        ok, errors = self.gates.validate_report(FIXTURES / "gate-valid-report.md")
        self.assertTrue(ok, errors)
        ok, errors = self.gates.validate_report(FIXTURES / "gate-invalid-report.md")
        self.assertFalse(ok)
        self.assertTrue(any("locked_test_evaluated_once" in error for error in errors), errors)

    def test_handoff_requires_full_open_item_coverage(self):
        ok, messages = self.handoff.validate_handoff(
            FIXTURES / "handoff-parent.md", FIXTURES / "handoff-child-ok.md"
        )
        self.assertTrue(ok, messages)
        ok, messages = self.handoff.validate_handoff(
            FIXTURES / "handoff-parent.md", FIXTURES / "handoff-child-missing.md"
        )
        self.assertFalse(ok)
        self.assertTrue(any("DISSENT-02" in message for message in messages), messages)
        self.assertTrue(any("EV-001" in message for message in messages), messages)


if __name__ == "__main__":
    unittest.main()

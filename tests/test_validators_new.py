import importlib.util
import sys
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SCRIPTS = ROOT / "skills/strategy-research/scripts"
FIXTURES = ROOT / "tests/fixtures"
sys.path.insert(0, str(SCRIPTS))


def load(name):
    spec = importlib.util.spec_from_file_location(name, SCRIPTS / f"{name}.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class WorkOrderValidatorTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.validator = load("validate_work_order")
        cls.gate = load("validate_gate")
        cls.freeze = load("validate_freeze_contract")

    def test_valid_work_order_passes(self):
        ok, errors = self.validator.validate_work_order(FIXTURES / "sr-work-order-valid.yaml")
        self.assertTrue(ok, errors)

    def test_multi_change_work_order_fails(self):
        ok, errors = self.validator.validate_work_order(
            FIXTURES / "sr-work-order-multi-change.yaml"
        )
        self.assertFalse(ok)
        self.assertTrue(any("single_change" in error for error in errors), errors)

    def test_gate_requires_confirmation(self):
        ok, errors = self.gate.validate_work(FIXTURES / "sr-work-order-valid.yaml")
        self.assertTrue(ok, errors)
        ok, errors = self.gate.validate_work(FIXTURES / "sr-work-order-multi-change.yaml")
        self.assertFalse(ok)
        ok, errors = self.gate.validate_research(FIXTURES / "sr-research-task-unconfirmed.yaml")
        self.assertFalse(ok)
        self.assertTrue(any("user_confirmed_at" in error for error in errors), errors)

    def test_valid_freeze_contract_passes(self):
        ok, errors = self.freeze.validate_freeze_contract(
            FIXTURES / "sr-freeze-contract-valid.yaml"
        )
        self.assertTrue(ok, errors)
        ok, errors = self.gate.validate_freeze(FIXTURES / "sr-freeze-contract-valid.yaml")
        self.assertTrue(ok, errors)

    def test_invalid_freeze_contract_fails(self):
        ok, errors = self.freeze.validate_freeze_contract(
            FIXTURES / "sr-freeze-contract-invalid.yaml"
        )
        self.assertFalse(ok)
        self.assertTrue(any("no_retuning" in error for error in errors), errors)
        self.assertTrue(any("stress_matrix" in error for error in errors), errors)


if __name__ == "__main__":
    unittest.main()

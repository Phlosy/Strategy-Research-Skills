import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


class LifecycleHandoffTests(unittest.TestCase):
    def test_lifecycle_contract_has_allowed_and_forbidden_transitions(self):
        text = (ROOT / "shared/references/lifecycle-gates.md").read_text(encoding="utf-8")
        for transition in (
            "idea -> draft",
            "draft -> candidate",
            "candidate -> challenger",
            "challenger -> candidate",
            "candidate -> frozen",
        ):
            self.assertIn(transition, text)
        for forbidden in ("frozen -> candidate: forbidden", "rejected -> frozen: forbidden"):
            self.assertIn(forbidden, text)

    def test_lifecycle_contract_covers_terminal_and_insufficient_paths(self):
        text = (ROOT / "shared/references/lifecycle-gates.md").read_text(encoding="utf-8")
        for transition in (
            "idea -> stopped",
            "draft -> stopped",
            "draft -> no_edge",
            "draft -> insufficient_evidence",
            "challenger -> rejected",
            "challenger -> insufficient_evidence",
            "candidate -> rejected",
            "candidate -> insufficient_evidence",
        ):
            self.assertIn(transition, text)

    def test_each_skill_declares_input_output_and_stop_boundary(self):
        expected = {
            "sr-create": ("idea", "draft"),
            "sr-research": ("draft", "candidate"),
            "sr-experiment": ("candidate", "challenger"),
            "sr-freeze": ("candidate", "frozen"),
        }
        for skill, (input_state, output_state) in expected.items():
            text = (ROOT / "skills" / skill / "SKILL.md").read_text(encoding="utf-8")
            self.assertIn(f"input_state: {input_state}", text)
            self.assertIn(f"output_state: {output_state}", text)
            self.assertIn("停止条件", text)

    def test_all_stage_templates_carry_parent_hash(self):
        templates = [
            ROOT / "skills/sr-research/assets/candidate-report-template.md",
            ROOT / "skills/sr-experiment/assets/experiment-report-template.md",
            ROOT / "skills/sr-freeze/assets/frozen-release-template.md",
        ]
        for template in templates:
            self.assertIn("parent_sha256:", template.read_text(encoding="utf-8"), str(template))


if __name__ == "__main__":
    unittest.main()

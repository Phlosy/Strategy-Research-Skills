import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SKILL = ROOT / "skills/strategy-research"


class LifecycleClosureTests(unittest.TestCase):
    def assertContains(self, relative, fragments):
        text = (SKILL / relative).read_text(encoding="utf-8")
        for fragment in fragments:
            self.assertIn(fragment, text, f"{relative}: missing {fragment}")

    def test_idea_lifecycle_statuses_defined(self):
        self.assertContains(
            "references/lifecycle-and-closure.md",
            ["active", "paused", "blocked", "closure_proposed", "closed", "superseded"],
        )

    def test_closure_results_defined(self):
        self.assertContains(
            "references/lifecycle-and-closure.md",
            ["frozen", "no_edge", "insufficient_evidence", "exhausted", "stopped_by_user"],
        )

    def test_forbidden_auto_transitions(self):
        self.assertContains(
            "references/discussion-loop.md",
            ["不允许 Research 自动跳到 Work", "不允许 Work 自动创建下一个 Work", "不允许 Work 自动进入 Freeze"],
        )

    def test_user_final_approval_required(self):
        self.assertContains(
            "references/lifecycle-and-closure.md",
            ["closure_proposed", "用户确认后才进入 `closed`"],
        )

    def test_completion_contract_fields_in_template(self):
        template = (SKILL / "templates/strategy-case.yaml").read_text(encoding="utf-8")
        for field in (
            "success_conditions",
            "mandatory_questions",
            "max_research_actions",
            "max_work_actions",
            "max_freeze_attempts",
            "same_failure_limit",
            "no_progress_limit",
        ):
            self.assertIn(field, template, f"missing {field}")

    def test_action_statuses_defined(self):
        self.assertContains("references/work-action.md", ["supported", "rejected", "partially_supported", "inconclusive", "invalid", "blocked"])
        self.assertContains("references/freeze-action.md", ["frozen", "rejected", "insufficient_evidence", "invalid_freeze", "cancelled"])


if __name__ == "__main__":
    unittest.main()

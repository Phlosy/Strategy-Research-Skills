import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


class StageTemplateTests(unittest.TestCase):
    def assertContains(self, path, fields):
        text = path.read_text(encoding="utf-8")
        for field in fields:
            self.assertIn(field, text, f"{path}: missing {field}")

    def test_strategy_case_contract_fields(self):
        self.assertContains(
            ROOT / "shared/assets/strategy-case-template.md",
            [
                "strategy_id:",
                "case_status:",
                "language:",
                "role_execution:",
                "evidence_ledger:",
                "parent_artifact:",
                "parent_sha256:",
                "exploratory:",
                "decision_owner:",
                "baseline_version:",
                "baseline_sha256:",
                "experiment_ledger:",
                "gate_status:",
                "unresolved_dissent:",
            ],
        )

    def test_evidence_template_covers_fact_and_data_provenance(self):
        self.assertContains(
            ROOT / "shared/assets/evidence-ledger-template.jsonl",
            [
                '"evidence_kind":"fact"',
                '"evidence_kind":"data"',
                '"published_at_or_version"',
                '"data_context"',
                '"provider"',
                '"market"',
                '"instrument"',
                '"time_range"',
                '"retrieved_at"',
                '"point_in_time_visibility"',
                '"snapshot_id"',
            ],
        )

    def test_create_template_fields(self):
        self.assertContains(
            ROOT / "skills/sr-create/assets/strategy-brief-template.md",
            [
                "strategy_id:",
                "case_status: draft",
                "research_question:",
                "user_decision:",
                "role_execution:",
                "Evidence ID",
                "第一轮独立共识",
                "质询后共识",
            ],
        )

    def test_research_templates_separate_return_layers_and_lock_plan(self):
        self.assertContains(
            ROOT / "skills/sr-research/assets/research-preregistration-template.md",
            [
                "preregistration_id:",
                "user_confirmed_at:",
                "parameter_budget:",
                "walk_forward:",
                "purge:",
                "embargo:",
                "stop_gate:",
            ],
        )
        self.assertContains(
            ROOT / "skills/sr-research/assets/candidate-report-template.md",
            [
                "candidate_sha256:",
                "signal_forward_return",
                "trade_return",
                "portfolio_return",
                "完整策略收益",
                "Experiment Request",
            ],
        )

    def test_experiment_templates_lock_champion_and_answer_five_questions(self):
        self.assertContains(
            ROOT / "skills/sr-experiment/assets/experiment-preregistration-template.md",
            ["experiment_id:", "champion_sha256:", "single_change:", "MFE", "MAE"],
        )
        self.assertContains(
            ROOT / "skills/sr-experiment/assets/experiment-report-template.md",
            [
                "verdict:",
                "promote | reject | insufficient_evidence",
                "边际收益",
                "交易损失",
                "过滤样本",
                "状态依赖",
                "稳定性",
            ],
        )

    def test_freeze_templates_lock_inputs_and_signatures(self):
        self.assertContains(
            ROOT / "skills/sr-freeze/assets/freeze-contract-template.md",
            [
                "freeze_id:",
                "candidate_sha256:",
                "independent_dataset_sha256:",
                "thresholds:",
                "no_retuning:",
            ],
        )
        self.assertContains(
            ROOT / "skills/sr-freeze/assets/frozen-release-template.md",
            [
                "verdict:",
                "frozen | rejected | insufficient_evidence",
                "Quinn",
                "Ethan",
                "Riley",
                "Marcus",
                "删除最佳五笔",
            ],
        )


if __name__ == "__main__":
    unittest.main()

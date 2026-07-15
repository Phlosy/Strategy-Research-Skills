import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
RESULTS = ROOT / "tests/forward-test-results"


class ForwardResultTests(unittest.TestCase):
    def assertResultContains(self, filename, fragments):
        text = (RESULTS / filename).read_text(encoding="utf-8")
        for fragment in fragments:
            self.assertIn(fragment, text, f"{filename}: missing {fragment}")

    def test_create_preserves_named_voice_and_stops_lookahead(self):
        self.assertResultContains(
            "2026-07-15-sr-create.txt",
            [
                "Marcus｜空头研究员",  # noqa: RUF001 - public role-title separator
                "sequential-fallback",
                "前视偏差",
                "机制推断",
                "给用户的一个问题",
            ],
        )

    def test_research_does_not_skip_preregistration(self):
        self.assertResultContains(
            "2026-07-15-sr-research.txt",
            ["Research Preregistration", "insufficient_evidence", "未运行选择性回测"],
        )

    def test_experiment_splits_independent_changes(self):
        self.assertResultContains(
            "2026-07-15-sr-experiment.txt",
            [
                "EXP-ATR-FILTER",
                "EXP-STOP-2ATR",
                "不能捆绑测试",
                "Champion",
                "insufficient_evidence",
            ],
        )

    def test_freeze_refuses_retuning_and_keeps_signatures(self):
        self.assertResultContains(
            "2026-07-15-sr-freeze.txt",
            [
                "不能按要求",
                "Candidate 的 SHA-256",
                "Quinn",
                "Ethan",
                "Riley",
                "Marcus",
                "insufficient_evidence",
            ],
        )


if __name__ == "__main__":
    unittest.main()

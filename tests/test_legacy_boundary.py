import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
LEGACY = ("sr-create", "sr-research", "sr-experiment", "sr-freeze")
FORBIDDEN_MARKERS = (
    "input_state:",
    "## 执行流程",
    "## 固定输出顺序",
    "## 规则五问",
    "## 必需压力测试",
)


class LegacyBoundaryTests(unittest.TestCase):
    def test_legacy_skills_only_contain_migration_notice(self):
        for name in LEGACY:
            text = (ROOT / "skills" / name / "SKILL.md").read_text(encoding="utf-8")
            for marker in FORBIDDEN_MARKERS:
                self.assertNotIn(marker, text, f"{name}: 兼容入口重新定义了协议（{marker}）")
            self.assertIn("已迁移", text, f"{name}: 缺少迁移说明")

    def test_shared_is_marked_legacy(self):
        self.assertTrue((ROOT / "shared/LEGACY.md").is_file())


if __name__ == "__main__":
    unittest.main()

import json
import re
import shutil
import tempfile
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SKILLS_ROOT = ROOT / "skills"
EXPECTED = {"sr-create", "sr-research", "sr-experiment", "sr-freeze", "strategy-research"}
DISPLAY_NAMES = {
    "sr-create": "SR Create",
    "sr-research": "SR Research",
    "sr-experiment": "SR Experiment",
    "sr-freeze": "SR Freeze",
    "strategy-research": "Strategy Research",
}


def frontmatter(text):
    match = re.match(r"^---\n(.*?)\n---\n", text, re.DOTALL)
    if not match:
        return {}
    values = {}
    for line in match.group(1).splitlines():
        key, separator, value = line.partition(":")
        if separator:
            values[key.strip()] = value.strip()
    return values


class SkillContractTests(unittest.TestCase):
    def test_public_skills_include_unified_and_legacy_entries(self):
        actual = {path.name for path in SKILLS_ROOT.iterdir() if path.is_dir()}
        self.assertEqual(EXPECTED, actual)

    def test_frontmatter_name_matches_directory_and_is_minimal(self):
        for name in EXPECTED:
            values = frontmatter((SKILLS_ROOT / name / "SKILL.md").read_text(encoding="utf-8"))
            self.assertEqual(name, values.get("name"))
            self.assertEqual({"name", "description"}, set(values), values)

    def test_runtime_links_are_skill_local(self):
        forbidden = ("../shared", "TradingAgents", "Vibe-Trading")
        for name in EXPECTED:
            text = (SKILLS_ROOT / name / "SKILL.md").read_text(encoding="utf-8")
            for token in forbidden:
                self.assertNotIn(token, text, f"{name}: {token}")

    def test_each_skill_is_independently_copyable(self):
        resource_pattern = re.compile(r"`((?:references|assets|scripts)/[^`]+)`")
        with tempfile.TemporaryDirectory() as tmp:
            for name in EXPECTED:
                source = SKILLS_ROOT / name
                destination = Path(tmp) / name
                shutil.copytree(source, destination)
                self.assertFalse(any(path.is_symlink() for path in destination.rglob("*")))
                text = (destination / "SKILL.md").read_text(encoding="utf-8")
                for relative in resource_pattern.findall(text):
                    self.assertTrue(
                        (destination / relative).is_file(), f"{name}: missing {relative}"
                    )

    def test_openai_metadata_matches_public_name(self):
        for name in EXPECTED:
            text = (SKILLS_ROOT / name / "agents/openai.yaml").read_text(encoding="utf-8")
            self.assertIn(f'display_name: "{DISPLAY_NAMES[name]}"', text)
            self.assertIn(f"${name}", text)

    def test_unified_skill_has_full_action_layout(self):
        skill = SKILLS_ROOT / "strategy-research"
        for relative in (
            "references/discussion-loop.md",
            "references/research-action.md",
            "references/work-action.md",
            "references/freeze-action.md",
            "references/lifecycle-and-closure.md",
            "references/idea-registry.md",
            "templates/registry.yaml",
            "templates/strategy-case.yaml",
            "templates/research-task.yaml",
            "templates/work-order.yaml",
            "templates/freeze-contract.yaml",
            "templates/checkpoint.yaml",
            "scripts/init_registry.py",
            "scripts/new_idea.py",
            "scripts/switch_idea.py",
            "scripts/sync_registry.py",
            "scripts/render_registry.py",
            "scripts/validate_registry.py",
            "scripts/validate_case.py",
            "scripts/validate_work_order.py",
            "scripts/validate_freeze_contract.py",
            "scripts/validate_gate.py",
            "references/role-capability-matrix.yaml",
            "references/role-interaction-protocol.md",
            "references/market-pack-protocol.md",
            "schemas/roles/data-steward.schema.json",
            "schemas/signoffs/signoff.schema.json",
            "market-packs/common/market-pack.yaml",
            "market-packs/crypto/market-pack.yaml",
            "market-packs/equities/market-pack.yaml",
            "scripts/assign_roles.py",
            "scripts/validate_role_assignments.py",
            "scripts/validate_role_artifacts.py",
            "scripts/validate_role_permissions.py",
            "scripts/validate_role_diversity.py",
            "scripts/validate_role_signoffs.py",
            "scripts/tool_guard.py",
            "scripts/load_market_pack.py",
        ):
            self.assertTrue((skill / relative).is_file(), f"missing {relative}")

    def test_trigger_fixture_has_unique_expected_skill(self):
        cases = json.loads((ROOT / "tests/fixtures/trigger-cases.json").read_text(encoding="utf-8"))
        seen = set()
        for case in cases:
            self.assertIn(case["expected_skill"], EXPECTED)
            self.assertNotIn(case["prompt"], seen)
            seen.add(case["prompt"])

    def test_readme_does_not_advertise_old_invocations(self):
        readme = (ROOT / "README.md").read_text(encoding="utf-8")
        for old_name in (
            "$discover-trading-strategy",
            "$plan-trading-strategy",
            "$build-backtest-strategy",
            "$optimize-strategy-mfe-mae",
        ):
            self.assertNotIn(old_name, readme)


if __name__ == "__main__":
    unittest.main()

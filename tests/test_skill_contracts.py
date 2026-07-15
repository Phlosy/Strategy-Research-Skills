import json
import re
import shutil
import tempfile
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SKILLS_ROOT = ROOT / "skills"
EXPECTED = {"sr-create", "sr-research", "sr-experiment", "sr-freeze"}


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
    def test_only_four_public_skills_exist(self):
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
            display = "SR " + name.removeprefix("sr-").title()
            self.assertIn(f'display_name: "{display}"', text)
            self.assertIn(f"${name}", text)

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

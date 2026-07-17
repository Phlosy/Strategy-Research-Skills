import json
import os
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
INSTALLER = ROOT / "bin/install.js"
SKILLS = ("sr-create", "sr-research", "sr-experiment", "sr-freeze")


@unittest.skipUnless(shutil.which("node"), "Node.js is required for npm installer tests")
class NpmInstallerTests(unittest.TestCase):
    def run_installer(self, codex_home, *arguments):
        environment = os.environ.copy()
        environment["CODEX_HOME"] = str(codex_home)
        return subprocess.run(
            ["node", str(INSTALLER), *arguments],
            cwd=ROOT,
            env=environment,
            capture_output=True,
            text=True,
            check=False,
        )

    def test_package_exposes_single_installer_binary(self):
        package = json.loads((ROOT / "package.json").read_text(encoding="utf-8"))
        self.assertEqual(
            {"strategy-research-skills": "bin/install.js"}, package["bin"]
        )
        self.assertEqual(">=18", package["engines"]["node"])

    @unittest.skipUnless(shutil.which("npx"), "npx is required for package execution tests")
    def test_packed_package_runs_through_npx(self):
        with tempfile.TemporaryDirectory() as tmp:
            package_result = subprocess.run(
                ["npm", "pack", "--silent", "--pack-destination", tmp],
                cwd=ROOT,
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(0, package_result.returncode, package_result.stderr)
            archive = Path(tmp) / package_result.stdout.strip().splitlines()[-1]
            target = Path(tmp) / "installed-skills"

            install_result = subprocess.run(
                [
                    "npx",
                    "--yes",
                    f"--package={archive}",
                    "--",
                    "strategy-research-skills",
                    "--skill",
                    "sr-create",
                    "--target",
                    str(target),
                ],
                cwd=ROOT,
                capture_output=True,
                text=True,
                check=False,
            )

            self.assertEqual(0, install_result.returncode, install_result.stderr)
            self.assertTrue((target / "sr-create" / "SKILL.md").is_file())

    def test_installs_all_skills_into_codex_home(self):
        with tempfile.TemporaryDirectory() as tmp:
            codex_home = Path(tmp) / "codex-home"
            result = self.run_installer(codex_home)

            self.assertEqual(0, result.returncode, result.stderr)
            for name in SKILLS:
                installed = codex_home / "skills" / name / "SKILL.md"
                self.assertEqual(
                    (ROOT / "skills" / name / "SKILL.md").read_bytes(),
                    installed.read_bytes(),
                )

    def test_existing_skill_aborts_before_installing_anything(self):
        with tempfile.TemporaryDirectory() as tmp:
            codex_home = Path(tmp) / "codex-home"
            existing = codex_home / "skills" / "sr-create"
            existing.mkdir(parents=True)
            marker = existing / "local-change.txt"
            marker.write_text("preserve me", encoding="utf-8")

            result = self.run_installer(codex_home)

            self.assertNotEqual(0, result.returncode)
            self.assertIn("--force", result.stderr)
            self.assertEqual("preserve me", marker.read_text(encoding="utf-8"))
            self.assertFalse((codex_home / "skills" / "sr-research").exists())

    def test_force_replaces_existing_skill(self):
        with tempfile.TemporaryDirectory() as tmp:
            codex_home = Path(tmp) / "codex-home"
            existing = codex_home / "skills" / "sr-create"
            existing.mkdir(parents=True)
            (existing / "local-change.txt").write_text("replace me", encoding="utf-8")

            result = self.run_installer(codex_home, "--skill", "sr-create", "--force")

            self.assertEqual(0, result.returncode, result.stderr)
            self.assertFalse((existing / "local-change.txt").exists())
            self.assertTrue((existing / "SKILL.md").is_file())


if __name__ == "__main__":
    unittest.main()

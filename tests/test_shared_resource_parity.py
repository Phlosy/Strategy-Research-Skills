import importlib.util
import tempfile
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SCRIPT_PATH = ROOT / "scripts/sync_shared_resources.py"


def load_sync_module():
    spec = importlib.util.spec_from_file_location("sync_shared_resources", SCRIPT_PATH)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class SharedResourceParityTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.sync = load_sync_module()

    def test_repository_copies_match_canonical_resources(self):
        self.assertEqual([], self.sync.collect_drift(ROOT))

    def test_drift_reports_every_changed_or_missing_copy(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "shared/references").mkdir(parents=True)
            (root / "skills/sr-create/references").mkdir(parents=True)
            (root / "skills/sr-research/references").mkdir(parents=True)
            (root / "shared/references/policy.md").write_text("canonical\n", encoding="utf-8")
            (root / "skills/sr-create/references/policy.md").write_text("stale\n", encoding="utf-8")
            manifest = {"references/policy.md": ["sr-create", "sr-research"]}
            drift = self.sync.collect_drift(root, manifest)
            self.assertEqual(2, len(drift), drift)
            self.assertTrue(any("stale" in item for item in drift), drift)
            self.assertTrue(any("missing" in item for item in drift), drift)

    def test_synchronize_is_idempotent_and_accepts_empty_manifest(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "shared/references").mkdir(parents=True)
            (root / "shared/references/policy.md").write_text("canonical\n", encoding="utf-8")
            manifest = {"references/policy.md": ["sr-create"]}
            self.assertEqual(
                ["skills/sr-create/references/policy.md"], self.sync.synchronize(root, manifest)
            )
            self.assertEqual([], self.sync.synchronize(root, manifest))
            self.assertEqual([], self.sync.synchronize(root, {}))


if __name__ == "__main__":
    unittest.main()

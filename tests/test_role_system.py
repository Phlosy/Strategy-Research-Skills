import importlib.util
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SCRIPTS = ROOT / "skills/strategy-research/scripts"
FIXTURES = ROOT / "tests/fixtures"
ROLE_FIXTURES = FIXTURES / "roles"
sys.path.insert(0, str(SCRIPTS))


def load(name):
    spec = importlib.util.spec_from_file_location(name, SCRIPTS / f"{name}.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def manifest_roles():
    path = ROOT / "skills/strategy-research/references/role-source-manifest.json"
    return json.loads(path.read_text(encoding="utf-8"))["roles"]


class AssignmentTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.assign = load("assign_roles")
        cls.validator = load("validate_role_assignments")

    def test_research_data_assignment(self):
        result = self.assign.assign(self.assign.load_matrix(), "research", "data")
        ra = result["role_assignment"]
        self.assertEqual("data_steward", ra["owner"])
        self.assertEqual("falsification_lead", ra["challenger"])
        self.assertEqual("reproducibility_auditor", ra["verifier"])

    def test_initial_discussion_does_not_use_all_roles(self):
        result = self.assign.assign(self.assign.load_matrix(), "initial_discussion")
        self.assertIn("research_chair", result["roles"])
        self.assertIn("mechanism_analyst", result["roles"])
        self.assertIn("falsification_lead", result["roles"])
        self.assertLess(len(result["roles"]), 11)

    def test_freeze_requires_all_signatories(self):
        result = self.assign.assign(self.assign.load_matrix(), "freeze")
        self.assertEqual(6, len(result["role_assignment"]["signatories"]))

    def test_assignment_validator_rejects_duplicate_roles(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "assignment.yaml"
            path.write_text(
                "action_id: research\nidea_id: IDEA-001\nmarket_pack: crypto\n"
                "role_assignment:\n  owner: data_steward\n  challenger: data_steward\n  verifier: falsification_lead\n"
                "required_artifacts: [data-contract]\n",
                encoding="utf-8",
            )
            ok, errors = self.validator.validate_assignment(path)
            self.assertFalse(ok)
            self.assertTrue(any("互不相同" in error for error in errors), errors)


class ArtifactSchemaTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.validator = load("validate_role_artifacts")
        cls.schemas = ROOT / "skills/strategy-research/schemas"

    def test_valid_mechanism_map_passes(self):
        ok, errors = self.validator.validate_artifact(
            ROLE_FIXTURES / "mechanism-map-valid.json", "mechanism_analyst", self.schemas
        )
        self.assertTrue(ok, errors)

    def test_generic_opinion_template_fails(self):
        ok, errors = self.validator.validate_artifact(
            ROLE_FIXTURES / "mechanism-map-generic.json", "mechanism_analyst", self.schemas
        )
        self.assertFalse(ok)
        self.assertTrue(any("artifact_type" in error for error in errors), errors)
        self.assertTrue(any("mechanism_chain" in error for error in errors), errors)

    def test_data_steward_requires_veto_and_signoff(self):
        ok, errors = self.validator.validate_artifact(
            ROLE_FIXTURES / "data-contract-valid.json", "data_steward", self.schemas
        )
        self.assertTrue(ok, errors)


class PacketIsolationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.init = load("init_registry")
        cls.new_idea = load("new_idea")
        cls.assign = load("assign_roles")
        cls.prepare = load("prepare_role_input")

    def _prepare_packets(self, isolation="isolated"):
        tmp = tempfile.TemporaryDirectory()
        root = Path(tmp.name)
        self.addCleanup(tmp.cleanup)
        self.init.main(["--project", str(root)])
        self.new_idea.main(["--project", str(root), "--title", "Role Test"])
        idea_dir = root / "Docs/strategy-research/ideas/IDEA-001-role-test"
        assignment = self.assign.assign(self.assign.load_matrix(), "research", "data")
        assignment_path = idea_dir / "assignment.yaml"
        assignment_path.write_text(
            "action_id: research\nidea_id: IDEA-001\nmarket_pack: crypto\n"
            "role_assignment:\n  owner: data_steward\n  challenger: falsification_lead\n  verifier: reproducibility_auditor\n"
            "required_artifacts: [data-contract, falsification-matrix, reproduction-manifest]\n",
            encoding="utf-8",
        )
        out = idea_dir / "role-packets"
        self.prepare.main(
            [
                "--case",
                str(idea_dir / "case.yaml"),
                "--ledger",
                str(idea_dir / "evidence-ledger.jsonl"),
                "--assignment",
                str(assignment_path),
                "--market",
                "crypto",
                "--out",
                str(out),
                "--isolation",
                isolation,
            ]
        )
        return idea_dir, out

    def test_packets_are_isolated_and_different(self):
        _, out = self._prepare_packets()
        for role in ("data_steward", "falsification_lead", "reproducibility_auditor"):
            self.assertTrue((out / role / "packet.yaml").is_file())
            self.assertTrue((out / role / "allowed-tools.yaml").is_file())
            self.assertTrue((out / role / "input-hashes.yaml").is_file())
            self.assertTrue((out / role / "required-output-schema.yaml").is_file())
        iris_tools = (out / "data_steward" / "allowed-tools.yaml").read_text(encoding="utf-8")
        sophia_tools = (out / "falsification_lead" / "allowed-tools.yaml").read_text(encoding="utf-8")
        self.assertIn("data.fetch_raw", iris_tools)
        self.assertNotIn("data.fetch_raw", sophia_tools)
        hash_a = (out / "data_steward" / "packet.yaml").read_text(encoding="utf-8")
        hash_b = (out / "falsification_lead" / "packet.yaml").read_text(encoding="utf-8")
        self.assertNotEqual(hash_a, hash_b)

    def test_sequential_fallback_is_disclosed(self):
        _, out = self._prepare_packets("sequential-fallback")
        readme = (out / "README.md").read_text(encoding="utf-8")
        self.assertIn("single-context committee simulation", readme)
        packet = (out / "data_steward" / "packet.yaml").read_text(encoding="utf-8")
        self.assertIn("sequential-fallback", packet)


class PermissionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.guard = load("tool_guard")
        cls.validator = load("validate_role_permissions")
        cls.manifest = manifest_roles()

    def test_role_tool_denial(self):
        config = self.manifest["mechanism_analyst"]
        ok, _ = self.guard.check_permission(config, "data.fetch_raw", None)
        self.assertFalse(ok)
        ok, _ = self.guard.check_permission(config, "evidence.append", None)
        self.assertTrue(ok)
        iris = self.manifest["data_steward"]
        ok, _ = self.guard.check_permission(iris, "data.fetch_raw", None)
        self.assertTrue(ok)

    def test_path_denial(self):
        config = self.manifest["mechanism_analyst"]
        ok, _ = self.guard.check_permission(config, "evidence.read", "Docs/strategy-research/ideas/IDEA-001/data/raw/x.csv")
        self.assertFalse(ok)

    def test_permission_log_detects_violation(self):
        with tempfile.TemporaryDirectory() as tmp:
            packets = Path(tmp) / "packets"
            (packets / "mechanism_analyst").mkdir(parents=True)
            (packets / "mechanism_analyst" / "allowed-tools.yaml").write_text(
                "allowed_tools: [evidence.read]\ndenied_tools: [data.fetch_raw]\n"
                "allowed_paths: ['{idea_dir}/artifacts/']\ndenied_paths: ['{idea_dir}/data/raw/']\n",
                encoding="utf-8",
            )
            log = Path(tmp) / "usage.jsonl"
            log.write_text(
                json.dumps({"role_id": "mechanism_analyst", "tool": "data.fetch_raw", "path": None}) + "\n",
                encoding="utf-8",
            )
            ok, errors = self.validator.validate_permission_log(log, packets)
            self.assertFalse(ok)
            self.assertTrue(any("data.fetch_raw" in error for error in errors), errors)


class DiversityTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.validator = load("validate_role_diversity")

    def _assignment(self, tmp):
        path = Path(tmp) / "assignment.yaml"
        path.write_text(
            "action_id: research\nidea_id: IDEA-001\nmarket_pack: crypto\n"
            "role_assignment:\n  owner: falsification_lead\n  challenger: statistical_methodologist\n  verifier: data_steward\n"
            "required_artifacts: []\n",
            encoding="utf-8",
        )
        return path

    def test_template_convergence_warns(self):
        with tempfile.TemporaryDirectory() as tmp:
            artifacts = Path(tmp) / "artifacts"
            artifacts.mkdir()
            for name in ("falsification_lead.json", "statistical_methodologist.json"):
                (artifacts / name).write_text(
                    (ROLE_FIXTURES / ("converged-a.json" if "falsification" in name else "converged-b.json")).read_text(encoding="utf-8"),
                    encoding="utf-8",
                )
            (artifacts / "data_steward.json").write_text(
                (ROLE_FIXTURES / "data-contract-valid.json").read_text(encoding="utf-8"),
                encoding="utf-8",
            )
            ok, errors, warnings = self.validator.validate_diversity(self._assignment(tmp), artifacts)
            self.assertTrue(ok, errors)
            self.assertTrue(any("相同段落" in warning for warning in warnings), warnings)
            self.assertTrue(any("证据集重合率" in warning for warning in warnings), warnings)

    def test_missing_artifact_is_error(self):
        with tempfile.TemporaryDirectory() as tmp:
            artifacts = Path(tmp) / "artifacts"
            artifacts.mkdir()
            ok, errors, _ = self.validator.validate_diversity(self._assignment(tmp), artifacts)
            self.assertFalse(ok)
            self.assertTrue(any("缺少专属产物" in error for error in errors), errors)


class SignoffTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.validator = load("validate_role_signoffs")

    def _assignment(self, tmp):
        path = Path(tmp) / "assignment.yaml"
        path.write_text(
            "action_id: freeze\nidea_id: IDEA-001\nmarket_pack: crypto\n"
            "role_assignment:\n  owner: reproducibility_auditor\n  challenger: falsification_lead\n  verifier: data_steward\n"
            "  signatories: [data_steward]\nrequired_artifacts: []\n",
            encoding="utf-8",
        )
        return path

    def test_valid_signoff_passes(self):
        with tempfile.TemporaryDirectory() as tmp:
            artifacts = Path(tmp) / "artifacts"
            artifacts.mkdir()
            (artifacts / "data_steward.json").write_text(
                (ROLE_FIXTURES / "data-contract-valid.json").read_text(encoding="utf-8"),
                encoding="utf-8",
            )
            ok, errors = self.validator.validate_signoffs(self._assignment(tmp), artifacts)
            self.assertTrue(ok, errors)

    def test_veto_requires_remediation(self):
        with tempfile.TemporaryDirectory() as tmp:
            artifacts = Path(tmp) / "artifacts"
            artifacts.mkdir()
            (artifacts / "data_steward.json").write_text(
                (ROLE_FIXTURES / "data-contract-veto.json").read_text(encoding="utf-8"),
                encoding="utf-8",
            )
            ok, errors = self.validator.validate_signoffs(self._assignment(tmp), artifacts)
            self.assertFalse(ok)
            self.assertTrue(any("remediation" in error for error in errors), errors)


class MarketPackTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.loader = load("load_market_pack")

    def test_packs_inject_different_rules(self):
        equities = self.loader.load_market_pack("equities")
        crypto = self.loader.load_market_pack("crypto")
        self.assertIn("price_adjustment", equities["data_contract"])
        self.assertIn("funding_rate", crypto["data_contract"])
        self.assertNotIn("funding_rate", equities["data_contract"])
        ok, errors = self.loader.validate_market_pack(crypto)
        self.assertTrue(ok, errors)

    def test_unknown_market_fails(self):
        with self.assertRaises(ValueError):
            self.loader.load_market_pack("algo-trading")

    def test_data_stub_does_not_fake_data(self):
        script = SCRIPTS / "data/discover.py"
        result = subprocess.run(
            [sys.executable, str(script), "--provider", "nonexistent", "--market", "crypto"],
            capture_output=True,
            text=True,
        )
        self.assertEqual(2, result.returncode)
        self.assertIn("STUB", result.stderr)
        self.assertIn("Nothing fetched or written", result.stderr)


if __name__ == "__main__":
    unittest.main()

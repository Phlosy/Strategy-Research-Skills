import importlib.util
import json
import sys
import tempfile
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SCRIPTS = ROOT / "skills/strategy-research/scripts"
FIXTURES = ROOT / "tests/fixtures"
sys.path.insert(0, str(SCRIPTS))


def load(name):
    spec = importlib.util.spec_from_file_location(name, SCRIPTS / f"{name}.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class RoleGapTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.init = load("init_registry")
        cls.new_idea = load("new_idea")
        cls.assign = load("assign_roles")
        cls.prepare = load("prepare_role_input")
        cls.promote = load("promote_candidate")
        cls.begin = load("begin_freeze")
        cls.finalize = load("finalize_freeze")
        cls.actions = load("action_manager")
        cls.sr_state = load("sr_state")
        cls.sr_yaml = load("sr_yaml")
        cls.vsign = load("validate_role_signoffs")
        cls.vart = load("validate_role_artifacts")
        cls.schemas = ROOT / "skills/strategy-research/schemas"

    def _project(self):
        tmp = tempfile.TemporaryDirectory()
        root = Path(tmp.name)
        self.addCleanup(tmp.cleanup)
        self.init.main(["--project", str(root)])
        self.new_idea.main(["--project", str(root), "--title", "Gap Test"])
        return root, root / "Docs/strategy-research/ideas/IDEA-001-gap-test"

    def _prepare(self, root, idea):
        assignment = self.assign.assign(self.assign.load_matrix(), "research", "data")
        assignment["idea_id"] = "IDEA-001"
        assignment["action_id"] = "research"
        path = idea / "assignment.yaml"
        path.write_text(self.sr_yaml.dump_yaml(assignment), encoding="utf-8")
        out = idea / "role-packets"
        self.prepare.main(["--case", str(idea / "case.yaml"), "--ledger", str(FIXTURES / "role-ledger.jsonl"), "--assignment", str(path), "--market", "crypto", "--out", str(out)])
        return out

    def test_non_empty_evidence_slices_differ(self):
        root, idea = self._project()
        out = self._prepare(root, idea)
        iris = (out / "data_steward" / "evidence-slice.jsonl").read_text(encoding="utf-8")
        marcus = (out / "falsification_lead" / "evidence-slice.jsonl").read_text(encoding="utf-8")
        self.assertIn("EV-002", iris)
        self.assertNotEqual(iris, marcus)
        sophia_facts = json.loads((out / "mechanism_analyst" / "facts.json").read_text(encoding="utf-8")) if (out / "mechanism_analyst").exists() else None
        iris_facts = json.loads((out / "data_steward" / "facts.json").read_text(encoding="utf-8"))
        self.assertEqual("not-disclosed", iris_facts["current_conclusion"])  # see_returns: false
        hashes = {role: (out / role / "packet.yaml").read_text(encoding="utf-8") for role in ("data_steward", "falsification_lead", "reproducibility_auditor")}
        self.assertEqual(3, len(set(hashes.values())))

    def test_strict_schema_rejects_extra_fields(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "artifact.json"
            path.write_text(
                json.dumps({
                    "artifact_type": "mechanism-map",
                    "mechanism_chain": "x", "support_evidence": [], "opposing_evidence": [],
                    "alternative_mechanisms": [], "necessary_conditions": [], "falsifiable_prediction": "x",
                    "withdraw_condition": "x", "trading_advice": "buy now",
                }),
                encoding="utf-8",
            )
            ok, errors = self.vart.validate_artifact(path, "mechanism_analyst", self.schemas)
            self.assertFalse(ok)
            self.assertTrue(any("未允许的字段" in error for error in errors), errors)

    def _promote_setup(self, root, idea, veto_artifact=None):
        work_dir = idea / "work"
        work_dir.mkdir(exist_ok=True)
        order = self.sr_yaml.parse_yaml((FIXTURES / "sr-work-order-valid.yaml").read_text(encoding="utf-8"))
        order["work_id"] = "WORK-001"
        order["market_pack"] = "crypto"
        order["data_contract"]["hash"] = "h"
        (work_dir / "WORK-001.yaml").write_text(self.sr_yaml.dump_yaml(order), encoding="utf-8")
        action = self.actions.plan(root, "IDEA-001", "work", order["question"])
        self.actions._transition(root, "IDEA-001", action["action_id"], "confirmed")
        self.actions._transition(root, "IDEA-001", action["action_id"], "running")
        self.actions._transition(root, "IDEA-001", action["action_id"], "completed", {"result_status": "supported"})
        artifacts = idea / "artifacts" / "roles"
        artifacts.mkdir(parents=True)
        for role in ("data_steward", "statistical_methodologist", "execution_analyst", "risk_analyst", "reproducibility_auditor", "falsification_lead"):
            artifact = {"signoff": {"status": "pass"}, "veto": {"active": False}}
            if veto_artifact and veto_artifact[0] == role:
                artifact = veto_artifact[1]
            (artifacts / f"{role}.json").write_text(json.dumps(artifact), encoding="utf-8")
        return work_dir, artifacts

    def _veto(self, role, rule_id, integrity=False):
        return {
            "signoff": {"status": "fail"},
            "veto": {"active": True, "domain": role, "rule_id": rule_id, "evidence_ids": ["EV-1"], "reason": "r", "remediation": ["fix"]},
        }

    def test_domain_vetoes_block_promote(self):
        for role, rule in (
            ("statistical_methodologist", "STAT-MULTICOMP-004"),
            ("execution_analyst", "EXEC-PRICE-001"),
            ("risk_analyst", "RISK-CONTRACT-001"),
        ):
            root, idea = self._project()
            _, artifacts = self._promote_setup(root, idea, (role, self._veto(role, rule)))
            with self.assertRaises(ValueError) as ctx:
                self.promote.promote(root, "IDEA-001", "WORK-001", "CANDIDATE-001", artifacts)
            self.assertIn("Active Veto", str(ctx.exception))

    def test_repro_veto_blocks_freeze(self):
        root, idea = self._project()
        _, artifacts = self._promote_setup(root, idea, ("reproducibility_auditor", self._veto("reproducibility_auditor", "REPRO-HASH-003")))
        with self.assertRaises(ValueError):
            self.promote.promote(root, "IDEA-001", "WORK-001", "CANDIDATE-001", artifacts)

    def test_user_override_and_integrity_override_rules(self):
        assignment = "action_id: freeze\nidea_id: IDEA-001\nmarket_pack: crypto\nrole_assignment:\n  owner: reproducibility_auditor\n  challenger: falsification_lead\n  verifier: data_steward\n  signatories: [execution_analyst]\nrequired_artifacts: []\n"
        with tempfile.TemporaryDirectory() as tmp:
            root_dir = Path(tmp)
            assignment_path = root_dir / "assignment.yaml"
            assignment_path.write_text(assignment, encoding="utf-8")
            artifacts = root_dir / "artifacts"
            artifacts.mkdir()
            exec_artifact = {
                "signoff": {"status": "fail"},
                "veto": {
                    "active": True, "overridden": True, "domain": "execution", "rule_id": "EXEC-PRICE-001",
                    "evidence_ids": ["EV-1"], "reason": "r", "remediation": ["use bid/ask"],
                    "override_record": {"overridden_rule_id": "EXEC-PRICE-001", "reason": "用户接受假设", "original_veto": "r", "recorded_at": "2026-08-05T00:00:00Z"},
                },
            }
            (artifacts / "execution_analyst.json").write_text(json.dumps(exec_artifact), encoding="utf-8")
            ok, errors = self.vsign.validate_signoffs(assignment_path, artifacts)
            self.assertTrue(ok, errors)
            exec_artifact["veto"]["rule_id"] = "DATA-LOOKAHEAD-001"  # integrity rule 越权使用
            (artifacts / "execution_analyst.json").write_text(json.dumps(exec_artifact), encoding="utf-8")
            ok, errors = self.vsign.validate_signoffs(assignment_path, artifacts)
            self.assertFalse(ok)
            self.assertTrue(any("不在其领域否决清单" in error for error in errors), errors)

    def test_freeze_independence_and_id_reuse(self):
        root, idea = self._project()
        matrix_assignment = self.assign.assign(self.assign.load_matrix(), "freeze")
        self.assertNotIn("mechanism_analyst", matrix_assignment["role_assignment"]["signatories"])
        _, artifacts = self._promote_setup(root, idea)
        self.promote.promote(root, "IDEA-001", "WORK-001", "CANDIDATE-001", artifacts)
        candidate_hash = self.sr_state.sha256_file(idea / "candidates" / "CANDIDATE-001.yaml")
        contract = self.sr_yaml.parse_yaml((FIXTURES / "sr-freeze-contract-valid.yaml").read_text(encoding="utf-8"))
        contract["freeze_id"] = "FREEZE-001"
        contract["candidate_id"] = "CANDIDATE-001"
        contract["candidate_hash"] = candidate_hash
        contract["user_confirmed_at"] = "2026-08-05T12:00:00Z"
        contract_path = idea / "freeze" / "FREEZE-001-contract.yaml"
        contract_path.parent.mkdir(exist_ok=True)
        contract_path.write_text(self.sr_yaml.dump_yaml(contract), encoding="utf-8")
        self.begin.begin_freeze(root, "IDEA-001", "FREEZE-001", str(contract_path), artifacts)
        with self.assertRaises(ValueError):
            self.begin.begin_freeze(root, "IDEA-001", "FREEZE-001", str(contract_path), artifacts)  # ID 不可复用
        # rejected freeze -> new freeze with same candidate must fail (candidate status freeze_rejected)
        self.finalize.finalize_freeze(root, "IDEA-001", "FREEZE-001", "rejected", artifacts)
        contract["freeze_id"] = "FREEZE-002"
        contract_path2 = idea / "freeze" / "FREEZE-002-contract.yaml"
        contract_path2.write_text(self.sr_yaml.dump_yaml(contract), encoding="utf-8")
        with self.assertRaises(ValueError):
            self.begin.begin_freeze(root, "IDEA-001", "FREEZE-002", str(contract_path2), artifacts)


if __name__ == "__main__":
    unittest.main()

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


class ExecutableLoopTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.init = load("init_registry")
        cls.new_idea = load("new_idea")
        cls.actions = load("action_manager")
        cls.evidence = load("evidence")
        cls.promote = load("promote_candidate")
        cls.begin = load("begin_freeze")
        cls.finalize = load("finalize_freeze")
        cls.evaluate = load("evaluate_completion")
        cls.propose = load("propose_closure")
        cls.confirm = load("confirm_closure")
        cls.sr_state = load("sr_state")
        cls.sr_yaml = load("sr_yaml")
        cls.pack = load("load_market_pack")

    def _fresh(self):
        tmp = tempfile.TemporaryDirectory()
        root = Path(tmp.name)
        self.addCleanup(tmp.cleanup)
        self.init.main(["--project", str(root)])
        self.new_idea.main(["--project", str(root), "--title", "Funding Rate Mean Reversion"])
        return root, root / "Docs/strategy-research/ideas/IDEA-001-funding-rate-mean-reversion"

    def _signoff_artifact(self, role, status="pass", veto_active=False):
        artifact = {"artifact_type": "signoff", "signoff": {"status": status, "domain": role}, "veto": {"active": veto_active}}
        if veto_active:
            artifact["veto"].update({"domain": "x", "rule_id": "DATA-LOOKAHEAD-001", "evidence_ids": ["EV-1"], "reason": "r", "remediation": ["fix"]})
        return artifact

    def test_full_crypto_success_loop(self):
        root, idea = self._fresh()
        pack = self.pack.load_market_pack("crypto")
        self.assertEqual("crypto", pack["market_id"])
        # Research action
        research = self.actions.plan(root, "IDEA-001", "research", "funding data availability")
        self.actions._transition(root, "IDEA-001", research["action_id"], "confirmed")
        self.actions._transition(root, "IDEA-001", research["action_id"], "running")
        self.actions._transition(root, "IDEA-001", research["action_id"], "completed", {"result_status": "supported"})
        self.actions.main(["--project", str(root), "--idea", "IDEA-001", "return-to-discussion", "--action", research["action_id"]])
        # Iris appends evidence
        record = {
            "evidence_id": "EV-200", "evidence_kind": "data", "claim": "OKX 资金费率历史数据 2022-03 起",
            "status": "verified-primary", "sources": [{"title": "t", "publisher": "OKX 数据文档", "published_at_or_version": "v", "locator": "l", "accessed_at": "d", "source_type": "primary"}],
        }
        self.evidence.append(root, "IDEA-001", "data_steward", record)
        # Work order + action
        work_dir = idea / "work"
        work_dir.mkdir(exist_ok=True)
        order = self.sr_yaml.parse_yaml((FIXTURES / "sr-work-order-valid.yaml").read_text(encoding="utf-8"))
        order["work_id"] = "WORK-001"
        order["market_pack"] = "crypto"
        order["data_contract"]["hash"] = "datahash123"
        (work_dir / "WORK-001.yaml").write_text(self.sr_yaml.dump_yaml(order), encoding="utf-8")
        work = self.actions.plan(root, "IDEA-001", "work", order["question"])
        self.actions._transition(root, "IDEA-001", work["action_id"], "confirmed")
        self.actions._transition(root, "IDEA-001", work["action_id"], "running")
        self.actions._transition(root, "IDEA-001", work["action_id"], "completed", {"result_status": "supported"})
        self.actions.main(["--project", str(root), "--idea", "IDEA-001", "return-to-discussion", "--action", work["action_id"]])
        # Signoffs for promote
        artifacts = idea / "artifacts" / "roles"
        artifacts.mkdir(parents=True)
        for role in ("data_steward", "statistical_methodologist", "execution_analyst", "risk_analyst", "reproducibility_auditor", "falsification_lead"):
            (artifacts / f"{role}.json").write_text(json.dumps(self._signoff_artifact(role)), encoding="utf-8")
        # Promote
        self.promote.promote(root, "IDEA-001", "WORK-001", "CANDIDATE-001", artifacts)
        candidate_path = idea / "candidates" / "CANDIDATE-001.yaml"
        candidate_hash = self.sr_state.sha256_file(candidate_path)
        # Freeze contract
        contract = self.sr_yaml.parse_yaml((FIXTURES / "sr-freeze-contract-valid.yaml").read_text(encoding="utf-8"))
        contract["freeze_id"] = "FREEZE-001"
        contract["candidate_id"] = "CANDIDATE-001"
        contract["candidate_hash"] = candidate_hash
        contract["required_signatories"] = ["data_steward", "statistical_methodologist", "execution_analyst", "risk_analyst", "reproducibility_auditor", "falsification_lead"]
        contract["user_confirmed_at"] = "2026-08-05T12:00:00Z"
        contract_path = idea / "freeze" / "FREEZE-001-contract.yaml"
        contract_path.parent.mkdir(exist_ok=True)
        contract_path.write_text(self.sr_yaml.dump_yaml(contract), encoding="utf-8")
        # Begin freeze, tamper candidate, finalize must fail, restore, finalize frozen
        self.begin.begin_freeze(root, "IDEA-001", "FREEZE-001", str(contract_path), artifacts)
        original_candidate_text = candidate_path.read_text(encoding="utf-8")
        candidate_path.write_text("tampered", encoding="utf-8")
        with self.assertRaises(ValueError):
            self.finalize.finalize_freeze(root, "IDEA-001", "FREEZE-001", "frozen", artifacts)
        candidate_path.write_text(original_candidate_text, encoding="utf-8")
        self.finalize.finalize_freeze(root, "IDEA-001", "FREEZE-001", "frozen", artifacts)
        case = self.sr_state.load_case(root, "IDEA-001")
        self.assertEqual("frozen", case["current_candidate"]["status"])
        # Resolve mandatory question so frozen closure is machine-recommended
        case["mandatory_questions"][0]["status"] = "resolved"
        self.sr_state.write_case(root, "IDEA-001", case)
        evaluation = self.evaluate.evaluate_completion(root, "IDEA-001")
        self.assertTrue(evaluation["closure_recommended"])
        self.assertEqual("frozen", evaluation["proposed_result"])
        # Closure
        self.propose.propose(root, "IDEA-001", "frozen", "Freeze 有效通过", ["EV-200"])
        self.confirm.confirm(root, "IDEA-001")
        case = self.sr_state.load_case(root, "IDEA-001")
        self.assertEqual("closed", case["lifecycle"]["status"])
        with self.assertRaises(PermissionError):
            self.actions.plan(root, "IDEA-001", "work", "after closed")

    def test_exhausted_failure_loop(self):
        root, idea = self._fresh()
        case = self.sr_state.load_case(root, "IDEA-001")
        case["counters"]["work_actions"] = 3
        case["stop_rules"]["max_work_actions"] = 3
        case["counters"]["consecutive_no_progress"] = 2
        case["stop_rules"]["no_progress_limit"] = 2
        self.sr_state.write_case(root, "IDEA-001", case)
        evaluation = self.evaluate.evaluate_completion(root, "IDEA-001")
        self.assertEqual("exhausted", evaluation["proposed_result"])
        self.propose.propose(root, "IDEA-001", "exhausted", "连续无进展达到上限", ["EV-1"])
        self.confirm.confirm(root, "IDEA-001")
        self.assertEqual("closed", self.sr_state.load_case(root, "IDEA-001")["lifecycle"]["status"])


if __name__ == "__main__":
    unittest.main()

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


class ExecutableCoreTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.init = load("init_registry")
        cls.new_idea = load("new_idea")
        cls.transition = load("transition_idea")
        cls.actions = load("action_manager")
        cls.evaluate = load("evaluate_completion")
        cls.propose = load("propose_closure")
        cls.confirm = load("confirm_closure")
        cls.reject = load("reject_closure")
        cls.proposals = load("manage_proposal")
        cls.checkpoint = load("render_checkpoint")
        cls.promote = load("promote_candidate")
        cls.begin = load("begin_freeze")
        cls.finalize = load("finalize_freeze")
        cls.sr_state = load("sr_state")
        cls.sr_tools = load("sr_tools")
        cls.evidence = load("evidence")
        cls.vmp = load("validate_market_pack")
        cls.sr_yaml = load("sr_yaml")

    def _project(self, title="Core Test"):
        tmp = tempfile.TemporaryDirectory()
        root = Path(tmp.name)
        self.addCleanup(tmp.cleanup)
        self.init.main(["--project", str(root)])
        self.new_idea.main(["--project", str(root), "--title", title])
        return root, root / "Docs/strategy-research/ideas/IDEA-001-core-test"

    def test_lifecycle_transitions(self):
        root, idea = self._project()
        self.transition.transition(root, "IDEA-001", "paused")
        self.transition.transition(root, "IDEA-001", "active")
        with self.assertRaises(ValueError):
            self.transition.transition(root, "IDEA-001", "closed")  # 未提出 Closure
        with self.assertRaises(ValueError):
            self.transition.transition(root, "IDEA-001", "closure_proposed")  # 缺 closure_reason
        self.transition.transition(root, "IDEA-001", "superseded")
        with self.assertRaises(ValueError):
            self.transition.transition(root, "IDEA-001", "active")  # superseded 不可回退

    def test_action_single_active_and_return_to_discussion(self):
        root, idea = self._project()
        self.actions.plan(root, "IDEA-001", "work", "first")
        with self.assertRaises(ValueError):
            self.actions.plan(root, "IDEA-001", "research", "second")  # 同一 Idea 只能一个未结束 Action
        action = self.actions.load_action(root, "IDEA-001", "ACTION-001")
        self.actions._transition(root, "IDEA-001", "ACTION-001", "confirmed")
        self.actions._transition(root, "IDEA-001", "ACTION-001", "running")
        self.actions._transition(root, "IDEA-001", "ACTION-001", "completed")
        self.actions.main(["--project", str(root), "--idea", "IDEA-001", "return-to-discussion", "--action", "ACTION-001"])
        case = self.sr_state.load_case(root, "IDEA-001")
        self.assertEqual("idle", case["current_action"]["status"])

    def test_closed_write_protection(self):
        root, idea = self._project()
        self.propose.propose(root, "IDEA-001", "stopped_by_user", "用户决定停止", ["EV-001"])
        self.confirm.confirm(root, "IDEA-001")
        with self.assertRaises(PermissionError):
            self.actions.plan(root, "IDEA-001", "work", "after close")
        with self.assertRaises(PermissionError):
            self.proposals.add(root, "IDEA-001", "new idea after close")
        with self.assertRaises(PermissionError):
            self.evidence.append(root, "IDEA-001", "mechanism_analyst", {
                "evidence_id": "EV-999", "evidence_kind": "fact", "claim": "x", "status": "unverified", "sources": []
            })

    def test_closure_flow_and_reject(self):
        root, idea = self._project()
        self.propose.propose(root, "IDEA-001", "exhausted", "达到预算", ["EV-001"])
        case = self.sr_state.load_case(root, "IDEA-001")
        self.assertEqual("closure_proposed", case["lifecycle"]["status"])
        self.reject.reject(root, "IDEA-001", "用户要继续")
        case = self.sr_state.load_case(root, "IDEA-001")
        self.assertEqual("active", case["lifecycle"]["status"])
        self.propose.propose(root, "IDEA-001", "exhausted", "达到预算", ["EV-001"])
        self.confirm.confirm(root, "IDEA-001")
        case = self.sr_state.load_case(root, "IDEA-001")
        self.assertEqual("closed", case["lifecycle"]["status"])
        self.assertEqual("exhausted", case["lifecycle"]["closure_result"])

    def test_completion_evaluator_hard_triggers(self):
        root, idea = self._project()
        case = self.sr_state.load_case(root, "IDEA-001")
        case["counters"]["work_actions"] = 5
        case["stop_rules"]["max_work_actions"] = 5
        self.sr_state.write_case(root, "IDEA-001", case)
        result = self.evaluate.evaluate_completion(root, "IDEA-001")
        self.assertFalse(result["continue_allowed"])
        self.assertTrue(result["closure_recommended"])
        self.assertEqual("exhausted", result["proposed_result"])
        self.assertTrue(any("max_work_actions" in trigger for trigger in result["hard_triggers"]))

    def test_proposal_lifecycle(self):
        root, idea = self._project()
        proposal = self.proposals.add(root, "IDEA-001", "加成交量过滤")
        self.proposals.transition(root, "IDEA-001", proposal["proposal_id"], "accepted")
        self.proposals.transition(root, "IDEA-001", proposal["proposal_id"], "implemented", implemented_by="WORK-001")
        data = self.sr_yaml.parse_yaml((idea / "proposals.yaml").read_text(encoding="utf-8"))
        self.assertEqual("implemented", data[0]["status"])
        self.assertEqual("WORK-001", data[0]["implemented_by"])
        with self.assertRaises(ValueError):
            self.proposals.transition(root, "IDEA-001", proposal["proposal_id"], "accepted")

    def test_checkpoint_renders_stable_options(self):
        root, idea = self._project()
        self.actions.plan(root, "IDEA-001", "research", "data question")
        checkpoint = self.checkpoint.build_checkpoint(root, "IDEA-001")
        mapping = checkpoint["checkpoint"]["option_map"]
        self.assertTrue(mapping)
        for key, option in mapping.items():
            self.assertIn("action", option)
            self.assertIn("stable_target_id", option)

    def test_market_pack_validation_and_work_order_gate(self):
        root, idea = self._project()
        pack = load("load_market_pack").load_market_pack("crypto")
        ok, errors = self.vmp.validate_pack(pack)
        self.assertTrue(ok, errors)
        order = idea / "work-order.yaml"
        order.write_text("market_pack: equities\n", encoding="utf-8")
        ok, errors = self.vmp.check_work_order(order, pack)
        self.assertFalse(ok)
        self.assertTrue(any("不一致" in error for error in errors))

    def test_providers_offline_and_under_project(self):
        root, idea = self._project()
        data_dir = idea / "data"
        raw = data_dir / "raw"
        raw.mkdir(parents=True)
        (raw / "bars.csv").write_text(
            "timestamp,open,high,low,close,volume\n2026-01-01T00:00:00Z,100,101,99,100.5,1000\n",
            encoding="utf-8",
        )
        spec = importlib.util.spec_from_file_location("fixture_provider", SCRIPTS / "data/providers/fixture_provider.py")
        fixture_module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(fixture_module)
        provider = fixture_module.FixtureProvider(market="crypto", fixture_dir=raw)
        rows = provider._read_rows(raw / "bars.csv")
        self.assertEqual([], provider.validate(rows))
        self.assertEqual([], provider.point_in_time_check(rows))
        provider.snapshot(raw)
        self.assertTrue((raw / "snapshot-manifest.json").is_file())
        normalized = provider.normalize(raw / "bars.csv", data_dir / "normalized")
        self.assertTrue(normalized.is_file())
        self.assertFalse(any(str(path).startswith(str(ROOT / "skills")) for path in data_dir.rglob("*")))

    def test_permission_e2e_via_builtin_script(self):
        root, idea = self._project()
        record = {
            "evidence_id": "EV-100", "evidence_kind": "fact", "claim": "官方规则",
            "status": "verified-primary", "sources": [{"title": "t", "publisher": "p", "published_at_or_version": "v", "locator": "l", "accessed_at": "d", "source_type": "primary"}],
        }
        self.evidence.append(root, "IDEA-001", "mechanism_analyst", record)
        self.assertTrue((idea / "tools-audit.jsonl").is_file())
        with self.assertRaises(PermissionError):
            self.evidence.append(root, "IDEA-001", "research_chair", record)  # Alex 无 evidence.append
        with self.assertRaises(PermissionError):
            self.sr_tools.guard("mechanism_analyst", "data.fetch_raw", None, idea)


if __name__ == "__main__":
    unittest.main()

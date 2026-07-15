import importlib.util
import tempfile
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
VALIDATOR_PATH = ROOT / "shared/scripts/validate_evidence_ledger.py"


def load_validator():
    spec = importlib.util.spec_from_file_location("evidence_validator", VALIDATOR_PATH)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def source(url, publisher, source_type="secondary"):
    return {
        "url": url,
        "title": f"{publisher} source",
        "publisher": publisher,
        "published_at_or_version": "2026-07-01",
        "locator": "section 2",
        "accessed_at": "2026-07-15",
        "source_type": source_type,
    }


def record(
    evidence_id="EV-001", status="single-source", sources=None, eligible=True, critical=False
):
    return {
        "evidence_id": evidence_id,
        "evidence_kind": "fact",
        "claim": "A testable factual claim.",
        "status": status,
        "decision_eligible": eligible,
        "critical": critical,
        "sources": sources if sources is not None else [source("https://example.com/a", "Example")],
        "notes": "fixture",
    }


class EvidenceValidatorTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.validator = load_validator()

    def assertValid(self, item):
        self.assertEqual([], self.validator.validate_records([item]))

    def assertInvalid(self, item, fragment):
        errors = self.validator.validate_records([item])
        self.assertTrue(any(fragment in error for error in errors), errors)

    def test_accepts_all_known_states_when_contract_is_satisfied(self):
        self.assertValid(
            record(
                status="verified-primary",
                sources=[source("https://official.example/rule", "Official", "primary")],
            )
        )
        self.assertValid(
            record(
                status="corroborated",
                sources=[source("https://a.example/x", "A"), source("https://b.example/y", "B")],
            )
        )
        self.assertValid(record(status="single-source"))
        self.assertValid(
            record(
                status="disputed",
                sources=[source("https://a.example/x", "A"), source("https://b.example/y", "B")],
                eligible=False,
            )
        )
        self.assertValid(record(status="unverified", eligible=False))

    def test_rejects_unknown_state_and_duplicate_ids(self):
        self.assertInvalid(record(status="trusted"), "unknown status")
        errors = self.validator.validate_records([record(), record()])
        self.assertTrue(any("duplicate evidence_id" in error for error in errors), errors)

    def test_rejects_missing_source_fields(self):
        item = record()
        del item["sources"][0]["locator"]
        self.assertInvalid(item, "locator")
        self.assertInvalid(record(sources=[]), "non-empty list")

    def test_enforces_status_semantics(self):
        self.assertInvalid(record(status="verified-primary"), "primary source")
        self.assertInvalid(record(status="corroborated"), "independent sources")
        self.assertInvalid(record(status="unverified", eligible=True), "decision_eligible=false")
        self.assertInvalid(record(status="disputed", eligible=True), "decision_eligible=false")
        self.assertInvalid(
            record(status="single-source", eligible=True, critical=True), "critical single-source"
        )

    def test_rejects_invalid_access_date(self):
        item = record()
        item["sources"][0]["accessed_at"] = "today"
        self.assertInvalid(item, "ISO date")

    def test_accepts_local_sources_and_requires_data_provenance(self):
        item = record()
        item["sources"][0].pop("url")
        item["sources"][0]["local_path"] = "data/source-note.md"
        self.assertValid(item)

        data_item = record()
        data_item["evidence_kind"] = "data"
        self.assertInvalid(data_item, "data_context")
        data_item["data_context"] = {
            "provider": "Example Exchange",
            "market": "perpetual",
            "instrument": "ETHUSDT",
            "time_range": "2024-01-01/2025-12-31",
            "retrieved_at": "2026-07-15T00:00:00Z",
            "point_in_time_visibility": "OHLC known after candle close",
            "snapshot_id": "sha256:abc",
        }
        self.assertValid(data_item)

    def test_append_only_prefix_cannot_be_rewritten(self):
        prior = [record()]
        current = [record(), record(evidence_id="EV-002")]
        self.assertEqual([], self.validator.validate_append_only(prior, current))
        rewritten = [record(evidence_id="EV-999"), current[1]]
        errors = self.validator.validate_append_only(prior, rewritten)
        self.assertTrue(any("rewritten" in error for error in errors), errors)

    def test_jsonl_loader_reports_invalid_json(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "ledger.jsonl"
            path.write_text('{"evidence_id": "EV-001"}\nnot-json\n', encoding="utf-8")
            _, errors = self.validator.load_jsonl(path)
            self.assertTrue(any("line 2" in error for error in errors), errors)

    def test_file_append_only_check_rejects_textual_rewrite(self):
        with tempfile.TemporaryDirectory() as tmp:
            previous = Path(tmp) / "previous.jsonl"
            current = Path(tmp) / "current.jsonl"
            previous.write_text('{"a":1,"b":2}\n', encoding="utf-8")
            current.write_text('{"b":2,"a":1}\n', encoding="utf-8")
            errors = self.validator.validate_file_append_only(previous, current)
            self.assertTrue(any("rewritten" in error for error in errors), errors)


if __name__ == "__main__":
    unittest.main()

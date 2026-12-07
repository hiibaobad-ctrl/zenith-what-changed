from pathlib import Path

from atgr.knowledge import KnowledgeBase
from atgr.generic_verifier import GenericVerifier
from atgr.verification import SourceVerifier


ROOT = Path(__file__).resolve().parents[1]


class HistoricalDemoService:

    def __init__(self):
        self.verifier = None

    def get_verifier(self):
        if self.verifier is None:
            from atgr.semantic import SemanticVerifier

            self.verifier = GenericVerifier(
                KnowledgeBase(
                    ROOT / "knowledge/beijing_housing.json"
                ),
                SourceVerifier(
                    ROOT / "beijing_evidence.json",
                    ROOT / "data/sources"
                ),
                SemanticVerifier()
            )

        return self.verifier

    def analyze(self, payload):
        if not isinstance(payload, dict):
            raise ValueError("Expected JSON object")

        facts = payload.get("facts")

        if not isinstance(facts, dict):
            raise ValueError("Expected facts object")

        allowed = {
            "application_date",
            "loan_type",
            "beijing_home_owned",
            "commercial_loan_history",
            "provident_fund_loan_history",
            "provident_fund_contributor"
        }

        if set(facts) - allowed:
            raise ValueError("Unexpected facts")

        if facts.get("application_date") is None:
            return {
                "status": "ASK",
                "candidate": None,
                "missing_facts": ["application_date"]
            }

        if facts.get("loan_type") is None:
            return {
                "status": "ASK",
                "candidate": None,
                "missing_facts": ["loan_type"]
            }

        if facts["loan_type"] not in (
            "commercial", "provident_fund"
        ):
            return {
                "status": "UNSUPPORTED_LOAN_TYPE",
                "candidate": None
            }

        result = self.get_verifier().analyze(
            facts, "beijing_housing"
        )

        candidates = result["supported_candidates"]

        candidate = (
            candidates[0]
            if result["status"] == "IMPLEMENTED_CHECKS_PASSED"
            and len(candidates) == 1
            else None
        )

        return {
            **result,
            "candidate": candidate,
            "domain": "beijing_housing",
            "classification_only": True,
            "candidate_is_conditional": True,
            "factual_acceptance_authorized": False,
            "independent_review": "PENDING",
            "verification_scope": "Bounded historical demo"
        }

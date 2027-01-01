import json
import unittest
from copy import deepcopy
from pathlib import Path
from atgr.universal_knowledge_service import UniversalKnowledgeService


class TestUniversalKnowledgeService(unittest.TestCase):
    def setUp(self):
        self.service = UniversalKnowledgeService()
        self.model = json.loads(Path("knowledge/us_dst_transfer.json").read_bytes())

    def test_validate(self):
        result = self.service.validate({"model": self.model})
        self.assertEqual(result["status"], "STRUCTURE_VALID")
        self.assertEqual(result["context_count"], 8)
        self.assertFalse(result["acceptance_authorized"])

    def test_transfer(self):
        result = self.service.analyze({"model": self.model, "version": "2007", "facts": {"calendar_date": "03-20"}})
        self.assertEqual(result["status"], "ASK")
        self.assertEqual(result["missing_fields"], ["location"])

    def test_emergence(self):
        result = self.service.compare({"model": self.model, "before_version": "2006", "after_version": "2007", "facts": {"calendar_date": "03-20"}})
        self.assertEqual(result["model_emerged_questions"], ["location"])
        self.assertIsNone(result["outcome_changed"])
        self.assertFalse(result["operational_question_elimination"])

    def test_no_factual_authorization(self):
        self.model["acceptance_authorized"] = True
        self.model["multi_route_verification"] = {"status": "PASS"}
        result = self.service.analyze({"model": self.model, "version": "2007", "facts": {"calendar_date": "03-20", "location": "new_york"}})
        self.assertEqual(result["candidate"], "SUPPORTED")
        self.assertEqual(result["multi_route_verification"]["status"], "INCOMPLETE")
        self.assertFalse(result["multi_route_verification"]["acceptance_authorized"])

    def test_duplicate_and_incomplete_rows(self):
        for mutation in ("duplicate", "missing"):
            with self.subTest(mutation=mutation):
                model = deepcopy(self.model)
                rows = model["versions"]["2006"]
                if mutation == "duplicate": rows.append(deepcopy(rows[0]))
                else: rows.pop()
                with self.assertRaises(ValueError): self.service.validate({"model": model})

    def test_bad_scope(self):
        result = self.service.analyze({"model": self.model, "version": "2007", "facts": {"location": "london"}})
        self.assertEqual(result["status"], "INVALID_CONTEXT")
        self.assertIsNone(result["candidate"])
        self.assertEqual(result["multi_route_verification"]["status"], "BLOCKED")

    def test_model_limits(self):
        self.model["attributes"]["excess"] = list(range(257))
        with self.assertRaises(ValueError): self.service.validate({"model": self.model})

    def test_arbitrary_domain_identifier(self):
        self.model["domain"] = "unseen_custom_domain"
        result = self.service.analyze({"model": self.model, "version": "2006", "facts": {"calendar_date": "01-15"}})
        self.assertEqual(result["domain"], "unseen_custom_domain")
        self.assertEqual(result["candidate"], "UNSUPPORTED")

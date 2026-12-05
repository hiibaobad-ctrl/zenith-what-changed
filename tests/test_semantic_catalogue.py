import json
import unittest

from copy import deepcopy
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from atgr.historical_reasoner import HistoricalReasoner
from atgr.semantic_catalogue import SemanticCatalogue
from atgr.binding_integrity import canonical_digest


class TestSemanticCatalogue(unittest.TestCase):

    @classmethod
    def setUpClass(cls):

        cls.engine = HistoricalReasoner()

        cls.result = cls.engine.analyze({
            **cls.engine.REQUIRED_SCOPE,
            "application_date": "2023-10-31",
            "commercial_record_count": 1,
        })

        cls.catalogue = json.loads(
            SemanticCatalogue.ARTIFACT.read_text(
                encoding="utf-8-sig"
            )
        )

        cls.manifest = json.loads(
            SemanticCatalogue.MANIFEST.read_text(
                encoding="utf-8-sig"
            )
        )

    def assess(self, result=None, data=None,
               repin=False, missing=False):

        result = deepcopy(
            self.result if result is None else result
        )

        data = deepcopy(
            self.catalogue if data is None else data
        )

        manifest = deepcopy(self.manifest)

        if repin:
            manifest["sha256"] = canonical_digest(data)

        with TemporaryDirectory() as directory:

            artifact = Path(directory) / "catalogue.json"
            reference = Path(directory) / "manifest.json"

            if not missing:

                artifact.write_text(
                    json.dumps(data),
                    encoding="utf-8",
                )

            reference.write_text(
                json.dumps(manifest),
                encoding="utf-8",
            )

            with patch.object(
                SemanticCatalogue, "ARTIFACT", artifact
            ), patch.object(
                SemanticCatalogue, "MANIFEST", reference
            ):

                return SemanticCatalogue().evaluate(result)

    def entry(self, data):

        return next(
            item for item in data["entries"]
            if item["proposition_id"] == "old_1"
        )

    def assert_unresolved(self, report):

        self.assertEqual(report["status"], "UNKNOWN")

        self.assertFalse(
            report.get("acceptance_authorized", False)
        )

    def test_valid_reference(self):

        report = self.assess()

        self.assertEqual(report["status"], "PASS")
        self.assertTrue(report["binding_matched"])
        self.assertFalse(report["acceptance_authorized"])

    def test_modified_scores(self):

        data = deepcopy(self.catalogue)

        self.entry(data)["positive"][0]["scores"][
            "entailment"
        ] = 0.50

        report = self.assess(data=data)

        self.assert_unresolved(report)

        self.assertEqual(
            report["catalogue_integrity"],
            "UNAVAILABLE_OR_INVALID",
        )

    def test_binding_mutations(self):

        mutations = {
            "application_date": "2023-11-01",
            "candidate": "FIRST_HOME",
            "source_text_sha256": "0" * 64,
            "modeled_scope": {
                **self.engine.REQUIRED_SCOPE,
                "beijing_home_count": 1,
            },
        }

        for field, value in mutations.items():

            with self.subTest(field=field):

                result = deepcopy(self.result)
                result[field] = value

                report = self.assess(result=result)

                self.assert_unresolved(report)

                self.assertFalse(
                    report.get("binding_matched", False)
                )

    def test_modified_structural_evidence(self):

        result = deepcopy(self.result)

        node = next(
            node for node in result["evidence_graph"]["nodes"]
            if node["node_id"] == "structural_evidence"
        )

        node["metadata"]["evidence"][0][
            "decision_cell"
        ]["text"] = "MODIFIED"

        self.assert_unresolved(
            self.assess(result=result)
        )

    def test_duplicate_assessment(self):

        data = deepcopy(self.catalogue)

        data["entries"].append(
            deepcopy(self.entry(data))
        )

        self.assert_unresolved(
            self.assess(data=data, repin=True)
        )

    def test_invalid_probabilities(self):

        data = deepcopy(self.catalogue)

        self.entry(data)["positive"][0]["scores"] = {
            "entailment": 0.99,
            "neutral": 0.90,
            "contradiction": 0.80,
        }

        self.assert_unresolved(
            self.assess(data=data, repin=True)
        )

    def test_missing_catalogue(self):

        self.assert_unresolved(
            self.assess(missing=True)
        )

    def test_failed_negative_control(self):

        data = deepcopy(self.catalogue)

        self.entry(data)["negative"][0]["scores"] = {
            "entailment": 0.95,
            "neutral": 0.03,
            "contradiction": 0.02,
        }

        self.entry(data)["negative"][0][
            "prediction"
        ] = "entailment"

        self.entry(data)["negative"][0][
            "status"
        ] = "SEMANTIC_SUPPORT"

        report = self.assess(data=data, repin=True)

        self.assert_unresolved(report)
        self.assertFalse(report["contradiction"])

    def test_no_candidate(self):

        result = deepcopy(self.result)
        result["candidate"] = None

        self.assert_unresolved(
            self.assess(result=result)
        )


if __name__ == "__main__":
    unittest.main()

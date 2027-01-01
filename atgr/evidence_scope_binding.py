import hashlib
import json

from copy import deepcopy

from atgr.contextual_applicability import (
    ContextualApplicabilityGate,
)


class EvidenceScopeBinding:

    VERSION = "1.0"

    @staticmethod
    def digest(text):

        return hashlib.sha256(
            text.encode("utf-8")
        ).hexdigest()

    @classmethod
    def fingerprint(cls, value):

        canonical = json.dumps(
            value,
            sort_keys=True,
            separators=(",", ":"),
            ensure_ascii=False,
            allow_nan=False,
        )

        return cls.digest(canonical)

    @staticmethod
    def required_text(value, name, limit):

        if (
            not isinstance(value, str)
            or not value.strip()
            or len(value) > limit
        ):
            raise ValueError("Invalid " + name)

        return value

    def bind(
        self,
        source,
        quote,
        universe,
        evidence_scope,
        reviewer,
    ):

        if not isinstance(source, dict):

            raise ValueError("Invalid source")

        source_id = self.required_text(
            source.get("source_id"),
            "source identifier",
            100,
        )

        source_text = self.required_text(
            source.get("text"),
            "source text",
            12000,
        )

        quote = self.required_text(
            quote,
            "quotation",
            4000,
        )

        reviewer = self.required_text(
            reviewer,
            "reviewer",
            100,
        )

        if quote not in source_text:

            raise ValueError(
                "Quotation not present in source"
            )

        ContextualApplicabilityGate.region(
            universe,
            evidence_scope,
        )

        annotation = {
            "binding_version": self.VERSION,
            "source_id": source_id,
            "source_sha256":
                self.digest(source_text),
            "quote": quote,
            "quote_sha256":
                self.digest(quote),
            "universe": deepcopy(universe),
            "evidence_scope":
                deepcopy(evidence_scope),
            "annotation_origin":
                "HUMAN_REVIEW_DECLARED",
            "reviewer": reviewer,
            "reviewer_identity_authenticated":
                False,
            "source_authenticity_established":
                False,
            "factual_acceptance_authorized":
                False,
        }

        annotation["annotation_id"] = (
            self.fingerprint(annotation)
        )

        return annotation

    def validate(self, source, annotation):

        if not isinstance(annotation, dict):

            raise ValueError(
                "Invalid annotation"
            )

        expected = self.bind(
            source=source,
            quote=annotation.get("quote"),
            universe=annotation.get("universe"),
            evidence_scope=annotation.get(
                "evidence_scope"
            ),
            reviewer=annotation.get("reviewer"),
        )

        valid = annotation == expected

        return {
            "status": (
                "BINDING_INTEGRITY_PASS"
                if valid
                else "BINDING_INTEGRITY_FAIL"
            ),
            "integrity_pass": valid,
            "source_authenticity_established":
                False,
            "reviewer_identity_authenticated":
                False,
            "independent_review_authenticated":
                False,
            "factual_acceptance_authorized":
                False,
        }

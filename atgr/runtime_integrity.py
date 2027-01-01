import json
import hashlib
import hmac

from pathlib import Path


class RuntimeEvidenceIntegrityError(ValueError):
    pass


class RuntimeEvidenceIntegrity:

    ARTIFACT = Path(
        "knowledge/python_asyncio_runtime_observation.json"
    )

    MANIFEST = Path(
        "knowledge/runtime_evidence_manifest.json"
    )

    def load(self):

        try:

            manifest = json.loads(
                self.MANIFEST.read_text(
                    encoding="utf-8-sig"
                )
            )

            raw = self.ARTIFACT.read_bytes()

            observed = hashlib.sha256(raw).hexdigest()

            if not hmac.compare_digest(
                observed,
                manifest["sha256"],
            ):

                raise RuntimeEvidenceIntegrityError(
                    "Runtime artifact fingerprint mismatch"
                )

            artifact = json.loads(
                raw.decode("utf-8-sig")
            )

        except (
            OSError,
            KeyError,
            TypeError,
            json.JSONDecodeError,
            UnicodeError,
        ) as exc:

            raise RuntimeEvidenceIntegrityError(
                "Invalid or unavailable runtime artifact"
            ) from exc

        if artifact["python_version"] != (
            manifest["observed_interpreter"]
        ):
            raise RuntimeEvidenceIntegrityError(
                "Interpreter provenance mismatch"
            )

        if artifact["platform"] != (
            manifest["observed_platform"]
        ):
            raise RuntimeEvidenceIntegrityError(
                "Platform provenance mismatch"
            )

        seen = set()

        for item in artifact["results"]:

            loop = item["event_loop"]

            if loop not in (
                "default", "proactor", "selector"
            ):
                raise RuntimeEvidenceIntegrityError(
                    "Unknown event-loop configuration"
                )

            if loop in seen:
                raise RuntimeEvidenceIntegrityError(
                    "Duplicate runtime observation"
                )

            seen.add(loop)

            if item["outcome"] not in (
                "SUPPORTED",
                "UNSUPPORTED",
                "UNRESOLVED",
            ):
                raise RuntimeEvidenceIntegrityError(
                    "Invalid runtime outcome"
                )

        if not seen:
            raise RuntimeEvidenceIntegrityError(
                "Empty runtime observations"
            )

        return artifact, {
            "status": "PASS",
            "sha256": observed,
            "scope": "Recorded artifact integrity",
            "independent_authentication": "NOT_ESTABLISHED",
            "unique_observations": len(seen),
        }

    def validate(self):

        try:

            _, report = self.load()

            return report

        except RuntimeEvidenceIntegrityError as exc:

            return {
                "status": "FAIL",
                "reason": str(exc),
            }

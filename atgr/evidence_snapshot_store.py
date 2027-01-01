import hashlib
import os
import re
import tempfile

from pathlib import Path


class EvidenceSnapshotStore:

    VERSION = "1.0"
    MAX_SOURCE_CHARS = 12000
    MAX_SOURCE_BYTES = 48000

    def __init__(self, directory="knowledge/evidence_snapshots"):

        self.directory = Path(directory)
        self.directory.mkdir(parents=True, exist_ok=True)

    @staticmethod
    def digest(text):

        if not isinstance(text, str):
            raise ValueError("Source must be text")

        return hashlib.sha256(
            text.encode("utf-8")
        ).hexdigest()

    def path_for(self, digest):

        if (
            not isinstance(digest, str)
            or not re.fullmatch(r"[0-9a-f]{64}", digest)
        ):
            raise ValueError("Invalid evidence fingerprint")

        return self.directory / f"{digest}.txt"

    def validate_text(self, text):

        if (
            not isinstance(text, str)
            or not text.strip()
            or len(text) > self.MAX_SOURCE_CHARS
        ):
            raise ValueError("Invalid source text")

        return text.encode("utf-8")

    def put(self, text, expected_digest=None):

        raw = self.validate_text(text)
        digest = self.digest(text)

        if (
            expected_digest is not None
            and expected_digest != digest
        ):
            raise ValueError("Source fingerprint mismatch")

        target = self.path_for(digest)
        created = not target.exists()

        if not created:

            self.load(digest)

        else:

            temporary = None

            try:

                with tempfile.NamedTemporaryFile(
                    dir=self.directory,
                    delete=False,
                ) as handle:

                    temporary = Path(handle.name)
                    handle.write(raw)
                    handle.flush()
                    os.fsync(handle.fileno())

                os.replace(temporary, target)

            finally:

                if temporary and temporary.exists():
                    temporary.unlink()

        return {
            "sha256": digest,
            "created": created,
            "byte_count": len(raw),
            "character_count": len(text),
            "integrity": "PASS",
            "source_authenticity": "NOT_ESTABLISHED",
        }

    def load(self, digest):

        target = self.path_for(digest)

        if not target.is_file():
            raise ValueError("Evidence snapshot missing")

        if target.stat().st_size > self.MAX_SOURCE_BYTES:
            raise ValueError("Evidence snapshot exceeds size limit")

        raw = target.read_bytes()

        if hashlib.sha256(raw).hexdigest() != digest:
            raise ValueError("Evidence snapshot integrity mismatch")

        try:
            text = raw.decode("utf-8")
        except UnicodeError as exc:
            raise ValueError("Invalid snapshot encoding") from exc

        self.validate_text(text)

        return text

    def inspect(self, digest):

        try:

            text = self.load(digest)

            return {
                "sha256": digest,
                "status": "AVAILABLE",
                "integrity": "PASS",
                "character_count": len(text),
                "source_authenticity": "NOT_ESTABLISHED",
            }

        except ValueError as exc:

            missing = str(exc) == "Evidence snapshot missing"

            return {
                "sha256": digest,
                "status": "MISSING" if missing else "INVALID",
                "integrity": "UNKNOWN" if missing else "FAIL",
                "error": str(exc),
                "source_authenticity": "NOT_ESTABLISHED",
            }

import unittest

from pathlib import Path
from tempfile import TemporaryDirectory

from atgr.runtime_aggregation import aggregate_runtime

from atgr.runtime_integrity import (
    RuntimeEvidenceIntegrityError,
)

from atgr.hosted_runtime import (
    HOSTED_RUNS,
    DIRECTORY,
    validate_archive,
)


class TestRuntimeAggregation(unittest.TestCase):

    WINDOWS = {
        "platform": "windows",
        "event_loop": "default",
        "outcome": "SUPPORTED",
    }

    LINUX = {
        "platform": "linux",
        "event_loop": "default",
        "outcome": "SUPPORTED",
    }

    def run_record(self, identifier, outcome,
                   platform="Windows"):

        return {
            "run_id": identifier,
            "artifact": {
                "python_version": "3.11.9",
                "platform": platform,
                "results": [{
                    "event_loop": "default",
                    "outcome": outcome,
                }],
            },
        }

    def test_repeated_observations(self):

        result = aggregate_runtime(
            "3.11",
            [self.WINDOWS],
            [
                self.run_record("A", "SUPPORTED"),
                self.run_record("B", "SUPPORTED"),
            ],
        )

        self.assertEqual(result["coverage"], 1.0)
        self.assertEqual(result["matched_contexts"], 1)
        self.assertEqual(
            result["recorded_run_observations"], 2
        )

    def test_partial_coverage(self):

        result = aggregate_runtime(
            "3.11",
            [self.WINDOWS, self.LINUX],
            [self.run_record("A", "SUPPORTED")],
        )

        self.assertEqual(result["coverage"], 0.5)

        self.assertEqual(
            result["status"],
            "PARTIAL_RUNTIME_SUPPORT",
        )

    def test_contradiction(self):

        result = aggregate_runtime(
            "3.11",
            [self.WINDOWS],
            [
                self.run_record("A", "SUPPORTED"),
                self.run_record("B", "UNSUPPORTED"),
            ],
        )

        self.assertEqual(result["coverage"], 0.0)
        self.assertEqual(result["disagreements"], 1)

        self.assertEqual(
            result["status"],
            "RUNTIME_DISAGREEMENT",
        )

    def test_unresolved_observation(self):

        result = aggregate_runtime(
            "3.11",
            [self.WINDOWS],
            [
                self.run_record("A", "SUPPORTED"),
                self.run_record("B", "UNRESOLVED"),
            ],
        )

        self.assertEqual(result["coverage"], 0.0)
        self.assertEqual(result["disagreements"], 0)

        self.assertEqual(
            result["observations"][0]["status"],
            "UNKNOWN",
        )

    def test_duplicate_run_identifier(self):

        with self.assertRaises(ValueError):

            aggregate_runtime(
                "3.11",
                [self.WINDOWS],
                [
                    self.run_record("A", "SUPPORTED"),
                    self.run_record("A", "SUPPORTED"),
                ],
            )

    def test_historical_version_isolation(self):

        result = aggregate_runtime(
            "3.7",
            [self.WINDOWS],
            [self.run_record("A", "SUPPORTED")],
        )

        self.assertEqual(result["coverage"], 0.0)
        self.assertEqual(result["observations"], [])

    def test_modified_archive_rejected(self):

        reference = HOSTED_RUNS[0]

        raw = (
            DIRECTORY / reference["filename"]
        ).read_bytes()

        with TemporaryDirectory() as directory:

            path = Path(directory) / "modified.zip"

            path.write_bytes(raw + b"MODIFIED")

            with self.assertRaises(
                RuntimeEvidenceIntegrityError
            ):

                validate_archive(path, reference)


if __name__ == "__main__":
    unittest.main()

import unittest

from copy import deepcopy

from atgr.binding_integrity import (
    BindingIntegrityError,
    canonical_digest,
    validate_binding,
    verify_snapshot,
)


class TestBindingIntegrity(unittest.TestCase):

    def setUp(self):

        self.reference = {
            "status": "STRUCTURAL_BINDINGS_MATCHED",
            "rule": {
                "count": 1,
                "outcome": "SECOND_HOME",
            },
        }

    def test_canonical_key_order(self):

        self.assertEqual(
            canonical_digest({"a": 1, "b": 2}),
            canonical_digest({"b": 2, "a": 1}),
        )

    def test_valid_binding(self):

        result = validate_binding(
            self.reference,
            self.reference,
        )

        self.assertEqual(
            result["status"],
            "BINDING_INTEGRITY_PASSED",
        )

    def test_modified_outcome(self):

        modified = deepcopy(self.reference)

        modified["rule"]["outcome"] = "FIRST_HOME"

        with self.assertRaises(BindingIntegrityError):

            validate_binding(
                modified,
                self.reference,
            )

    def test_modified_context(self):

        modified = deepcopy(self.reference)

        modified["rule"]["count"] = 2

        with self.assertRaises(BindingIntegrityError):

            validate_binding(
                modified,
                self.reference,
            )

    def test_unresolved_reference(self):

        reference = {
            **self.reference,
            "status": "UNKNOWN",
        }

        with self.assertRaises(BindingIntegrityError):

            validate_binding(reference, reference)

    def test_snapshot_is_independent_copy(self):

        result = validate_binding(
            self.reference,
            self.reference,
        )

        result["snapshot"]["rule"]["count"] = 99

        self.assertEqual(
            self.reference["rule"]["count"],
            1,
        )

    def test_unchanged_snapshot(self):

        digest = canonical_digest(self.reference)

        self.assertTrue(
            verify_snapshot(
                self.reference,
                digest,
            )
        )

    def test_runtime_modification(self):

        digest = canonical_digest(self.reference)

        self.reference["rule"]["count"] = 100

        with self.assertRaises(BindingIntegrityError):

            verify_snapshot(
                self.reference,
                digest,
            )

    def test_nonfinite_value(self):

        with self.assertRaises(ValueError):

            canonical_digest({
                "value": float("nan")
            })

    def test_boolean_integer_distinction(self):

        self.assertNotEqual(
            canonical_digest({"value": True}),
            canonical_digest({"value": 1}),
        )


if __name__ == "__main__":
    unittest.main()

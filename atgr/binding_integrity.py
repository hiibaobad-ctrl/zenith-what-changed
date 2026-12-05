import hashlib
import hmac
import json

from copy import deepcopy


class BindingIntegrityError(ValueError):
    pass


def canonical_bytes(value):

    return json.dumps(
        value,
        sort_keys=True,
        ensure_ascii=False,
        separators=(",", ":"),
        allow_nan=False,
    ).encode("utf-8")


def canonical_digest(value):

    return hashlib.sha256(
        canonical_bytes(value)
    ).hexdigest()


def validate_binding(proposed, reference):

    if not isinstance(proposed, dict):

        raise BindingIntegrityError(
            "Invalid proposed binding"
        )

    if not isinstance(reference, dict):

        raise BindingIntegrityError(
            "Invalid reference binding"
        )

    if reference.get("status") != (
        "STRUCTURAL_BINDINGS_MATCHED"
    ):

        raise BindingIntegrityError(
            "Reference evidence is unresolved"
        )

    expected = canonical_digest(reference)
    observed = canonical_digest(proposed)

    if not hmac.compare_digest(
        expected, observed
    ):

        raise BindingIntegrityError(
            "Binding differs from reconstructed "
            "source reference"
        )

    return {
        "status": "BINDING_INTEGRITY_PASSED",
        "sha256": expected,
        "snapshot": deepcopy(reference),
        "trust_scope":
            "Local reconstructed source reference",
    }


def verify_snapshot(snapshot, expected_digest):

    observed = canonical_digest(snapshot)

    if not hmac.compare_digest(
        observed, expected_digest
    ):

        raise BindingIntegrityError(
            "Validated reasoning snapshot changed"
        )

    return True

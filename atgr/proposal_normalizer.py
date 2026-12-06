import hashlib
import json

from copy import deepcopy
from itertools import product


class ProposalNormalizer:

    VERSION = "1.1"

    MAX_EXPANSION_PER_ASSERTION = 32
    MAX_NORMALIZED_ASSERTIONS = 256

    TEMPORAL_NAMES = {
        "version",
        "versions",
        "temporal_version",
        "temporal_versions",
    }

    @staticmethod
    def _key(value):
        if type(value) not in (str, int, bool):
            raise ValueError("Invalid scalar value")
        return (type(value).__name__, value)

    @classmethod
    def _same_values(cls, left, right):
        return (
            isinstance(left, list)
            and isinstance(right, list)
            and len(left) == len(right)
            and {cls._key(v) for v in left}
                == {cls._key(v) for v in right}
        )

    @staticmethod
    def _child_id(parent, index, conditions):
        canonical = json.dumps(
            {
                "parent": parent,
                "index": index,
                "conditions": conditions,
            },
            sort_keys=True,
            separators=(",", ":"),
            ensure_ascii=False,
        )

        suffix = hashlib.sha256(
            canonical.encode("utf-8")
        ).hexdigest()[:12]

        return f"{parent[:80]}__{index:03d}_{suffix}"

    def normalize(self, proposal):

        if not isinstance(proposal, dict):
            raise ValueError("Invalid proposal")

        if set(proposal) != {
            "attributes", "versions", "assertions"
        }:
            raise ValueError("Unexpected proposal fields")

        result = deepcopy(proposal)
        attributes = result["attributes"]
        versions = result["versions"]
        assertions = result["assertions"]

        if not isinstance(attributes, dict):
            raise ValueError("Invalid attributes")

        for field, domain in attributes.items():

            if (
                not isinstance(field, str)
                or not field.strip()
                or not isinstance(domain, list)
                or not domain
            ):
                raise ValueError("Invalid attribute domain")

            keys = [self._key(value) for value in domain]

            if len(keys) != len(set(keys)):
                raise ValueError("Duplicate attribute domain values")

        if (
            not isinstance(versions, list)
            or not versions
            or any(
                not isinstance(v, str) or not v.strip()
                for v in versions
            )
            or len(set(versions)) != len(versions)
        ):
            raise ValueError("Invalid temporal versions")

        if not isinstance(assertions, list):
            raise ValueError("Invalid assertions")

        operations = []
        seen_parent_ids = set()

        # Identify an exactly duplicated temporal dimension.
        temporal_fields = [
            field for field in attributes
            if field.lower().replace("-", "_")
            in self.TEMPORAL_NAMES
        ]

        if len(temporal_fields) > 1:
            raise ValueError(
                "Multiple temporal attribute aliases"
            )

        temporal_field = None

        if temporal_fields:
            temporal_field = temporal_fields[0]

            if not self._same_values(
                attributes[temporal_field],
                versions,
            ):
                raise ValueError(
                    "Ambiguous temporal attribute"
                )

            del attributes[temporal_field]

            operations.append({
                "operation":
                    "REMOVE_DUPLICATE_TEMPORAL_ATTRIBUTE",
                "attribute": temporal_field,
            })

        normalized = []
        expanded_count = 0

        for assertion in assertions:

            if not isinstance(assertion, dict):
                raise ValueError("Invalid assertion")

            parent_id = assertion.get("assertion_id")

            if (
                not isinstance(parent_id, str)
                or not parent_id.strip()
                or len(parent_id) > 100
            ):
                raise ValueError("Invalid assertion identifier")

            if parent_id in seen_parent_ids:
                raise ValueError("Duplicate assertion identifier")

            seen_parent_ids.add(parent_id)

            version = assertion.get("version")

            if version not in versions:
                raise ValueError("Unknown assertion version")

            if assertion.get("outcome") not in (
                "SUPPORTED", "UNSUPPORTED"
            ):
                raise ValueError("Invalid assertion outcome")

            for field in ("source_id", "quote"):
                value = assertion.get(field)

                if (
                    not isinstance(value, str)
                    or not value.strip()
                ):
                    raise ValueError("Invalid assertion " + field)

            conditions = assertion.get("conditions")

            if not isinstance(conditions, dict):
                raise ValueError("Invalid conditions")

            conditions = deepcopy(conditions)

            # Temporal state belongs to assertion.version,
            # not to contextual conditions.
            if temporal_field in conditions:

                temporal_condition = conditions[
                    temporal_field
                ]

                version = assertion.get("version")

                consistent = (
                    type(temporal_condition) is type(version)
                    and temporal_condition == version
                ) or (
                    isinstance(temporal_condition, list)
                    and len(temporal_condition) == 1
                    and type(temporal_condition[0])
                        is type(version)
                    and temporal_condition[0] == version
                )

                if not consistent:
                    raise ValueError(
                        "Conflicting temporal condition"
                    )

                del conditions[temporal_field]

                operations.append({
                    "operation":
                        "REMOVE_REDUNDANT_TEMPORAL_CONDITION",
                    "assertion_id": parent_id,
                })

            array_fields = []
            scalarized = []

            # Validate and identify OR-valued conditions.
            for field, value in list(conditions.items()):

                if field not in attributes:
                    raise ValueError(
                        "Condition references unknown attribute"
                    )

                allowed = attributes[field]
                allowed_keys = {
                    self._key(item) for item in allowed
                }

                if not isinstance(value, list):

                    if self._key(value) not in allowed_keys:
                        raise ValueError(
                            "Scalar condition outside declared domain"
                        )

                    continue

                if not value:
                    raise ValueError("Empty condition array")

                keys = [self._key(v) for v in value]

                if len(keys) != len(set(keys)):
                    raise ValueError("Duplicate condition values")

                if not set(keys).issubset(allowed_keys):
                    raise ValueError(
                        "Condition outside declared domain"
                    )

                if len(value) == 1:
                    conditions[field] = value[0]
                    scalarized.append(field)
                else:
                    array_fields.append(field)

            if scalarized:
                operations.append({
                    "operation":
                        "SCALARIZE_SINGLETON_CONDITION",
                    "assertion_id": parent_id,
                    "fields": scalarized,
                })

            if not array_fields:
                item = deepcopy(assertion)
                item["conditions"] = conditions
                normalized.append(item)
                continue

            # Multiple independent OR-valued dimensions are ambiguous.
            # Never manufacture relationships through Cartesian expansion.

            if len(array_fields) > 1:
                raise ValueError(
                    "Ambiguous multi-attribute conditions; "
                    "provide separate assertions for each supported pairing"
                )

            array_fields.sort()

            expansion_size = (
                len(conditions[array_fields[0]])
                if array_fields else 1
            )

            if expansion_size > self.MAX_EXPANSION_PER_ASSERTION:
                raise ValueError("Assertion expansion limit exceeded")

            if (
                len(normalized) + expansion_size
                > self.MAX_NORMALIZED_ASSERTIONS
            ):
                raise ValueError("Total normalized assertion limit exceeded")

            combinations = product(
                *(conditions[field] for field in array_fields)
            )

            generated_ids = []

            for index, combination in enumerate(
                combinations, start=1
            ):

                child = deepcopy(assertion)
                child_conditions = deepcopy(conditions)

                for field, value in zip(
                    array_fields, combination
                ):
                    child_conditions[field] = value

                child["conditions"] = child_conditions
                child["assertion_id"] = self._child_id(
                    parent_id,
                    index,
                    child_conditions,
                )

                generated_ids.append(
                    child["assertion_id"]
                )

                normalized.append(child)

            expanded_count += len(generated_ids)

            operations.append({
                "operation":
                    "EXPAND_MULTI_VALUE_CONDITION",
                "parent_assertion_id": parent_id,
                "fields": array_fields,
                "expansion_mode":
                    "SINGLE_ATTRIBUTE_OR_EXPANSION",
                "generated_assertion_ids":
                    generated_ids,
            })

        normalized_ids = [
            item["assertion_id"] for item in normalized
        ]

        if len(normalized_ids) != len(set(normalized_ids)):
            raise ValueError("Normalized assertion identifier collision")

        if len(normalized) > self.MAX_NORMALIZED_ASSERTIONS:
            raise ValueError("Total normalized assertion limit exceeded")

        result["assertions"] = normalized

        report = {
            "normalizer_version": self.VERSION,
            "raw_assertion_count": len(assertions),
            "normalized_assertion_count": len(normalized),
            "expanded_assertion_count": expanded_count,
            "operations": operations,
            "deterministic": True,
            "original_proposal_preserved": True,
        }

        return result, report

import re
from collections import defaultdict

from atgr.verification import normalize, fingerprint


def segment_text(text):

    segments = re.findall(
        r"[^。！？；\n]+[。！？；]?",
        text,
    )

    return [
        segment.strip()
        for segment in segments
        if segment.strip()
    ]


def token_count(tokenizer, premise, hypothesis):

    encoded = tokenizer(
        premise,
        hypothesis,
        add_special_tokens=True,
        truncation=False,
        verbose=False,
    )

    return len(encoded["input_ids"])


class TokenAwareEvidenceVerifier:

    def __init__(
        self,
        source,
        semantic,
        max_tokens=512,
        max_radius=4,
    ):

        self.source = source
        self.semantic = semantic
        self.max_tokens = max_tokens
        self.max_radius = max_radius

    def build_candidates(self, hypothesis, excerpts):

        if not excerpts:
            raise ValueError("No evidence anchors")

        grouped = defaultdict(list)
        documents = {}

        for excerpt in excerpts:

            source_id = excerpt["source_id"]

            check = self.source.verify_quote(
                source_id,
                excerpt["quote"],
            )

            if check["status"] != "QUOTE_MATCHED":
                raise ValueError(
                    "Evidence fidelity check failed"
                )

            grouped[source_id].append(
                excerpt["quote"]
            )

            documents[source_id] = self.source.load(
                source_id
            )

        candidates = []
        skipped = []
        seen = set()

        def add_candidate(level, passages):

            premise = "\n".join(
                p["text"] for p in passages
            )

            digest = fingerprint(premise)

            if digest in seen:
                return

            seen.add(digest)

            tokens = token_count(
                self.semantic.tokenizer,
                premise,
                hypothesis,
            )

            if tokens > self.max_tokens:

                skipped.append({
                    "level": level,
                    "tokens": tokens,
                    "reason": "TOKEN_BUDGET_EXCEEDED",
                })

                return

            candidates.append({
                "level": level,
                "premise": premise,
                "tokens": tokens,
                "characters": len(premise),
                "sha256": digest,
                "passages": passages,
            })

        add_candidate(
            "G0",
            [
                {
                    "source_id": e["source_id"],
                    "source_hash": documents[
                        e["source_id"]
                    ]["sha256"],
                    "text": e["quote"],
                }
                for e in excerpts
            ],
        )

        source_segments = {}
        source_anchors = {}

        for source_id, quotes in grouped.items():

            document = documents[source_id]

            segments = segment_text(
                document["text"]
            )

            anchors = set()

            for quote in quotes:

                target = normalize(quote)

                matches = [
                    i for i, segment in enumerate(segments)
                    if target in normalize(segment)
                ]

                if not matches:
                    raise ValueError(
                        "Unlocated sentence anchor"
                    )

                anchors.update(matches)

            source_segments[source_id] = segments
            source_anchors[source_id] = anchors

        for radius in range(self.max_radius + 1):

            passages = []

            for source_id, segments in (
                source_segments.items()
            ):

                indexes = set()

                for anchor in source_anchors[source_id]:

                    indexes.update(range(
                        max(0, anchor - radius),
                        min(
                            len(segments),
                            anchor + radius + 1,
                        ),
                    ))

                indexes = sorted(indexes)

                passages.append({
                    "source_id": source_id,
                    "source_hash": documents[
                        source_id
                    ]["sha256"],
                    "sentence_indexes": indexes,
                    "text": "\n".join(
                        segments[i] for i in indexes
                    ),
                })

            add_candidate(
                f"S{radius}",
                passages,
            )

        return candidates, skipped

    def verify(self, hypothesis, excerpts):

        try:

            candidates, skipped = self.build_candidates(
                hypothesis,
                excerpts,
            )

        except Exception as exc:

            return {
                "status": "EVIDENCE_UNAVAILABLE",
                "error": str(exc),
                "evaluations": [],
                "selected": None,
            }

        evaluations = []

        for candidate in candidates:

            try:

                result = self.semantic.verify(
                    candidate["premise"],
                    hypothesis,
                )

            except Exception as exc:

                result = {
                    "status": "INCONCLUSIVE",
                    "error": str(exc),
                }

            evaluations.append({
                **candidate,
                "semantic": result,
            })

        supported = [
            item for item in evaluations
            if item["semantic"]["status"]
            == "SEMANTIC_SUPPORT"
        ]

        contradicted = [
            item for item in evaluations
            if item["semantic"]["status"]
            == "SEMANTIC_CONTRADICTION"
        ]

        selected = None

        if supported and contradicted:

            status = "CROSS_GRANULARITY_DISAGREEMENT"

        elif contradicted:

            status = "SEMANTIC_CONTRADICTION"

        elif supported:

            status = "SEMANTIC_SUPPORT"

            selected = min(
                supported,
                key=lambda item: item["tokens"],
            )

        else:

            status = "INSUFFICIENT_SUPPORT"

        return {
            "status": status,
            "selected": selected,
            "evaluations": evaluations,
            "skipped": skipped,
            "granules_evaluated": len(evaluations),
            "granules_skipped": len(skipped),
            "contradiction_count": len(contradicted),
            "search_complete": not skipped,
        }

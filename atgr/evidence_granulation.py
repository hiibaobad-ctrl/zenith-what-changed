from atgr.verification import normalize, fingerprint


class AdaptiveEvidenceVerifier:

    def __init__(self, source, semantic):

        self.source = source
        self.semantic = semantic

    def locate_context(self, excerpt, radius):

        document = self.source.load(
            excerpt["source_id"]
        )

        lines = [
            line.strip()
            for line in document["text"].splitlines()
            if line.strip()
        ]

        target = normalize(excerpt["quote"])

        matches = [
            index
            for index, line in enumerate(lines)
            if target in normalize(line)
        ]

        if not matches:
            raise ValueError(
                "Cannot locate quotation in source lines"
            )

        indexes = set()

        for index in matches:

            start = max(0, index - radius)

            end = min(
                len(lines),
                index + radius + 1,
            )

            indexes.update(range(start, end))

        selected = [
            lines[index]
            for index in sorted(indexes)
        ]

        return {
            "source_id": excerpt["source_id"],
            "source_hash": document["sha256"],
            "source_url": document["final_url"],
            "line_indexes": sorted(indexes),
            "text": "\n".join(selected),
        }

    def build_granules(self, excerpts):

        if not excerpts:
            raise ValueError("No supporting evidence")

        for excerpt in excerpts:

            check = self.source.verify_quote(
                excerpt["source_id"],
                excerpt["quote"],
            )

            if check["status"] != "QUOTE_MATCHED":
                raise ValueError(
                    "Evidence fidelity check failed"
                )

        granules = [{
            "level": "G0",
            "type": "atomic_quotes",
            "passages": [
                {
                    "source_id": e["source_id"],
                    "text": e["quote"],
                }
                for e in excerpts
            ],
        }]

        for level, radius in (
            ("G1", 0),
            ("G2", 1),
            ("G3", 3),
        ):

            passages = []
            seen = set()

            for excerpt in excerpts:

                context = self.locate_context(
                    excerpt,
                    radius,
                )

                key = (
                    context["source_id"],
                    context["text"],
                )

                if key not in seen:

                    passages.append(context)
                    seen.add(key)

            granules.append({
                "level": level,
                "type": "source_context",
                "radius": radius,
                "passages": passages,
            })

        unique = []
        hashes = set()

        for granule in granules:

            premise = "\n".join(
                passage["text"]
                for passage in granule["passages"]
            )

            digest = fingerprint(premise)

            if digest in hashes:
                continue

            hashes.add(digest)

            granule["premise"] = premise
            granule["characters"] = len(premise)
            granule["sha256"] = digest

            unique.append(granule)

        return unique

    def verify(self, hypothesis, excerpts):

        try:

            granules = self.build_granules(
                excerpts
            )

        except Exception as exc:

            return {
                "status": "EVIDENCE_UNAVAILABLE",
                "error": str(exc),
                "selected": None,
                "evaluations": [],
            }

        evaluations = []

        for granule in granules:

            result = self.semantic.verify(
                granule["premise"],
                hypothesis,
            )

            evaluations.append({
                **granule,
                "semantic": result,
            })

        supported = [
            item
            for item in evaluations
            if item["semantic"]["status"]
            == "SEMANTIC_SUPPORT"
        ]

        contradicted = [
            item
            for item in evaluations
            if item["semantic"]["status"]
            == "SEMANTIC_CONTRADICTION"
        ]

        if supported and contradicted:

            status = "CROSS_GRANULARITY_DISAGREEMENT"
            selected = None

        elif contradicted:

            status = "SEMANTIC_CONTRADICTION"
            selected = None

        elif supported:

            status = "SEMANTIC_SUPPORT"

            selected = min(
                supported,
                key=lambda item: item["characters"],
            )

        else:

            status = "INSUFFICIENT_SUPPORT"
            selected = None

        return {
            "status": status,
            "selected": selected,
            "evaluations": evaluations,
            "granules_evaluated": len(evaluations),
            "contradiction_count": len(contradicted),
        }

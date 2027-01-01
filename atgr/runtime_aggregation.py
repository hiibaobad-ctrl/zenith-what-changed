def aggregate_runtime(version, contexts, runs):

    run_ids = [run["run_id"] for run in runs]

    if len(run_ids) != len(set(run_ids)):
        raise ValueError("Duplicate runtime experiment identifier")

    observations = []

    for context in contexts:

        matched = []

        for run in runs:

            artifact = run["artifact"]

            observed_version = ".".join(
                artifact["python_version"].split(".")[:2]
            )

            if observed_version != version:
                continue

            if artifact["platform"].lower() != context["platform"]:
                continue

            for probe in artifact["results"]:

                if probe["event_loop"] != context["event_loop"]:
                    continue

                matched.append({
                    "run_id": run["run_id"],
                    "outcome": probe["outcome"],
                    "python_version": artifact["python_version"],
                    "platform": artifact["platform"],
                    "source_sha256": run.get("json_sha256"),
                })

        if not matched:
            continue

        outcomes = {
            item["outcome"]
            for item in matched
        }

        resolved = outcomes - {"UNRESOLVED"}

        if any(
            outcome != context["outcome"]
            for outcome in resolved
        ):
            status = "FAIL"

        elif "UNRESOLVED" in outcomes:
            status = "UNKNOWN"

        else:
            status = "PASS"

        observed = (
            next(iter(outcomes))
            if len(outcomes) == 1
            else "CONFLICTING_OR_MIXED"
        )

        observations.append({
            "context": context,
            "expected": context["outcome"],
            "observed": observed,
            "status": status,
            "python_version": matched[0]["python_version"],
            "platform": matched[0]["platform"],
            "run_count": len(matched),
            "runs": matched,
        })

    passed = sum(
        item["status"] == "PASS"
        for item in observations
    )

    failed = sum(
        item["status"] == "FAIL"
        for item in observations
    )

    coverage = passed / len(contexts) if contexts else 0.0

    if failed:
        status = "RUNTIME_DISAGREEMENT"

    elif passed and coverage == 1.0:
        status = "ALL_MODELED_CONTEXTS_OBSERVED"

    elif passed:
        status = "PARTIAL_RUNTIME_SUPPORT"

    else:
        status = "RUNTIME_NOT_OBSERVED"

    return {
        "status": status,
        "matched_contexts": passed,
        "disagreements": failed,
        "coverage": coverage,
        "observations": observations,
        "recorded_run_observations": sum(
            item["run_count"]
            for item in observations
        ),
        "provenance": "Local and GitHub-hosted runtime experiments",
        "independent_authentication": "NOT_ESTABLISHED",
    }

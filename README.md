# WhatChanged | 这条回答还适用吗？

### From static answers to auditable, evolving knowledge intelligence.

**Team ZENITH · Hiba & Hajar**

Zhihu Hackathon S3 | AI × Knowledge & Exploration

![Backend](https://img.shields.io/badge/Backend-Python-3776AB)
![Frontend](https://img.shields.io/badge/Frontend-React%20%2B%20TypeScript-3178C6)
![Architecture](https://img.shields.io/badge/Architecture-Neural--Symbolic-6750A4)
![Frontend](https://img.shields.io/badge/Frontend-V12.3-00897B)
![Tests](https://img.shields.io/badge/Regression-390%2F390-2E7D32)

---

## The problem

Knowledge does not become permanently correct simply
because it was correct when published.

Software evolves. Policies change. Context matters.
Supporting evidence may become unavailable.

Conventional AI systems can retrieve and summarize
information, but retrieval alone does not establish
whether a conclusion remains applicable to a particular
user, environment or historical version.

WhatChanged investigates five fundamental questions:

1. Is this knowledge still applicable?
2. Under which contextual conditions?
3. What information must be clarified?
4. What changed between knowledge versions?
5. What evidence supports the resulting decision?

## Our solution

WhatChanged is an evidence-bound neural-symbolic
framework for adaptive temporal granular reasoning
and auditable knowledge applicability.

Instead of treating every user query as an answer
generation task, we represent it as a contextual
decision problem over a structured knowledge universe.

The system combines LLM-assisted knowledge construction
with formal mathematical reasoning, temporal comparison,
persistent evidence and multi-route verification.

## Research and engineering contributions

| Module | Contribution |
|---|---|
| ATGR | Adaptive Temporal Granular Reasoning |
| Contextual refinement | Entropy and information gain |
| CEAG | Context-sensitive evidence applicability |
| Knowledge DNA | Quantitative knowledge evolution |
| Rough-set analysis | Dependency, reducts and contextual structure |
| AMREV | Semantic, structural and executable verification |
| Evidence Integrity Gate | Execution-time enforcement of registered evidence integrity |
| Living Knowledge Graph | Interactive relationships and provenance |
| Knowledge Passport | Exportable reasoning and execution records |

These mechanisms form an integrated architecture.
We do not claim to have invented the underlying
information-theoretic or rough-set mathematical theories.

## Architecture

```mermaid
flowchart TD
    A[Source knowledge] --> B[LLM-assisted proposal]
    B --> C[Human model review]
    C --> D[Evidence-aware compiler]
    D --> E[Persistent model registry]
    E --> F{Evidence integrity gate}
    F -->|Complete and valid| G[ATGR reasoning]
    F -->|Missing or invalid| H[Execution blocked]
    G --> I[Contextual granules]
    I --> J[Entropy and information gain]
    I --> K[Temporal comparison]
    J --> L[Conditional candidate or clarification]
    K --> M[Knowledge DNA]
    L --> N[Multi-route verification]
    M --> O[Interactive frontend]
    N --> O
    H --> O
    O --> P[Living Knowledge Graph]
    O --> Q[Knowledge Passport]
```

## Why contextual intelligence matters

Consider the question:

> Does SQLite 3.35.0 support DELETE RETURNING?

Without knowing the table type, a definitive answer
is not justified.

- Ordinary table: SUPPORTED.
- FTS5 virtual table: UNSUPPORTED.

The compatible context granule contains conflicting
decisions.

Under the engine's uniform context weighting,
the decision entropy is one bit.

Refining the granule by table type reduces the
conditional decision entropy to zero.

WhatChanged therefore asks for the missing table type
instead of assuming a definitive outcome.

This example corresponds to an observed disagreement
in our controlled E045 comparison.

## Mathematical foundations

Let U_v denote the admissible knowledge universe
at version v.

For partial observations x, the compatible granule is:

    G_v(x) = {u in U_v : u satisfies x}

The decision entropy is:

    H(D) = -sum_d p(d) log2 p(d)

Information gain for a candidate attribute a is:

    IG(a) = H(D) - H(D | a)

The engine evaluates compatible contextual outcomes,
identifies unresolved decisions and selects informative
refinement attributes.

When individual attributes have zero information gain,
the reasoning implementation can account for attribute
interactions instead of assuming that no refinement
is useful.

Temporal analysis characterizes changes in knowledge
partitions and decision outcomes.

Implemented measures include:

- Decision drift.
- Entropy change.
- Mutual information.
- Variation of information.
- Rough-set dependency.
- Reducts and core attributes.

Mathematical redundancy does not automatically
authorize operational question elimination.

## Evidence accountability

The persistent knowledge architecture distinguishes:

- Model integrity.
- Evidence snapshot integrity.
- Contextual applicability.
- Semantic support.
- Source authenticity.
- Independent factual acceptance.

Registered evidence-bound models are prevented from
executing when required evidence snapshots are missing
or invalid.

Restoring the original evidence permits the model
to be evaluated again without changing its identity.

Historical retrieval integrity is distinct from
execution-time evidence integrity.

Passing an integrity check does not establish that
the evidence itself is factually correct.

Inline previews and legacy model-only evaluations
have explicitly different execution semantics.

## Product capabilities

- English and Chinese interface.
- Evidence-grounded knowledge construction.
- Human review of AI-generated model proposals.
- Adaptive granular decision visualization.
- Interactive contextual clarification.
- Before-and-after temporal analysis.
- Knowledge DNA and rough-set visualization.
- Evidence Lab and verification diagnostics.
- Persistent model registration and retrieval.
- Interactive Living Knowledge Graph.
- Search, filtering, node inspection, focus and zoom.
- Knowledge Passport with evidence and execution provenance.
- Explicit evidence-aware execution blocking.

## Scientific evaluation

### E045: Controlled reasoning comparison

All four systems received knowledge derived from
the same 18 runtime observations.

| Metric | Unconditional | Qwen3:8b | Static | WhatChanged |
|---|---:|---:|---:|---:|
| Accuracy | 33.33% | 77.78% | 72.22% | 100% |
| Macro-F1 | 0.1667 | 0.6441 | 0.7152 | 1.000 |
| Answer coverage | 100% | 97.22% | 66.67% | 77.78% |
| Selective accuracy | 33.33% | 77.14% | 75.00% | 100% |
| Clarification recall | 0% | 12.50% | 100% | 100% |
| Incorrect definitive answers | 24 | 8 | 6 | 0 |
| Temporal accuracy | 66.67% | 91.67% | 66.67% | 100% |
| Temporal changes detected | 0/4 | 4/4 | 0/4 | 4/4 |

WhatChanged correctly classified 36/36 controlled
queries. Qwen3:8b correctly classified 28/36.

Seven of Qwen's eight errors occurred in contexts
requiring clarification.

The benchmark is a controlled known-evidence reasoning
comparison, not an independent generalization benchmark.

### E045B: Documentation-to-execution validation

Documentation-derived predictions were committed
before executing the corresponding runtime tests.

Three actual SQLite versions and six structural
contexts were evaluated.

- Prediction agreement: 18/18.
- Macro-F1: 1.000.
- Supported outcomes: 2/2 identified.
- Unsupported outcomes: 16/16 identified.
- Retained ID preservation: 18/18.
- Database integrity: 18/18.
- Genuine temporal changes detected: 1/1.

This experiment separates documentation-derived model
construction from newly collected executable outcomes.

It uses manually encoded documentation summaries,
a small same-domain benchmark and a local prediction
freeze rather than external preregistration.

### Additional validation

| Validation | Result |
|---|---|
| Backend regression suite | 390/390 |
| E043 historical runtime invariants | 18/18 |
| E044 evidence availability conditions | 4 conditions |
| E044B HTTP contract | 8/8 |
| V12.3 frontend operation checks | 8/8 |
| V12.3 restoration acceptance | 16/16 |
| Cross-artifact reproducibility audit | 14/14 |
| Research archive checksums | 24/24 |

These results refer to their respective frozen
experimental and release checkpoints.

## Repository structure

```text
atgr/          Mathematical reasoning and evidence services
evaluation/    Experimental runners, protocols and results
experiments/   Research and diagnostic experiments
knowledge/     Structured knowledge and runtime manifests
tests/         Backend regression tests
frontend/      V12.3 interactive application (unified release)
docs/          Technical and submission documentation
server_v2.py   Local HTTP API
requirements.txt
```

## Getting started

The following backend commands target the verified
Python implementation. The final unified release
must also contain the V12.3 frontend.

### 1. Create the Python environment

Windows PowerShell:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

macOS or Linux:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
```

### 2. Optional local AI provider

For live LLM-assisted knowledge proposals,
install and start Ollama, then obtain the model:

```bash
ollama pull qwen3:8b
```

The default provider endpoint is:

    http://127.0.0.1:11434

The model can be configured through the environment
variable WHAT_CHANGED_AI_MODEL.

Formal reasoning over existing structured models
does not require a fresh LLM inference for each query.

### 3. Start the backend

From the repository root:

```bash
python server_v2.py
```

The backend listens locally on:

    http://127.0.0.1:8766

Check:

    http://127.0.0.1:8766/api/health

### 4. Start the frontend

From a unified checkout containing the frontend:

```bash
cd frontend
npm ci
npm run dev
```

Use the URL printed by Vite.

Verify that the frontend API proxy targets
the local backend on port 8766.

For a production build:

```bash
npm run build
```

The V12.3 release archive records Node v26.13.1
and npm 11.20.0 as the tested frontend environment.

Clean-environment unified release verification
must confirm the final installation instructions.

## API reference

| Method | Endpoint | Purpose |
|---|---|---|
| GET | /api/health | Backend status |
| GET | /api/ai/status | Local AI provider status |
| GET | /api/models/catalogue | Registered models |
| POST | /api/ingest | Knowledge ingestion |
| POST | /api/models/propose | AI model proposal |
| POST | /api/models/construct | Evidence-aware model construction |
| POST | /api/models/validate | Model validation |
| POST | /api/models/register | Persistent registration |
| POST | /api/models/retrieve | Model and evidence retrieval |
| POST | /api/models/analyze | Contextual analysis |
| POST | /api/models/compare | Temporal comparison |
| POST | /api/analyze | Domain-specific analysis |
| POST | /api/compare | Domain-specific comparison |

## Reproducibility

Scientific checkpoints:

| Component | Git checkpoint |
|---|---|
| Backend | a152074ca9b44e081d518fbd4399928cac2332a7 |
| Frontend V12.3 | aa021ab5ab48f418fcd578c98496298436516bd0 |
| Comparative evaluation | 488624b3b58e1898cfb6d6fe850538602d363a4c |
| E045B prediction freeze | 81e2c64 |

Key evaluation artifacts:

- evaluation/results/e043_historical_comparison.json
- evaluation/results/e044b_http_contract.json
- evaluation/results/e045_final_comparison.json
- evaluation/results/e045_final_freeze.json
- evaluation/results/e045b_external_validation.json
- evaluation/results/e045b_prediction_freeze.json
- evaluation/results/e045b_runtime_observations.json
- evaluation/results/e045b_freeze_record.json
- evaluation/runtimes/runtime_manifest.json

Historical SQLite binaries are not included
in Git. Consult the runtime manifest for the
original archive locations and fingerprints.

The E045B runner additionally requires Python
linked against SQLite 3.45.1 and access to the
original prediction-freeze commit.

Original Qwen inference artifacts are preserved
in the V12.3 research archive.

Git line-ending conversion may affect byte-level
hashes. Verify original artifacts using their
preserved bytes. Report normalized-text comparisons
separately from original byte-level integrity.

## Testing

Targeted evidence-enforcement regression:

```bash
python -m unittest discover -s tests -p "test_evidence_execution_gate.py" -v
```

HTTP integration contract:

```bash
python -m evaluation.e044b_http_contract
```

Full regression:

```bash
python -m unittest discover -s tests -v
```

The complete archived regression run reported
390 passing tests under offline test conditions.

Reproducing that full run requires the original
ignored evidence fixtures and semantic caches.
These must be restored separately; they are not
all included in a clean Git checkout.

Run experimental scripts in a separate working copy.
Do not overwrite frozen scientific artifacts.

## Proposed Zhihu integration

WhatChanged could extend existing Zhihu answers
with an applicability analysis layer:

- Historical answer applicability.
- Context-specific follow-up questions.
- Evidence and version comparison.
- Author-facing knowledge maintenance.
- Transparent provenance and revision records.

This is a proposed integration direction,
not a claim of an existing Zhihu production deployment.

## Limitations

- Small, controlled experimental datasets.
- A single direct neural baseline configuration.
- No independent cross-domain generalization result.
- Human review remains necessary for model construction.
- Evidence integrity does not establish source authenticity.
- Verification routes have different evidentiary strengths.
- Reasoning latency excludes initial knowledge construction.
- Large-scale production performance is not yet established.

## Team

**ZENITH**

Hiba & Hajar

Our vision is to move from static answer generation
toward contextual, evolving and auditable knowledge
intelligence.

**Knowledge should not merely have an answer.
It should have an applicability boundary,
a history and an evidence record.**

# ZENITH — Visual Knowledge Model Lifecycle

## Implementation baseline

- Frozen V6: fbf2949
- V7 checkpoint: 14c1e4e
- Branch: frontend/visual-model-builder
- Backend compiler version observed: 1.0
- Model schema version: 1.0

## API contracts

All POST requests use application/json.

### GET /api/ai/status

Purpose: inspect neural inference readiness.

Observed readiness: AI_READY.

Readiness does not establish successful extraction.

### POST /api/models/propose

Request:
- domain
- claim_id
- claim
- sources: [{source_id, reference, text}]

Response fields:
- status
- proposed_attributes
- proposed_versions
- proposed_assertions
- model
- human_confirmation_required
- automatic_execution
- acceptance_authorized

Successful proposal status:
AI_PROPOSAL_REVIEW_REQUIRED.

Real Qwen extraction has been exercised.
Successful end-to-end proposal compilation remains pending.

### POST /api/models/construct

Request:
- domain
- claim_id
- claim
- attributes: attribute-to-scalar-array mapping
- versions: array of version identifiers
- sources: [{source_id, reference, text}]
- assertions: array of evidence assertions

Each assertion contains:
- assertion_id
- version
- conditions: attribute-to-scalar mapping
- outcome: SUPPORTED or UNSUPPORTED
- source_id
- quote

Observed successful response:
- status: MODEL_PROPOSAL_CONSTRUCTED
- compiler_version
- model
- model_sha256
- structural_validation
- decision_row_count
- outcome_distribution
- assertion_coverage
- accepted_assertion_count
- rejected_assertions
- source_manifest
- semantic_verification
- independent_review
- acceptance_authorized
- automatic_execution

### POST /api/models/validate

Request:
- model

Observed response:
- status: STRUCTURE_VALID
- model_sha256
- domain
- claim_id
- versions
- attributes
- context_count
- source_review
- acceptance_authorized

Structural validity does not establish factual accuracy.

### POST /api/models/analyze

Request:
- model OR model_id
- version
- facts

Do not supply both model and model_id.

Returns contextual reasoning, compatible contexts,
decision entropy, information gain, clarification
recommendations and verification information.

Complete observed response:
docs/experiments/v7_lifecycle_results.json

### POST /api/models/compare

Request:
- model OR model_id
- before_version
- after_version
- facts

Returns temporal reasoning and Knowledge DNA information.

Complete observed response:
docs/experiments/v7_lifecycle_results.json

### POST /api/models/register

Request:
- model

Observed successful response:
- status: MODEL_REGISTERED
- model_id

Identical model registration preserves identity.

### GET /api/models/catalogue

Observed response:
- status: CATALOGUE_READY
- registry_version
- models

Each catalogue entry includes:
- model_id
- domain
- claim_id
- claim
- versions
- integrity
- factual_verification

### POST /api/models/retrieve

Request:
- model_id

Observed response:
- status: MODEL_RETRIEVED
- model_id
- model
- integrity
- factual_verification
- acceptance_authorized

Retrieval preserves compiled model contents.

Original complete source documents are not included
in the observed retrieved model.

## Compiled knowledge model

Observed fields:
- schema_version
- domain
- claim_id
- claim
- attributes
- admissible
- versions
- sources
- evidence_manifest
- assertion_evidence
- row_evidence_bindings
- provenance
- review_status

Assertion evidence includes source and quotation
SHA-256 fingerprints, quotation fidelity and
semantic support status.

Row evidence bindings retain version, context,
outcome, assertion identifiers and semantic
verification status.

## Frontend-derived metadata

frontend_preview_agreement is calculated locally.

It compares provisional and compiled outcomes
and their assertion bindings.

It is not backend verification metadata and
is not included in the registered model identity.

## Experimental results

Automated lifecycle integration: 20/20 passed.

Demonstrated for the synthetic batch-export model:
- Deterministic compilation
- Structural validity
- Source and quotation fingerprint consistency
- Persistent registration
- Lossless retrieval
- Registration idempotence
- Inline/registered contextual reasoning equivalence
- Inline/registered temporal reasoning equivalence

The only observed reasoning response difference was
registered_model_used, which identifies execution path.

Additional incomplete-evidence experiment:
- Two compiled decision rows
- One SUPPORTED
- One UNKNOWN
- Assertion coverage: 0.5
- Preview/compiler outcome agreement: 2/2
- Evidence binding agreement: 2/2

Frontend structural conflict preservation was
demonstrated separately.

## Scientific boundaries

- Structural validation is not factual verification.
- Quotation fidelity is not semantic entailment.
- Fingerprints do not establish source authenticity.
- Missing evidence remains UNKNOWN.
- Conflicting draft assertions remain visible.
- Acceptance authorization must reflect backend data.
- No simulated successful verification.

## Remaining limitations

- Successful real-Qwen proposal compilation pending.
- Full CEAG and AMREV visualization pending.
- General preview/compiler equivalence not established.
- Backend conflict equivalence requires additional tests.
- Draft persistence and confirmation reset require
  explicit browser acceptance confirmation.
- Invalid quotation rejection requires final test evidence.
- Complete editing of retrieved models requires
  restoration of original source documents.
- GitHub synchronization remains pending.
- Error response contracts are not exhaustively tested.


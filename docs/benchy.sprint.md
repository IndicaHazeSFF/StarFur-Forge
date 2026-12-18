# Benchy — reusable local model screening and history

2026-12-18 · Engineering sprint under E01–E05 and E09–E11. Not a second roadmap.
BY01 and BY02 are provider-free foundations. BY03a compares one selected declaration with mocked claims only; actual local inspection remains open. Roger alone approves and dictates model additions. Benchy will not discover, suggest, download or add models. BY04a previews selected schedules; reviewed replay masks and full ordering parity remain open. BY03 host inspection needs its own review.
No automatic continuation into discovery, installed reads, downloads, browser writes,
training or live calls. M17 remains the product priority; this parallel evaluation
lane neither needs private data nor opens M13. The apartment does not depend on it.

## The user experience to build

Pick an already installed, approved local model profile, select fictional suites,
preview the exact call and resource budget, explicitly start from the terminal.
See per-category history in a separate, read-only local page. A compatible new
Ollama package needs a validated data record, not a Python edit. A new backend,
suite, permission, executable or scoring method still needs code review.

## Ownership and flow

1. **Catalog** declares only Roger-approved models. An installed tag is not identity or consent.
   Separate operator-approved profiles from untrusted observations. Match the
   resolved local package and template digests and declared capabilities again
   before execution. No dynamic Python imports, paths, URLs or shell fragments
   in profiles; no alias substitution, installs or server changes.
2. **Planner** owns immutable scenarios, order, ceilings and required controls.
   No I/O. Output is a plan, never a grant. The original two-model runner and
   scorecard stay reproducible; no generalization by weakening their pins.
3. **Executor** is a separate, disposable process with explicit terminal intent.
   The old replay temporarily rebinds db.DB_PATH: never call it inside the API,
   assistant or another shared interpreter. Use only authored fictional inputs
   and test-owned stores. Never send installed data. No generated text becomes
   memory, a real adventure event, a tool invocation or a change to routing.
4. **Review** keeps transient response inspection outside the ledger. Transport,
   Core validation, meaning, safety and operator preference are distinct. Never
   pipe the original runner's stdout (includes answers/proposals) into history.
   Persist only reviewed allowlisted metadata and bounded verdicts; no prompt,
   response, hidden reasoning, user identifier, arbitrary error or path. Blind
   samples need their own explicitly approved fictional-only review path.
5. **History** revalidates records on read as well as write. Reuse the manifest,
   comparison helpers and opt-in ledger, with a versioned case extension, not a
   parallel database. Existing v1 records are not automatically Benchy records.
   Readers cannot trust a schema tag alone. A bounded aggregate projection is
   the only source for presentation. No browser access to the ledger or runner.
6. **Presentation** starts with an offline report from safe aggregates. Later,
   a dedicated local page can reuse the approved projection after access review.
   No new bearer destination, provider probing, arbitrary file server, external
   scripts, polling job, model wakeup or execution endpoint. The E05 apartment
   panel is a distinct, smaller consumer, not the developer console.

## BY01 contract (implemented, not a run)

`pipeline/benchy.py` layers CaseReceipt → BenchyArm → compare_arms over
BenchmarkRunManifest and ModelComparisonEvidence. One arm is a single category
across both packs. Suite `benchy-resident`, version `benchy-resident-v1`.
Ordered slots are pack:mode:case, independent of the model and actual run order.
Keep distinct run identities. Repetitions use new IDs, not overwritten cells.

| Workload | Slots per arm | Output cap per call | Meaning |
|---|---:|---:|---|
| chat | 8 | 192 | Explicit constraints; voice preference scored separately |
| adventure | 8 | 256 | Core structure and faithful event/mutation semantics separately |
| interpretation | 6 | 192 | Then, now with cause, raw fictional no-history abstention |
| document | 4 | 1024 | Two chunks per pack; reviewable supported facts /10 per pack, not number of rows |
| replay | 8 | 128 | End-to-end coverage based on reviewed authored-unit masks |
| equal-evidence | 4 | 128 | Same evidence including distractors; reading only |
| document-probe | 4 | 1024 | Diagnostic instruction change; never feeds replay |
| burst | 4 | 192 | Diagnostic cold setup then warm sort; never pool with main |

38 main + 8 diagnostic slots per model. Existing two-model fake full-coverage
matrix: 92 calls. Frozen in tests/test_benchy.py against the original rehearsal
digest, **not** a digest of live responses. Keep fake guarded-empty and withdrawn
zero-send checks outside the raw no-history model control. Preserve the original
NQ rubrics in docs/nemotron-qwen-benchmark.sprint.md; new wording or metrics need
a new version, not a silent edit. Never infer story fidelity from valid JSON.

### What may change?

Compare only like evidence (fixture with fixture, live with live). Human judgments
and historical observations stay separate. Hold fixture, metric, policy, runtime,
hardware, seed, provider, quantization, context, category and submitted inputs
fixed. Match each semantic input digest in scenario order, excluding package
identity. Bind messages including evidence, schema, effective generation controls
(including thinking), stream and residency settings. Record any wire adaptation;
different behavior or unknown equivalence belongs in a separate series.
Use SHA-256 over canonical typed payloads, never Python hash(). The original
runner's input hashes cover fewer fields; do not silently upgrade them.

- **model**: distinct stock package fingerprints, same Core fingerprint and Git
  revision. Different native templates may be intrinsic to the packages; record
  both. This compares deployments, not a causal effect of parameter count.
- **architecture**: fixed model profile, weights, template and adapter. Require a
  different architecture fingerprint; a Git revision may change but is not enough.
  Keep the runtime fingerprint independent of the Core revision. If different
  retrieval produces different model inputs, show end-to-end observations only,
  not a matched-input win. A causal ablation needs its own controlled protocol.
- **adapter**: stock vs one digest-bound removable adapter on exactly the same
  base, template and Core. A future Phi test could propose a task label or typed
  fields from fictional examples. Compare with fixed rules and the stock model
  on unseen, rights-cleared cases, including ambiguous, conflicting and forbidden
  requests. Score abstention, false grants proposed, latency, and regressions.
  Core alone decides permission. No training or adapter activation here; G06–G09
  still govern lineage, approval, privacy, transfer and rollback.

`metadata_compatible` means only that the declarations match. Not attestation,
a score, an approval or a winner. A miss stays measured. Abstention is a behavior;
the rubric determines whether it was correct. Blocked/not_run mean no submission.
Partial or pending_review prevents a completed comparison. Unknown submission
halts the campaign; record the attempted input and an unresolved execution state,
never retry or label it unsent. Missing metadata is not equality. Keep numerator,
attempted, scheduled, unmeasured and veto counts. Do not rank partial data. No
aggregate StarFur score. Report total seconds per useful success including failed
effort (undefined at zero successes); separate response time from release checks.

## Delivery order and gates

Each item is one reviewable target, split further if needed. F = fake tests,
I = disposable integration, L = separate live approval, H = Roger acceptance.

| ID | Depends on | Deliverable and exit check |
|---|---|---|
| BY01 | — | F: freeze original fake matrix and declare categories, receipt and three pairwise comparison contracts. No execution. Partial E01, not closure of E01. |
| BY02 | BY01 | F: pure validated profile registry over BenchmarkModelProfile; exact ID, package/template pins, backend, quantization, context/output limits, supported thinking modes, structured support and resource class. Test a third fixture without code changes; reject duplicates, ambiguous aliases, extra fields, invalid values and unknown capabilities. No discovery. |
| BY03 | BY02 | F/I: explicit local inventory adapter, mocked first; reconcile selected pins only. Missing, changed, remote, unsupported, unknown or busy stays ineligible. No pulls or probes on page load. Review actual local inspection separately. |
| BY04 | BY02 | F: immutable selected-suite plan, caps, balanced order and fake preview. Prove original parity and three-profile rotation. No silent retries, skipped negatives or automatic budget expansion. Replay requires reviewed per-pack masks or stays blocked. |
| BY05 | BY03, BY04 | F/I: isolated sequential executor with fake default. One send per slot, strict local cloud-off checks, admission and per-profile headroom, deadlines, interruption, no retries, final API + CLI unload and GPU recovery. Stop on uncertain effect or release. No process kills. L only on separately approved pinned campaign. |
| BY06 | BY04 | F: objective checks plus explicit manual rubric queue. Negative controls, fabricated facts, stale corrections, unsupported actions, valid-but-wrong JSON, abstention, duplicates, zero denominators. Test reviewed masks and unreviewed withholding. |
| BY07 | BY05, BY06 | F/I: opt-in versioned ledger receipts; bind controls, outcome, cleanup and measurement availability. Reject duplicates, mixed schemas and secret/raw fields; preserve skipped, interrupted and failed attempts. Re-read and verify in temporary storage. |
| BY08 | BY07 | F: read-only legacy adapter for the 92 sanitized receipts. Reconcile pack counts and scorecard, preserve caveats and missing fields. No guessed pins or promotion to matched v1 data. |
| BY09 | BY07, BY08 | F: bounded reviewed aggregate projection by category and version. Reject corrupt series; missing, stale, pending and incompatible stay visible. No private labels or ledger access by UI. |
| BY10 | BY09 | I/H: read-only offline HTML history and sortable categories; empty, stale, long and malicious labels; keyboard and small screens. Review any eventual server route separately. |
| BY11 | BY10 | I/H: history chart and compatible side-by-side comparisons with sample sizes, speed, failure and resource filters. Distinguish before/after GPU samples from peaks. Don't connect incompatible points. |
| BY12 | BY06, BY09 | F/I/H: separately shuffled, approved fictional voice review; tie/skip/pending, no labels before judgment. Link only bounded votes to exact runs. Never conflate preference with correctness. |

First live reuse waits for profile, plan, isolation, scoring and receipt gates.
A trial of three models is not implicit in a two-model budget. Keep game
coexistence unproven. No automatic recommendations or default switches.

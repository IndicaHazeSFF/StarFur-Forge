# StarFur Forge — completed work by evidence

**Maintained completion register · adopted 11 December 2026.** This is evidence, not a work queue or permission to activate anything. Older detailed records and raw receipts are preserved. A completed component is not a claim that its surrounding feature shipped. “Fixture” means controlled inputs, “live” means a particular real-provider run, and “operator” means a person observed the stated behavior. None implies the others.

## Verified slices since adoption

Record one entry per closed ID, grouped by subsystem. Retain the original row (ID, prerequisites, change and gates), closure date, evidence by gate, limits and follow-up IDs. Note which downstream prerequisites were retired so the original dependency history can be reconstructed. Never close a row on the strength of a partial pass. Regressions get a new active ID with a cross-reference; do not erase the earlier result.

### M01 · Ordinary-session replay baseline — 2026-12-12

| ID | After | Change | Acceptance / limit |
|---|---|---|---|
| M01 | — | Capture ordinary session behavior with fake provider A, test SQLite, distinct marker and independent forget in session B. Inspect the next outbound request, not just a search result. | I: characterize current echo, fresh-session negative and neutral-history control. Make the corrected behavior the acceptance test; no real records. |

WSL: 11 focused tests ran (10 passed, 1 expected failure). A second session forgot the SQLite fixture marker via the local command. Direct recall and a fresh session excluded it; the same session still sent it as a prior assistant reply while retaining neutral history. The desired no-echo assertion is an expected failure, not a privacy pass. No live provider, installed data or runtime change. Retired M01 from M02's prerequisites; M04 owns the fix and conversion to a passing regression.

### M02 · Explicit historical recall decision — 2026-12-12

| ID | After | Change | Acceptance / limit |
|---|---|---|---|
| M02 | — | Define explicit historical recall intent and a Core decision: eligible packet, ask for clarification, or local no-evidence reply. Keep the raw benchmark control separate. | F: ambiguous date, no evidence, stale, revoked, wrong owner and forgotten yield no protected data or fallback. Ordinary creative chat unchanged. |

WSL: 31 focused tests, including the existing M01 expected failure. Typed intent goes through current supplied read attestations and the bounded projection; clarification and indistinguishable denial are local-only. No runtime caller, prose parser, storage, transport, or fallback. Ordinary chat and the raw demo control are unchanged. Retired M02 from M03's prerequisites.

### M03 · Detached AssistantSession protected turn — 2026-12-13

| ID | After | Change | Acceptance / limit |
|---|---|---|---|
| M03 | — | Use a detached protected-turn path at the AssistantSession boundary with injected policy, resolver and transport. Bind request, owner, persona and cutoffs; omit prior protected exchanges at insertion. | I: complete answer once; no pair, secondary proposal, mood/skill update, raw trace or partial stream on success, interruption, failure or timeout. Preserve unrelated turns. |

WSL: 116 focused tests, 115 passes and the existing M01 expected failure. Fake callbacks bind an explicit intent to a grant and selection, recheck before transport and before return, and leave ordinary history, persona state and diagnostics untouched. Interrupted, timed-out and failed streams publish no protected text. No command, API, live provider wiring or installed authorization. Retired the satisfied M03 prerequisites from M04 and M05; neither gate is closed.

### M04 · Ordinary-session memory replay invalidation — 2026-12-13

| ID | After | Change | Acceptance / limit |
|---|---|---|---|
| M04 | — | Handle legacy session invalidation: track scope/policy revisions, discard affected context before requests and diagnostic reads; clear conservatively if lineage is unknown. | I: remove the expected-failure marker from the ordinary-session replay test and retire its baseline echo assertion. Prove no echo after forget, scope change, correction, persona switch or eviction; test cached IDs, explanations, errors and debug modes. |

WSL: full provider-free discovery ran 1,924 tests, with one skip. The M01 no-replay test now passes normally. Canonical SQLite replay uses bounded read-only lookups, current visibility and row digests, and transitive in-memory lineage. Forget, correction, scope and selection changes drop dependent history and diagnostics; independent prefix stays. Unknown lineage clears just the affected session. The existing application eviction tests passed. No persisted memory or schema changes, no live model, and no claim of atomic ordering across a concurrent write and provider submission. Custom loader fixtures are not authenticated stores. Retired M04 from M12's prerequisites.

### M05 · Local-owner enrollment contract — 2026-12-13

| ID | After | Change | Acceptance / limit |
|---|---|---|---|
| M05 | — | Design an enrolled local owner and OS adapter per installation, store and session; specify who can enroll/revoke and what a compromised same-account process means. | D/F: local terminal flag, UID copied to another installation, dashboard bearer, API, model, persona, RP and adventure cannot enroll or obtain access. |

Roger approved the one-account, one-installation, one-store threat boundary. WSL: 28 focused provider-free tests passed. Synthetic proofs exercise explicit enrolment and opt-in, revocation with a retained revision, invalid and mismatched inputs, and shared/prose/story ingress denial. Windows and WSL adapter requirements are documented; no actual enrollment, OS adapter, persistence, activation or model calls. Retired M05 from M06's prerequisites.

### M06 · Ordered disclosure and revocation — 2026-12-13

| ID | After | Change | Acceptance / limit |
|---|---|---|---|
| M06 | — | Define one final policy/route check ordered against irreversible submission. Specify send vs revoke winner, interrupted delivery and a second check before releasing the answer. | D/I: two competing processes, both orders, no later disclosure; no long DB lock across inference, replay or claim of retracting sent bytes. Unsupported ordering stays off. |

Roger approved the bounded actual-send and release order. WSL: 34 focused tests passed. Disposable competing processes verified revoke-first and send-first ordering, route revision changes, denied reply release after revoke, and no resend or release after interruption/crash. The fixture relies on trusted bounded callbacks and does not enforce deadlines for a real transport. No runtime wiring, installed authority, service, or live model. Retired the M06 prerequisite from M07.

### M07 · Pinned read-only platform readiness — 2026-12-13

| ID | After | Change | Acceptance / limit |
|---|---|---|---|
| M07 | — | Implement read-only platform readiness on disposable stores, binding OS identity, owner, installation, schema, path and exact store. | W/N: reject replacement, links, missing enrollment or schema drift before opening for writes. No auto-creation, config override or enrollment at normal startup. |

Native Windows: 7 tests ran, 6 passed and the WSL-only symlink test skipped. WSL: 37 focused tests ran, 36 passed and the Windows-only junction test skipped. The actual Windows process SID and fixture owners, and WSL effective/real UID and fixture owners, were checked. Both accepted the pinned closed fixture without modifying it and denied replacement, links and schema drift. No installed database, enrollment, service or model. This is disposable readiness, not a write grant or live/WAL adapter. Retired M07 from M08's prerequisites.

### M08 · Private one-slot backup and disposable restore — 2026-12-13

| ID | After | Change | Acceptance / limit |
|---|---|---|---|
| M08 | — | Apply the approved one-slot owner-only local policy: no timed expiry, Git/cloud or in-place restore. Exercise SQLite-consistent snapshot and restore to disposable copies including WAL, old schema, interrupted upgrade and integrity checks. | D/W/N: recover exact evidence and receipts; no copying only the main DB, in-place restore, production repair or implicit factory reset. |

Roger approved the local owner-only one-slot policy and temporary native ACL rehearsal. Three native Windows tests passed, including owner-only ACLs of the published backup and restore files. The same files ran 25 WSL tests (one native-only junction skip). Committed WAL evidence and receipts survived, uncommitted rows did not; corruption and in-place restore were refused, an interrupted replacement kept the earlier snapshot, and a disposable upgrade rolled back. No installed backup area, real data, services, provider call or power-loss durability claim. Retired M08 from M09's prerequisites.

### M09 · Detached schema enablement and one reviewed legacy link — 2026-12-13

| ID | After | Change | Acceptance / limit |
|---|---|---|---|
| M09 | — | Reconcile schema creator and startup checks behind a separate enablement action. Keep legacy IDs, sources and unknown dates; admit one reviewed binding on recall or reinforcement. | I/D: old rows remain inspectable; no bulk rewrite. Simulated migration rollback, stale revision, no fallback from hidden history; real enrollment and schema activation require approval. |

WSL: 39 provider-free tests passed. Read-only startup inspection, exact confirmation and in-transaction current policy check, rollback on interrupted second schema write, and rejection of drift or shadow tables. One reviewed link reused the existing atomic linker; legacy IDs, sources and unknown dates stayed intact, with no fallback from hidden history. No installed startup change, real enrollment or schema activation. Retired M09 from M10's prerequisites.

### M10 · Exact remember confirmation and receipt — 2026-12-13

| ID | After | Change | Acceptance / limit |
|---|---|---|---|
| M10 | — | Route one exact explicit remember through the designated writer. Bind expiring preview/confirmation to effect, principal, fact, session, store and policy revision; commit evidence with operation receipt. | I/W: duplicate vs conflicting retry, lock contention, lost reply and restart. Reconcile by authorized receipt read, never automatic repeat. |

WSL: 31 provider-free tests passed. Tested one-shot expiring confirmation, exact effect/store/owner/session and same-transaction policy, duplicate/conflict outcomes, busy, atomic receipt rollback, and separately authorized reconciliation after a lost acknowledgement/reopen. No runtime command, installed writer, content or live provider. Retired M10 from M11 and P03's prerequisites.

### M11 · Correction, withdrawal and restore reconciliation — 2026-12-13

| ID | After | Change | Acceptance / limit |
|---|---|---|---|
| M11 | — | Add explicit correction and separate forget with disambiguation. Publish invalidation for caches, associations and future indexes; specify backup expiry and retention exceptions. | I: different effective/known times, competing correction, ambiguous name and tombstone after restart. No stale explanation or resurrection; no promise of immediate erasure. |

Roger approved keeping manually managed backups while requiring current tombstones before usable recall. WSL: 29 provider-free tests passed. Correction preserves effective time and advances known time; competing correction conflicts. Forget requires the exact single target at preview and commit; a forgotten receipt/selection stays denied after reopen. Correction and forget commit scope-only invalidation records atomically; installed index/association consumers are not enabled. Older backups stay unchanged, no current authority means diagnostic-only, and reconciled fixtures refuse forgotten recall. Retired M11 from M12, M14, K01, U01's prerequisites.

### M12 · Same-snapshot historical recall — 2026-12-13

| ID | After | Change | Acceptance / limit |
|---|---|---|---|
| M12 | — | Resolve one reading, its original event and optional trigger in one authorized snapshot. Use existing bounded projection and timeline selector; bind local-only route and exact model. | I: fresh process, interleaved withdrawal, missing trigger, same ID in another scope, excessive timeline and malformed lineage fail closed. No silent truncation. |

WSL: 41 focused provider-free tests passed. Verified fresh-process selection, missing/withdrawn trigger, wrong scope, malformed and overlong timelines, model retargeting denial, and an interleaved withdrawal that invalidates the read before dispatch. Exact route and policy are supplied attestations in the fixture. No live transport, runtime wiring or model call. Retired the M12 prerequisite from M13, K03, P05.

### R01 · Provider contract and offline inventory — 2026-12-13

| ID | After | Change | Acceptance / limit |
|---|---|---|---|
| R01 | — | Inventory each task's provider contract, budgets, cancellation and residency capabilities. Include CLI, API, assistant proposals, adventure, annotation and research; distinguish configured, unavailable, unhealthy and unprobed. | F: disabled means no probe, hidden fallback or queued generation; status works offline. |

Documented configured profile budgets, capabilities, cancellation and residency, fallback distinctions and the limited meaning of health or lifecycle states across CLI, API, chat, proposals, adventures, annotation and research. WSL: 125 provider-free routing/application tests passed, including offline status and disabled-provider denial. No provider probe or change. Retired the R01 prerequisite from R02, R04.

### R04 · Exact protected route attestation — 2026-12-13

| ID | After | Change | Acceptance / limit |
|---|---|---|---|
| R04 | — | Attest route identity and enforced task controls before dispatch. Start loopback-only, local weights and cloud disabled; reject LAN, proxies, unsupported controls, hosted fallback or ambiguous locality. | F/I: injected second provider passes identical tasks, unknown route denies. No UI or persona selects disclosure policy. |

WSL: 28 focused tests passed. Two explicitly selected fake adapters accepted the same protected task. Changed provider, adapter, model, artifact, endpoint, limits or peer deny; so do missing enforced controls, cloud, DNS, LAN, proxies, redirects, automatic retries and fallback. This is a supplied-evidence contract, not a real transport or attestation of Ollama. No live probes, model calls or ordinary route changes. Retired the R04 prerequisite from M13, T05, J04.

## Baseline through 3ef12ef

The following consolidated milestones predate stable slice IDs. They do not automatically satisfy any new acceptance gate.

## Memory and the fundraising demonstration

| Delivered | Evidence and exact boundary |
|---|---|
| Explicit assistant memory and legacy recall | Core commands, SQLite records, scoped search, inspect, forget and proposal review. Existing IDs remain valid without invented dates. Active-status checks protect direct reads, not every copy in conversation history. |
| Time-aware evidence | Isolated timeline records distinguish event, observation, interpretation and later correction. Tests cover reopening, competing writes, receipts and removal. This is not an installed history migration. |
| Review and confirmation | Synthetic preview and exact confirmation work on disposable data. Explicit refusal and stale-state handling were exercised. These controls confer no installed write authority. |
| Interpretation across restart | A fictional GUI backup request has a Monday reaction and a later rescue. Fresh readers reconstruct different views from one temporary database. Withdrawing the trigger blocks the protected reading before a request. |
| Prompt sequencing | Earlier misses are retained. The revised Monday answer passed; ordered Friday evidence alone did not resolve timing. The two-part prompt passed the bounded Friday check. These were separate local model observations, not a continuous ordinary chat. |
| Missing history | The raw live control invented an office context and missed. The **separate** deterministic demo guard refused without a model request. Roger reproduced all five fake-transport cases. This does not repair the model or prove general abstention. |

Key recording checkpoints: ec9e639 (dated question), 8a1af7c (ordering), 060e117 (two-part answer), 3ef12ef (guard). The guarded build had 19 focused checks. No recording, publication or audience acceptance is claimed.

## Reusable product components

| Area | Delivered and demonstrated | Boundary |
|---|---|---|
| Core and routing | Explicit commands, separate task profiles, route preview, Focus Mode, workload admission, busy response and recovery; interrupted proposal extraction preserved the finished reply. | A cancellation report is not proof of provider stop. |
| Persona | Authored profiles, runtime traits, mood, bounded context and presentation cues. | Current style is not proof of durable relationship development. |
| Apartment | Browser snapshot, bundled Murr art, explicit Ambient Presence switch and reviewed idle cues. Roger observed toggle, refresh pause and resumption. | No claim of independent background work, screen access or a Godot apartment. |
| Adventures | Workspace manifests, append-only events, corrections, typed projections and resources, staged turns, provenance, participant proposals and separately recorded transcript pairs. | Live local smokes distinguished review, abort, explicit commit and reload. Transcript alone does not establish canon. |
| Documents and lore | Chunked processing, review proposals, retry reporting, local job lifecycle and disposable workflow checks. | Controlled jobs and synthetic worker checks are not authorization or proof of native private processing. |
| Tools | Inert proposal, preview, grant, approval, revocation, audit, quarantine and denial paths. A sandbox smoke verified non-materialization. | Descriptors and readiness inspection do not provide hostile-code isolation. |
| Public research | Local Tavily discovery, selected-link fetch, prepared HTML text, cited claim review and deterministic presentation exercised. Relationship review also exercised after a rejected response. | Search results are not evidence. No general verification, automatic learning or live Brave result claimed. |
| Evaluation | Versioned benchmarks, experiment ledger, controlled knowledge-seed prompts and matched order plans. Tiny-Py and StarFur maintainer pilots produced replies with unload checks. | Valid replies do not establish skill. The closed-game run did not erase the severe Fortnite lobby slowdown. |

## Audit checkpoint

At 3ef12ef, 184 focused WSL tests passed across 28 modules. Disposable probes distinguished direct recall from chat replay, literal retrieval from a paraphrase, and stored rows from the newest-1,000 search window. These are observations, not fixes. The earlier full-suite checkpoint ran 1,894 tests with one skip; it was not rerun for this documentation review. No model, private document, production memory, native worker or game was required.

# StarFur Forge — inclusive build sequence

11 December 2026 · proposal for review, not an activation or replacement of current instructions. This is the remaining work, not a progress percentage. Each row is a separately verifiable change. Existing history stays intact. No implementation, real-data access, model call, deployment or publication is authorized by a row.

## Destination and shortest useful path

Murr is the default character, not the architecture. A new installation starts as a useful local assistant. With one deliberate choice it can feel like sharing a room with a continuing resident. She can be quiet, ask a question that actually matters, disagree, be briefly irritated, repair a misunderstanding, pursue a permitted interest and return to the same unfinished work. She knows which things she observed, was told, inferred or merely imagined. Her personality survives changing models. She can feel alive without claiming human consciousness, biological needs or a human life.

**First video:** chat and the backup story. No apartment shot required. **First product milestone:** a useful, low-resource apartment with real continuity. Godot is an optional client, not a requirement for the video or Core. **Public beta:** an ordinary user can install, understand, control, recover and remove the supported product. **Long horizon:** extensible skills, creative collaboration and persistent worlds. Neither an autonomous world nor a lab-grade research stack gates the apartment.

**Why this order:** close the replay gap before attaching another evidence source. Prove one fact, one changed interpretation and one safe refusal before broadening recall. Get one interrupted sketch back on screen before investing in elaborate routines. Start resource measurement now; a safe fallback must not depend on a gaming watchdog. Do not put private workers, VM execution, a particular model, paid voice work or 3D asset generation on the critical path.

### Reading and shipping a slice

- The **After** column names prerequisites; a dash means independent of new work. IDs are stable, not release numbers. When a row says review, its deliverable is a decision and testable contract, not permission to turn it on. If a platform or decision remains unresolved, ship the disabled path or stop that lane. Split platform-specific implementations separately and repeat the indicated check per platform.
- **F** = deterministic, provider-free fixtures or contract tests. **I** = application/CLI/API integration with temporary state and fakes. **W** = scoped WSL acceptance. **N** = separate native Windows acceptance. **L** = explicitly approved, bounded live comparison, one attempt per cell, pinned model, ceiling and verified unload. **H** = human observation/acceptance. **D** = decision before implementation or activation. Combined gates require all named checks. A fake pass does not satisfy L, N or H.
- For each change record version, source revision, exact fixture, limits, intended/actual outcome and unresolved risks. Demonstrate the negative case as well as success. Keep failed and unrun cells visible. Verify exact files and test in the intended environment before committing. No unrelated file copies, broad backfills, provider calls, private runs or automatic retries of uncertain effects.
- **Default queue:** M01–M03, M04–M07, then M08–M13 for the first authorized path. In parallel: D01–D03, E01–E04, R01–R04, A01–A03 and P01–P02 on fixtures. Then close R05, P03–P08 and A04–A10 for the apartment milestone. Expand recall and development by measured need; finish memory gates before scaling knowledge. Later lanes join only at their explicit dependencies. Capability work can proceed on test doubles before deployment, never by silently enabling a dependent feature.
- **Ownership:** Core owns identity, permissions, clocks, state, provenance, effect admission, receipts and public projections. Model output is untrusted intent or wording. Existing explicit memory, proposal, persona, roleplay and adventure commands remain Core paths. Exposing any such effect to a model requires a separate broker adapter with typed arguments, audience, resource scope and confirmation. Presentation sends intents and renders bounded snapshots; it never becomes a second database owner.

## D · Chat-first proof, separate from product activation

| ID | After | Change | Acceptance / limit |
|---|---|---|---|
| D01 | — | Prepare a 60–90 s chat cut: Monday, request a GUI backup; later the edit fails and the backup rescues it. Show the actual restart boundary or label captures from separate runs. | H: legible questions and source labels; no retelling to the model or implication of installed chat. No apartment prerequisite. |
| D02 | D01 | Show “How did you take it on Monday?” then “How do you see it now, and why?” Preserve the actual local answers, including their separate conditions. | H: a viewer can identify the unchanged event, earlier feeling and later reason without explanatory narration. No invented motive or hindsight. |
| D03 | D02 | Show missing evidence and the demo's local refusal. Distinguish the earlier unguarded model miss, policy refusal and withdrawal. End with what support would fund. | H: label fictional fixture, captured vs live and scripted vs generated. No raw trace, private data, rerecording until a pass, publishing or fundraising action without approval. |

## M · From an isolated memory to one safe conversation

**Four ways in:** experience and source (what happened, to whom and who says so); semantics (different words, same possible meaning); associations (what connects, with which relation and provenance); time (when it applied versus when it became known). These work together. A paraphrase may lead to a related old experience; only evidence visible now and valid at the requested cutoffs can enter the answer. Context is a temporary selection, not a new experience.

An **event** records the request. A dated **interpretation** records “I felt doubted”, not “Roger distrusted me”. A later **trigger** is the rescue. A second reading can appreciate the precaution without deleting the first. A correction of a mistaken date is different: retain the predecessor and the time the correction became known. Today’s access policy overrides every historical query. Never reconstruct unknown history from the current row or a model's prior prose.

| ID | After | Change | Acceptance / limit |
|---|---|---|---|
| M01 | — | Capture ordinary session behavior with fake provider A, test SQLite, distinct marker and independent forget in session B. Inspect the next outbound request, not just a search result. | I: characterize current echo, fresh-session negative and neutral-history control. Make the corrected behavior the acceptance test; no real records. |
| M02 | M01 | Define explicit historical recall intent and a Core decision: eligible packet, ask for clarification, or local no-evidence reply. Keep the raw benchmark control separate. | F: ambiguous date, no evidence, stale, revoked, wrong owner and forgotten yield no protected data or fallback. Ordinary creative chat unchanged. |
| M03 | M02 | Use a detached protected-turn path at the AssistantSession boundary with injected policy, resolver and transport. Bind request, owner, persona and cutoffs; omit prior protected exchanges at insertion. | I: complete answer once; no pair, secondary proposal, mood/skill update, raw trace or partial stream on success, interruption, failure or timeout. Preserve unrelated turns. |
| M04 | M03 | Handle legacy session invalidation: track scope/policy revisions, discard affected context before requests and diagnostic reads; clear conservatively if lineage is unknown. | I: M01 now shows no echo after forget, scope change, correction, persona switch or eviction; test cached IDs, explanations, errors and debug modes. |
| M05 | M03 | Design an enrolled local owner and OS adapter per installation, store and session; specify who can enroll/revoke and what a compromised same-account process means. | D/F: local terminal flag, UID copied to another installation, dashboard bearer, API, model, persona, RP and adventure cannot enroll or obtain access. |
| M06 | M05 | Define one final policy/route check ordered against irreversible submission. Specify send vs revoke winner, interrupted delivery and a second check before releasing the answer. | D/I: two competing processes, both orders, no later disclosure; no long DB lock across inference, replay or claim of retracting sent bytes. Unsupported ordering stays off. |
| M07 | M06 | Implement read-only platform readiness on disposable stores, binding OS identity, owner, installation, schema, path and exact store. | W/N: reject replacement, links, missing enrollment or schema drift before opening for writes. No auto-creation, config override or enrollment at normal startup. |
| M08 | M07 | Choose backup location, retention and deletion. Exercise SQLite-consistent snapshot and restore to disposable copies including WAL, old schema, interrupted upgrade and integrity checks. | D/W/N: recover exact evidence and receipts; no copying only the main DB, in-place restore, production repair or implicit factory reset. |
| M09 | M08 | Reconcile schema creator and startup checks behind a separate enablement action. Keep legacy IDs, sources and unknown dates; admit one reviewed binding on recall or reinforcement. | I/D: old rows remain inspectable; no bulk rewrite. Simulated migration rollback, stale revision, no fallback from hidden history; real enrollment and schema activation require approval. |
| M10 | M09 | Route one exact explicit remember through the designated writer. Bind expiring preview/confirmation to effect, principal, fact, session, store and policy revision; commit evidence with operation receipt. | I/W: duplicate vs conflicting retry, lock contention, lost reply and restart. Reconcile by authorized receipt read, never automatic repeat. |
| M11 | M10 | Add explicit correction and separate forget with disambiguation. Publish invalidation for caches, associations and future indexes; specify backup expiry and retention exceptions. | I: different effective/known times, competing correction, ambiguous name and tombstone after restart. No stale explanation or resurrection; no promise of immediate erasure. |
| M12 | M11,M04 | Resolve one reading, its original event and optional trigger in one authorized snapshot. Use existing bounded projection and timeline selector; bind local-only route and exact model. | I: fresh process, interleaved withdrawal, missing trigger, same ID in another scope, excessive timeline and malformed lineage fail closed. No silent truncation. |
| M13 | M12,R04 | Offer default-off, owner-only local terminal recall with bounded then/now questions, complete-only release and local refusal. Provide post-turn safe reasons without evidence bodies. | D/W/N/L/H: approved disposable rehearsal first; restart, provider swap, no history, withdrawal, no fallback. Installed use needs separate consent and positive checks for that platform. |
| M14 | M11 | Route approved proposals through the same operation/receipt boundary. Preserve explicit scopes and per-item decisions under batch review. | I: duplicate observations, rejected suggestions, fiction, interrupted batches and retries cannot create extra facts. |
| M15 | M14 | Attach approved document excerpts through versioned source/span/revision references. Separate author, quoted speaker, project canon and user belief. | I: source replacement or withdrawal invalidates dependent disclosure; proposed text is not promoted automatically. |
| M16 | M13,M14 | Resolve domain-operator vs persona read semantics and optional local browser review. Reuse exact preview semantics only after compatibility and fresh intent review. | D/I/H: read-only dashboard remains read-only; no writes via bearer, shared chat or background refresh. Native/browser route is optional. |

## K · Better recall without inflating belief

**Three independent weights.** Accessibility is cue-dependent: it may fade and revive. Confidence belongs to a claim and its independent sources; keep it below certainty. Personal importance belongs to a resident. A memorable event can be poorly supported. A source can be reliable and irrelevant. Fading is not deletion. Inspect, correct and forget still apply. Introduce no new ranking term without a case where it improves behavior.

| ID | After | Change | Acceptance / limit |
|---|---|---|---|
| K01 | M11 | Define provenance families and evidence identities apart from text hashes. Separate legacy confidence from new support; distinguish claim, quotation, observation, inference and test result. | F/I: repeats, mirrors, paraphrase and model echo count once; independent corroboration raises support, conflict lowers or supersedes it. No 1.0 certainty or retroactive edits. |
| K02 | K01 | Add bounded accessibility and persona salience with explicit time, decay floor, meaningful-use event and inspectable cause. Keep reads pure. | F: vary one weight at a time; old cue recovers an active fact, passively polling never reinforces, forgotten never returns. |
| K03 | M12 | Replace the newest-1,000 prefilter with indexed, scoped candidate search. Use bounded paging and a separate final context budget. | I: old exact symbol survives 1,000 newer distractors, restricted rows cannot crowd it out. Track latency, RAM and prompt size. |
| K04 | K03,K02 | Support typed, sourced, directed or symmetric edges. Bound fan-out, hop count, cycles and score contribution; recheck both endpoints and edge. | F/I: a good cue recalls a related fact; a stale or private neighbour and its existence stay hidden. No inference of truth from connectivity. |
| K05 | K03,E03 | Add optional semantic candidate IDs with explicit revision and embedding identity. Build/rebuild only eligible partitions; stale index, unavailable service or revoked consent never overrides SQLite. | D/I/L: paired paraphrase, exact syntax, false friend, no match, near tie and rebuild. Do not embed private content or call a hosted service by default. |
| K06 | K04,K05 | Compare lexical, semantic, fused and association paths on frozen questions. Calibrate abstention, tie handling and source diversity; describe why a result was selected in safe terms. | F/L: publish hit rates, wrong-scope and stale hits, no-answer precision and cost separately. Choose the simplest adequate route, including lexical-only. |
| K07 | K06,M15 | Reopen a long synthetic history across time, roles and model swaps; measure consistency under corrections, replay, expiry and deliberate removal. | I/L: pass knowledge, continuity and isolation cases before broad seed ingestion. Keep export, deletion and provenance inspectable. |

## P · Persona, emotion and earned continuity

| ID | After | Change | Acceptance / limit |
|---|---|---|---|
| P01 | — | Define a versioned Core stat catalog (range, effect, scope, sensitivity, recovery) and validated editable persona presets. Keep warmth, directness, humor, curiosity, initiative, patience and verbosity compatible. | F: Murr and an archivist use different subsets. Missing is not zero, unknown has no effect. Preset edits cannot erase learned changes or grant powers. |
| P02 | P01 | Build disposable neutral/irritated/repair previews. Convert bounded energy, attention, valence and traits into sparse style cues. | F/H: compare identical help; warmth can fall, sarcasm is not compulsory. Facts, safety, effort and permission stay equal. No real conflict, persistence or model required for cue tests. |
| P03 | P02,M10 | Store only eligible lasting changes as persona/stat rows in the same approved SQLite store. Use one operation ID for qualifying experience and adjustment. | I: replay, render, restart and concurrent sessions cannot double-count. Distinguish ephemeral values in public snapshots; changing provider does not reset identity. |
| P04 | P03 | Scope relationships by persona and person. Separate short mood, longer trust/familiarity and very slow temperament; limit magnitude and allow repair. | I/H: one rude remark nudges tone, recalling it is not a second insult. An apology is new evidence. Cross-person, fictional and unrelated encounters do not spill. |
| P05 | P04,M12 | Bind new interpretations to evidence, distinguish correction from changed perspective and support recomputation after withdrawal. | I: Monday and Friday remain distinct after reload. Reappraisal alone changes neither external facts nor skill. Withdrawn dependencies cannot survive in visible cues. |
| P06 | P03 | Form reversible interest candidates from repeated curiosity, novelty and real outcomes. Add inspect, encourage, mute, correct and remove controls. | F/I: one remark is insufficient. Decay revives with a cue, a muted topic stays quiet; an interest cannot browse or spend. |
| P07 | P06 | Give Core a bounded unfinished-work queue with origin, next step, artifact revision, budget, permission needs and proposed/active/waiting/completed/failed/abandoned states. | I: restore safe intent, not effects. Interrupt and reopen the same item without duplicate completion or fabricated progress while off. |
| P08 | P05,P07 | Ground the resident's account of what she wanted, attempted, observed, finished or couldn't do. Allow meaningful questions, disagreement, quiet endings and proportionate repair. | H/L: long conversation with restart and model swap. No constant help prompts, fabricated activity, guilt, coercion, exclusivity or invented human needs; answer identity questions honestly. |

## R · Responsive, local and useful with the model unloaded

| ID | After | Change | Acceptance / limit |
|---|---|---|---|
| R01 | — | Inventory each task's provider contract, budgets, cancellation and residency capabilities. Include CLI, API, assistant proposals, adventure, annotation and research; distinguish configured, unavailable, unhealthy and unprobed. | F: disabled means no probe, hidden fallback or queued generation; status works offline. |
| R02 | R01 | Test Focus Mode, per-provider and shared-device admission across chat and background workers, including independent processes and stale leases. | I/W: interactive work wins, busy requests defer predictably, interruption frees only owned work. Never assume HTTP completion proves stop. |
| R03 | R02 | Measure cold/warm start, queue time, first visible token, total duration, throughput, memory peaks and time to verified unload separately. Track truncation and lost connections. | F/L: length is not success by default; preserve a completed reply on proposal interruption. No hidden retries or clearing unrelated models. |
| R04 | R01 | Attest route identity and enforced task controls before dispatch. Start loopback-only, local weights and cloud disabled; reject LAN, proxies, unsupported controls, hosted fallback or ambiguous locality. | F/I: injected second provider passes identical tasks, unknown route denies. No UI or persona selects disclosure policy. |
| R05 | R02,R03 | Offer a foreground-safe profile: defer optional work, cap interactive budgets and make pause/resume obvious. Compare idle, lobby and in-game operation against matched baselines. | N/L/H: predeclare frame-time, low-FPS, memory and recovery limits on target hardware. Prior 150–200+ to 7–12 FPS lobby collapse remains unresolved. Stop on serious degradation. |
| R06 | R05 | If needed, separately review an opt-in read-only resource sampler with coarse foreground signals and no retained titles by default. | D/N/H: measure overhead, compatibility and opt-out. No game-process injection, private content, automatic termination or assurance of anti-cheat approval. |

## A · First product: a resident in the apartment

| ID | After | Change | Acceptance / limit |
|---|---|---|---|
| A01 | — | Specify one bounded snapshot contract for identity, cue, project step, public counts, freshness, availability and actual storage class. Degrade missing values to unknown. | F/I: no private evidence, token, internal thought or file path. Polling cannot start work or write state. |
| A02 | A01 | Test the web client disconnected, reconnected, paused, hidden, stale and provider-free. Separate authenticated same-origin reads from explicit direct-loopback presence activation. | I/H: no redirects or token persistence. Persona change invalidates stale controls; reconnect never grants permission. |
| A03 | A01 | Build a second renderer fixture for scalable layered poses, action priority, accessible reduced motion and fallback art. Review asset rights, clean head and hair slots. | F/H: scale without clipped anchors; absent overlays fall back. Only pinned assets public; manifest paths are not a file server. |
| A04 | A02,P07 | Bind a real reversible local sketch to a project ID, artifact revision and recorded step. Pause for a request and restore the same step rather than choosing a random idle animation. | I: crash and reopen while interrupted; artifact and projection agree. No provider, camera or made-up offline work. |
| A05 | A04 | Add a small deterministic scheduler for reading, relaxing, stretching, sleep, window and object interactions. Keep explicit actions above idle cues; budget wakeups. | F/I: fake-clock replay, long silence, sleep/wake, time jumps, cancelled action. Renderer is never the clock or owner. |
| A06 | A05,P08 | Offer one optional Ambient Presence toggle after setup; default assistance remains neutral. Separate frequency, quiet hours, idle autonomy, source grants and interruption controls. | H: mascot, friend, assistant and custom persona work without romance. Off halts initiative; no penalty, nagging, forced questions or constant disclaimers. |
| A07 | A06 | Ask for input only on a real choice, e.g. hatch-light color. Accept silence, refusal, later or “surprise me”. Offer new work on explicit “I'm back” only by invitation. | I/H: no repeated pressure, duplicate greeting or show-and-tell without a new artifact. Fictional bedroom etiquette is not physical surveillance. |
| A08 | A03,A05 | Prototype the apartment in a replaceable Godot or equivalent client with object anchors, roaming, idle routines and bounded action acknowledgements. | H: switch back to simple renderer with the same state, including missing art and dropped acknowledgements; no per-frame inference. |
| A09 | A03,R05 | For native desktop overlay, default to non-activating click-through while gaming; deliberate hotkey opens interaction, escape returns focus. Offer scaling, monitor placement and a quick hide control. | N/H: windowed, fullscreen, captured cursor, DPI and monitor changes, alt-tab, crash and low resources. No stolen clicks/focus; disable where unsupported. |
| A10 | A04,A06,A07,M13,R05 | Walk the product path: help with a task, resume a sketch, restart, ask about changed perspective, remove a source, go offline and reconnect. | H/N: recognizable continuity without narration, visible user control and correct abstention. Optional renderer and overlay can stay disabled pending their own gates. |

## E · Benchmarks run beside the build

| ID | After | Change | Acceptance / limit |
|---|---|---|---|
| E01 | — | Assign stable suite/version and scenario IDs, policy and metric versions, positive, negative and withdrawal cases. Separate unit, synthetic, live and human evidence. | F: pass, miss, abstain, partial, blocked and not-run have explicit denominators; failed takes survive. A refusal may be correct for policy and a model miss separately. |
| E02 | E01 | Write optional run receipts to the validated local ledger: exact revision, fixture/architecture hashes, settings, seed, hardware, OS, runtime, provider, resolved model, quantization, context, limits, timestamps and run identity. | F: reject duplicate/incompatible metadata; missing evidence is unknown. No raw prompt, reply, private identifier, key or hidden reasoning in default export. |
| E03 | E02 | Freeze Synthetic History v1 with project-only sources and independent ground truth: source spans, supersession, similar names, noise, contradictory accounts, reinforcement, dated queries, multi-hop and negative cases. | F: manifest replay is deterministic; answer key never enters context. Later versions increase adversarial ambiguity and duration, not silent edits to v1. |
| E04 | E02,A01 | Project the latest approved result per suite, version and evidence class into a bounded public summary. Show date, counts, repeatability, latency if measured and stale/missing state. | F: reject malformed results and mixed versions. No raw ledger access by clients, aggregate “StarFur score” or inference from fixture admission to real gameplay. |
| E05 | E04,A02 | Add a collapsed Benchmark results panel below the apartment with Fixture, Live model and Operator labels. | I/H: open/close offline, unrecorded/stale results, screen reader, responsive layout. No new bearer destination, test launch, polling job or model wakeup. |
| E06 | E03,M13 | Compare no-history, authorized transcript and retrieved evidence on the same questions after real restarts. Freeze prompt policy, model, sampling, context and order protocol. | F/L: score event, dated perspective, causation, fabricated motive, abstention and disclosure separately. Any protected disclosure fails the gate. |
| E07 | E06,K06 | At fixed model compare raw → retrieval → associations → full context. Then hold Core state fixed and vary older baseline, ~4B floor, ~8–10B resident, larger local or MoE reference. | L: balance order, repeat seeds, report dispersion, prompt cost, source accuracy and misses. Hosted ceiling only after a new disclosure decision on synthetic data. |
| E08 | E07 | Publish locally reproducible aggregate JSON/JSONL and readable study report. Include hypothesis, baseline, intervention, stopping rules, uncertainty, failures, energy/resource and interruption cost. | F/H: another person can reproduce the comparison. Obtain consent, withdrawal/deletion plan and applicable review before any human study or publication. No consciousness inference. |

## T · Tools and research, one contract per capability

| ID | After | Change | Acceptance / limit |
|---|---|---|---|
| T01 | — | Trace one existing inert proposal through registry, schema, permission evaluation, preview, dispatch, quarantine and audit. Define a versioned descriptor binding all seven, with an owner and risk class. | F: missing validators, ambiguous versions, conflicting names and implicit permissions reject registration. No arbitrary package imports. |
| T02 | T01 | Bind a harmless fourth fixture tool through that contract; generate help and common conformance tests from its declaration. | I: add/remove the fixture without editing broker policy, persona, model or client. A new class of effect still requires Core review. |
| T03 | T02 | Bind requests to controller, session, exact arguments, resource, purpose, budget and expiry. Recheck grant, explicit approval and revocation at dispatch. | I: changed targets, replay, stale preparation and model-supplied approvals have zero effects. Distinguish local shortcuts from shared chat/API. |
| T04 | T03 | Reconcile interrupted calls with durable minimum receipts and a bounded result viewer. | I: distinguish not started, failed, completed and unknown. Cancel is not undo. Never retry uncertain effects; no secret/raw payload in audit. |
| T05 | T03,R04 | Review exact public query disclosure before enabling a configured search adapter. Preserve explicit local Tavily/Brave selection, no silent fallback. | I/L: fake both; separately authorize each live canary. Never disclose chat, memories or credentials as query text. Discovery is not evidence or permission to fetch. |
| T06 | T05 | Select one URL; revalidate scheme, DNS results, connected public destination and limits; isolate text preparation and quarantine. | I: reject redirects, proxies, local/private/metadata addresses, unsafe media and excessive input. Treat page instructions as data. Preserve URL, time and digest. |
| T07 | T06 | Bind claims to actual passages, not search snippets. Compare dates, independence, conflicting or weak evidence and source quality. | F/I: mirrors do not corroborate. Distinguish proposal, cited but unverified, supported, disputed and insufficient. Preserve contrary evidence and inspectable citations. |
| T08 | T07,M13 | Route important, current, high-stakes, uncertain or explicitly factual questions to an evidence check independent of persona. Separate fiction from requests to pause and verify. | I/L: without eligible evidence or permission, explain the limit or ask; never guess, automatically browse or invent sources. Check normal chat and roleplay exits. |
| T09 | T08,P06,R05 | Allow a separately approved interest plan with topic, destinations, duration, cost, quiet hours, foreground limits and revocation. | I/H: no unattended work by default. Stop on revoke or exhaustion; report what was actually read. No promotion to memory, skill or fact by browsing. |

## B · Optional execution, never a base installation requirement

| ID | After | Change | Acceptance / limit |
|---|---|---|---|
| B01 | T04 | Match every requested isolation and resource claim against current Core-owned backend capabilities and readiness evidence. | F/N: unsupported Windows edition, disabled virtualization, missing image, transport or supervisor all deny. WSL and native subprocesses are never hostile-code isolation. |
| B02 | B01 | Review an opt-in managed Hyper-V guest: supported host, operator-managed features, trusted image provenance, patch cycle, private authenticated worker channel and resource costs. | D/N: separate administrator setup from ordinary use. No automatic elevation, feature changes, image downloads or fallback. |
| B03 | B02 | Specify fresh guest copy-in and output manifest. Reject traversal, aliases, links, junctions, reparse points and protected Core locations. | F/N: no host shares, inherited environment, credentials, clipboard, devices or host sockets. Validate exports separately before any approved copy-out. |
| B04 | B03 | Prove offline guest isolation and enforced CPU, memory, process, disk, output and wall-time limits. | N: real guest tests demonstrate host, localhost services, DNS and metadata denial. Outbound allowlists need a separate review. Application validation alone is not isolation. |
| B05 | B04 | Supervise one disposable fixture run, including boot, heartbeat, timeout, cancellation, crash, restart and cleanup receipts. | N/H: no orphan work or automatic replay; fence uncertain completion and cleanup failures. Deletion cannot undo disclosures or external effects. |
| B06 | B05 | Evaluate manual disposable Windows Sandbox separately, then lower-trust development containers if useful. | D/N: show network, clipboard, mapping, persistence, automation and shared-kernel differences. Never silently substitute one for another. |

## J · Documents, authoring and private annotation

| ID | After | Change | Acceptance / limit |
|---|---|---|---|
| J01 | E03 | Send a synthetic long manuscript through intake, chunk boundaries, annotation, review and indexed lookup. Track stable source offsets, missing spans and retries independently. | I: malformed, interrupted and duplicate chunks cannot mark a partial document clean. The provider gets bounded chunks, never control of the document. |
| J02 | J01,R02 | Rehearse job progress, restart, cancel, explicit resume, expiry and deletion through the same local client surface. | W: preserve the 24-hour deadline from submission, not last access. No automatic resubmission after interruption. Expired source, results and derived access become unavailable. |
| J03 | J02 | Isolate novel lore from assistant memory and project references. Review proposed facts, appearances, contradictions and timeline corrections against canonical relative paths. | I/H: preserve human-authored text outside managed spans. Reanalysis is inspectable and reversible where promised. Use a fictional chapter before any approved Crown of Claws excerpt. |
| J04 | J02,R04 | Keep private worker activation parked. Resolve the C8l lifetime/identity gate for a separately managed local worker, same-owner interference, route changes, revocation and terminal cleanup. | D: require a new reviewed design and platform evidence. Earlier synthetic handoffs do not authorize private processing, launch, credentials or service changes. |
| J05 | J04 | Rehearse the reviewed transport with disposable input, bounded chunks and receipt reconciliation across both processes. | W/N: no unintended listener, retained content, secondary provider or duplicate submission. Stop on ambiguous ownership, lost worker or unknown completion. |
| J06 | J05,M15 | Seek a separately scoped private pilot with exact input, local route, retention, deletion and stop conditions. | D/H: demonstrate review, withdrawal and disposal end to end. No unattended imports or assumption that WSL evidence proves packaged behavior. |

## G · Learning with receipts

| ID | After | Change | Acceptance / limit |
|---|---|---|---|
| G01 | K07,E07,J01 | Assemble a small versioned knowledge seed library. Leave subjects open; start with a fictional project guide, rights, scope, revision and pinned passages. | F: reproducible manifest; no direct SQL inserts. Keep project references, Murr's experiences and current Core configuration distinct. |
| G02 | G01,M15 | Compare unassisted, reference-only and reference-plus-reviewed-experience answers using matched controls and novel facts. | I/L: withhold answers, isolate runs, test supersession and negative queries. Report pretraining wins separately from acquired knowledge. |
| G03 | G02,P07 | Link an attempted task to its result, independent evaluator, failure reason and later retry. | I: distinguish read, attempted, demonstrated and transferable. A self-report, repeated retrieval or pleasing reply is not skill. |
| G04 | G03,B05 | Try a tiny isolated GUI exercise; assess behavior, then transfer to a changed problem without leaking the solution. | N/H: reproduce success and failure against held-out tests. An optional authorized visual inspection may add evidence, not replace functional checks. |
| G05 | G03,T09 | Let the resident propose a study goal, save permitted progress, ask for feedback and resume on another day. | H: identify the source, what changed and what remains unproven. Cancellation, unavailable tools and model changes preserve honest status. |

## S · Story continuity and authoring

| ID | After | Change | Acceptance / limit |
|---|---|---|---|
| S01 | — | Stress the existing append-only log, transaction IDs, correction graph, active-event resolution and resource preconditions under competing writers. | F/I: one commit or explicit abort; stale, corrupt, missing or partially written inputs fail closed without reset. |
| S02 | S01 | Bind checkpoint, premise revision, branch, cursor and projection version. Resume a checkpoint or restart from a chosen premise without copying later knowledge. | I/W: replay and incremental state agree after reload, correction and abandoned branches. Retain original history. |
| S03 | S02,J03 | Import one reviewed premise, cast, constraints and milestones as adventure-local data with source IDs. | I: reject conflicting IDs and invalid references. No automatic novel extraction, edits to canon or assistant-memory writes. |
| S04 | S02,P04 | Project only witnessed or disclosed events, local relationships, resources and permitted persona traits. | I: brass key test: one witness remembers, an absent actor cannot know until told; reload and correct the discovery. No leak between worlds or into real chat. |
| S05 | S04 | Exercise one player turn: participant suggestion → optional transcript pair → **separate explicit** consequence generation → Core-validated staging → reviewed commit. | I/L: silence is valid; suggestion is not possession. Inspect provenance and abort, then commit once and restart. Verify typed effects and resource bounds. |
| S06 | S05,E01 | Score multi-turn contradiction, repetition, knowledge leaks, causal consistency, recovery and player agency under the same starting state. | F/L/H: compare with and without context. Keep imaginative quality separate from log integrity. |
| S07 | S03,S06 | Package a reviewed scenario as versioned portable data: premise, optional branching milestones, NPCs, resource catalog, assets and rights. | I: validate on import, preview conflicts, reject executable content and unsupported versions. A new game never modifies its template. |

## V · Perception, voice and creative capabilities

| ID | After | Change | Acceptance / limit |
|---|---|---|---|
| V01 | A06,T03 | Expose a local context-source contract for time, app/game, media, system events and supported integrations. Score relevance before inference. | I/H: separate opt-ins, quiet periods, deduplication and immediate revocation. Nothing observed becomes durable by default. |
| V02 | V01 | Add Screen Awareness, off by default: selected window/region, single look or bounded user interval, visible indicator and pause. Prefer metadata before OCR or native capture. | N/H: switching windows, loss of scope or lock stops capture. Preview in the apartment window grants no analysis, retention, transmission or control. |
| V03 | V02 | Bind a separately permitted local vision request to a selected frame and task. Try editor help, co-reading a PDF and following an episode. | I/H: respect cursor/time and spoilers. No claims about unseen content, raw-frame logs or implicit input control. |
| V04 | V01 | Add independent mic/STT and optional webcam presence signals with local processing and conservative arrival cues. | N/H: uncertain signal means no greeting. No identity inference, bystander recording or security claim by default. Muting or revoking takes effect immediately. |
| V05 | A02,R05 | Implement interruptible TTS and expression timing with text, silent and temporary voice fallbacks. | I/H: swap in Murr's commissioned licensed voice only with actor consent, rights and quality acceptance. Do not ship substitutes as her official voice. |
| V06 | T07 | Ask generalist versus specialist before researching image models, including Hugging Face listings. Present provenance, license, compatibility, cost and memory fit. | I: discovery never downloads, installs or executes. Review each step independently and decline unsuitable artifacts. |
| V07 | V06,R05,P07 | Generate one approved local image through a replaceable adapter. Save a preview, provenance and completion status under explicit project policy. | L/H: cancel cleanly; Murr can show an actual painting later, not claim a failed render. Publication and canon admission remain separate. |
| V08 | M13,T03 | Design optional paired-device continuity, scopes, revocation, version conflicts and disconnected behavior. | D: no LAN, remote or hosted activation under current defaults. Test stale device denial with fakes before considering real pairing. |

## W · Optional worlds, engines and cinematic production

| ID | After | Change | Acceptance / limit |
|---|---|---|---|
| W01 | S02 | Define world-local places, environment, containment, transforms, object IDs, ownership and adjacency. | F: move one object between two rooms, reject impossible containment and simultaneous ownership, rebuild identically. |
| W02 | W01,S04 | Run one NPC with goals, needs, priorities and a routine on a deterministic clock. Persist scheduled events, seed, pause and bounded catch-up. | I: same event sequence after restart; interactive and opt-in unattended runs respect budgets. No inference for routine behavior. |
| W03 | W02 | Add a second actor, ties, reputation, competing intent and scoped social memories. Resolve conflicting actions conventionally. | F: deterministic winner, visible causes, distinct recollections. An LLM may propose a plan but cannot resolve physics or grant knowledge. |
| W04 | W03,A03 | Specify engine-neutral versioned snapshots, deltas, typed action/navigation requests, animation and physics receipts. Exercise a fake adapter then Godot. | I/H: disconnect, reorder and replay; resync without duplicate effects. Engine owns frame simulation; Core validates lasting consequences. |
| W05 | W04,R05 | Activate nearby actors in detail and distant regions on scheduled events; bound offscreen work and catch-up. | F/N: compare against full-detail small world, preserve causal invariants and stop at resource thresholds before scaling. |
| W06 | S07,V07 | Build a visual novel from a validated cast, dialogue, scenes and artwork. Review generated scenarios, locations and assets before import. | H: play alternate choices without breaking required milestones. Expensive procedural levels and 3D generation wait for W05 and measured capacity. |
| W07 | W04,W06 | Derive a director timeline with action IDs, shot choices, camera and audio tracks from a frozen branch. | H: replay and record without altering the world. Any spectator feed needs independent rights, privacy and publication review. |
| W08 | S07 | FoxFire Dispatch / ATS Career: separate carrier/driver records for truck, trailer, location, jobs, cost, maintenance and reputation. | I/H: approve dispatch, manually match ATS job, report once, receive follow-up. FoxFire Freight's neon carnival voice is replaceable. |
| W09 | W08,V01 | Compare optional telemetry with manual results; separately permit dashboard vision only after V03. | I: reconcile stale/conflicting data, plausible loads, route notes, fuel reminders and occasional stories. No trucking rules in Core. |
| W10 | W09,T04 | Review a Trucky-style job adapter and in-game dispatch messages with explicit effect grants and later bounded autonomy. | D/H: no duplicate jobs or sends after lost replies; support another carrier and full manual fallback. |

## U · Supported beta, then distribution

| ID | After | Change | Acceptance / limit |
|---|---|---|---|
| U01 | A10,M11 | Test clean native install as an ordinary user with no WSL, provider, network, hypervisor or paid assets. | N/H: useful local controls, clear disabled states and recovery help. No silent services, elevation or downloads. |
| U02 | U01 | Exercise upgrades, failed migration, backup restore, export, deletion and uninstall with test profiles. | N: preserve user files by default; distinguish removable data, backups and external effects. Unsupported versions fail safely. |
| U03 | U02,R05 | Freeze the supported feature matrix, licenses, accessibility, diagnostics, privacy defaults and resource targets. | H/N: independent user completes the apartment loop. Keep failed coexistence modes disabled; no gaming claim without a measured pass. |
| U04 | U03 | Rehearse Steam package, offline startup, updates, rollback, optional content and removal on clean machines. | N/H: approve distribution separately. Workshop requires S07, moderation, provenance and revocation. No mandatory VM, specific model or developer tools. |

## X · Independent improvements after proof

| ID | After | Change | Acceptance / limit |
|---|---|---|---|
| X01 | — | Export a bounded deterministic architecture graph from imports, AST and metadata, grouped by subsystem with size and test links. | F: malformed files degrade safely. Viewer need not load source. |
| X02 | E01 | Project safe phase, request, transaction, route, retrieval count and timing events to a local bounded stream, not log scraping. | I: disabled equivalence, redaction, slow or disconnected consumers never block Core. No prompts, hidden reasoning or private bodies. |
| X03 | X01,X02 | Overlay one request, provider transitions and corrected adventure commit/abort on the graph; later add cached Git deltas, coverage and latency overlays. | H: viewer failure cannot affect state. Same read-only export works for 2D, 3D and automated consumers. |
| X04 | E07 | Compare LittleBit-style compression, recurrent depth and HybridAgent/HybridLink-style latent processing as separate experiments. | L: control base model, effective precision, backend, context and memory overhead; measure quality, latency and energy. No latent state grants authority. |
| X05 | G04,E07 | Test a proposed improvement in a disposable fork against frozen baselines and regressions. | D: independently review diff, rights and measured transfer. No production self-edit, weight promotion, deployment or permission change. |
| X06 | T02,E01 | Evaluate TensorTrade-style offline simulations with frozen data, costs, leakage checks and held-out periods. | F: no brokerage, credentials, live trading or claims about future returns. |

**Review at every integration:** can a second persona, model, tool, renderer or adventure package use the same documented contract without changing Core's decisions? If not, name the missing boundary and test it with a second implementation before extracting a framework. New authority, storage semantics and irreversible effects are never plug-in shortcuts.

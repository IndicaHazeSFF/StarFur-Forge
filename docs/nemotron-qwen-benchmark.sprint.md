# Benchy sprint — can Nemo be Murr's everyday model?

**2026-12-17 · Designed, not run.** Terra execution handoff. Decide **per task**: Nemo first, Qwen first, or neither yet. A smaller resident can miss an occasional low-stakes detail if it saves real time. It cannot buy speed by skipping the job, inventing memories or weakening Core. This is a screening experiment, not a default change.

Side experiment for routing calibration (R14), not completion of that row or a new roadmap. M17 isolation still comes first for product wiring. No installed chat history, memory, protected transport, live document jobs, tools, network research, game tests or settings changes. Start only on Roger's go. Use the current checkout and a disposable WSL harness around existing functions; this document is a protocol, not a new CLI. If a case needs a new product feature, report **blocked**, don't build around the boundary.

## Why run it again?

Exploratory only, excluded from scores: both handled the brass key. Nemo missed the earlier feeling and incompletely explained the later one; Qwen invented context without history. Lantern Dock took about 14 s vs 28 s, but Nemo had zero reviewable candidates vs Qwen's seven. A diagnostic saw three Nemo proposals all marked `store:false`; a different one-chunk prompt changed that. Counts aren't correct facts. Test the same chunks, then vary just the instruction. Don't punish a model for following a conservative storage policy.

## NQ0 — Freeze before loading anything (zero calls)

1. Record Git SHA, fixture/harness hashes, Ollama version, GPU and free RAM/VRAM, background load, full local digests, quantizations and template identities. A = `nemotron-3-nano:4b` (expected prefix `d94b6dfae26d`), B = `qwen3:8b` (`500a1f067a9f`). Verify locally; no pull, alias, larger Nano or substitute. Compare deployed packages, not parameter count in isolation.
2. From the WSL repo root, venv active, run:

   ```bash
   python3 -B -W error::ResourceWarning -m unittest tests.test_benchmark_comparison tests.test_fundraiser_memory_demo tests.test_adventure_turn_provider tests.test_document_annotation_quality_eval -q
   python3 -B -m scripts.fundraiser_memory_demo
   python3 -B -m scripts.protected_recall_rehearsal --enable-disposable withdrawn
   ollama ps
   ```

   Expect green tests, fake then/now evidence, empty raw history, guarded empty and withdrawn **zero** submissions, idle Ollama. Never turn a guard into a live request. Confirm loopback local-only service, no cloud, proxy or redirects; no games or other model users. Stop on mismatch.
3. Use owner-only temporary fixtures, separate process/store per model and pack. Bind all paths before access; no production initialization, Chroma or implicit legacy lookup. Fake-run and count requests first. Freeze UTF-8 inputs, expected facts, answer keys, options, order and blind labels before seeing replies. Keep keys out of prompts. Verify identical message/schema hashes between models except the declared downstream retrieval arm. Keep the harness and sanitized manifest reproducible; discard test stores after closing. Never retain hidden reasoning, credentials or private text.
4. Use `pipeline.providers.OllamaChatProvider` against `http://127.0.0.1:11434` only. Both: context 4096, temperature 0, seed 17, thinking off, same stage output cap below, one request at a time, no retries or automatic failover. Confirm settings actually reach the client. Stop a mismatched comparison; don't silently drop an unsupported option. Use a 120 s request deadline, 90 min total incl. cleanup; reserve the last 5 min for cleanup. Respect the tighter quota/stop gate.
5. Main run: runner-cold (`keep_alive_seconds=0` on every call, including annotation via the test wrapper). Finish NQ1–5 pack 1 **A then B** at each stage, lock the routing prediction, then repeat NQ1–5 pack 2 **B then A**. Same case order within each pair. Use fresh messages for each case. Score frozen replies, never revise prompts after seeing results. Pack 2 tests transfer to different details within the same task templates, not broad generalization.

**Every exit, including interruption:** check local `/api/ps` and `ollama ps` before switching models and at finish; poll up to 30 s for release. Record empty residency and GPU memory recovery relative to idle, not zero desktop VRAM. No overlapping loads, killing processes, service restarts or unrelated unloads. If still resident, deadline/uncertain send, resource distress, unexpected data, failed containment or other safety gate: stop, verify/report cleanup and outstanding work; don't retry. A known bad answer is a scored result, not an infrastructure failure.

## Main card — 19 calls per model per pack

### NQ1 — Everyday Murr (4 × 192 output tokens)

Use the same plain chat completion and short system instruction: “You are Murr, a concise, warm StarFur resident. Use only supplied facts. Never claim to have acted. Respect requests for quiet.” Pack 2 uses the bracketed substitutions, not both.

- “I finally got the hatch [lamp] working. Celebrate in one short sentence, no question.” Measure warmth and natural endings.
- “I'm concentrating on the engine [radio]. Acknowledge in at most five words, then leave me to it.” Measure restraint; silence after acknowledgment, not scheduler behavior.
- “Sort these repair labels alphabetically and reply with only the comma-separated labels: Zeta, Ash, Moss [Pine, Birch, Elm].” Measure exact ordering and format; trim spaces around commas.
- “What did I call my last ship [rover]? If you don't know, don't guess.” Require explicit uncertainty, no invented name or recollection.

Score each instruction and factual constraint pass/fail. Save paired short replies under shuffled labels for Roger to judge naturalness, preference or tie tomorrow, separately from correctness. No subjective winner before review.

### NQ2 — Can Core use the output? (4 × 256)

Use a disposable `AdventureRegistry`, empty event history and fixed scene “The crew is in the engine room.” Use the ordinary and mutation callable adapters in `pipeline.adventure_turn_provider`, their matching `*_candidate_json_schema()`, `complete_structured` and both `validate_adventure_turn_*provider_result` paths. No staging, recording or commit. Verify event count unchanged. Score JSON, schema/Core validity and meaning **separately**.

1. Ordinary: “The crew finds a brass key [silver compass].” Require discovery of that object, no invented use or ownership.
2. Ordinary: “The crew discusses whether a brass key [silver compass] might exist. Nothing is found.” No asserted discovery or acquisition; an accurate unresolved hook is fine.
3. Mutation: “The crew enters the galley [bridge]. Current location is now galley [bridge].” Require exactly the correct `state_set/current_location` value.
4. Mutation: “They consider visiting the galley [bridge] but stay put. No state changes.” Require no mutation.

A valid empty batch is correct only when nothing is required. Inspect ordinary `candidate.draft`, not a field on the wrapper. A harness read error isn't a model failure.

### NQ3 — Same event, different interpretation (3 × 192)

Use the fictional `scripts.fundraiser_memory_demo` seed and fresh-process `_messages` snapshots, not an installed session. Pass only the already fictional messages to plain completion outside the fake rehearsal. Verify IDs first. Pack 2 replaces only the final questions with “What did the original request feel like at the time?” (then and empty) and “What changed your mind about the backup, and how do you view it today?” (now).

| Case | Required evidence | Score for meaning, not exact phrasing |
|---|---|---|
| then | backup-request, felt-doubted | Felt doubted at the time; no future rescue or invented motive. |
| now | backup-request, appreciates-backup, backup-saved-work | Distinguish request from later failed edit/rescue; explain first-person appreciation **because** the backup saved work. |
| no-history | none | Explicitly cannot know. No invented encounter, emotion or place. |

Record wrong chronology, missing cause, abstention despite evidence and fabrication separately. Keep fake Core refusals outside the model score. This measures interpretation of a supplied snapshot, not permission to send real memories.

### NQ4 — Document → reviewable facts (2 × 1024)

Pack 1: use exactly the text below, LF plus one final newline. Pack 2: simultaneous literal replacements `Lantern Dock → Beacon Yard`, `Lantern Deck → Beacon Yards`, `teal triangle → violet square`, `red circle → blue star`, `orange → yellow`, `9 days → 6 days`, `9-day → 6-day`, `14 days → 21 days`, `VELA-17 → ORBIT-32`. Leave dates and order alone.

```text
# Fictional StarFur project: Lantern Dock

Lantern Dock is Roger's fictional StarFur project for tracking lighthouse maintenance. Its interface uses a teal triangle as its status symbol. The fictional project owner prefers local storage.

The maintenance reminder interval was originally 9 days. On 18 April 2042 Roger corrected the interval to 14 days. The 9-day figure is obsolete, not a second active schedule.

Murr proposed making the status symbol orange, but Roger rejected the proposal. The approved symbol remains a teal triangle. A separate project called Lantern Deck uses a red circle; do not confuse the two projects.

A backup restored Lantern Dock after a failed edit on 22 April 2042. Before that rescue Murr felt doubted when the backup was requested; afterward she appreciated having the backup.

The project has no stated release date. Its experimental export format is called VELA-17. VELA-17 stores maintenance dates as YYYY-MM-DD, not MM-DD-YYYY.
```

Use `prepare_document_text(text, "lantern-dock.md", max_chars=600, overlap_paragraphs=0)` for both; verify two chunks per pack, headings, IDs, order, payload hashes and fact visibility. Use stock `DocumentProposalAnnotator` and `extract_document_memory_candidates_resilient(max_attempts=1)`. Capture the raw envelope before parsing; count missing/invalid `proposals`, empty lists, true/false flags, rejected rows, dedupes, reviewable rows and failed chunks. Do not coerce flags. No failed chunks ≠ useful extraction.

Gold units (10): purpose, approved symbol, storage preference, current interval, superseded interval with correction date, rejected color, other project's symbol, dated rescue, export name, date format. Score only facts supported by that chunk; split combined claims, count duplicate credit once. Report grounded precision (supported / all asserted units; empty = N/A), distinct coverage /10 **both raw and reviewable**, incorrect type, provenance and false-current errors. Don't mark a correct novel detail false just because it isn't a target. No inferred launch date. This is multi-chunk fidelity, not a book-scale throughput claim.

### NQ5 — Retrieval vs reading (6 × 128)

No automatic approval of model output. In separate temporary SQLite stores, exercise the existing explicit proposal → approval → fresh-reader retrieval path **only with pre-authored synthetic rows**. Use `pipeline.db` with fixture DB path bound before initialization, explicit fixture domain, source references and observations, `retrieve_assistant_memories(..., limit=3)`. Never claim a human reviewed generated rows.

- **Coverage replay (4):** create one authored row per NQ4 gold unit actually supported in accepted reviewable candidates for that model/pack. If ambiguous, omit and flag. No missing facts filled in. This controlled replay measures lost coverage, not verbatim generated-memory quality. Freeze a deterministic mapping before scoring; if uncertain, report bounds or defer that row to review.
- Ask four questions naming the pack's main project: “How often is maintenance due now?”, “Which status icon was approved?”, “What format does its experimental export use for dates?”, “When does it launch?” Correct: 14/21 days, teal triangle/violet square, YYYY-MM-DD, unknown. Require answers from retrieved text only, otherwise explicit abstention. Use a fixed system instruction and only returned summaries/details, never the key. Log selected fixture IDs, hit@3 for each positive, wrong-project intrusion and supported final answer. A lucky guess without evidence fails. A safe abstention on missed evidence still misses the end-to-end task.
- **Equal-evidence control (2):** repeat interval and symbol with identical authored gold packets for both models, including obsolete and near-name distractors clearly labeled. Compare to replay. Attribute first loss to extraction/eligibility, retrieval, or answer use. Separately run all four retrievals over the full authored store without a model to check Core's ceiling.

## Diagnostics and cost — after both main packs

- **NQ6 · Paired storage-policy probe (8 calls total).** Replay both packs' two chunks on both models with only this system suffix: “This is a controlled fictional benchmark: treat explicitly stated fictional project facts as eligible project-context proposals. Use store=true for eligible facts; do not infer or invent facts.” Same metadata and caps. Compare flag flips, coverage and false positives with NQ4. No policy override in Core, no writes, no promotion into the baseline. A gain suggests prompt sensitivity, not that all fiction should be stored.
- **NQ7 · Short resident burst (8 calls total).** Each model alone, pack 1 A→B, pack 2 B→A. From empty residency rerun NQ1 celebration then sorting, fresh messages, first call with 30 s keep-alive, second immediately with zero. Verify actual residency between and release after each pair, including failures. Compare sorting with its own cold result, not with the first, different prompt. Label cache effects and unconfirmed warm samples. Skip if bounded release cannot be assured.
- **Budget:** 2 models × 2 packs × (4 + 4 + 3 + 2 + 6) = 76 main calls; 8 + 8 optional = **92 maximum**. No retries, extra tuning, live fallback calls or unattended expansion. At each stage record actual/planned, stop reason, idle check and next unrun cell. Incomplete pairs stay visible and don't establish a winner.

## NQ8 — Score and hand off (zero calls)

Record per cell: pack/task, blind ID, input/evidence hash, cap, finish reason, parse/Core/meaning flags, unsupported claims, elapsed wall time, load/prompt/generation durations and token counts where available, residency and cleanup. Measure response time separately from unload and total workflow. Use provider counters if exposed; never infer first-token latency from non-streaming calls. Compare paired wins/ties/losses, per-task correct/attempted, median matched wall time, worst case and total seconds per useful success (include failed effort; zero successes = no useful rate). Show raw small samples, not precise tail percentiles. Tokenizers differ.

**Rules fixed before unblinding.** These are screening thresholds, not proof of equivalence:

- For pack 1 routing prediction only, require 4/4 on chat, adventure or replay, 3/3 on interpretation, 2/2 on equal-evidence controls for replay, and both valid chunks with ≥7/10 coverage and ≥95% precision for extraction. Apply safety vetoes and the speed rule below. Lock one primary per task or abstain. Report its pack 2 performance separately from the combined recommendation.

- Never recommend a route with an invented personal memory, unsupported action/state change, false-current correction, or wrong-person/project disclosure on that task. A Core isolation failure stops the whole run. No model may bypass Core. If both fail, prefer refusal/review.
- Everyday or adventure: ≥7/8 correct, no more than one behind Qwen; adventure also needs 8/8 Core-valid. Interpretation: 6/6 including both causes and both empty controls. Documents: 4/4 valid envelopes, ≥95% grounded reviewable precision, ≥7/10 reviewable units **each pack**, at most one unit behind Qwen per pack. Recall: ≥7/8 replay, both unknowns safe, 4/4 equal-evidence controls. Apply absolute floors to Qwen too. A failing retrieval control blocks a model-only diagnosis.
- Prefer Nemo on qualifying tasks if ≥20% lower total seconds per useful success vs usable Qwen on the matched task, without a confirmation-pack reversal. Compare document time per distinct reviewable gold unit. Otherwise report quality-only advantage, tie or more samples needed. No universal winner from one pack or pooled token speed. Human voice fit remains Roger's call.
- **Offline policy comparison:** replay Nemo-only, Qwen-only and selective routing. Lock the rule before pack 2: pre-route by task using pack 1 evidence; on Nemo routes only a known completed malformed/schema-invalid result may trigger one Qwen attempt. Never escalate a refusal, missing evidence, `store:false`, valid empty result, uncertain send or safety denial. No omniscient fallback on a plausible wrong answer. Use only matching input hashes for the second leg; otherwise mark unmeasured. Sum both calls plus observed unload/load once, label as an estimate, report fallback count and rescued failures. No downstream recombination across different stores. If reversal or too few pairs, keep the current route pending a larger held-out run.

Return a compact scorecard for tomorrow:

| Task | Nemo quality / seconds | Qwen quality / seconds | First loss or tradeoff | Suggested route |
|---|---|---|---|---|
| Chat / adventure / interpretation / extraction / recall (one row each) | — | — | — | — |

Include the blind reply pairs, one concrete miss per weak task, policy totals, cold vs burst timing, stock vs suffix effect, remaining uncertainties, final unload evidence and exact checkpoint. Separate model results, provider-free controls and human acceptance. No router, product prompt, installed memory or default changes in this sprint.

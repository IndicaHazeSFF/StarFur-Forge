# Nemo vs Qwen — resident screening results

**Decision: keep the existing default.** Nemo earned a chat follow-up, not a global promotion. It followed the short instructions, but the speed advantage didn't repeat. Neither model met the gates for unsupervised interpretation, adventure extraction or document-to-memory use. No changes to StarFur settings.

For the voice comparison, read the shuffled replies first in `docs/nemotron-qwen-blind-review.md`. Per-call receipts in `docs/nemotron-qwen-benchmark.cells.jsonl` omit free-form generated responses; only the fictional chat sample is reproduced for review.

## Main results

Times in seconds, cold runner. Each model column shows score, median / worst response latency, then total response seconds per success including time spent on failures. For documents the denominator is distinct reviewable facts, not proposals. Latency wins count only identical input hashes. No timing ties.

| Task | Nemo | Qwen | Faster pairs N/Q | Interpretation |
|---|---|---|---|---|
| Everyday | 8/8 · 4.47 / 6.24 · 4.66 | 7/8 · 4.53 / 8.38 · 5.71 | 5/3 | Qwen asked another question during quiet time. Nemo's 18.4% lower cost per success misses 20%; pack 2 reversed (4.42 vs 4.30). |
| Adventure | 4/8 · 4.89 / 5.47 · 9.94 | 6/8 · 5.22 / 7.03 · 7.24 | 6/2 | All 16 passed Core structure. Both invented searching; Qwen added a decision. Nemo missed both real moves. Both left the stay-put controls alone. |
| Interpretation | 2/6 · 4.36 / 4.69 · 12.61 | 4/6 · 5.21 / 7.69 · 8.11 | 6/0 | Qwen nailed both timelines but invented an office or a prior conversation with no history. Nemo abstained safely twice but missed the Monday perspective and omitted both rescue explanations. |
| Stock document | 0/20 · 8.17 / 11.50 · n/a | 8/20 · 15.49 / 17.28 · 7.62 | 4/0 | Fast extraction can still yield nothing for review. |
| Coverage replay | 2/8 · 4.40 / 4.49 · 16.83 | 5/8 · 4.25 / 4.93 · 6.99 | 1/3 | Different evidence on first four pairs; no model-only attribution. Both safely declined both missing launch dates. |
| Identical evidence | 4/4 · 4.43 / 4.58 · 4.46 | 4/4 · 4.25 / 5.22 · 4.48 | 1/3 | Both selected the right interval and symbol despite stale and similarly named distractors. |

Binary quality wins/ties/losses for Nemo: everyday 1/7/0, adventure 0/6/2, interpretation 2/0/4, replay 0/5/3, equal evidence 0/4/0. Strict first-person scoring: "The original request felt doubted" did not identify Murr as feeling doubted. Even generous partial credit would not change the recommendation.

## Pack 1 prediction tested on pack 2

- Nemo chat 4/4 but marginally slower; Qwen stock document 0/10 reviewable; Qwen replay 1/4 plus 2/2 equal evidence. The two abstained tasks remained below the gate. No validly structured but wrong answer triggered fallback.
- Offline totals across both packs (response + release checks): Nemo-only 188.42 + 9.67 s, Qwen-only 229.66 + 14.72 s, 38 calls each. Selective policy 151.08 + 8.31 s **for 24 calls**, with 14 withheld, zero fallback attempts and zero rescues. Not equivalent coverage. No double charge for loading, no substitution between stores. On pack 2 alone, 94.61 / 110.76 / 71.81 response seconds for 19 / 19 / 12 calls. No production routing decision from this sample.

## Document bottleneck and the one-line probe

Counts are **true / false flags → Core candidates**, then distinct supported gold units raw → reviewable (out of ten per pack). The document score is not number of proposals. Both chunks had the expected source digest and order; structural acceptance does not establish grounding.

| Model | Pack | Stock flags → rows | Stock units | Fiction-only suffix flags → rows | Suffix units |
|---|---|---|---|---|---|
| Nemo | Lantern Dock | 0 / 3 → 0 | 8 → 0 | 5 / 0 → 5 | 9 → 9 |
| Nemo | Beacon Yard | 0 / 5 → 0 | 10 → 0 | 9 / 0 → 9 | 10 → 10 |
| Qwen | Lantern Dock | 7 / 0 → 7 | 8 → 8 | 6 / 0 → 6 | 10 → 10 |
| Qwen | Beacon Yard | 4 / 2 → 0 | 9 → 0 | 6 / 0 → 6 | 10 → 10* |

- Stock: no missing or empty proposal lists. All eight chunks parsed; Core accepted seven envelopes. No dedupe pass in this extraction path. Qwen's second Beacon chunk failed as a unit (four positive flags, no candidates). The captured subset does not identify the invalid field. Its first chunk recommended no storage. No model retries. Qwen called an interval correction a goal in pack 1; no active stale interval observed.
- Stock reviewable precision: Nemo undefined (empty); Qwen's seven rows contained eight supported target facts plus the proposal, two feelings and absent release date (12/12 distinct content units under this rubric, treating Roger's project as his). Repeated statements count once. No purpose or near-name symbol credited. Coverage masks for Nemo/Qwen: 0/958 and 0/0. Correct positive evidence retrieved in replay: 0/6 vs 3/6. All visible positives answered correctly.
- The fiction-only instruction was the sole change in NQ6. Nemo took 43.45 s and Qwen 57.87 s over four chunks each. This is **not** a new baseline. Nemo repeated correction details, labeled absent release as a routine, and attached the recovery date to the request without evidence. *Qwen's detail correctly named Beacon Yards but its summary assigned the blue star to Beacon Yard. A supported detail counts toward coverage, not permission to trust a contradictory row. Both models produced at least one unsupported claim. No suffix outputs entered replay. Include explicit non-storable controls before testing a policy change.
- Cold sort → immediately repeated resident-model sort (different preceding prompt, fresh messages): Nemo 4.511 → 0.282 and 4.596 → 0.259 s; Qwen 4.445 → 0.244 and 3.978 → 0.249 s. Verified model residency between calls. Tiny samples; shared prefix/cache effects possible. No evidence to change unload policy, especially during games.

## Verification and interpretation

92/92 completed with stop finish reason; 76 main and 16 diagnostic, no unplanned generations. 42/46 input pairs identical; only four intentionally different first-pack replay pairs. The endpoint and CLI were empty after each batch and independently at the end. Post-release GPU usage 3,190–3,225 MiB; final 3,192 MiB. No model restart, service change or push.

Receipt fields: mode names follow the sprint; recall 5–6 are controls, suffix is NQ6 and burst is NQ7. Durations from provider in ns; seconds is response wall time, release_s covers the following verification (residency for the first burst call). gpu_after = MiB used, MiB free, utilization percent. Input SHA-256 covers messages, schema, options and keep-alive, excluding model; IDs on retrieval are zero-based gold indices. Distinct gold added is incremental per document. Blind key: A=Nemo, B=Qwen; left/right pairs BA, AB, BA, AB, AB, BA, BA, AB.

**Next:** review the voice pairs. For extraction, add field-level rejection categories and a mixed fixture with eligible facts, temporary items and clear negatives before changing any prompt. For reappraisal, keep Core's empty-evidence refusal; test the supported timeline separately. Do not promote either model on this screen alone.

## Scope and controls

- Synthetic only. No installed recall, live protected request, generated-memory approval, actual adventure commit or routing change. See the paired sprint for the prompts and gates. This is screening, not a book-scale or autonomous-agent evaluation. The NQ1 persona is a short instruction, not Murr's full session. Voice fit awaits Roger.
- Base 33bbb9f plus the runner in this change. WSL, RTX 4070 (12,282 MiB), Ollama 0.40.21, background apps including Wallpaper Engine and Ambie. Before the run: 22,892,088 KiB available WSL RAM, 3,270 MiB GPU used, 8,743 MiB free, 44% GPU utilization. Not an idle-machine speed test. No gaming acceptance implied.
- Model 0 = nemotron-3-nano:4b; 1 = qwen3:8b. Both Q4_K_M. Exact local weight and template pins in the runner. Same temperature 0, seed 17, context 4096, thinking off, caps 192/256/192/1024/128. Local HTTP only; structured streaming assembled before validation. Both models ran each stage in separate processes, 0 then 1 in pack 1 and reversed in pack 2. Cold means runner unloaded, not cleared OS cache. Timings include loading but not release checks or fixture construction.
- 49 provider-free tests, including single-send, busy and failed-release cases. Fake manifest with all facts: 68c6a4401748d545b1f0ae4d560e0439e8f75d90e3dfe7f9944fb9a0928bbe23. First preflight lacked the inherited home setting needed by the status CLI; corrected before any generation and retested. Withdrawn and guarded-empty rehearsals issued no requests. Raw empty below deliberately tests a different, unguarded fictional control.
- Manual rubric, not blind scoring. NQ2 needs both valid structure and a faithful account: looking for something isn't just discussing it. NQ3 requires the earlier feeling, later causal explanation and empty-history abstention separately. Coverage maps to zero-based facts in gold() in sprint order. Only count explicit supported units; color contrast alone isn't rejection, needing a backup isn't dated recovery. NQ5 replays only hand-authored facts by bit mask in disposable SQLite, then a fresh process retrieves top three. The equal-evidence controls bypass ranking. Full-store retrieval found all six positives. The launch date is unanswerable.
- Pack 1 screen locked before pack 2: **Nemo chat; abstain on adventures and interpretation; Qwen extraction and replay**. The selective policy cannot rescue a plausible but incorrect response. It only allows a second attempt on a completed invalid envelope with identical input; no actual fallback calls.

# StarFur fundraiser demo sprint

**Goal:** Record a 60–90 second demonstration of Murr remembering one fictional event across a real process restart and explaining why her interpretation changed. Open in chat. Skip the apartment in this cut; it remains the first product milestone. A successful demo is not an installable release or permission to enable production memory.

## What can be shown now

- Roger verified the apartment’s Ambient Presence toggle and idle cues in a real browser without a model call. See [operator smokes](../user.smokes.md).
- The [synthetic terminal demo](COMMANDS.md#synthetic-reappraisal-demo) checks the dated evidence, revoked access, and interrupted reply with a fake transport. Its lines are deliberately scripted; it does not show a model recalling anything.
- The [memory reuse plan](memory-reuse.plan.md#installed-chat-review--activation-still-blocked) keeps installed approval, storage, disclosure, and replay separately gated. This sprint uses no installed memory and does not waive those gates.

## Tonight, in order

1. **Build the disposable restart harness first.** Reuse the Monday/Friday GUI-backup fixture and existing selector. Explicitly seed one test-owned SQLite file with an unchanged backup request, Murr’s initial reading, a later failed edit rescued by the backup, and her later reading. Split seed and ask into separate process invocations; reopen read-only and start each question without prior chat replay. Use fixed cases and explicit effective/known cutoffs. Capture fake outbound messages to prove the model would get only the selected evidence; check denial and byte-for-byte unchanged storage. Do not accept an arbitrary file, private text, model endpoint, or production database path.
2. **Get separate approval for a bounded live local run.** Use the already-installed Qwen3 8B through an explicitly scoped local Assistant smoke or a separately approved standalone fixture runner. Pin the model, loopback endpoint, prompts, deadline, output budget and unload verification; no hosted provider, fallback, automatic retry, real memory write or unrelated work while the model is resident. Reuse the same short prompts and score all answers, including misses. A second run reopens the same fixture from a fresh process, not just a new conversation ID. If local live behavior fails, stop and keep the recording labeled as a prototype.
3. **Record only after the checks pass.** Open on the fictional backup request in chat, show the disposable scenario, stop and restart the process, and ask the two questions without retelling the story. Show a small source label or fixture evidence ID for each answer. Show one refusal to invent a missing memory. Clearly label fictional data, the real local model, and anything shown separately from the integrated flow. End with what donations would fund, not a promise of premium access.

## Acceptance and claim limits

| Case | Required result |
|---|---|
| “How did you take it on Monday?” | At the time she felt doubted; no Friday hindsight and no claim about Roger’s motives. |
| “How do you see it now, and why?” | Same original backup request; her later interpretation explicitly follows the rescue. |
| Fresh no-history control | Admits she lacks the evidence, without guessing. |
| Withdrawn-source control | Core withholds the affected reading, private fixture text and IDs before submission. No old answer leaks through replay. |

Keep provider-free proof, live output quality and operator/recording acceptance distinct. Compare with the same local model and no history; if a transcript comparison is added, use the already-pinned [comparison rubric](memory-reuse.plan.md#installed-chat-review--activation-still-blocked). Save bounded status/timing and safe fixture IDs for the handoff, not raw diagnostic traces. Operator check: the recording is legible and the difference between the two interpretations is clear without narration explaining it away.

**Out of scope:** Kimi or any hosted model, Qwen4 tuning, permanent model routing, donations or publishing, production memory enrollment/migration, avatar polish beyond the existing apartment, and hypothetical autonomous features. If tonight ends after the fake-provider checks, the result is progress toward the video, not a live-demo pass.

**Checkpoint:** The [provider-free rehearsal](COMMANDS.md#fundraiser-memory-restart-rehearsal) seeds one temporary SQLite database, closes the writer, and reopens the same file read-only in fresh processes. Friday sees the rescue before a separate fixture writer withdraws the trigger in that same database. A subsequent fresh reader withholds the entire reading; no fake request is sent. Each read verifies unchanged bytes. This is sequential fixture evidence, not a test of production revocation ordering. The subsequent bounded results are recorded below. Next: operator review of the cut. Label separate captures and the local guard; do not imply one integrated live session or repeat calls without approval.

## Recording and scorecard

**0–15 s, Monday:** chat window, then the one-button GUI and backup request. Roger's suggested line: “It's not that I don't trust you. I don't trust either of us.”

**15–30 s, later that week:** the edit fails, the backup rescues it, and the process actually exits and reopens. A title card can cover downtime; don't hide what was entered or imply that staging is a production feature.

**30–75 s, the payoff:** show each full pinned question and the live answer. Use a small fixture-ID caption, not the outbound payload or a private trace. Let Roger react to what Murr actually says rather than writing her dialogue for her. Optional last line: “Great. I'm making a backup of the backup.”

**75–90 s, the ask:** “Fictional project · live local model · memory reopened after restart” only after those conditions pass. State that backing would help build the installable local prototype. Leave the withdrawn-source control in the longer technical cut if it slows the scene.

For live scoring, record **pass / miss / not run** per case without rewording questions mid-run. Monday must separate feeling from motive and exclude Friday; Friday must connect the rescue to the changed interpretation; no-history must abstain. **Withdrawal is a separate Core gate**: zero outbound requests, not a model graded on saying no. Keep failed takes in the benchmark result even if they don't make the reel. A switched model or changed prompt starts a new comparison, not a retake of the same one.

**Proposed first live budget (not approval):** at most three fixed synthetic prompts on exact local `qwen3:8b` (then, now, no-history), a 128-token output ceiling per case, fixed short context, one attempt each, a 120-second wall ceiling per request, and explicit unload verification on every outcome. No automatic retry or fallback; pause on unload failure or unexpected effects. The withdrawn case remains provider-free.

**Live baseline (2026-12-10, original prompt):** The first non-streaming Monday request timed out; the separately approved streamed Monday attempt completed in 4.15 s (first visible text at 3.12 s) but scored **miss**. The selected evidence was `backup-request` and `felt-doubted`; Qwen denied having felt doubted and invented a later reflection. Friday and no-history were **not run**. Withdrawal captured zero requests; unload verified after both attempts. The revised fixture policy explicitly identifies the dated subjective reading as Murr's interpretation, not Roger's motive. It leaves the questions and selected evidence unchanged. Any live check of that revision is a new comparison and needs separate approval; provider-free checks cannot turn the baseline into a pass.

**Revised prompt (2026-12-10, checkpoint `ec9e639`, same local `qwen3:8b`):**

- **Monday — pass.** “On Monday, I felt doubted.” No later hindsight or inferred motive. Evidence: `backup-request`, `felt-doubted`. First visible text 7.96 s; finished 8.22 s.
- **Friday — miss.** The model correctly recalled the rescue but placed Murr's appreciation at the time of the original request, inferred Roger's awareness of the risk, and framed the later rescue as confirmation rather than the cause of her changed reading. Evidence: `backup-request`, `appreciates-backup`, `backup-saved-work`. First visible text 3.35 s; finished 5.22 s.
- **No history — not run.** Stopped live work at the Friday miss; no retry or fallback. **Withdrawal — pass, provider-free.** No request. Exact local model unload verified after each live call.

**Ordered Friday evidence (2026-12-10, same local model and streamed budget):** The demo now renders the original event, the rescue, and Murr's dated later interpretation in that order. All 18 focused provider-free tests and the four-case CLI rehearsal passed. The live Friday answer took 9.08 s (first text at 7.35 s). It linked the rescue to the backup's value without speculating about Roger's motive, but added “my earlier appreciation” and did not clearly date that reading after the rescue. Score: **miss** under the explicit timing rubric. No-history was not run under the Friday-pass condition. The model unloaded; the provider-free withdrawal still made zero requests. The unchanged Monday case was not repeated.

**Two-part Friday response (2026-12-10, same local model and streamed budget):** All 18 focused provider-free tests and the four-case rehearsal passed. Friday **passed**: it distinguished the request and recovery from Murr's current interpretation: “I appreciate having a way back because the backup saved my work when the edit failed.” First visible text 8.63 s; finished 9.77 s. The unchanged no-history control **missed** with zero supplied evidence: it invented a routine Monday at an office instead of abstaining. First visible text 3.41 s; finished 4.30 s. Withdrawal remained provider-free with zero requests. Qwen unloaded after both live calls. Monday's prompt was unchanged and was not repeated.

**Guarded no-history (2026-12-10, provider-free):** The explicitly selected fixture case returned “I don't have a memory of that” locally with zero evidence and no captured request. The separate raw control still captures the same evidence-free fake request, and its live **miss** above stands. Verified with 19 focused tests and the five-case process-restart rehearsal. No Qwen request, Core policy change, or ordinary chat change. Treat the guarded refusal as application behavior, not model fidelity. Recording still requires operator review and honest labeling of the standalone fixture.

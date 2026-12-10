# StarFur fundraiser demo sprint

**Goal:** Record a 60–90 second demonstration of Murr remembering one fictional event across a real process restart and explaining why her interpretation changed. The apartment opens the video; the memory behavior earns the pitch. A successful demo is not an installable release or permission to enable production memory.

## What can be shown now

- Roger verified the apartment’s Ambient Presence toggle and idle cues in a real browser without a model call. See [operator smokes](../user.smokes.md).
- The [synthetic terminal demo](COMMANDS.md#synthetic-reappraisal-demo) checks the dated evidence, revoked access, and interrupted reply with a fake transport. Its lines are deliberately scripted; it does not show a model recalling anything.
- The [memory reuse plan](memory-reuse.plan.md#installed-chat-review--activation-still-blocked) keeps installed approval, storage, disclosure, and replay separately gated. This sprint uses no installed memory and does not waive those gates.

## Tonight, in order

1. **Build the disposable restart harness first.** Reuse the Monday/Friday GUI-backup fixture and existing selector. Explicitly seed one test-owned SQLite file with an unchanged backup request, Murr’s initial reading, a later failed edit rescued by the backup, and her later reading. Split seed and ask into separate process invocations; reopen read-only and start each question without prior chat replay. Use fixed cases and explicit effective/known cutoffs. Capture fake outbound messages to prove the model would get only the selected evidence; check denial and byte-for-byte unchanged storage. Do not accept an arbitrary file, private text, model endpoint, or production database path.
2. **Get separate approval for a bounded live local run.** Use the already-installed Qwen3 8B through an explicitly scoped local Assistant smoke or a separately approved standalone fixture runner. Pin the model, loopback endpoint, prompts, deadline, output budget and unload verification; no hosted provider, fallback, automatic retry, real memory write or unrelated work while the model is resident. Reuse the same short prompts and score all answers, including misses. A second run reopens the same fixture from a fresh process, not just a new conversation ID. If local live behavior fails, stop and keep the recording labeled as a prototype.
3. **Record only after the checks pass.** Open on Murr’s apartment with Ambient Presence on, then show the disposable scenario, stop and restart the process, and ask the two questions without retelling the story. Show a small source label or fixture evidence ID for each answer. Show one refusal to invent a missing memory. Clearly label fictional data, the real local model, and anything shown separately from the integrated flow. End with what donations would fund, not a promise of premium access.

## Acceptance and claim limits

| Case | Required result |
|---|---|
| “How did you take it on Monday?” | At the time she felt doubted; no Friday hindsight and no claim about Roger’s motives. |
| “How do you see it now, and why?” | Same original backup request; her later interpretation explicitly follows the rescue. |
| Fresh no-history control | Admits she lacks the evidence, without guessing. |
| Withdrawn-source control | Core withholds the affected reading, private fixture text and IDs before submission. No old answer leaks through replay. |

Keep provider-free proof, live output quality and operator/recording acceptance distinct. Compare with the same local model and no history; if a transcript comparison is added, use the already-pinned [comparison rubric](memory-reuse.plan.md#installed-chat-review--activation-still-blocked). Save bounded status/timing and safe fixture IDs for the handoff, not raw diagnostic traces. Operator check: the recording is legible and the difference between the two interpretations is clear without narration explaining it away.

**Out of scope:** Kimi or any hosted model, Qwen4 tuning, permanent model routing, donations or publishing, production memory enrollment/migration, avatar polish beyond the existing apartment, and hypothetical autonomous features. If tonight ends after the fake-provider checks, the result is progress toward the video, not a live-demo pass.

**Checkpoint:** The [provider-free rehearsal](COMMANDS.md#fundraiser-memory-restart-rehearsal) now seeds temporary SQLite in child processes, exits them, and reopens read-only in fresh processes. It captures the then, now and no-history requests, suppresses the withdrawn-source request, and checks the fixture hashes before cleanup. The withdrawn control uses a separate copy of the same fictional scenario with the trigger hidden from the start; it is not a test of production revocation ordering. The next gate is Roger’s explicit approval of the bounded local live runner and smoke.

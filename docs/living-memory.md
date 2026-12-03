# How Murr remembers

**Four questions:** What happened? What else means the same thing? What does it connect to? When was it true?

**Three weights:** Easy to recall is not the same as well supported, and neither means personally important.

**Three timescales:** Mood is about this moment; relationship is about this person; temperament is about Murr across situations.

“4D memory” is StarFur’s shorthand for four ways to find and interpret an experience. It doesn't mean four databases, four numbers in an embedding, or a claim about consciousness. This guide describes the **intended system** first; the status table below says what actually runs.

## One memory, four ways in

Suppose Roger helps Murr build her first Python GUI. She predicts that creating a button will make the window appear. It doesn't. They add the event loop, run the example, and see the window. What should she remember?

| Dimension | In that example |
|---|---|
| **Experience and source** | “Roger showed me” is different from “I predicted” and “we ran it and saw the window.” Keep the source and outcome. A guide describing the same exercise is a reference, not another experience Murr lived. |
| **Meaning** | “That little desktop app we made” should find the lesson even if the record says “Python GUI.” Embeddings help find candidates by meaning; a close match doesn't prove anything. Exact names and error messages still benefit from word matching. |
| **Association** | The button links to the lesson, the failed attempt, and the successful test. A link can mean *related to*, *supports*, or *conflicts with*. Bringing up the failed prediction helps explain the lesson; it doesn't support that prediction. |
| **Time** | Keep when the attempt happened, when Murr learned the result, and which belief it corrected. “What did you expect before we ran it?” and “What do you know now?” deserve different answers. |

### Why one score isn't enough

- **Recall strength:** how readily this memory comes to mind for this cue. It can fade with disuse and rise with a good cue or meaningful use. Fading lowers priority; it does not delete the record. Explicit forget, retention, and access rules still win.
- **Evidence confidence:** how well the claim is supported, always below certainty in the target design. A genuinely independent observation can raise it; contradiction can lower or supersede it. Recalling, paraphrasing, or citing the same observation ten times is still one piece of evidence.
- **Personal importance:** how much the experience matters to this persona. Murr's first GUI with Roger can remain a landmark long after creating a button becomes routine. That doesn't make the first attempt's technical conclusion correct.

## From experience to an answer

1. **Keep the right owner.** Core distinguishes user-approved personal memory, Murr's own experiences, project references, and fictional adventures. Reading a chapter or acting out a betrayal is not permission to write a real-world memory. A model can propose a connection; Core decides whether policy and evidence allow recording it.
2. **Build context for this question.** In the target system Core first restricts eligible memories by owner, visibility, status and the relevant time. It then uses words, semantic similarity and bounded association links to select a small set. Context is the selection for *this turn*, not another permanent copy. SQLite records and provenance, not embeddings or generated prose, are authoritative.
3. **Use evidence at the right strength.** Murr should distinguish “you told me,” “I tested it,” “I used to think,” and “I don't know.” A missing or ambiguous match is a reason to abstain. Reading an answer back is not an additional observation.
4. **Learn by testing.** Remembering a guide establishes exposure. Trying the example establishes an attempt. A verified outcome supports a lesson; succeeding on a different example supports transfer of skill. Record failures too. Interest can motivate Murr to *propose* another exercise; it never grants tool access, compute, or permission to change production.

## Why Murr can sound different without becoming less helpful

| State | What should change it | What it may change |
|---|---|---|
| **Mood** | A recent interaction or activity; small changes settle back toward baseline. | Energy, attention, or briefly drier wording. |
| **Relationship** | Distinct experiences with a particular person, including positive interactions and repair. | Familiarity and tone with **that person**, not with everybody. |
| **Temperament** | Authored persona traits form the baseline; any permitted lasting drift should be slow and bounded. | Murr's usual warmth, directness, humor, curiosity, initiative, patience, and verbosity. |

One sharp remark might earn a short “That was harsh. The fix is on line 42.” Tomorrow's recollection is **not a second insult**. An apology can count as new experience. None of these stats should reduce the quality of legitimate help, change factual standards, grant permissions, or pressure the user to stay.

## What works today (2026-12-02)

The [persona loader](../pipeline/persona.py) reads authored identity from Markdown but currently initializes all seven numeric traits to 0.5. Energy and attention start at 0.5, mood valence at 0 (neutral), and activity at idle. `persona inspect` is a read, not a stat editor. The [current reply formula](../pipeline/behavior.py) includes `warmth = clamp(base_warmth + 0.12 × valence, 0, 1)`: a baseline of 0.60 at valence −0.50 gives warmth 0.54. This controls a **style cue**, not the words the model must say; it does not yet incorporate per-person trust.

| In the code | Where the intended behavior stops |
|---|---|
| [SQLite memory, proposal evidence and one-hop associations](../pipeline/db.py) persist. Production recall ranks lexical matches and follows explicit weighted links. | Ranking starts from the 1,000 most recently updated active records in a domain. In a disposable fixture, an older active record missed even on its exact words. No general as-of history or recall-driven reinforcement of approved records. |
| [Semantic and hybrid retrievers](../pipeline/retrieval.py) exist for injected tests and benchmarks; lore has a separate embedding path. The production SQLite retriever now applies restrictive persona policies before candidate limits, ranking and association expansion. | Normal assistant recall isn't semantic. In the audit fixture “violet bicycle” matched; “purple two-wheeler” did not. Injected retrieval adapters still receive the existing final visibility check; they do not establish the production pre-ranking guarantee. |
| Approved records have importance and confidence. Replaying the same proposal evidence with a source reference no longer raises confidence or the observation count, even without observation text. | These aren't the three independent weights above. Explicit `remember` still sets confidence to 1.0; no historical counts were repaired. |
| [Persona traits and mood](../pipeline/persona_state.py) reach chat as [style guidance](../pipeline/context.py). There are rules for [mood transitions](../pipeline/momentary_state.py), [per-person relationships](../pipeline/relationship.py), and [development](../pipeline/persona_development.py), including interest decay and verified skill reinforcement. | The mutable [persona runtime](../pipeline/persona_runtime.py) is restart-ephemeral. Ordinary chat does not build a lasting per-person relationship or autobiography from these parts. A research claim, cited seed, or proposed action is not verified learning. |

## How we'll know the pieces work together

The [synthetic history fixture](../tests/fixtures/living_memory_history_v1.json) pins five temporal questions independently of production recall. **Effective time** asks when a fact applied; **learning time** asks what evidence was available to Murr. A correction about January 3 changes today's reconstruction of January 3, not what Murr believed on that day. A later move is a change in the world, not a correction. The fixture checks expected evidence IDs with a test-only oracle; real storage, retrieval, and restart behavior aren't tested by it yet.

The [pure temporal selector](../pipeline/memory_timeline.py) now passes the pinned cases. It takes one already-authorized, bounded timeline and two explicit inclusive cutoffs. It returns an evidence record or no match; ambiguous, incomplete, or oversized histories are rejected. It does not decide access, persist anything, or answer live chat.

The [disposable restart test](../tests/test_memory_timeline_restart.py) stages a synthetic timeline in temporary SQLite, then queries from fresh read-only connections. Its proposed first access rule is **authorize the whole scoped timeline under current policy before applying either historical cutoff**. A date selector never restores access or bypasses explicit forgetting. Revocation hides the timeline until access is restored; forgetting stays in effect even with visibility on and must not expose old evidence IDs or resurrect a superseded value. A correction chain with gaps must not be treated as a complete answer. Whole-timeline gating is deliberately conservative; finer per-record policy and production retention remain separate design work.

Before expanding the knowledge library, use a frozen fictional experience the model couldn't already know. First prove duplicate evidence cannot inflate confidence and hidden records cannot influence visible selection. Then teach the experience, restart, retrieve it by paraphrase and by an associated cue, and advance a fake clock until its everyday priority fades. A precise cue must still recover it, with its original source and learning date. Correct the fact and check both “then” and “now”; an explicitly forgotten item must not return through an index or neighbor.

Finally, replay one rude interaction without counting it twice; supply a distinct repair signal. Check for proportionate changes in tone with that person, equal-quality help, and no change for another person. Use the existing seed exercises to test application on a *new* problem, not recall of a supplied answer. These are **acceptance criteria**, not completed features or authorization to ingest private data.

## One database, different residents (design, not implemented)

### Core-owned timeline store boundary (design)

- **Isolation and ownership.** Treat one stable fact key within a Core-resolved namespace as one timeline. Resolve the principal and use the current access policy in Core; a persona ID, source reference, model suggestion, or remembered claim is never permission. Reuse the same SQLite database eventually, but implement and exercise the new tables first only through an injected disposable connection. No startup schema changes or legacy backfill in the first adapter.
- **Two clocks, immutable evidence.** Store a scope-bound evidence ID, effective timestamp, Core-assigned learning timestamp, correction predecessor, and approved evidence reference. Normalize to UTC; never substitute an event date for the time Core accepted evidence. An actual change adds a new effective point; a correction appends at the predecessor's effective point. Prior records stay immutable. Do not guess missing times on old rows.
- **One atomic write.** Under a single transaction, recheck current write authority and timeline status, validate the proposed successor against the complete chain, and commit both the evidence record and its scope-bound replay receipt or neither. Exact retry of an accepted operation returns the same receipt only while currently authorized; reusing its identity for different content fails. Concurrent corrections must not fork the same predecessor. Invalid predecessor, stale policy, forgotten timeline, or capacity failure must leave records and receipts unchanged.
- **Current policy governs historical reads.** Authorize the whole scoped timeline and materialize its inputs from the same read snapshot. Return the same public no-result for absent, inaccessible, and forgotten histories. Never filter out a private predecessor and silently guess from the rest. Forget wins over either historical cutoff, replay and any future index. Revocation or forgetting also invalidates retained selections before a later request. This is not immediate erasure from backups or recall of already-disclosed replies; those retention and delivery rules are separate.
- **First adapter gate.** Verify rollback, exact replay versus conflicting retry, competing corrections on separate test-owned connections, cross-scope IDs, reopening, and denial after revoke/forget. Use the pinned evidence IDs before adding any CLI, chat, memory migration, embedding, or live-provider route. A pass is evidence for the isolated adapter, not for installed data or live authorization.

Use the existing SQLite file for lasting persona state, not a new file per resident. Keep validated Python records for calculations; keep a human-editable, versioned preset in each persona package for the authored starting character. A preset edit must not erase earned changes or silently reinterpret old experiences. One database keeps a qualifying experience and its lasting adjustment in the same transaction; it does not make shared access permissible.

Core defines a versioned stat catalog: name, range, default, scope, and permitted effect. Store values as rows keyed by persona and stat rather than adding a column for every new trait. The profile selects which stats apply, their baselines, sensitivities, and recovery rates. For example, Murr could enable playfulness while an archivist enables formality instead. **Absent is not zero**; unknown stats have no effect until Core defines and tests a mapping. Scope a relationship to **both** persona and person. A mood can settle toward that persona's own baseline without making a brief irritation a lasting trait.

**Updating is not rendering.** One eligible new interaction may nudge state once. Reading it to render five replies makes no further adjustment. Translate bounded values into a few understandable cues (for example, “be concise; skip the playful aside”). Broad bands avoid sudden shifts; less warmth does not automatically mean more sarcasm. A planned **Preview as irritated** compares the same question against the same persona's neutral reply using a disposable override. Check that facts, useful help, and permissions stay the same; closing the preview leaves no memory, relationship change, or preset edit.

## Three separate proofs: knowledge, skill, and continuity

| Promise to test | What would count |
|---|---|
| Learn a fact absent from model training | Use an invented, unpublished chapter, not Roger's private manuscript. Chapter 3 reports a lost key; chapter 11 reveals a deliberate handoff. After restart, distinguish what the reader knew then, what the current draft establishes, and whether a particular character knows. Cite the passage or say the text doesn't establish it. This is project canon, not Murr's lived experience. |
| Learn a transferable skill | Hold the base model fixed. After a GUI lesson and verified exercise, present a different broken program after restart. Credit a correct, tested fix on that new task, not quoting the lesson. The earlier seed trials showed improved attribution, not a demonstrated gain in coding skill. No model-weight update is required for this system-level test. |
| Carry on an apartment project | Leave a drawing unfinished. During a permitted idle period Murr may resume it within budget; after restart she can show what actually changed. If the PC slept or permission was off, the drawing stays unfinished. An interest may motivate a research request, not grant a web search or invent work done while away. |

**“Murr, come look at this.”** A future apartment window may show a miniature of an explicitly selected editor window. Displaying it is not permission to inspect it with vision, retain a frame or memory, disclose it to a provider, or operate the desktop. End or revoke sharing and the apartment window returns to its normal view; switching apps must not silently share the new app. This is a proposed use of the [roadmap's Screen Awareness control](../ROADMAP.md#screen-awareness-control-planned), not an existing capture feature.

## The brass-key test: one world, different witnesses

Adventure Murr may start with resident Murr's authored character. Reuse the memory rules and stat definitions, **not personal records across worlds**. Story experiences and relationship changes belong to the adventure and participant. Keep three questions separate: **What happened? Who knows? How do they react?** A committed handoff sets the holder regardless of recall strength. A courier's temperament may influence a *proposed next action*, never rewrite the holder. Recording narration alone doesn't commit an event.

**Planned restart test:** the player gives a brass key to a courier while Murr is outside. Commit the handoff, save, and restart. Ask both characters who holds “the hatch opener.” The courier can recall receiving it; Murr cannot use a hidden event or an association to guess. After the courier tells her and that disclosure is recorded in the story, Murr may say “the courier told me,” never “I saw it.” The holder hasn't changed a second time. A betrayal here must not change apartment Murr's trust in Roger. This tests perspective, paraphrase, provenance, time, and isolation without requiring every minor NPC to have a full resident biography.

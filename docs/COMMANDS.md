# StarFur Forge ÃƒÆ’Ã†â€™Ãƒâ€ Ã¢â‚¬â„¢ÃƒÆ’Ã¢â‚¬Å¡Ãƒâ€šÃ‚Â¢ÃƒÆ’Ã†â€™Ãƒâ€šÃ‚Â¢ÃƒÆ’Ã‚Â¢ÃƒÂ¢Ã¢â‚¬Å¡Ã‚Â¬Ãƒâ€¦Ã‚Â¡ÃƒÆ’Ã¢â‚¬Å¡Ãƒâ€šÃ‚Â¬ÃƒÆ’Ã†â€™Ãƒâ€šÃ‚Â¢ÃƒÆ’Ã‚Â¢ÃƒÂ¢Ã¢â€šÂ¬Ã…Â¡Ãƒâ€šÃ‚Â¬ÃƒÆ’Ã¢â‚¬Å¡Ãƒâ€šÃ‚Â Command Reference

Temporary operator reference while StarFur Forge is under development.

## Slice / WSL test handoff workflow

Until revoked, development uses this loop: implement scoped slice(s), list only
their changed/new files in `session.files.md`, copy the queued files to the
existing WSL checkout before a needed test, verify exact copies, run the focused
test, and repeat. Existing older files may be overwritten; this is not a mirror
or deletion sync. Unrelated dirty files, local config, credentials, runtime
`data/`, `adventures/` and Chroma are excluded. Conflicting independent WSL edits
or unsafe linked paths stop for review. See AGENTS.md for the exact roots/scope.

The manifest is a pending queue. Verified copies leave it; failed/unverified
copies remain. Once all copies are verified, clear the queue and copy/verify the
final manifest too. Later edits re-enter the queue; test failures are recorded,
not erased by a successful copy. Durable history stays in CHANGELOG/sprint docs.
Focused provider-free suites and disposable `starfur.py assistant` terminal
smokes are authorized; other operations and visual/audio/game-performance
checks still require the user. Execution approval controls remain in effect.

Pause immediately for copy failures, post-copy hash mismatches, unexpected file
changes, path/permission problems or possible runtime-data impact. Preserve the
pending queue and wait for the user; do not force, retry or work around them.
Ordinary JSON/assertion/traceback code failures may be fixed and retested within
the current job, including matching tests. A traceback involving corruption,
security boundaries, unexpected external effects or broader authority still
requires a pause. Job scope, not the number of files, controls that distinction.

## Provider-free regression checks

### Explicit local annotation-job maintenance (POSIX/WSL)

Standalone operator controls, not assistant/chat/API commands. Supply an
**existing owner-only private job directory**; no default directory is created.
Do not use a store owned by a live process. This is local OS-user trust, not
multi-user authentication.

Every call requires `--acknowledge-maintenance`: **opening fences unfinished
queued/running intent and deletes expired job records**, even for list/status.
Once open, progress reads themselves are passive. Retention remains 24 hours
from original submission, never renewed by access or resume.

    python3 starfur.py annotation-jobs --root /absolute/private/job-store --acknowledge-maintenance list
    python3 starfur.py annotation-jobs --root /absolute/private/job-store --acknowledge-maintenance status AJ-<32-lowercase-hex>
    python3 starfur.py annotation-jobs --root /absolute/private/job-store --acknowledge-maintenance resume AJ-<32-lowercase-hex>
    python3 starfur.py annotation-jobs --root /absolute/private/job-store --acknowledge-maintenance delete AJ-<32-lowercase-hex> --confirm-delete AJ-<same-32-lowercase-hex>

Angle-bracket values are placeholders, not literal shell input. Deletion needs
the exact ID twice and removes only that job's private source/results. Missing
or mismatched confirmation refuses before store opening/maintenance. Deletion
is logical, not secure erasure of backups/media; canonical memories/adventures
are untouched. Resume only records queued intent: no provider/processor starts,
and a later owner fences it again. Processing controls remain deferred.

Explicit private submission accepts UTF-8 text from stdin (not a file-path
argument). Both confirmations are required before input is consumed. The
existing 2 MiB intake ceiling, supported text suffixes and structural profiles
remain unchanged; blank/nonchunkable input is refused before store opening.

    python3 starfur.py annotation-jobs --root /absolute/private/job-store --acknowledge-maintenance submit --filename notes.md --domain personal --profile assistant_note --confirm-store < /path/to/notes.md

The shell opens the exact source you selected. StarFur receives only bytes;
`--filename` is a display name without path components. Defaults are `personal`
and `assistant_note`; explicit `project:<slug>` and structural profiles such as
`technical_document` are supported through the normal intake validator. The
source is private plaintext, not encrypted, and queued without calling a model.
Output remains content-free progress; there is no source/result inspection or
review rehydration here. Every repeated confirmed submission creates a new job
within the store's existing capacity, not an idempotent retry. A later open
fences queued intent as interrupted until explicit resume/processing controls.
Ctrl+C returns exit status 130 and warns that storage completion may be
uncertain; inspect before retrying. No automatic retry or provider-stop claim.

Output is content-free JSON progress or a deletion acknowledgement. Completed
is not factual quality. Busy owners, malformed state, unsafe roots and native
Windows storage fail closed; inspect the cause rather than forcing recovery.
Exit status: 0 success, 2 refusal. `python3 -m pipeline.document_job_control`
supports the same arguments without starting the assistant. No key/service needed.

Disposable local-control regression (no real job directory needed):

    python3 -W error::ResourceWarning -m unittest discover -s tests -t . -p "test_document_job_control.py" -v

Disposable submission/input regression:

    python3 -W error::ResourceWarning -m unittest discover -s tests -t . -p "test_document_job_submission.py" -v

### Full and focused regression commands

### Explicit private completed-result inspection

Private annotation processing policy (2026-10-28): LAN/hosted/cloud deny for
now. Only literal loopback endpoints may describe the first target, and that
alone is not permission to send source text: a local Ollama server can relay
cloud models. Actual server cloud-disabled/local-model evidence and sealed
direct transport are separate gates; no public processing command is connected.
Do not change your service just to run the provider-free locality tests:

    python3 -m unittest discover -s tests -t . -p "test_document_job_locality.py" -v

Reference: [Ollama cloud disablement](https://docs.ollama.com/faq#how-do-i-disable-ollamas-cloud-features).
Setting `OLLAMA_NO_CLOUD=1` in a StarFur client shell does not establish what an
already-running Ollama server was configured to do. Any future server setup or
restart requires the operator; the agent does not change services here.

The opt-in direct loopback transport is an internal foundation only: no command
enables it or produces verified deployment evidence. Its trusted fake-transport
tests require no Ollama service/key/network and change no server settings:

    python3 -W error::ResourceWarning -m unittest discover -s tests -t . -p "test_document_job_loopback.py" -v

The tests verify framing/controls and application/store composition, not actual
network isolation, cloud disablement, model bytes, speed or remote termination.

The provider-free local-model-listing parser accepts only a previously obtained,
bounded `/api/tags` JSON document for one exact configured model. It does not
contact Ollama or inspect model files, and its declared digest/`gguf` result is
not verified local-byte or local-execution evidence. Do not use `/api/show` for
this boundary: it can include model templates and system prompts. Test only:

    python3 -W error::ResourceWarning -m unittest discover -s tests -t . -p "test_document_job_model.py" -v

This local-only command discloses candidate prose, unlike ordinary job status.
Repeat the exact job ID to confirm disclosure to your terminal. Candidate text
may quote private source content and can remain in terminal scrollback/logs
after the job expires or is deleted. Do not run it in a shared/logged terminal
unless that disclosure is intended. The existing store-maintenance acknowledgement
is still required; opening can fence unfinished jobs and sweep expired records.

    python3 starfur.py annotation-jobs --root /absolute/private/job-store --acknowledge-maintenance inspect-result AJ-<32-lowercase-hex> --confirm-inspect AJ-<same-32-lowercase-hex> --offset 0 --limit 5

Replace placeholders; do not paste angle brackets literally. Completed results
only, fixed original expiry, default five/max ten candidates per page, 128 KiB
UTF-8 page ceiling. Reduce the limit for oversized candidate pages; there is
no automatic truncation, continuation or retry. `next_offset` gives an explicit
next page. Raw document/observation fields, filenames, paths, runtime hashes,
provider metadata and unrestricted provenance are not output. Candidate prose
is untrusted and noncanonical; model confidence is not verification. `JC-####`
refs are display-only and cannot approve, import or create a memory. Inspection
creates no review/handoff/state and calls no provider. Missing, expired,
unfinished or invalid output fails closed without a partial page. Status/list
continue to be content-free. No shared chat/API control or processing command
is enabled. Package execution supports the same operator arguments.

Disposable result-inspection integration checks:

    python3 -W error::ResourceWarning -m unittest discover -s tests -t . -p "test_document_job_inspection.py" -v

Internal annotation-job runtime-binding regression (disposable POSIX/WSL
stores and fake providers, no key/service or real documents required):

    python3 -W error::ResourceWarning -m unittest discover -s tests -t . -p "test_document_job_runtime.py" -v

There is no user-facing processing command yet. The internal bound runtime
captures exact per-attempt provider/profile settings and checks them before and
after each chunk; configuration drift fences that attempt without auto-rebind
or retry. A future explicit new attempt may select current settings, but this
is not a guarantee about model bytes. Bound checkpoints now optionally retain
declared configuration fingerprints internally; mixed or legacy-unknown
coverage is not silently called uniform. Existing public progress/CLI output
does not expose those hashes. Ordinary unbound records remain storage-v2;
explicit bound writes use storage-v3. Reads never migrate/backfill evidence.
No production migration or public processing control is enabled.

Durable declared-configuration regression (disposable stores/fake providers):

    python3 -W error::ResourceWarning -m unittest discover -s tests -t . -p "test_document_job_provenance.py" -v

Run full discovery from the repository root with an explicit top level:

    python -m unittest discover -s tests -t . -v

For a focused subset:

    python -m unittest discover -s tests -t . -p "test_adventure_*.py" -q

The `tests.*` package identity prevents collisions with root-level manual
scripts. Do not use the old full-discovery form without `-t .`. Both manual
`test_chunker.py` scripts retain explicit inspection behavior but do no corpus
work when imported. Actual chunker unit coverage lives in
`tests/test_chunker_regression.py`. No Ollama/Chroma service or API key is needed;
tests use injected fakes and temporary state, including test-owned reset/restore
fixtures. Do not run real factory-reset/restore commands for this smoke.

The WSL 1,132-test run passed but exposed unclosed SQLite handles. Scoped
repository transactions now close deterministically; raw `db.connect()` callers
still own explicit closure. Native temporary restore and the full 1,139-test
suite pass with no observed connection warnings. API tests use a tiny test-owned
PNG and close clients on failed reads; production assets, transport and timeouts
are unchanged. This is not a production/concurrent-restore or installed-asset
transport guarantee; report any recurring platform failure rather than skipping it.

The combined maintenance/benchmark WSL gate passed all 1,163 tests repeatedly,
and all six lifecycle tests passed separately. The validator-only slice's focused
WSL check also passed directly after its two source/test hashes matched Windows:

    python3 -W error::ResourceWarning -m unittest discover -s tests -t . -p "test_adventure_initiative.py" -q

Expected: 13 tests OK. Optional full discovery now includes 1,169 tests.
No live-model smoke is required: valid policy semantics/prompts are unchanged.
There should be no unclosed database or unraisable-warning output. Inspect stderr as well as the final OK:
destructor warnings are not always ordinary assertion failures. Synthetic
annotation retry/progress and temporary reindex messages are expected fixture
output, not a request to run live analysis or ingestion. No key, model load,
Assistant session, or real factory reset/restore is needed for this gate.

### Benchmark metadata and comparison foundations

Existing explicit `--record-ledger` options still opt into recording; none is
needed for the regression check above. New manifest construction/appends now
reject malformed or unsupported metadata before writes. `--hardware-profile`
remains a user-supplied non-sensitive label, not automatic host discovery.
Programmatic hardware fields are limited to `profile`, `os`, `architecture`,
`cpu`, `gpu`, `runtime`, `python_version`, `ram_gb`, `vram_gb`, `logical_cores`.
Never put credentials, prompts, host/user identity or private paths in labels.
Nested values/unknown keys, invalid timestamps/types and non-finite numbers deny.
Historical ledgers are not rewritten or retroactively verified.

`pipeline.benchmark_comparison` is an API-only, provider-free foundation, not a
new user command or a live benchmarking runner. It checks supplied fixed-workload
model-scaling declarations and returns `metadata_compatible`, `incompatible`, or
`insufficient_metadata` with closed reasons/counts. Hash commitments and labels
are declarations, not independently measured/verified evidence. Policy/metric
bindings must represent the full fixed experiment settings (including generation
budgets/options, preparation/retrieval policy and metric definitions); the guard
does not generate those commitments or score accuracy, significance or performance.
Missing identities/defaults cannot be silently filled. Existing reports and
normal chat do not invoke the guard; later capture/export/runner integration
requires its own reviewed slice. See `2026-10-14.benchmark-foundation.sprint.md`.

Run commands from:

    ~/StarFur-Forge

---

## Start the Forge

Enter the project:

    cd ~/StarFur-Forge

Activate the Python environment:

    source .venv/bin/activate

Confirm the virtual environment:

    which python

Expected:

    /home/roger/StarFur-Forge/.venv/bin/python

Start Docker services:

    docker compose up -d

Check Docker services:

    docker compose ps

Check Ollama:

    systemctl status ollama --no-pager

---

## StarFur CLI

Show structured-memory status:

    python starfur.py status

Analyze a canon document and create lore proposals:

    python starfur.py analyze canon/manuscript/chapter-prologue.md

Inspect an entity:

    python starfur.py entity "Elias Voss"

Aliases also work:

    python starfur.py entity Elias

---

## Trusted Local Tool Review

The interactive local Assistant CLI now exposes the first trusted control
surface for the provider-free tool broker:

    python starfur.py assistant

Inside Assistant Mode:

    tool help
    tool list
    tool propose sandbox.run {"task_kind":"python_tests","objective":"Run a harmless fixture.","files":[{"path":"main.py","content":"print('safe')"}]}
    tool propose web.fetch {"url":"https://example.com/public.txt"}
    tool fetch https://example.com/public.txt
    tool propose web.search {"query":"Please research the current public price of X."}
    tool search <public query>
    tool preview <TI-id>
    tool grant <TI-id>
    tool approve <TI-id>
    tool prepare <TI-id>
    tool execute <TI-id>
    tool artifact <TF-id>
    tool search artifact <TF-search_id>
    tool search select <TF-search_id> <rank>
    tool search fetch <TF-search_id> <rank>
    tool research <TF-id>[, TF-id...]: <question>
    tool research selected <TF-search_id> <rank>: <question>
    tool research search <public query> <rank>: <question>
    tool research list
    tool research inspect <RR-id>
    tool research relationships <RR-id>
    tool research relationships list
    tool research relationships inspect <RX-id>
    tool research relationships brief <RX-id>
    tool research brief <RR-id>
    tool research answer <RR-id>[: <exact question>]
    tool status <TI-id>
    tool deny <TI-id>
    tool revoke <TI-id>
    tool cancel <TI-id>

`sandbox.run` remains deliberately inert: validation, preview, a one-use
session-ephemeral grant, and explicit approval do not create its supplied
files or execute work. The local CLI additionally exposes a controlled
`web.fetch` smoke path. Its proposal and preview perform no DNS or HTTP. After
an exact grant and approval, `tool prepare` resolves and records short-lived
destination and URL-only public-disclosure evidence; `tool execute` consumes
that evidence once and may perform one pinned, credential-free HTTPS GET for
plain text or Markdown. The result contains only a quarantined artifact
reference, and `tool artifact` is the bounded local inspection step. Artifact
inspection distinguishes the response source media from the prepared text media;
for example, an HTML source is displayed as `Source media: text/html` and
`Prepared media: text/plain`. Prepared text remains untrusted external source
data rather than a claim of HTML safety or factual truth.
`web.search` uses the same explicit grant/approval/preparation lifecycle. It is
disabled by default. Two opt-in hosted adapters are available, selected
explicitly when the trusted local CLI starts. They are alternatives for that
session; StarFur never silently switches providers or spends another provider's
credits. Supply only the selected provider's user-owned key through the process
environment:

    read -rsp "Brave Search API key: " STARFUR_BRAVE_SEARCH_API_KEY; export STARFUR_BRAVE_SEARCH_API_KEY; echo
    python3 starfur.py assistant --enable-brave-search

or:

    read -rsp "Tavily API key: " STARFUR_TAVILY_API_KEY; export STARFUR_TAVILY_API_KEY; echo
    python3 starfur.py assistant --enable-tavily-search

For the usual Tavily session, prefer the local launcher instead:

    bash scripts/start_tavily_assistant.sh

The launcher displays one `*` per entered or pasted key character without
revealing the key itself. The key remains session-only and is unset when the
Assistant process exits.

It prompts when the key is absent, passes the key only to the Assistant process,
and clears the launcher's environment when Assistant Mode exits. It does not
save the key in StarFur configuration or a shell-history command.

Do not place the key in `assistant.json`, a persona, a tool proposal, a shell
history entry, or a committed file. Each flag is accepted only by the trusted
local Assistant CLI, and the flags are mutually exclusive; shared chat/API
still cannot control tools. Startup and
proposal preview perform no search request, the preview intentionally withholds
the query, and every query still requires its own grant, approval, preparation,
and execution. A completed search exposes only one quarantined list of
untrusted public links through `tool search artifact`. Search results are not
factual support and do not fetch their links automatically. The provider-neutral
runtime remains provider-neutral and injectable so another hosted or self-hosted
adapter can be added later without changing Core authority or artifact contracts.
When both the opt-in search runtime and native `web.fetch` runtime are enabled,
`tool search select <TF-search_id> <rank>` may turn one exact session-local
discovery link into a fresh inert `web.fetch` proposal. It performs no DNS or
HTTP itself, carries no search-provider authority forward, and still requires
its own preview, grant, approval, preparation, and execution. Selection is not
factual support or a permission to fetch.
`tool research` explicitly submits one to eight already-quarantined public-text
artifacts to the configured local research task profile. It returns strict packet-local
cited claim proposals for review, not a final answer, and cannot create memory,
learning, adventure, or canonical state. It is unavailable through shared
chat/API requests and does not add automatic research behavior. Selecting
multiple sources does not itself establish corroboration or truth.
`tool search <public query>` is the trusted-local fast path for a public query
you typed. It uses the same one-use proposal, grant, approval, preparation, and
execution chain as the expanded `web.search` controls, then stops at a
quarantined untrusted discovery-link artifact. Inspect it with `tool search
artifact <TF-search_id>`; results are not facts and links are never fetched
automatically. Selecting this trusted-local command is itself the explicit
research intent; the query does not need special wording such as “please
research.” It still has no effect through shared chat/API input.
`tool search fetch <TF-search_id> <rank>` is the equally explicit trusted-local
fast path for one link you already selected by rank from that artifact. It
creates a fresh exact `web.fetch` request through the same one-use lifecycle,
then stops at the quarantined fetched artifact for separate inspection.
`tool research selected <TF-search_id> <rank>: <question>` explicitly chains
that one selected-link fetch into the existing local, nonpublishing cited-claim
review. It still produces only an untrusted `RR-...` review; it never returns a
final answer or creates memory, learning, adventure, or canonical state.
`tool research search <public query> <rank>: <question>` is the equivalent
trusted-local convenience path when the user explicitly types both the query
and discovery rank. It runs the same public search, exact selected-link fetch,
and nonpublishing claim-review steps. It never automatically selects a result;
the returned review remains untrusted and noncanonical.
Each generation also creates a bounded session-local `RR-...` review record.
`tool research list` and `tool research inspect <RR-id>` reopen only the cited
claim proposals and public source labels; reviews are not approvals and vanish
on session eviction or restart.
`tool research relationships <RR-id>` may explicitly send only that existing
claim review's bounded metadata to the separate local relationship route. It
creates an untrusted session-local `RX-...` record; `tool research relationships
list` and `tool research relationships inspect <RX-id>` reopen it. Relationship
labels are neither corroboration nor verification and cannot create an answer,
memory, learning record, adventure event, or canonical state.
`tool research relationships brief <RX-id>` is a deterministic convenience
presentation that joins that record back to its still-live claim review. It
calls no model and cannot recover an evicted `RR-...` review.
`tool research brief <RR-id>` deterministically presents reviewed claims with
their public citations, still labeled source-backed but unverified. It is not a
new model response or verified final answer.
`tool research answer <RR-id>` is the explicit local answer gate: it either
renders those same cited claims as source-backed but unverified, or says no
supported claims exist. It does not call a model, infer truth, or create state.
Adding `: <exact question>` checks a digest-and-length binding against the
question used to create the session-local review before rendering. A mismatch
fails closed without revealing the stored question, calling a model, or writing
state.

Tool requests and fetched artifacts disappear when their bounded application
session is evicted or the process restarts. Changing the active persona,
mounted adventure, or policy binding makes an outstanding request stale and
denies it.

The trust decision belongs to the local interactive CLI adapter, not to the
text of a command. The shared chat/OpenWebUI/API path reserves the `tool`
namespace but always rejects grant and approval controls; a conversation ID,
bearer token, attached document, quoted instruction, or model response cannot
become tool authority. There is no HTTP approval or execution endpoint. Native
public fetching remains restricted to this explicit local flow until its WSL
smoke gate passes; fetched text stays untrusted and cannot create memory,
skills, commands, or provider instructions.

---

## Assistant Persona Configuration

The assistant persona is loaded from the path configured in `config/assistant.json`:

    {
      "persona_path": "persona/default.md"
    }

Persona files control presentation and style only. Memory retrieval, policy, safety,
commands, proposals, and provenance remain engine responsibilities. If the file is
missing, unreadable, empty, or invalid, StarFur uses a neutral built-in persona.

The multi-persona foundation uses declarative packages that contain only a persona's
presentation prompt and immutable initial state. Providers, shared Core memory,
tools, permissions, and active-session selection remain Core responsibilities.
Configured persona packages can be inspected and switched for the current session:

    persona list
    persona current
    persona use <persona-id>
    persona inspect

    persona assets

Switching clears this session's recent messages, replay bookkeeping, turn
diagnostics, debug trace and temporary proposal previews. Starting or ending
roleplay and replacing the mounted adventure context clear the same chat view.
This does not erase previous terminal output or modify stored proposals, shared
assistant memories, providers, tools, permissions, or the configuration file.
Persona selection and conversation IDs are not access controls. Do not share
one API credential or memory domain between people expecting private chats.
Turn diagnostics omit memories rejected by the active persona's visibility
policy, including their IDs and counts. This is not per-chat authorization.
The stock configuration includes `murr` (the startup persona), `neutral`, and
`nova`. `persona inspect` is read-only: it displays bounded runtime metadata
and persona-local development counts, never the full prompt or raw learning
evidence.

Each package may declare `minimum_shared_memory_confidence` in
`config/assistant.json`. After deterministic retrieval, the active persona sees
only same-domain active memories meeting that threshold. The stock packages use
`0.0`, preserving existing recall. `context stats` omits identifiers and counts
for filtered memories; this setting never rewrites memory or
changes another persona's state.

Packages may also declare `allowed_memory_scopes` as `null` (unrestricted) or a
subset of `personal`, `preference`, `project`, `relationship`, `routine`, and
`roleplay`. Existing rows use the conservative type-derived scopes; a newly
available explicit `visibility_scope` may override that fallback only when a
trusted/user-controlled workflow assigns it. Nothing infers `roleplay` (or any
other sensitive category) from memory prose. After ranking, both scope and
confidence must permit a record before it enters the active persona's context
or memory introspection. Stock packages remain unrestricted.

To explicitly control scope metadata without asking the model to classify
content, use either of these exact commands:

    memory scope <M-### or numeric id> <personal|preference|project|relationship|routine|roleplay|type-derived>
    proposal scope <P-### or numeric id> <personal|preference|project|relationship|routine|roleplay|type-derived>

`proposal scope` works only while the proposal is pending. `type-derived` (also
accepted as `clear`) removes explicit metadata and restores the legacy
memory-type fallback. These commands are domain-scoped and do not call a model.

Persona Runtime attention is a bounded internal presentation cue, not a user-memory
or skill system. When explicitly configured persona-local interests directly match a
request, StarFur may use up to two as optional examples or follow-up ideas. It never
claims expertise, redirects the request, or stores an interest from ordinary chat.

## Retrieval Evaluation

Run the checked-in temporary-SQLite retrieval benchmark:

    python starfur.py retrieval-eval

The report separates `lexical`, `semantic`, and `no_match` fixture tiers. The
production retriever intentionally uses lexical matching only; semantic-tier failures
are a measured future capability gap, not a reason to silently enable semantic chat
retrieval.

To run isolated semantic or hybrid comparisons with the fixed local `nomic-embed-text`
fixture embedder and a temporary Chroma collection:

    python starfur.py retrieval-eval --strategy semantic --explain
    python starfur.py retrieval-eval --strategy hybrid --explain

To measure cutoff tradeoffs without changing any runtime policy:

    python starfur.py retrieval-eval --strategy semantic --semantic-sweep
    python starfur.py retrieval-eval --strategy hybrid --semantic-sweep

To inspect one explicit fixture-only cutoff:

    python starfur.py retrieval-eval --strategy semantic --semantic-min-similarity 0.47 --explain

To measure whether a clear-first-result margin improves precision at a chosen cutoff:

    python starfur.py retrieval-eval --strategy semantic --semantic-min-similarity 0.47 --semantic-margin-sweep

To inspect one explicit cutoff-and-margin policy, including acceptance or ambiguity-rejection reasons:

    python starfur.py retrieval-eval --strategy semantic --semantic-min-similarity 0.47 --semantic-min-margin 0.02 --explain

These commands never read or modify the production assistant database or Chroma
collection. They require the local embedding model and Chroma dependency to be available.
## Ollama Generation Options

Optional, validated provider settings live in `config/assistant.json` and apply to
normal assistant responses plus proposal extraction and repair calls:

    "ollama_options": {
      "temperature": 0.4,
      "top_k": 40,
      "top_p": 0.9,
      "seed": 420
    }

All settings are optional; `{}` preserves Ollama provider defaults. `seed: 420` is
useful for repeatable debugging, while omitting `seed` uses normal provider behavior.
Only `temperature`, `top_k`, `top_p`, and `seed` are accepted to prevent silent typos.

## Assistant Memory Associations

### Synthetic timeline review (developer smoke)

Run `python3 -B starfur.py assistant --synthetic-memory-review` from the repository root in an interactive terminal. This mutually excludes normal Assistant runtime flags. The fixture uses SQLite in memory and never loads the configured database or a model.

1. `timeline status` — expect `legacy_undated`.
2. `timeline preview` — inspect the one StarFur hatch-review binding. It makes no change.
3. Copy the exact `timeline confirm …` command shown in the preview. It expires after two minutes and is invalidated by reopening/cancelling the preview or using it.
4. `timeline status` — expect `timeline` after a successful confirm. `quit` discards the database.

`timeline cancel` discards the pending preview. Ordinary Assistant and API requests cannot use these controls; this isn't a production timeline editor.

### Synthetic reappraisal demo

From the repository root in an interactive terminal, run `python3 -B -m scripts.memory_reappraisal_demo <case>`:

- `then`: one fake submission; Murr felt doubted.
- `now`: one fake submission; the backup rescued a failed edit.
- `revoked`: no submission and no reply.
- `interrupted`: one fake submission, no partial reply displayed.

The standalone demo accepts only these fixed cases. It does not start Assistant Mode, read or write installed memory, open a server, or run a model. The printed replies are deterministic fixture output, not a model-quality or installed-access test.

### Fundraiser memory restart rehearsal

From the repository root, run `python3 -B -m scripts.fundraiser_memory_demo`. The command owns and removes its temporary SQLite fixture; separate processes seed, reopen and withdraw one source in the same file. Expect different Monday and Friday evidence, a captured fake request with no evidence for the raw no-history control, and no request after withdrawal. The separate guarded no-history case captures no request and prints the fixed local refusal “I don't have a memory of that.” No model or server is started. This checks fixture behavior across a process restart, not generated dialogue or installed chat policy.

### Disposable protected recall rehearsal

From an interactive WSL terminal at the repository root:

```bash
python3 -B -m scripts.protected_recall_rehearsal --enable-disposable then
python3 -B -m scripts.protected_recall_rehearsal --enable-disposable now
python3 -B -m scripts.protected_recall_rehearsal --enable-disposable withdrawn
python3 -B -m scripts.protected_recall_rehearsal --enable-disposable withdraw-after-send
```

Expect different fictional readings for `then` and `now`, then zero fake sends for `withdrawn` and one fake send but no protected reply for `withdraw-after-send`. Substitute `chat-swap` or `persona-swap` for zero sends after an audience change, or `reselect-after-send` for one send with no reply even when returning to the same persona. The other fixed cases are `no-history`, `route-swap` and `interrupted`. Each invocation starts with fresh disposable state and reopens that fixture read-only for selection. No paths, arbitrary prompts, server, installed enrollment or provider are accepted. Passing this rehearsal does not attest the real Ollama transport or ordinary chat privacy.

Assistant-memory associations are currently an engine/API foundation rather than an interactive command. They link two active assistant memories within one domain using explicit provenance, type, and bounded strength. Retrieval may include one-hop related context only when one endpoint directly matches the user request; `context stats` shows the association contribution in its retrieval reasons. Associations are never inferred or mutated during normal chat.

## External Web UI API

Run the local OpenAI-compatible Assistant API:

    python starfur.py serve

Endpoints:

    GET  /health
    GET  /v1/models
    GET  /v1/starfur/persona-runtime
    POST /v1/chat/completions
    POST /v1/starfur/documents/prepare
    POST /v1/starfur/documents/annotate
    GET  /v1/starfur/documents/review?review_id=DR-...
    GET  /v1/starfur/documents/reviews
    POST /v1/starfur/documents/review
    POST /v1/starfur/documents/context

`/v1/starfur/documents/prepare` is the first explicit external-document intake boundary. Send a JSON object with `filename`, UTF-8 text `content`, optional `domain` (`personal` or `project:<slug>`), and optional structural `profile`. It accepts `.md`, `.markdown`, and `.txt` names up to 2 MiB of UTF-8 content, validates/chunks them through StarFur, and returns source/chunk metadata only. It does not call a model, create proposals, write SQLite/Chroma, or inject the document into a chat turn.

Profiles are `assistant_note` (legacy behavior), `technical_document`, `adventure_state`, and `manuscript`. `adventure_state` preserves Markdown headings and explicit labels such as `CURRENT SCENE`, `RELATIONSHIPS`, `UNRESOLVED THREADS`, and `STORY IS HERE` before bounded paragraph/sentence chunking. The OpenWebUI Filter defaults to `auto`, which selects `adventure_state` when it sees `STORY IS HERE` or at least two other explicit story-state labels; ordinary uploads retain `assistant_note` behavior. Structural prechunking reduces provider calls for large, sectioned documents, but annotation remains synchronous and review-only in this release.

`/v1/starfur/documents/annotate` accepts the same validated request body, sends each prepared chunk to the currently active configured provider through the shared application facade, and returns reviewable candidate proposals with source/chunk provenance. Annotation itself does not create pending proposals, write SQLite/Chroma, approve anything, or inject document text into chat. The response includes a short-lived `review.id`, display candidate IDs such as `C-001`, and a content-derived candidate identity; invalid model output returns HTTP 422.

For a long annotation launched from a terminal, add `?stream=terminal` and use `curl -N`. This opt-in text transport prints a completed-chunk progress bar followed by the final JSON result; the normal endpoint remains the standard one-response JSON API for OpenWebUI and other clients:

    FILE="$HOME/StarFur-Forge/story.md"
    jq -n \
      --arg filename "$(basename "$FILE")" \
      --arg content "$(cat "$FILE")" \
      --arg domain "personal" \
      '{filename:$filename, content:$content, domain:$domain}' |
    curl -sN -X POST \
      -H "Authorization: Bearer starfur-local" \
      -H "Content-Type: application/json" \
      'http://127.0.0.1:8001/v1/starfur/documents/annotate?stream=terminal' \
      --data-binary @-

Terminal progress exposes only `completed/total` chunk counts. It does not stream source text, candidate content, provider output, or diagnostics; cancellation/disconnection never changes the review-only persistence rules.

To deliberately add one reviewed candidate to the existing pending-proposal workflow, call `/v1/starfur/documents/review` with only its returned `review_id`, `candidate_id`, and exact confirmation:

    {"review_id":"DR-...","candidate_id":"C-001","confirm":"create pending proposal"}

To hand off several already-reviewed candidates at once, send only their returned IDs and the plural exact confirmation. The server validates the entire batch before it writes any candidate, then reports each normal idempotent pending-proposal result in request order:

    {"review_id":"DR-...","candidate_ids":["C-001","C-002"],"confirm":"create pending proposals"}

To inspect an active review without re-annotation, call:

    GET /v1/starfur/documents/review?review_id=DR-...

It returns bounded candidate fields and ephemeral candidate status (`pending`,
`handed_off`, or `rejected`), never raw source chunks. A rejection is only a
short-lived review decision; it creates no proposal or memory:

    {"review_id":"DR-...","candidate_ids":["C-001"],"confirm":"reject document candidates"}

The server uses its in-memory validated candidate—not client-supplied proposal fields—then calls the normal idempotent pending-proposal writer with original chunk evidence. The result is still pending and must be approved/rejected through the existing proposal controls. Review sessions default to 24 hours, disappear on server restart, and remain bounded by the server's active-review limit. Set the top-level assistant configuration field `document_review_ttl_seconds` to an integer from 60 through 604800 when a different local TTL is needed.

Use the printed canonical candidate ID, including its zero-padding (`C-001`,
then `C-1000` when applicable). Case and surrounding whitespace are accepted;
short IDs, extra zero-padding, and non-ASCII digit aliases are rejected. A
dismissed candidate cannot be selected again through a different spelling.

`GET /v1/starfur/documents/reviews` lists only active review IDs and bounded source/review metadata; it never calls a model or exposes raw document text.

`/v1/starfur/documents/context` is a separate, read-only source-selection endpoint for an active review. It accepts a `review_id`, an explicit `query`, and optional `limit` (1-8, default 3), then returns only lexical-matching chunks from the server-held source with stable scores and reasons. It does not create proposals, call a model, modify the review, or attach text to assistant chat on its own. This is the connector-facing context packet that later OpenWebUI custom retrieval will consume; raw source text remains absent from normal review metadata.

    {"review_id":"DR-...","query":"What graphics card is in the desktop?","limit":1}

To attach a reviewed document only to one chat turn, add the API extension below to the ordinary `/v1/chat/completions` request. StarFur uses the actual latest user message as the lookup query; the extension intentionally does **not** accept raw text or a client-selected query. Selected chunks are untrusted reference data sent to the model for that turn. They do not become chat history or an automatic proposal source. Shared chat does not expose turn diagnostics.

    {
      "model":"starfur-assistant",
      "messages":[{"role":"user","content":"What graphics card is in the desktop?"}],
      "starfur_document_context":{"review_id":"DR-...","limit":1}
    }

The review must be active and in the same assistant-memory domain. `context stats`, proposal commands, and memory introspection remain Core-owned command paths; an attached document never overrides them.

In OpenWebUI running in Docker, add an OpenAI connection with base URL `http://host.docker.internal:8001/v1` and model `starfur-assistant`; use the port selected when starting `serve`. The adapter preserves StarFur persona, retrieval, policy, proposals, and session state; it does not expose SQLite or Chroma. Use `--api-key <token>` for a bearer token. If OpenWebUI runs in Docker or another network namespace, bind explicitly with `--host 0.0.0.0` and use the host gateway address; do not expose an unauthenticated server beyond the local machine. Streaming uses OpenAI-compatible SSE chunks.

### Optional OpenWebUI attachment bridge

For one-file, provenance-safe source context in OpenWebUI, install
`integrations/openwebui/starfur_document_filter.py` as an OpenWebUI **Filter
Function** and attach it only to `starfur-assistant`. Configure its Valves:

    STARFUR_BASE_URL=http://host.docker.internal:8001
    STARFUR_API_KEY=starfur-local
    DOMAIN=personal
    DOCUMENT_CONTEXT_LIMIT=3
    OPENWEBUI_BASE_URL=http://localhost:8080

The Filter declares module-level `file_handler = True`, so OpenWebUI skips its
built-in RAG for that model. It also clears attachment reference fields as a
defense against builds that do not fully honor that switch. It accepts exactly one UTF-8 `.md`, `.markdown`,
or `.txt` attachment per turn, downloads it from the authenticated OpenWebUI
file API, invokes StarFur `/documents/annotate`, then forwards only the
short-lived `review_id` and bounded context limit in `starfur_document_context`.
StarFur derives source retrieval from the user's actual latest message. Raw
document text is never appended to the user message or conversation history.

Attachment failures are safe and non-persistent. The Filter may report a bounded stage/category such as attachment download, StarFur annotation request, timeout, or transport error; it intentionally does not show raw exception text, URLs, tokens, source text, or stack traces.

Annotation candidates are not persisted by the Filter. Its status message
includes the short-lived `DR-...` review ID and candidate count. In the same
OpenWebUI model chat, use these exact controls (with the reported ID):

    document review DR-...
    document review list
    document approve DR-... C-001 [C-002 ...]
    document reject DR-... C-001 [C-002 ...]

`document review list` shows active review IDs without calling the model, and
`document review <id>` displays bounded candidate metadata without calling the
model. `document approve` creates only normal pending proposals; use the
existing `proposal approve <id>` command for final assistant-memory approval.
`document reject` dismisses only the ephemeral reviewed candidate and writes no
proposal/memory. The Filter's process-local review cache defaults to 24 hours;
restart/expiry safely requires re-annotation. Unsupported, multiple, or failed
attachments produce a status notice and no source context—there is no hidden
fallback to OpenWebUI RAG. See `integrations/openwebui/README.md` for full
setup and the smoke test.

### API conversation isolation

Ordinary shared chat is **single-turn**, even with a stable identifier.
Only the latest user message is used, with authored persona and policy,
selected capabilities and any explicitly attached reviewed document packet.
No implicit memory lookup, association expansion, previous exchanges, runtime
attention, mounted adventure/roleplay context or automatic proposal extraction.
Shared `context stats` returns an unavailable notice. The local terminal's
legacy recall and history are separate; they are not private enrollment.

Identifiers still route explicit controls and model/persona selections.
Requests for the same identifier are serialized; different identifiers may
run concurrently. An in-flight slot is never evicted mid-request. Explicit
document review, adventure commands and runtime snapshots have separate
boundaries. Do not give mutually untrusted users a shared server or key.

For `POST /v1/chat/completions`, StarFur selects the identifier in this order:

1. `X-StarFur-Conversation` request header;
2. JSON `conversation_id` (StarFur extension);
3. JSON `metadata.starfur_conversation_id` (StarFur extension);
4. OpenAI-compatible JSON `user` field;
5. the legacy shared `default` session when none is supplied.

For example:

    curl -H "Authorization: Bearer starfur-local" \
      -H "X-StarFur-Conversation: openwebui-chat-42" \
      -H "Content-Type: application/json" \
      http://127.0.0.1:8001/v1/chat/completions \
      -d '{"model":"starfur-assistant","messages":[{"role":"user","content":"Hello"}]}'

Identifiers are opaque local map keys, not user authentication or a security
boundary. They are limited to 128 safe identifier characters. Sessions are
in-memory and bounded with least-recently-used eviction; a restart clears only
ephemeral chat state. A frontend that does not send a stable per-chat key still
uses the legacy default session, so it does **not** gain separate-chat isolation
automatically.

## Runtime Ollama Model Selection

`config/assistant.json` `chat_model` is the startup default. Inside Assistant Mode, select from models installed locally in Ollama without restarting:

    model list
    model current
    model use <model-name>

`model list` calls Ollama's Python client API and marks the active model. `model use` verifies the exact installed model (tags such as `qwen3:8b` are supported) and changes only the current assistant session; it does not rewrite configuration, conversation history, proposals, SQLite, or Chroma. The selected model is used for subsequent chat and proposal-extraction calls. `context stats` continues to show the model used for its recorded turn.

### Local API chat helper

`scripts/sf_chat.sh` is an optional Bash convenience client for one local API
turn. It accepts an opaque conversation ID followed by the message text:

    bash scripts/sf_chat.sh adventure-a "adventure status"
    bash scripts/sf_chat.sh adventure-a "What is currently happening?"

Reusing an ID targets the same bounded API conversation; a different ID uses a
separate session. The script requires `curl` and `jq`, reads
`STARFUR_API_BASE` and `STARFUR_API_KEY` when set, and otherwise targets the
standard local endpoint/token. It does not create a Core command, grant access
to storage, or keep the server running; start `python starfur.py serve` in a
separate terminal first.

Inspect the configured task/profile route preview without calling or probing a provider:

    routing status

This shows the resolved provider/model, bounded context/output budgets, configured workload label, optional model-residency request, and any configured pre-request fallback for each typed task. It is descriptive only; it cannot switch models, execute a task, alter configuration, or prove that a model was loaded or unloaded.

Run one explicit, non-generating availability check for the already configured provider:

    routing probe

This calls only the provider's supported model-list health method and retains a bounded session-local status, timestamp, optional model count, and bounded error message. It never generates text, changes the selected model, reads or writes memory, or exposes a model-list payload. Run `routing status` afterward to see the updated route availability.

Temporarily defer balanced/background provider work while you game or need the
computer responsive:

    focus mode on
    focus mode status
    focus mode off

Focus Mode is session-local and manual. It performs no process/window monitoring,
does not change priority or unload a model, and leaves deliberately requested
interactive chat available. It defers configured balanced/background work before
the provider is called. `routing status` marks each configured deferred task as
`focus=deferred`. The authenticated read-only apartment can show only the
selected session's on/off state; it never changes Focus Mode or exposes route
details, task names, process/window information, or resource enforcement.

Within one StarFur application process, routed provider calls share a
capacity-one in-memory gate per provider. A second concurrent conversation is
deferred before it reaches that provider; it is not queued and the user can try
again after the active call finishes.
Live external document annotation uses the same gate before its first model
request, so a foreground chat and a multi-chunk annotation cannot concurrently
submit work to the same application-local provider.
The bounded latest-route diagnostic may label a rejected turn
`provider_concurrency_busy`; it exposes no queue position, lease, host state,
or request content.

`scripts/sf_chat.sh` reports that transient condition as `StarFur provider is
busy; retry after the active request finishes.` and exits with status `75`.
Other local API failures remain nonzero and include the bounded API message.

For an explicit local cross-process trial, launch every cooperating StarFur
process with the same opt-in flag:

    python starfur.py assistant --enable-cross-process-provider-gate
    python starfur.py serve --host 127.0.0.1 --port 8001 --api-key starfur-local --enable-cross-process-provider-gate

The flag adds one nonblocking OS advisory lease per exact provider using a
fixed runtime directory under this checkout. Streamed requests retain capacity
until the response is exhausted or closed. A crash cannot leave ownership in
the lock-file contents; the OS releases the handle. This coordinates only
cooperating processes in the same checkout and OS lock domain. It does not
promise Windows-native/WSL lock interoperability, queueing, fairness, provider
termination, GPU throttling, priority control, or host-level enforcement. The
live WSL contention/recovery smoke has passed. The feature remains opt-in while
native-Windows behavior and mixed Windows/WSL non-interoperability are still
explicitly outside the validated boundary.

Run the checked-in provider-free route portability contract:

    python starfur.py routing-eval
    python starfur.py routing-eval --record-ledger data/experiment_ledger.jsonl --run-id routing-baseline-001

This evaluates declarative profiles and fixture provider-status records only. It
never constructs, probes, or calls a provider; accesses no conversation,
adventure, memory, or runtime data. It writes an aggregate-only experiment
ledger record only when `--record-ledger` is supplied explicitly.

Run the checked-in provider-resource admission contract:

    python starfur.py provider-resource-eval
    python starfur.py provider-resource-eval --record-ledger data/experiment_ledger.jsonl --run-id provider-resource-baseline-001

This runs four fixed provider-free policy fixtures. It records only closed
admission/defer statuses and reason labels when explicitly ledgered; it does not
probe a host or provider, reserve resources, route work, or prove enforcement.
## Assistant Proposal Provenance

Automatic assistant-memory proposals are derived from user observations only.
Questions, information requests, and assistant-generated answers are not canonical
memory evidence. Explicit `remember this:` commands and user corrections remain
valid memory sources. Future assistant-self memory, if added, must use a separate
explicit provenance type and opt-in behavior.
Speculative or playful future statements are not proposed unless the user clearly
expresses their own intent, plan, or goal (for example, “I want to…” or “I plan to…”).

## Assistant Memory Classification

Assistant proposals use the existing stored types; no schema migration is required:

- `preference` ? enduring likes, dislikes, choices, or settings.
- `personal_fact` ? stable personal facts, including owned hardware/setup or cautiously stated health facts; never diagnoses.
- `experience` ? completed or bounded personal events.
- `project_context` ? facts about projects, systems, workstreams, or technical setup.
- `relationship_context` ? relationships with people, pets, teams, or other social connections.
- `ongoing_situation` ? current unresolved or time-sensitive circumstances.
- `goal` ? intended outcomes or plans.
- `routine` ? repeated habits, schedules, or usual practices.

An explicit correction is classified as the corrected fact's underlying type and should identify the correction in its details. Ambiguous observations should produce no proposal.

## Interrupting Generation

Press Ctrl+C during a streamed response to stop that generation and return to the
assistant prompt. Ollama-backed JSON-schema tasks also use a streamed transport
internally, so participant/adventure/research candidate generation can be interrupted
without publishing a partial candidate. The partial response is not saved to
conversation history and does not produce a memory proposal, transcript, or event.
Closing the response requests cancellation but is not proof that the provider stopped;
check system/provider activity if resource use continues. Press Ctrl+C while waiting at
the input prompt to exit cleanly.

Ctrl+C during non-streaming memory-proposal extraction or its repair also returns
to the prompt. If the visible reply already completed, the CLI says
`Memory proposal generation interrupted. Completed reply kept.` The completed
recent-history pair stays; the interrupted proposal is not persisted or retried.
`context stats` records the completed chat and interrupted proposal separately.
Local capacity cleanup is not proof that Ollama stopped processing.

### Offline repair of the inspected Action Smoke registration

Only for the known Action Smoke orphan with its existing manifest/transcript and
no event log. Stop all StarFur assistant/server writers first; this helper is not
concurrent registry recovery and does not stop or inspect processes itself.
From the repository root, preview without writing:

```bash
python3 scripts/restore_action_smoke.py --root adventures
```

Only after a successful preview, explicitly apply:

```bash
python3 scripts/restore_action_smoke.py --root adventures --apply
```

Apply validates exact identity, declared roster/resources, transcript sequence,
and existing registry records; linked inputs, unexpected workspace files,
conflicting identities, and detected input changes fail closed. It backs up the
original registry plus existing manifest/transcript and the optional regular
`.transcript.write.lock` file into a private directory
under `adventures/_registration_backups/`, prints that location, and atomically
replaces only the registry with one added entry. Other records and story files
are preserved; a repeated successful repair is a no-op. Retain backups if an
error occurs. No automatic repair, new adventure, provider call, Core command,
event, memory, or general-purpose recovery endpoint is introduced.

The normal transcript lock file is preserved, backed up, and rechecked without
acquiring, deleting, or rewriting it. Its presence is not proof of an active
writer; stopping all StarFur writers remains a separate required step.

Copy only the pending source/docs manifest between checkouts; do not overwrite
WSL `adventures/` or `data/` with another checkout's runtime state.

## Assistant Memory Review

Start interactive Assistant Mode:

    python starfur.py assistant

### Session roleplay mode

The first roleplay control is deliberately session-local and does not create an
adventure database, replay history, or persistent story world:

    roleplay begin [optional title]
    roleplay status
    roleplay end

You may also use the clear casual phrases `let's roleplay` or `let's go on an
adventure`. Entering or leaving mode clears recent conversation context. While
active, Core marks eligible new memory proposals and explicit `remember this:`
requests with the explicit `roleplay` visibility scope. This is not automatic
classification: only an explicit active roleplay session can add that scope.

Relationship-meter scores are internal roleplay data. Normal in-character
replies describe them qualitatively; explicitly ask for meter or score
diagnostics to see raw values.

### Future adventure workspace registry

Prepare or inspect isolated CYOA workspace metadata with exact Core commands:

    adventure list
    adventure create <title>
    adventure inspect <title>
    adventure load <title>
    adventure refresh
    adventure resume <title>
    adventure begin <title>
    adventure restart fresh <new title>
    adventure restart established <checkpoint-id|label>: <new title>
    adventure session
    adventure status
    adventure events
    adventure event provenance <AE-######>
    adventure imports
    adventure import inspect <AI-######>
    adventure import bundles
    adventure import bundle create <title>: <AI-######> <AI-######> [...]
    adventure import bundle inspect <AB-######>
    adventure import bundle status <AB-######>
    adventure import map <AI-######> <C-###> <premise|state|relationship|knowledge|resource|exclude>
    adventure import mappings <AI-######>
    adventure import status <AI-######>
    adventure import commit premise <AI-######> <C-###>
    adventure import commit state <AI-######> <C-###> <key>: <value>
    adventure import commit relationship <AI-######> <C-###> <character> <dimension>: <value>
    adventure import commit knowledge <AI-######> <C-###> <character> <knows|believes|uncertain>: <fact>
    adventure import commit resource <AI-######> <C-###> <resource-id> <operation>[: <value>]
    adventure transcript
    adventure transcript record <user|narrator>: <text>
    adventure checkpoint <label>
    adventure checkpoints
    adventure checkpoint inspect <checkpoint-id|label>
    adventure corrections
    adventure retract <AE-######>: <reason>
    adventure state
    adventure state set <key>: <value>
    adventure correct state <AE-######> <key>: <value>
    adventure relationships
    adventure relationship set <character> <dimension>: <value>
    adventure correct relationship <AE-######> <character> <dimension>: <value>
    adventure knowledge
    adventure knowledge set <character> <knows|believes|uncertain>: <fact>
    adventure correct knowledge <AE-######> <character> <knows|believes|uncertain>: <fact>
    adventure participants
    adventure participant inspect <participant-id>
    adventure participant context <participant-id>
    adventure participant initiative status <participant-id>
    adventure participant action generate <participant-id> <trigger>: <completed user-turn text>
    adventure participant actions
    adventure participant action generation status
    adventure participant action record <TP-###>
    adventure resources
    adventure resource <resource-id> <operation>[: <value>]
    adventure correct resource <AE-######> <resource-id> <operation>[: <value>]
    adventure turn begin
    adventure turn status
    adventure turn generate <completed user-turn text>
    adventure turn generate transcript
    adventure turn generate all <completed user-turn text>
    adventure turn generate all transcript
    adventure turn generation status
    adventure turn candidates
    adventure turn review
    adventure turn mutations generate <completed user-turn text>
    adventure turn mutations generate transcript
    adventure turn mutation generation status
    adventure turn mutations
    adventure turn resources generate <completed user-turn text>
    adventure turn resources generate transcript
    adventure turn resource generation status
    adventure turn resources
    adventure turn inspect
    adventure turn remove <staged-event-number>
    adventure turn stage candidate <TC-###>
    adventure turn stage mutation candidate <TM-###>
    adventure turn stage resource candidate <TR-###>
    adventure turn stage <event-type>: <summary>
    adventure turn stage state <key>: <value>
    adventure turn stage relationship <character> <dimension>: <value>
    adventure turn stage knowledge <character> <knows|believes|uncertain>: <fact>
    adventure turn stage resource <resource-id> <operation>[: <value>]
    adventure turn commit
    adventure turn abort
    adventure record <event-type>: <summary>
    adventure pause
    adventure end
    adventure unload

    python starfur.py adventure-eval

`adventure create` writes only a local registry entry and manifest under
`adventures/<stable-id>/`. `adventure load` attaches that workspace to the
current conversation, clears its recent chat context, and reads at most eight
validated authoritative event summaries when its event log already exists. The
selection preserves the opening event plus high-value continuity facts and
recent state in chronological order; it is not necessarily the last eight.
`adventure refresh` explicitly rebuilds the mounted workspace from its current
authoritative log after another session has changed it. It clears recent chat
context and is unavailable while a staged turn exists, so it cannot silently
discard uncommitted drafts.
`adventure restart fresh <new title>` creates and mounts a fully isolated new
workspace. It preserves the previously loaded adventure unchanged and carries no
events, state, checkpoints, recent conversation, or roleplay session into the new one.
`adventure restart established <checkpoint-id|label>: <new title>` creates and mounts
an isolated child workspace from one verified checkpoint of the currently loaded
adventure. It copies only that authoritative event prefix and immutable resource
catalog, records its parent/checkpoint origin, and excludes later parent history,
parent checkpoints, recent conversation, and roleplay context. It is not a restore,
rewind, or mutation of the source workspace.
`adventure events` displays those bounded stored summaries without a model call.
`adventure event provenance <AE-######>` is a read-only audit of a generated
ordinary event's bounded generation ID, candidate ID, task/provider/model labels,
origin event count, and explicit transcript record references when used. It never
returns raw prompts, provider output, hidden context, or chain-of-thought.
`adventure imports` lists reviewed document selections staged for the loaded
workspace, and `adventure import inspect` displays one selected candidate set.
They are read-only source-review controls: staged imports do not establish
events, state, replay facts, or memories.
`adventure import bundles` lists optional user-authored groups of two or more
already staged document sources. Use `adventure import bundle create` to group,
for example, a `details.md` and exported conversation for the same adventure;
`adventure import bundle inspect` lists its source records. Bundles are
non-canonical organizational metadata, not an automatic import or prompt mount.
`adventure import bundle status` combines the read-only candidate mapping and
canonical-history audit for every source in one bundle; it cannot alter any
mapping, event, state, memory, or prompt context.
`adventure import map` records an explicit user-authored destination plan for
one staged candidate. `adventure import mappings` inspects the latest plan.
Mappings are not commits: they create no event, state, replay fact, or memory.
`adventure import status` is a read-only per-candidate audit: it shows the
current mapping and any canonical events committed from its prior mappings.
Mapping a candidate to `exclude` changes only that future plan; it never
retracts already recorded adventure events.
`adventure import commit premise` is the initial narrow canonical bridge: it
requires that exact candidate's current mapping to be `premise`, then records
one auditable `premise` event using the reviewed candidate summary/details.
It is idempotent for the same mapping. State, relationship, knowledge, and
resource mappings remain plans only until their separate typed commit paths exist.
`adventure import commit state` is the next typed bridge. It requires a current
`state` mapping but also requires the user to supply the validated state key and
value explicitly; the reviewed document is provenance, not authority to infer a
state mutation. It is idempotent for that mapping and exact typed value.
`adventure import commit relationship` likewise requires a current `relationship`
mapping and an explicit qualitative character/dimension/value. It never derives
numeric meters or a relationship from document prose.
`adventure import commit knowledge` requires a current `knowledge` mapping and
an explicit character-specific `knows`, `believes`, or `uncertain` claim. A
document does not make a belief objective world truth.
`adventure import commit resource` requires a current `resource` mapping and a
resource operation valid for the loaded adventure's immutable resource catalog.
The document cannot invent resources, bypass bounds, or expose hidden values.
`adventure transcript` displays optional presentation history kept separately from
authoritative events. `adventure transcript record` explicitly stores one bounded
user or narrator line; it never creates story state, replay facts, memories, or a
model request. After explicitly recording one adjacent `user` line followed by one
`narrator` line, `adventure turn generate transcript` may use that pair as bounded,
untrusted candidate-extraction input. It does not make the transcript authoritative,
stage a candidate, or write an event. Any incomplete or non-adjacent pair fails
closed. `adventure turn generate <completed user-turn text>` remains the direct
manual source path; `adventure turn generation status` reports bounded task outcome
and transcript record references when that explicit source path was used.
`adventure turn generate all` is the explicit paired convenience path: it runs the
ordinary and typed candidate tasks separately against the same bounded completed
turn, then displays their separate inboxes through `adventure turn review`. It
never merges their authority. If either request fails, both replacement inboxes
are cleared while unrelated manual staged drafts remain untouched. Before and
after each provider-latent generation, Core compares the mounted snapshot with
the durable event-log count; a cross-session story write rejects the candidates
until the user explicitly refreshes the adventure.
`adventure checkpoint <label>` creates a named immutable reference to the current
authoritative event-log prefix; `adventure checkpoints` lists those references; and
`adventure checkpoint inspect <checkpoint-id|label>` recomputes the verified prefix's
derived facts without changing the mounted session. A checkpoint is not yet a snapshot,
rewind, restore, or branch and cannot change story state.
`adventure corrections` is a read-only audit of active, superseded, and retracted event IDs.
It never calls a model. `adventure retract <AE-######>: <reason>` appends one explicit
Core-owned audit event that makes a currently active event stop affecting authoritative
projections; it never deletes history and cannot retract a retraction.
The four explicit `adventure correct` forms append one schema-v2 typed replacement for a
currently active state, relationship, character-knowledge, or resource event. They never edit
or delete history, infer corrections from narration, correct ordinary prose events, or resolve
contradictions. A correction must target the current active tip; use
`adventure corrections` to inspect its ID first.
`adventure state` displays the complete current authoritative state projected from
explicit state-change records. Prompt context uses a separate deterministic bounded
selection, so context limits never discard state. `adventure state set <key>: <value>` writes one
validated `state_change` event and refreshes that projection. Keys must use
lowercase letters, numbers, and underscores (for example `current_location`).
Core never extracts state from ordinary narration or model output.
`adventure relationships` displays complete qualitative character relationship
facts; prompt context uses a separate deterministic bounded selection. `adventure relationship set <character> <dimension>: <value>` records
one explicit `relationship_change` event, such as `adventure relationship set
Vespera trust: cautious`. Latest values are event-backed and rebuildable; Core
never assigns relationships from ordinary narration or a provider response.
`adventure knowledge` displays complete character-specific knowledge, beliefs,
and uncertainty; prompt context uses a separate deterministic bounded selection. `adventure knowledge set <character> <knows|believes|uncertain>:
<fact>` writes one explicit `character_knowledge` event, for example
`adventure knowledge set Vespera believes: the hatch is trapped`. A belief or
uncertainty is not automatically objective world truth; Core never derives it
from narration or a provider response.
`adventure participants` lists the workspace's declared adventure-local roster.
`adventure participant inspect <participant-id>` renders only that participant's
bounded event-backed perspective from the mounted adventure projections. A
participant is not an autonomous agent or a full assistant-memory instance:
persona and participant IDs are context labels, never permissions, and these
read-only controls cannot call a provider, schedule action, or create memories.

`adventure participant context <participant-id>` reports only selected shared
event, relationship, knowledge, and public-resource counts plus the rendered
view's character count. The displayed ceilings apply per category; the existing
`max_context_facts` policy limits shared event selection, not every category
combined. These are not model tokens or the full request budget. The report
contains no fact bodies, participant identities, namespace, or event references.
Whole facts are additionally fitted to the unchanged 12,000-character view
ceiling. Selection preserves existing category order (shared events,
relationships, knowledge, public resources) and item order. A fact that does
not fit is skipped intact; later smaller facts may still be selected. Views
already within the ceiling render identically. `Whole facts omitted for
character budget` counts only size omissions after subject/visibility filtering
and category caps, not hidden facts or full-history omissions. No canonical
fact is changed, summarized, or cut into partial text. This is not importance
ranking, full-request token budgeting, or a CPU/GPU guarantee.
Inspection uses the mounted snapshot without reading full history; run `adventure
refresh` separately to reload changes written elsewhere. Neither command grants
participant initiative, and usage inspection leaves pending/staged work intact.

`adventure participant initiative status <participant-id>` is a read-only
inspection of one declared policy and this session's current participant-action
pacing counters. It lists the eligibility decision for each declared trigger
and separately reports whether the story binding and matching staged turn are
active. Policy eligibility alone neither permits generation nor checks provider
readiness. The view exposes no private binding/turn identifier.
It does not schedule an initiative opportunity, call a provider, create a
proposal/transcript/memory/event, or make the participant autonomous. Its
pacing counters are session-local and reset when the assistant session restarts.

`adventure participant action generate <participant-id> <trigger>: <completed
user-turn text>` is an explicit, model-backed request for untrusted `TP-###`
action candidates. The model receives a versioned JSON data frame, not a
delimiter-based source block. Quotes, newlines, and command-shaped text stay
inside one untrusted turn value. UTF-8 validation and a 64,000-byte serialized
source-frame ceiling run before provider use; violations report `input_invalid`
with no candidate/state write or automatic retry. The existing turn/view and
profile limits remain unchanged. This is data framing, not prompt-injection
immunity, permission, or a full-prompt token/resource budget.

The request proposes only untrusted
action candidates for one roster participant. It requires an active staged
adventure turn, an active story session explicitly bound with `adventure begin
<title>`, and that participant's declared, eligible policy. A plain `adventure
load` remains useful for inspection/replay but cannot authorize participant
action generation. `adventure
participant actions` reopens only the session-local review output. Each candidate
summary appears as JSON-quoted/escaped `Proposed wording (untrusted)` beneath
its ID/action label. Even wording such as "Murr takes the key" is an untrusted
proposal, not a Core assertion of a completed action. Generation guidance asks
for proposed-next-step wording, but the parser does not guess grammar, rewrite
the summary, or change the declared action kind.

Participant-action review output belongs to one exact session-local story
binding. Ending roleplay, switching/unloading the workspace, or beginning a new
story session invalidates that review before it can be reopened or copied to a
transcript; regenerate under the current binding instead.
It also belongs to the exact staged turn that requested it. Aborting or replacing
that turn invalidates the review, including when generation finishes afterward;
the failure category is `staged_turn_binding_stale`. Draft edits within the same
staged turn preserve its request identity and do not independently expire review.

`adventure participant action generation status` reports bounded completed,
failed, or stale status without provider output. A candidate is not an action:
it cannot stage an event, create a transcript/memory, or run autonomously, and
there is no action-performance command in this slice. `adventure participant
action record <TP-###>` is the one explicit presentation exception: it copies a
currently reviewed candidate once together with its captured player-turn text
into the optional adventure transcript as one atomic noncanonical `user` then
`narrator` pair. It does not create an adventure event, change state, write
memory, establish initiative history, or perform a game-world action. That
explicit pair can later be supplied to the existing transcript-based candidate
review flow, which remains separately model-backed and review-only. For the
current loaded session only, a recorded participant transcript counts toward
that participant's declared cooldown and per-turn maximum; merely generating or
reviewing a candidate does not. These pacing counters reset after an adventure
remount or application restart.
`adventure turn` provides an explicit staged-event transaction for future
generated adventure turns. `adventure turn stage` keeps one ordinary validated
event draft in session memory only; the `state`, `relationship`, `knowledge`, and `resource`
variants stage one Core-validated structured fact. None alter prompt context or
the event log until `adventure turn commit` atomically appends the full batch;
the opaque Core request ID makes a matching completed-commit retry idempotent.
`adventure turn inspect` is the read-only pre-commit review of that staged batch;
hidden resource changes remain redacted. It never creates an event or changes a
projection.
`adventure turn candidates` displays only the current noncanonical, provider-untrusted
candidate batch for the loaded workspace. Candidates become stale after any authoritative
story write. `adventure turn stage candidate <TC-###>` requires an active transaction and
explicitly stages just that validated ordinary candidate; repeating the same candidate is a
no-op. Neither command creates candidates, calls a model, or writes an event.
`adventure turn review` is a read-only convenience view that renders the ordinary
`TC-###` and typed `TM-###` inboxes together after their separate explicit generation
requests. It does not generate, select, stage, commit, or make the channels share authority;
each remains independently stale-checked and must be staged explicitly.
`adventure turn resources generate` is a third, separate model task for the
first deliberately narrow generated-resource route. It can propose only `set`
operations on declared **public enum** resources and only one of each resource's
finite catalog values. It creates a distinct `TR-###` review inbox; inspect it
with `adventure turn resources` (or the combined read-only `adventure turn
review`) and explicitly stage one with `adventure turn stage resource candidate
<TR-###>`. The full immutable catalog plus current and staged state are still
revalidated at staging. Hidden IDs/current values, non-enum resources, numeric
or inventory operations, and automatic staging remain unavailable.
Like the ordinary and typed routes, `adventure turn resources generate transcript`
accepts only the latest explicitly recorded adjacent `user` then `narrator`
pair as bounded untrusted source input; it does not make that transcript
authoritative.
`adventure turn mutations generate` runs a separate, explicit model task that may
propose only typed `state_set`, `relationship_set`, `knowledge_set`, or
`resource_change` mutations. Its `TM-###` inbox is distinct from ordinary `TC-###`
events; `adventure turn mutations` is read-only and `adventure turn stage mutation
candidate <TM-###>` still requires an active staged turn. A selected resource proposal
must additionally validate against the loaded adventure's immutable resource catalog
and current/staged resource state. No generated candidate is automatically staged or
persisted.
When the selected local route implements Core-owned structured output, ordinary
and typed generation receive their separate portable structural JSON Schemas as
conformance guidance. Core still independently validates every candidate's
closed fields, bounds, vocabulary, and version, and a failed structured request
never falls back to an unconstrained second model call. The current portable
typed schema admits only text-valued state, relationship, and knowledge changes;
it rejects generated `resource_change` candidates until a catalog-shaped resource
schema has its own validation and smoke-test gate.
`adventure turn remove <staged-event-number>` discards exactly one inspected
draft while retaining the rest of the session-local batch. It is not a canonical
event deletion; no stored history exists until the remaining batch is committed.
`adventure turn abort` discards staging, and a mount change also discards it.
The direct state, relationship, knowledge, and resource commands remain documented
immediate-write alternatives.
`adventure` is a reserved Core command namespace. Exact documented forms run as
shown; malformed or unknown `adventure ...` input, including a pasted leading
`/` or `\\`, returns deterministic Core
guidance and never falls through to model generation, memory proposals, chat
history changes, or adventure writes.
`python starfur.py adventure-eval` runs only checked-in, deterministic adventure
integrity fixtures. It opens no provider, production memory, or live adventure
workspace; the current suite measures event-backed projections, generic resource
boundaries, bounded replay, and repeatability.
Generic adventure resource declarations remain scenario/package data. With a
declared catalog, `adventure resource <resource-id> <operation>[: <value>]`
explicitly validates and appends one generic resource operation; its `adventure
turn stage resource ...` counterpart remains session-local until commit. Plain
text values are accepted for text-like resources; use JSON for booleans, numbers,
or structured inventory values such as `["brass_key", 1]`. `adventure resources`
displays only public values. Hidden values and their event summaries never enter
normal model context or read-only inspection.
While a workspace is mounted, numeric relationship-meter wording in retrieved
`relationship_context` memories is redacted before normal narration unless the
user explicitly asks for a meter, score, or internal diagnostic. This changes
only prompt presentation; stored records and `context stats` remain intact.
`adventure record` is the initial explicit Core-owned write path; it requires a
loaded workspace and one of: `choice`, `discovery`, `promise`, `lie`,
`relationship_change`, `emotional_transition`, `state_change`,
`unresolved_hook`, `character_knowledge`, `inventory_change`, or
`location_change`.
`adventure resume <title>` is an exact load alias that does not begin roleplay
automatically. `adventure pause` ends the mounted adventure/active roleplay
session while preserving its stored event log. `adventure end` does the same
immediately; `end story now` is its exact Core-owned alias. Neither deletes,
archives, resets, or changes an adventure workspace.
`adventure begin <title>` is the explicit story-session entry point: it loads
one existing workspace and starts roleplay with that workspace title as its
session label. It creates no workspace or event and cannot infer a story from
ordinary chat.

Loading a *different* workspace with `adventure load <title>` ends any active
roleplay session before the new workspace is mounted. This prevents a roleplay
label and its fictional context from silently crossing into another adventure;
use `adventure begin <title>` to load and bind the new story session explicitly.
Likewise, `adventure unload` ends a currently active roleplay session while
leaving the stored workspace unchanged.

`adventure session` is a read-only lifecycle view showing the active persona,
loaded workspace, session-local roleplay label, whether its private Core story
binding is active, branch origin when present, and whether a turn is staged. A
matching roleplay label alone is not a story binding. It does not reveal
prompts, narrative event text, binding identifiers, or private persona runtime
data.
This slice never captures narration, automatically creates events, starts
roleplay, writes shared assistant memory, runs a replay engine, or creates an
adventure database/index. A duplicate normalized title is rejected; future
resume controls will be explicit rather than silently creating another world.

`what is loaded?` is a read-only conversational alias for `adventure status`.

**Local Assistant CLI only:** explicit `remember:`, `forget:` (including the
`this:` forms), memory and proposal management, and bulk confirmation operate
on the operator's legacy domain. These commands do not enroll a private chat
or grant a persona access. Shared chat/API management requests are refused
even with a conversation ID. Ordinary shared chat also skips automatic recall
and proposal extraction. These restrictions do not secure other API routes.

Review pending proposals in the local CLI:

    proposal list
    proposal inspect <id>
    proposal approve <id>
    proposal reject <id>
    proposal approve all
    proposal scope <id> <scope|type-derived>

`proposal approve all` previews all pending proposals in the active domain and shows low-confidence warnings. Only the next local operator command can confirm with exactly `approve all`; another local command cancels. Shared confirmations are refused. Approval preserves normal provenance and reports individual results.

Inspect approved memories:

    memory inspect <M-###>
    memory scope <M-###> <scope|type-derived>

List or search active memories in the current domain:

    memory list
    memory search <query>

Soft-forget an active memory by title/summary or compact reference:

    forget this: <memory title>
    forget this: M-###

User-facing references are compact (`M-001` for memories and `P-001` for proposals). Legacy numeric IDs remain accepted for compatibility.

Approval is not automatic by default. Rejected proposals remain in history, and approving a proposal twice is refused.

---

## Lore Review

Review pending lore proposals:

    python -m pipeline.review_proposals

Review controls:

    A = Approve
    E = Edit
    R = Reject
    S = Skip
    Q = Quit

---

## Annotation Testing

Inspect Qwen annotations without creating proposals:

    python -m pipeline.inspect_annotations

The source document is currently configured inside:

    pipeline/inspect_annotations.py

This is temporary. A future StarFur CLI command will accept the
document path directly.

---

## Chroma / Canon Ingestion

Run incremental canon ingestion:

    python -m pipeline.ingest

Do NOT use:

    python pipeline/ingest.py

Pipeline modules use package-qualified imports and should be run
with `python -m`.

---

## Python Checks

Compile StarFur:

    python -m compileall -q pipeline starfur.py

Compile one module:

    python -m py_compile pipeline/annotator.py

---

## Git

Check repository state:

    git status

Stage changes:

    git add .

Commit:

    git commit -m "Commit description"

Recent commits:

    git log --oneline --decorate -5

---

## SQLite

Open the StarFur database:

    sqlite3 data/starfur.db

Show tables:

    sqlite3 data/starfur.db ".tables"

Show entity schema:

    sqlite3 data/starfur.db ".schema entities"

Show confirmed entities:

    sqlite3 -header -column data/starfur.db \
    "SELECT id, canonical_name, entity_type, status FROM entities;"

Show proposals:

    sqlite3 -header -column data/starfur.db \
    "SELECT id, proposed_name, proposed_entity_type, status FROM proposals;"

Show appearances:

    sqlite3 -header -column data/starfur.db "
    SELECT
        e.canonical_name,
        a.source,
        a.scene_index,
        a.chunk_index
    FROM appearances a
    JOIN entities e ON e.id = a.entity_id
    ORDER BY e.canonical_name, a.source, a.chunk_index;
    "

---

## Current Architecture

Permanent canon:

    canon/

Structured memory:

    data/starfur.db

Semantic memory:

    ChromaDB

Local inference:

    Ollama

Startup model default:

    config/assistant.json -> chat_model (currently qwen3:8b)

The interactive `model use` command can override this for the current session only.

Main CLI:

    starfur.py

---

## Planned Commands

These do NOT exist yet.

    starfur sync

Automatically process new and changed canon.

    starfur review

Review pending lore proposals.

    starfur inspect <file>

Inspect annotations without modifying memory.

    starfur rebuild

Reconstruct generated databases from canonical Markdown.

    starfur commands

Display this command reference.

Eventually the CLI should be installed so commands become:

    starfur status
    starfur sync
    starfur review
    starfur entity "Ceph"

rather than requiring `python starfur.py`.

---

## Design Rule

Canonical Markdown is intended to become the durable source of truth.

SQLite and Chroma should ultimately be rebuildable from:

    canon/

plus StarFur source/configuration.

## Sync

Synchronize StarFur's canon, semantic memory, and structured memory:

    python starfur.py sync

Sync automatically skips unchanged manuscript files and embeddings.


## RAG Testing

Start the interactive StarFur canon RAG:

    python -m pipeline.rag


## Performance Testing

Time an annotation test:

    time python -m pipeline.inspect_annotations

Planned: automatic performance logging and:

    python starfur.py perf


Assistant proposal inspection:

    proposal inspect <id>

Displays a domain-scoped proposal, identity, lifecycle, and oldest-first evidence without changing state.


    memory inspect <M-###>

Displays a domain-scoped canonical memory and evidence linked during proposal approval. Legacy memories may show no recorded evidence provenance.


    python starfur.py assistant-context "query" [--domain personal] [--limit 8] [--explain]

Displays deterministic ranked active canonical assistant memories and scoring reasons without invoking the chat model.


    python starfur.py retrieval-eval

Runs the checked-in retrieval benchmark against a temporary SQLite corpus and reports top-1/top-3 hit rate, irrelevant results, repeatability, and failures.


    python starfur.py retrieval-eval --strategy deterministic|semantic|hybrid

Semantic and hybrid strategies require explicit temporary Chroma dependencies; deterministic remains the default chat/evaluation path.


Semantic retrieval evaluation uses only a temporary fixture Chroma collection with injected embeddings; production collections are never opened by the benchmark.


Conversational memory explanations such as “Why do you remember that?” are disabled pending private audience and transport checks. Use `memory inspect <id>` in the trusted local terminal for direct operator inspection without model generation.


Interactive `assistant` responses stream incrementally in the terminal while the complete response remains buffered for history and proposal processing.


### Assistant Context Assembly

Assistant prompt construction is deterministic and read-only. The context layer combines the configured persona, its bounded presentation-only runtime state, and engine policy with already-retrieved active memories (including each selected memory's non-empty details), the bounded recent conversation window, and the current user message. It does not retrieve memories, write data, call a model, summarize history, or apply token budgeting. When a selected memory directly answers a question, engine policy requires the factual answer first; persona warmth may follow. `context stats` reports the same plan's bounded size/accounting metadata. It also reports measured phase timings (prompt build, retrieval, association, provider, proposal, and total turn) and an estimated completion-token count. Timing values are diagnostics only and are not used for routing or budgeting.

Assistant chat now reaches Ollama through a narrow `ChatProvider` adapter. Routed specialists may instead implement only the smaller completion contract; model discovery and health probing remain optional provider-owned capabilities. Core normalizes complete responses and streamed text fragments through a provider-neutral text-only contract before chat, document annotation, or adventure extraction use them; raw provider payload shapes do not become application contracts. This does not change the installed-model commands or Ollama configuration; it establishes the provider boundary used by future LM Studio, hosted, and specialist-capability adapters. The assistant remains responsible for prompt/context assembly, streaming state, memory proposals, and diagnostics.


    context stats

Interactive assistant command that displays the bounded diagnostics snapshot for the latest completed or interrupted conversational turn: model/provider, typed task-route summaries, persona/runtime-state/policy sizes, prompt and response character counts, estimated token counts, recent-context size, selected memory IDs with deterministic scores/reasons, per-persona shared-memory visibility decisions, latency, stream first-token timing, and proposal outcome. Route summaries show only task ID, selected provider/model, configured-fallback marker, and a closed outcome such as submitted, completed, unavailable, failed, or stream-cancelled; they never expose prompts, raw provider output, memory content, or provider payloads. The command is read-only: it does not invoke a model, query/write memory stores, or retain raw prompts/conversation text.


Hidden development reset (not shown in normal help):

    python starfur.py factory-reset --all --confirm

Requires typing `StarFur Factory Reset`; creates a SQLite backup and scopes deletion to assistant memory plus the configured semantic collection. Production reset additionally requires `--allow-production-reset`.


Hidden development restore:

    python starfur.py factory-restore

Lists timestamped backups, asks for a backup selection, and requires typing `StarFur Factory Restore`. Current data is safety-backed up before replacement.


### Shared runtime diagnostics

The local API exposes the bounded, read-only diagnostics snapshot at `GET /v1/starfur/diagnostics` (with the same bearer token as the other endpoints). It reports provider configuration and whether health was probed, active/startup model, capability manifest fingerprint and IDs, fallback state, lifecycle readiness, and the latest recorded turn timings plus its bounded task-route trace. Its `routing` section is a passive preview of whether configured task profiles would be routable through the current provider status; it does not switch, probe, or call a provider. Normal diagnostics never call Ollama or read/write memory stores. To explicitly run one non-generating provider availability probe, use `GET /v1/starfur/diagnostics?probe=provider`; it reports only health status, timestamp, model count when available, and a bounded error message.

`GET /v1/starfur/persona-runtime` returns the active conversation's bounded persona-runtime snapshot for future dashboard, TUI, and apartment presentation. It includes public identity/trait/state metadata and local record counts only. It does not call a model, seed a persona state, reveal prompts or raw evidence, modify memory stores, or edit configuration. `GET /v1/starfur/resident-snapshot` additionally includes the last completed turn's bounded task-route summary, aggregate configured/routable/unavailable route counts, a passive sanitized optional-sandbox status, and aggregate session-local tool lifecycle counts. These are informational only. Tool counts reveal no request IDs, arguments, files, resources, grants, approvals, audit events, results, artifacts, or backend details. Snapshot polling does not probe, install, enroll, connect, authorize, approve, dispatch, cancel, or execute.
## Capability-aware assistant explanations

StarFur Core owns a structured capability manifest rather than placing feature knowledge in persona files. During ordinary conversation no capability block is added. Explicit questions such as `What can you do?` receive the current public capability manifest; narrowly named features such as memory proposals or model switching receive only matching capability entries. Persona controls presentation, while Core remains authoritative for what is currently supported. This does not expose private databases, hidden reasoning, or unregistered future features.
Proposal review commands require an identifier: proposal inspect <id>, proposal approve <id>, or proposal reject <id>. proposal approve all remains the explicit batch flow.

Direct proposal-help questions such as How do I approve new memories? receive Core-owned syntax so persona responses cannot invent or omit proposal IDs.

## Direct Command Help

Questions such as How do I search memories?, How do I show context diagnostics?, or How do I select a model? return Core-owned, exact command syntax rather than model-generated instructions. list models is an accepted alias for model list.

Persona Runtime diagnostics:

    persona inspect

This is read-only and shows bounded state metadata plus derived behavior controls without displaying the full persona prompt or changing runtime state. Normal chat receives the same Core-provided presentation-only behavior guidance; it cannot override engine policy, factual grounding, provenance, commands, or permissions.

`persona assets` shows only declared visual-state names from the active persona package's manifest. It never exposes package-relative paths, opens files, or loads assets.

Resident apartment activity:

The public Murr placeholder is stock art only. A configured custom idle image cannot replace it; absent or changed stock art falls back to the generic visual.

Open the bundled `/starfur/apartment` route on the StarFur server you want to view. The token is used only for that server's same-origin snapshot and explicit Ambient Presence toggle; redirects are refused. To change servers, open that server's apartment page.

On direct loopback with a configured API key, use **Ambient Presence: Off** to opt into quiet authored visual cues. Click again for Off. It expires after 15 minutes and ends on persona switch, conversation eviction or server restart. Closing the tab stops polling but does not guarantee immediate revocation; use Off for that. No model, perception, memory writes or server timers.

Click Connect after changing the token or conversation. An edit clears the previous view and stops refresh until reconnect; authentication refusal also stops polling. Turning refresh off hides the timed look without turning Ambient Presence off. Resuming requests a fresh snapshot, not the missed cues. Leaving the page clears the tab's token.

    resident status
    resident action <idle|resting|reading|working|waiting|chatting|adventuring>
    resident action clear
    resident routine preview <0|1|2|3>

This is an exact Core-owned, persona-local, restart-ephemeral presentation state. It does not start work, call a provider, change memory, or imply autonomous activity. `resident action clear` restores the Core default `idle` state. The apartment dashboard may show the action even when no matching authored animation is installed yet.

`resident routine preview 1` previews resting and `resident routine preview 3` previews reading when the resident is at Core-default idle; slots 0 and 2 are silent. An explicit action suppresses cues. Preview assumes presence enabled, quiet mode off, and no foreground work for the fixture only. It does not enable Ambient Presence, change the displayed action, call a provider, or start a timer. Send the command as a separate message.

### External document annotation resilience

`POST /v1/starfur/documents/annotate` processes chunks independently. Invalid or empty annotation output is retried up to three times; later attempts tell the provider to return only a JSON object or `{"proposals": []}`. A partially successful response remains reviewable and includes a bounded `failures` list with chunk ID, ordering metadata, attempt count, and `invalid_annotation_output`; failed chunks do not create proposals or persist source text. Re-annotate a source later to retry failed chunks.

### External document candidate identity

Each reviewed document candidate has stable provenance derived from its source chunk plus candidate ordinal. Multiple valid facts extracted from one chunk therefore become separate pending proposals when explicitly handed off; repeating the same `C-###` handoff remains idempotent and returns `duplicate_evidence` rather than creating another proposal.

### Approved document retrieval

A reviewed document candidate affects assistant chat only after normal proposal approval. The resulting active assistant memory participates in the same deterministic, domain-scoped retrieval as other approved memories. Context and context stats may label it as an `approved external document`; they do not expose raw uploaded text, source IDs, or chunk identifiers. Pending, rejected, and forgotten document-derived records are not retrievable.

### Retrieval benchmark

`python starfur.py retrieval-eval` runs the deterministic fixture benchmark against a temporary SQLite database. Results now include `benchmark_version`, strategy, per-case expected/returned IDs, Recall@K, Precision@K, irrelevant-result count, and repeatability. It does not read or mutate production memory/Chroma.

### Benchmark manifests

`pipeline/benchmark.py` provides the first metadata-only benchmark layer. `BenchmarkRunManifest` records workload, architecture fingerprint, provider/model/quantization, context size, seed, hardware, and run identity. `build_scaling_plan()` creates same-workload/different-model plans without invoking providers or touching production data.

### Explicit benchmark result recording

`retrieval-eval` remains read-only by default. To append its temporary-fixture result to a local, privacy-bounded JSONL ledger, opt in with a path:

    python starfur.py retrieval-eval --record-ledger data/experiment_ledger.jsonl --run-id retrieval-baseline-001 --git-commit <commit> --hardware-profile "RTX 4070"

The ledger stores versioned manifest metadata, expected/returned fixture memory IDs, retrieval scores/reasons, aggregate metrics, and pass/fail results. It deliberately rejects raw prompts and responses, and does not read production assistant memory or Chroma.

Adventure-turn benchmark results use the same opt-in ledger and keep the pipeline outcomes separate: generation completion, candidate validation, Core-use/staging, and canonical commit are recorded as bounded counts and rates. Turn text, provider payloads, and narrative prose are never retained by this result schema. This distinction lets a failed model response be measured separately from a successful Core commit or final narration-quality review.

`python starfur.py adventure-turn-eval` runs the deterministic C3 orchestration fixture suite in temporary adventure workspaces. It tests valid candidate review/stage/commit, explicit no-change output, invalid envelopes, and stale-origin rejection without invoking a model or touching an installed adventure. Add `--record-ledger <path>` to retain the bounded outcome record.

### Participant lifecycle regression benchmark

    python starfur.py adventure-participant-eval
    python starfur.py adventure-participant-eval --record-ledger /tmp/starfur-participant-smoke.jsonl --run-id participant-smoke-001

This runs eleven `adventure-participant-lifecycle-v2` fixtures through real session
commands in temporary workspaces, using synthetic responses only. Cases cover
review-only and no-action output, once-only user/narrator transcript pairs,
pacing, interruption/capacity recovery, stale origin, and malformed envelopes,
plus missing story bindings, binding end/replacement during generation, and
explicit fresh-request recovery. The v2 version/fingerprint distinguishes the
expanded suite from historical seven-case v1 evidence; prior records remain
unchanged.
Each run repeats the suite to measure determinism. No API server, key, Ollama,
Chroma, production memory, or installed adventure is accessed. The optional
ledger record contains closed labels/counts and an internal fixture manifest;
`--git-commit` and `--hardware-profile` may add explicit run metadata. It is not
a live-model quality or verified-stop benchmark. Default runs append nothing.

### Task/provider profiles

Set the top-level `provider_mode` in `config/assistant.json` to `"ollama"`
(the default) or `"disabled"`. Disabled mode starts the local resident,
persona runtime, Core commands, and read-only dashboard without routing any
generation or annotation work. It reports the provider as unavailable instead
of silently selecting a fallback. It is intended for offline resident use and
provider-free smoke tests; switch back to `"ollama"` to enable the configured
local model again. This is fail-closed: a disabled session rejects injected
chat adapters and provider registries instead of allowing dependency wiring to
silently restore generation.

`config/assistant.json` may declare validated `task_profiles` for workloads such as `assistant_chat`, `assistant_proposal`, `adventure_turn_generation`, `document_annotation`, `coding`, `vision`, and `image_generation`. A profile may declare a provider label, model, bounded generation settings, context size, output ceiling, fallback task name, workload label, and an optional `model_keep_alive_seconds` request. For Ollama, a configured residency value is forwarded as `keep_alive`; omitted values preserve Ollama's default behavior. It is a request rather than a measured guarantee that memory was released. Profiles do not construct or probe providers. Normal session chat, proposal extraction, and generated-adventure-turn calls now form a deterministic route from bounded provider status and submit it through one already-injected chat adapter. The route is chosen before the request; a provider failure never triggers an implicit second request or model fallback.

The stock interactive profiles set 8192/4096-token contexts and
`max_output_tokens` to `1024` for normal assistant chat and `256` for proposal
extraction. The stock balanced adventure profiles likewise request `512`
tokens for ordinary-event candidates and `256` for typed mutation/resource
candidates. These are conservative local defaults for foreground usability;
users may adjust an explicit profile value within the validated configuration
bounds. Earlier live replies cut off at both tested normal-chat ceilings;
the contribution of reasoning versus visible output was not measured. The
narrower structured and proposal tasks remain at their smaller ceilings.

A profile may additionally set `"model_thinking": false` or `true`. Omission
or `null` preserves the provider default. This is separate from `options`:
the Ollama adapter forwards it as top-level `think`, only after declaring
support for that control. Other adapters without that declaration fail before
provider use. An installed model/server may still reject the request; there is
no implicit retry or fallback. The stock `assistant_chat` profile sets it to
`false`; the stock `adventure_participant_action_generation` profile also
requests `false`, retaining its 4096 context, 256 output, and `keep_alive=0`.
Other structured workloads retain their configured/provider defaults. The
installed participant default passed its focused WSL compatibility smoke with
both review-only and valid no-action output. This is not a speed, quality,
resource-enforcement, or verified-stop guarantee for other models/servers.
Named reasoning levels are not supported by this initial boolean
contract. See the [Ollama chat API](https://docs.ollama.com/api/chat).

`routing status` includes `thinking=off`/`on` for an explicitly configured
profile without probing a provider. After normal chat, `context stats` reports
the bounded finish reason: `stop`, `length`, `unknown`, or `not_reported`.
When the provider reports `length`, the local CLI adds a separate output-limit
notice, the turn is `output_limited`, and memory-proposal extraction is skipped.
Partial answer text remains visible conversation history, but StarFur never
continues or increases the budget automatically. JSON and SSE chat responses
report `finish_reason: "length"`; a missing/unknown provider reason becomes
`null`, not an invented `stop`. Core-owned deterministic controls report `stop`.
Ollama schema-constrained results and document annotation reject a reported
output limit even when the text looks like complete JSON. No thinking text or
raw provider metadata is exposed by these contracts.

Adventure ordinary/typed/resource/participant generation status and trusted
local research failures distinguish a reported structured output limit as
`provider_output_limit`. Such a result is rejected before JSON/task validation,
even when it looks complete: no candidate, transcript, event, research review,
memory, or learning record is published. This is separate from malformed output
and a transport failure. There is no automatic retry, continuation, budget
increase, or fallback; local capacity is released, which is not verified proof
that a remote provider stopped. Legacy unreported completion status retains the
existing strict task-validation path rather than an invented natural stop.

### Pasted commands and real context diagnostics

Send each Core command as its own message. A single multiline message containing
an unquoted command-shaped line is rejected in full with guidance before any
command, retrieval, model call, or document extension runs. StarFur does not
automatically split or execute a pasted batch. This includes multiline control
payloads: use a single-line control request. Ordinary multiline prose remains
supported; quote command examples or use fenced code blocks to discuss them.
Some terminals deliver pasted lines as separate `input()` requests rather than
one multiline message; each separately delivered request still runs normally.

`context stats` returns the existing bounded Core snapshot. Whole-message
read-only aliases are `show context stats`, `show me context stats`,
`display context stats`, `show context diagnostics`, `show me context diagnostics`,
`display context diagnostics`, `show current context stats`, `show my context stats`,
`what are my context stats`, `what are my current context stats`, and
`what are the current context stats` (case-insensitive, optional trailing `?`).
They call no model and report explicitly when no snapshot is available. A valid
request other than exact `approve all` still cancels an outstanding bulk
confirmation; an ambiguous multiline request is rejected before that flow and
does not consume or clear confirmation.

Model-written statistics in ordinary chat or quoted examples are not actual
Core diagnostics. This boundary prevents explicit controls from becoming model
prompts; it does not claim to verify or filter arbitrary generated prose.

Document annotation has its own bounded content-validation policy: the configured `document_annotation` profile may receive two attempts for a chunk, then an explicitly configured `document_annotation_fallback` profile may receive one attempt only when the primary output remained invalid. The current stock configuration uses Qwen3 8B alone for all three bounded attempts. It is classified as `background`, so manual Focus Mode defers a new annotation request before any model call; it does not unload between chunks. Phi-4 Mini remains an explicit benchmark/experimental model rather than an automatic intake fallback, because the first public quality runs produced schema-valid empty output with zero expected-fact recall. A valid empty proposal list ends the sequence normally. Annotation results expose only model labels, bounded attempt counts, and whether fallback ran; no provider output is retained. Both paths remain review-only and create no memory until the existing explicit review/approval flow.

After an explicit annotation request, record its bounded reliability outcome without retaining source text, review IDs, candidates, prompts, or provider output:

    python starfur.py annotation-eval-record \
      --primary-model qwen3:8b --primary-attempts 3 \
      --fallback-attempts 0 \
      --chunks 1 --failed-chunks 0 --candidates 3 \
      --record-ledger data/experiment_ledger.jsonl

Use the `execution` object returned by `/documents/annotate` for the exact model labels, attempt counts, fallback use, and `elapsed_ms` latency value. The reliability benchmark fingerprint identifies the bounded-validation contract; the recorded model and attempt fields, rather than a hard-coded primary/fallback label, identify the observed route. A valid empty candidate list is still a successful reliability result; fact quality remains a separate reviewed benchmark concern.

Compare all recorded annotation observations without reading source documents or model output:

    python starfur.py annotation-eval-report --ledger data/experiment_ledger.jsonl

The report shows reliability and extraction quality separately: a schema-valid
empty candidate list can pass reliability but correctly fail quality recall.

For checked-in quality fixtures, save a standard (non-progress-streaming) API
annotation response locally, then score only its structured candidates. The
ledger receives recall, precision, false-positive, missed-target, and optional
latency counts—not candidate wording or source text:

    python starfur.py annotation-quality-eval \
      --response /tmp/qwen-model-comparison.json \
      --case model-comparison-facts \
      --primary-model qwen3:8b \
      --record-ledger data/experiment_ledger.jsonl

Run the checked-in public fixture directly against one installed Ollama model.
This is an explicit provider call, but it creates no review, proposal, memory,
or semantic entry:

    python starfur.py annotation-quality-run \
      --model phi4-mini:latest \
      --record-ledger data/experiment_ledger.jsonl

An `assistant_chat` profile model establishes Assistant Mode's startup default; later `model use` selections still control chat and proposal calls for that session. Document annotation may use its own configured model. If a profile names a provider other than the already active provider, StarFur fails clearly rather than silently substituting a backend.

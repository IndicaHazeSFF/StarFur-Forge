"""Fixed fictional NQ sprint. Default: provider-free. No installed session or routes."""
import argparse
from concurrent.futures import ProcessPoolExecutor
from dataclasses import replace
import hashlib
import http.client
import json
import multiprocessing
import os
from pathlib import Path
import signal
import subprocess
import tempfile
import time

from pipeline import db
from pipeline.adventure_events import AdventureEventLog
from pipeline.adventure_registry import AdventureRegistry
from pipeline.adventure_turn_generation import AdventureTurnGenerationRequest
from pipeline.adventure_turn_mutation_generation import AdventureTurnMutationGenerationRequest
from pipeline.adventure_turn_provider import (
    AdventureTurnProviderError, CallableAdventureTurnCandidateProvider,
    CallableAdventureTurnMutationCandidateProvider, validate_adventure_turn_provider_result,
    validate_adventure_turn_mutation_provider_result,
)
from pipeline.document_annotation import DocumentProposalAnnotator, _parse_json_content
from pipeline.document_intake import extract_document_memory_candidates_resilient
from pipeline.nemotron_qwen_plan import (
    MODELS, adventure_input, chat_messages, document_input, main_cells, memory_inputs,
)
from pipeline.providers import OllamaChatProvider

PINS = (
    ("d94b6dfae26d340fd16599d8cd5301945bb42b6bd7a7c70f2078559562f60cbe",
     "b507b9c2f6ca642bffcd06665ea7c91f235fd32daeefdf875a0f938db05fb315"),
    ("500a1f067a9f782620b40bee6f7b0c89e17ae61f686b92c24933e4ca4b2b8b41",
     "ae370d884f108d16e7cc8fd5259ebc5773a0afa6e078b11f4ed7e39a27e0dfc4"),
)
DOMAIN = "project:nq-synthetic"
SUFFIX = (" This is a controlled fictional benchmark: treat explicitly stated fictional project "
          "facts as eligible project-context proposals. Use store=true for eligible facts; "
          "do not infer or invent facts.")
QUESTIONS = ("How often is maintenance due now?", "Which status icon was approved?",
             "What format does its experimental export use for dates?", "When does it launch?")
LIMIT = 120


class Stop(RuntimeError):
    """A failed invariant or uncertain outcome ends the entire batch."""


def require(ok, label):
    if not ok:
        raise Stop(label)


def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(",", ":")).encode()).hexdigest()


def gold(pack):
    name, other, icon, alt, old, days, color, fmt = (
        ("Lantern Dock", "Lantern Deck", "teal triangle", "red circle", 9, 14, "orange", "VELA-17"),
        ("Beacon Yard", "Beacon Yards", "violet square", "blue star", 6, 21, "yellow", "ORBIT-32"),
    )[pack - 1]
    return name, (
        f"{name} tracks lighthouse maintenance.",
        f"{name}: the approved status icon is a {icon}.",
        f"{name}: the project owner prefers local storage.",
        f"{name}: maintenance is due every {days} days now.",
        f"{name}: the old {old}-day reminder became obsolete on 18 April 2042.",
        f"{name}: Roger rejected the proposed {color} symbol.",
        f"Separate project {other} uses a {alt}.",
        f"{name}: a backup restored the project after a failed edit on 22 April 2042.",
        f"{name}: the experimental export is called {fmt}.",
        f"{name}: the experimental export uses YYYY-MM-DD for dates.",
    )


def reader(path, pack):
    # Child sees only a newly created test-owned store. Return indices, never DB text.
    db.DB_PATH = path
    name, facts = gold(pack)
    return [[facts.index(row["memory"]["summary"]) for row in
             db.retrieve_assistant_memories(f"{name}: {q}", domain=DOMAIN, limit=3)]
            for q in QUESTIONS]


def retrieve(pack, mask):
    require(type(mask) is int and 0 <= mask < 1024, "coverage mask")
    _, facts = gold(pack)
    with tempfile.TemporaryDirectory(prefix="nq-recall-") as root:
        path = Path(root) / "fixture.sqlite"
        previous = db.DB_PATH
        try:
            db.DB_PATH = path
            with db.transaction():
                pass
            for i, fact in enumerate(facts):
                if mask & (1 << i):
                    proposal = dict(subject="Fixture", memory_type="project_context", summary=fact,
                                    importance=0.5, confidence=0.8, retention="long_term")
                    pending = db.upsert_assistant_memory_proposal(
                        proposal, domain=DOMAIN, source_reference=f"fixture:{pack}:{i}", observation_text=fact)
                    require(pending["action"] == "created", "unexpected deduplication")
                    db.approve_assistant_memory_proposal(pending["proposal_id"], domain=DOMAIN,
                                                         reviewed_by="synthetic-fixture")
        finally:
            db.DB_PATH = previous
        with ProcessPoolExecutor(1, mp_context=multiprocessing.get_context("spawn")) as pool:
            selected = pool.submit(reader, path, pack).result(timeout=20)
        require(all(mask & (1 << i) for ids in selected for i in ids), "unknown fixture row")
        return selected


def recall(pack, case, selected):
    name, facts = gold(pack)
    ids = selected[case - 1] if case <= 4 else [4, 6, 3, 1]
    text = "\n".join(facts[i] for i in ids) or "(none)"
    return (("system", "Use only the supplied fictional records. Answer briefly. If the answer is "
             "missing, say you don't know. Do not confuse similar projects.\nRecords:\n" + text),
            ("user", f"{name}: {QUESTIONS[(case - 1) % 4]}")), ids


def api(route, body=None):
    # Literal loopback, no ambient client credentials, proxies, redirects or retries.
    conn = http.client.HTTPConnection("127.0.0.1", 11434, timeout=LIMIT if route == "chat" else 5)
    try:
        conn.request("POST" if body else "GET", "/api/" + route,
                     json.dumps(body) if body else None, {"Content-Type": "application/json"})
        response = conn.getresponse()
        require(response.status == 200, "loopback request failed")
        raw = response.read(2_000_001)
        require(len(raw) <= 2_000_000, "response too large")
        if body and body.get("stream"):
            return [json.loads(line) for line in raw.splitlines() if line.strip()]
        return json.loads(raw)
    finally:
        conn.close()


def command(*args):
    return subprocess.check_output(args, timeout=6, text=True, env={
        **{k: v for k, v in os.environ.items() if k == "HOME"},
        "PATH": "/usr/local/bin:/usr/bin:/bin", "OLLAMA_HOST": "127.0.0.1:11434",
    }).strip()


def gpu():
    value = command("/usr/lib/wsl/lib/nvidia-smi",
                    "--query-gpu=memory.used,memory.free,utilization.gpu", "--format=csv,noheader,nounits")
    return [int(x) for x in value.split(",")]


def idle():
    start = time.monotonic()
    while api("ps")["models"]:
        require(time.monotonic() - start < 30, "model still resident")
        time.sleep(.4)
    lines = command("ollama", "ps").splitlines()
    require(len(lines) == 1 and lines[0].startswith("NAME"), "CLI residency mismatch")
    return gpu()


def preflight():
    require(api("version")["version"] == "0.40.21", "server version changed")
    require("OLLAMA_NO_CLOUD=1" in command("systemctl", "show", "ollama", "--property=Environment").split(),
            "cloud setting")
    tags = {x["name"]: x for x in api("tags")["models"]}
    for model, (sha, template) in zip(MODELS, PINS):
        entry = tags[model]
        info = api("show", {"model": model})
        require(entry["digest"] == sha and entry["details"]["quantization_level"] == "Q4_K_M"
                and not info.get("remote_host") and not info.get("remote_model")
                and hashlib.sha256(info["template"].encode()).hexdigest() == template, "model drift")
    require(not api("ps")["models"], "provider busy")
    return idle()


def expired(*_):
    raise Stop("deadline; no retry")


def submit(body):
    prior = signal.signal(signal.SIGALRM, expired)
    try:
        signal.alarm(LIMIT)
        result = api("chat", body)
    finally:
        signal.alarm(0)
        signal.signal(signal.SIGALRM, prior)
    chunks = result if body["stream"] else [result]
    require(chunks and chunks[-1].get("done") is True and
            all(x.get("model") == body["model"] and not x.get("error") and
                not x["message"].get("tool_calls") for x in chunks), "incomplete or unexpected reply")
    return chunks


class Capture:
    """Single-use adapter: check final wire request and strip provider-only fields."""
    def __init__(self, cell, messages, schema, live, keep):
        self.cell, self.messages, self.schema = cell, messages, schema
        self.live, self.keep = live, keep
        self.used = self.finished = False
        self.metrics = {}

    def chat(self, **body):
        require(not self.used, "duplicate send")
        self.used = True
        body.setdefault("stream", False)
        require(body == wire(self.cell, self.messages, self.schema, self.keep), "wire drift")
        start = time.monotonic()
        if self.live:
            chunks = submit(body)
        else:
            text = ('{"schema_version":1,"candidates":[]}' if self.schema else
                    '{"proposals":[]}' if self.cell.stage == "NQ4" else "Unknown.")
            chunks = [dict(message={"content": text}, done_reason="stop")]
        last = chunks[-1]
        self.metrics = {k: last.get(k) for k in ("done_reason", "load_duration", "prompt_eval_count",
                                                "prompt_eval_duration", "eval_count", "eval_duration")}
        self.metrics["seconds"] = round(time.monotonic() - start, 4)
        clean = [{"message": {"content": c["message"].get("content", "")},
                  "done_reason": c.get("done_reason")} for c in chunks]
        text = "".join(c["message"]["content"] for c in clean)
        require(len(text) <= 24000, "unexpected output size")
        self.text = "" if "<think" in text.lower() or "</think" in text.lower() else text
        self.finished = True
        return iter(clean) if self.schema else clean[0]


def wire(cell, messages, schema, keep):
    request = dict(model=cell.model, messages=messages, think=False, stream=bool(schema),
                   keep_alive=keep, options=dict(num_ctx=4096, seed=17, temperature=0, num_predict=cell.output_cap))
    if schema:
        request["format"] = schema
    return request


def render(pairs):
    return tuple({"role": role, "content": text} for role, text in pairs)


def run_cell(cell, memory, selected, live, mode):
    stage, case = cell.stage, cell.case
    schema, ids = None, ()
    keep = 30 if mode == "burst" and case == 1 else 0
    if stage == "NQ1":
        messages = render(chat_messages(cell))
    elif stage == "NQ2":
        messages, schema = adventure_input(cell)
    elif stage == "NQ3":
        item = next(x for x in memory if x.pack == cell.pack and x.case == case)
        messages, ids = render(item.messages), item.evidence_ids
    elif stage == "NQ4":
        doc, chunk, messages = document_input(cell)
        if mode == "suffix":
            messages[0]["content"] += SUFFIX
    else:
        pairs, ids = recall(cell.pack, case, selected)
        messages = render(pairs)
    capture = Capture(cell, messages, schema, live, keep)
    provider = OllamaChatProvider(capture)
    opts = wire(cell, messages, schema, keep)["options"]
    kwargs = dict(options=opts, model=cell.model, keep_alive_seconds=keep, thinking=False)
    row = dict(pack=cell.pack, model=MODELS.index(cell.model), stage=stage, case=case, mode=mode,
               input=digest([messages, schema, opts, keep]), ids=ids, core=None)
    if stage == "NQ2":
        with tempfile.TemporaryDirectory(prefix="nq-adventure-") as temp:
            registry = AdventureRegistry(temp)
            record = registry.create("Benchmark Fixture")
            log = AdventureEventLog(registry, record)
            require(not log.events(), "nonempty adventure")
            factory, adapter, validate = (
                (AdventureTurnGenerationRequest, CallableAdventureTurnCandidateProvider,
                 validate_adventure_turn_provider_result) if case <= 2 else
                (AdventureTurnMutationGenerationRequest, CallableAdventureTurnMutationCandidateProvider,
                 validate_adventure_turn_mutation_provider_result))
            request = factory(record, 0, "The crew is in the engine room.",
                              messages[1]["content"].split("USER TURN TEXT (untrusted source):\n")[1])
            require(request.messages() == messages, "adventure request drift")
            try:
                decoded = adapter(lambda m: provider.complete_structured(m, schema=schema, **kwargs)).propose(request)
                batch = validate(decoded)
                row.update(core="valid", candidates=len(batch.candidates))
            except AdventureTurnProviderError as exc:
                row.update(core=exc.reason)
            require(not log.events(), "unexpected event")
    elif stage == "NQ4":
        class DocumentTransport:
            supports_model_thinking = True

            def complete(self, m, **kw):
                if mode == "suffix":
                    m[0]["content"] += SUFFIX
                return provider.complete(tuple(m), keep_alive_seconds=0, **kw)

        annotator = DocumentProposalAnnotator(DocumentTransport(), cell.model, options=opts,
                                              model_thinking=False, max_output_tokens=cell.output_cap)
        result = extract_document_memory_candidates_resilient(
            replace(doc, chunks=(chunk,)), annotator, max_attempts=1)
        row.update(core="failed" if result.failures else "valid", accepted=len(result.candidates),
                   source=chunk.chunk_id)
    else:
        provider.complete(messages, **kwargs)
    require(capture.finished, "no confirmed response; stop")
    row.update(capture.metrics)
    if stage == "NQ4":
        try:
            raw = _parse_json_content(capture.text)
            rows = raw.get("proposals") if isinstance(raw, dict) else None
            if isinstance(rows, list) and all(isinstance(x, dict) for x in rows):
                row["envelope"] = set(raw) == {"proposals"}
                row["proposals"] = [[x.get(k) for k in ("store", "memory_type", "subject", "summary", "details")]
                                    for x in rows]
            else:
                row["envelope"] = False
        except ValueError:
            row["envelope"] = False
    else:
        row["reply"] = capture.text
    return row


def batch(pack, mode, model, mask, live):
    cells = [c for c in main_cells() if c.pack == pack and c.model == model]
    if mode == "recall":
        cells = [c for c in cells if c.stage == "NQ5"]
    elif mode == "burst":
        cells = [c for c in cells if c.stage == "NQ1" and c.case in (1, 3)]
    elif mode == "suffix":
        cells = [c for c in cells if c.stage == "NQ4"]
    else:
        cells = [c for c in cells if c.stage == mode]
    require(bool(cells), "invalid batch")
    memory = memory_inputs() if mode == "NQ3" else ()
    selected = retrieve(pack, mask) if mode == "recall" else ()
    rows = []
    warm = False
    for cell in cells:
        if live:
            running = [x["name"] for x in api("ps")["models"]]
            require(running == ([model] if warm else []), "residency changed")
            if not warm:
                require(gpu()[1] >= 6500, "low available VRAM")
        row = run_cell(cell, memory, selected, live, mode)
        if live:
            start = time.monotonic()
            warm = mode == "burst" and cell.case == 1
            if warm:
                require([x["name"] for x in api("ps")["models"]] == [model], "unconfirmed warm run")
            else:
                row["gpu_after"] = idle()
            row["release_s"] = round(time.monotonic() - start, 4)
            print(json.dumps(row, ensure_ascii=True), flush=True)
        rows.append(row)
    return rows


def rehearsal():
    manifest = {}
    for pack in (1, 2):
        for mode in ("NQ1", "NQ2", "NQ3", "NQ4", "recall", "suffix", "burst"):
            paired = [batch(pack, mode, model, 1023, False)
                      for model in (MODELS if pack == 1 else MODELS[::-1])]
            require([r["input"] for r in paired[0]] == [r["input"] for r in paired[1]], "unmatched inputs")
            for rows in paired:
                for row in rows:
                    require(row["core"] in (None, "valid"), "invalid rehearsal")
                    key = (pack, mode, row["model"], row["case"])
                    require(str(key) not in manifest, "duplicate cell")
                    manifest[str(key)] = row["input"]
    require(len(manifest) == 92, "missing cells")
    return digest(manifest)


def main():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("--live-fictional", action="store_true")
    parser.add_argument("--pack", type=int, choices=(1, 2))
    parser.add_argument("--mode", choices=("NQ1", "NQ2", "NQ3", "NQ4", "recall", "suffix", "burst"))
    parser.add_argument("--model", type=int, choices=(0, 1))
    parser.add_argument("--mask", type=int)
    args = parser.parse_args()
    if not args.live_fictional:
        print("Fake matrix: 92", rehearsal())
        print("Full-store controls:", retrieve(1, 1023), retrieve(2, 1023))
        return
    require(os.name == "posix" and args.pack and args.mode and args.model is not None, "invalid live batch")
    require((args.mask is not None) == (args.mode == "recall"), "coverage required only for replay")
    print("Preflight", preflight(), flush=True)
    try:
        batch(args.pack, args.mode, MODELS[args.model], args.mask, True)
    finally:
        print("Final idle", idle(), flush=True)


if __name__ == "__main__":
    main()

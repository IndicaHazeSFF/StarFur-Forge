"""Reference library wiring over fictional test-owned strings."""
from dataclasses import replace
from hashlib import sha256
import json
import unittest

from pipeline.knowledge_seed_library import (
    MAX_SEED_CONTEXT_CHARACTERS, SeedSourceInput, prepare_knowledge_seed_collection, select_seed_references,
)
from pipeline.knowledge_seed_trial import (
    build_seed_reference_trial, score_knowledge_trial_response,
)


def reference(key, text):
    return SeedSourceInput(key, "edition-1", key + ".md", sha256(text.encode("utf-8")).hexdigest(), text)


class KnowledgeSeedLibraryTests(unittest.TestCase):
    def setUp(self):
        self.buttons = reference("buttons", "# Finch UI\n\nKeep both buttons visible at large text.")
        self.layout = reference("layout", "# Finch guides\n\nA row wraps in narrow layouts.")

    def test_binds_exact_intake_bytes_and_scope_in_stable_order(self):
        entries = (self.layout, self.buttons)
        collection = prepare_knowledge_seed_collection(domain="project:finch", sources=entries)
        self.assertEqual(collection, prepare_knowledge_seed_collection(
            domain="project:finch", sources=entries[::-1]))
        source = collection.sources[0]
        self.assertEqual(("buttons", "edition-1"), (source.source_key, source.version))
        self.assertEqual(self.buttons.expected_sha256, source.document.content_hash)
        self.assertEqual("project:finch", source.document.chunks[0].domain)
        self.assertNotIn("Keep both buttons", repr(collection))
        for change in (dict(domain="project:other", sources=entries),
                       dict(domain="project:finch", sources=(replace(self.buttons, version="edition-2"), self.layout))):
            self.assertNotEqual(collection.collection_sha256,
                prepare_knowledge_seed_collection(**change).collection_sha256)

    def test_refuses_unpinned_duplicate_oversize_or_out_of_scope_sources(self):
        for sources in ((), (self.buttons,) * 9, (self.buttons, self.buttons),
                (self.buttons, replace(self.buttons, source_key="another")),
                (self.buttons, replace(self.layout, source_key="buttons")),
                (replace(self.buttons, text="tampered"),),
                (replace(self.buttons, filename="../buttons.md"),),
                (reference("wide", "é" * 9000),)):
            with self.subTest(source_count=len(sources)), self.assertRaises(ValueError):
                prepare_knowledge_seed_collection(domain="project:finch", sources=sources)
        for domain in (None, "personal", "PROJECT:finch", " project:finch "):
            with self.subTest(domain=domain), self.assertRaises(ValueError):
                prepare_knowledge_seed_collection(domain=domain, sources=(self.buttons,))

    def test_selection_preserves_reference_provenance_and_returns_no_filler(self):
        collection = prepare_knowledge_seed_collection(domain="project:finch",
            sources=(self.layout, self.buttons))
        opts = dict(domain=collection.domain, expected_collection_sha256=collection.collection_sha256)
        selection = select_seed_references(collection, **opts, query="buttons visible")
        excerpt, = selection.excerpts
        source = collection.sources[0]
        self.assertEqual(("buttons", "edition-1", source.document.source_id, source.document.chunks[0].chunk_id),
            (excerpt.source_key, excerpt.version, excerpt.source_id, excerpt.chunk_id))
        self.assertNotIn("Keep both buttons", repr(selection))
        self.assertEqual((), select_seed_references(collection, **opts, query="volcanic basalt").excerpts)
        for changed in (dict(opts, domain="project:other"), dict(opts, expected_collection_sha256="0"*64),
                        dict(opts, limit=True), dict(opts, limit=5)):
            with self.subTest(changed=changed), self.assertRaises(ValueError):
                select_seed_references(collection, **changed, query="buttons visible")

    def test_selection_ranks_across_sources_and_bounds_whole_excerpts(self):
        entries = tuple(reference(f"guide-{i}", ("cedar " * 170) + f" index-{i}") for i in range(6))
        better = reference("z-best", ("cedar scroll " * 75) + "unique")
        collection = prepare_knowledge_seed_collection(domain="project:finch", sources=(*entries, better))
        selection = select_seed_references(collection, domain=collection.domain,
            expected_collection_sha256=collection.collection_sha256, query="cedar scroll")
        self.assertEqual(("z-best", "guide-0", "guide-1"), tuple(row.source_key for row in selection.excerpts))
        self.assertLessEqual(sum(len(row.text) for row in selection.excerpts), MAX_SEED_CONTEXT_CHARACTERS)
        originals = {c.chunk_id: c.text for source in collection.sources for c in source.document.chunks}
        for row in selection.excerpts:
            self.assertEqual(originals[row.chunk_id], row.text)

    def test_benchmark_citations_derive_only_from_real_selected_excerpts(self):
        collection = prepare_knowledge_seed_collection(domain="project:finch",
            sources=(self.layout, self.buttons))
        args = dict(domain=collection.domain, expected_collection_sha256=collection.collection_sha256,
            choices=(("accept", "Accept."), ("defer", "Defer.")))
        trial = build_seed_reference_trial(collection, **args, question="buttons visible")
        citation, = trial.citations
        self.assertEqual(("REF-001",), trial.request.visible_evidence)
        self.assertEqual(("REF-001", "buttons", "edition-1"),
            (citation.citation_id, citation.source_key, citation.source_version))
        result = json.loads(trial.request.payload_json)
        source = collection.sources[0].document
        self.assertEqual([{"id": citation.citation_id, "text": source.chunks[0].text}], result["evidence"])
        self.assertEqual(source.chunks[0].chunk_id, citation.chunk_id)
        for outside_metadata in (citation.chunk_id, "project:finch", "edition-1", "EXP-"):
            self.assertNotIn(outside_metadata, trial.request.payload_json)
        self.assertNotIn("Keep both buttons", repr(trial))
        absent = build_seed_reference_trial(collection, **args, question="volcanic basalt")
        self.assertEqual(((), ()), (absent.citations, absent.request.visible_evidence))
        score = score_knowledge_trial_response(absent.request,
            '{"choice":"accept","citations":["REF-001"]}', expected_choice="accept",
            required_references=("REF-001",), required_experiences=())
        self.assertFalse(score.reference_attribution)
        self.assertEqual(1, score.unavailable_citation_count)
        with self.assertRaises(ValueError):
            build_seed_reference_trial(collection, **dict(args, domain="project:other"), question="buttons visible")

"""Provider-free assembly of a small, caller-pinned reference collection.

This is not an approval or disclosure boundary. It opens no files, writes no
state, and cannot create experience, memories, or persona development.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from hashlib import sha256
import json
import re

from pipeline.document_context import build_document_context_packet
from pipeline.document_intake import PreparedDocument, prepare_document_text
from pipeline.document_prechunker import ASSISTANT_NOTE_PROFILE


MAX_SEED_SOURCES = 8
MAX_SEED_SOURCE_BYTES = 16_384
MAX_SEED_CONTEXT_CHUNKS = 4
MAX_SEED_CONTEXT_CHARACTERS = 3200
_PROJECT = re.compile(r"project:[a-z0-9][a-z0-9_-]{0,63}\Z")
_LABEL = re.compile(r"[a-z0-9][a-z0-9._-]{0,63}\Z")
_FILENAME = re.compile(r"[A-Za-z0-9][A-Za-z0-9_.-]{0,75}\.(?:md|markdown|txt)\Z", re.IGNORECASE | re.ASCII)
_SHA256 = re.compile(r"[0-9a-f]{64}\Z")


@dataclass(frozen=True, slots=True)
class SeedSourceInput:
    source_key: str
    version: str
    filename: str
    expected_sha256: str
    text: str = field(repr=False)


@dataclass(frozen=True, slots=True)
class PreparedSeedSource:
    source_key: str
    version: str
    document: PreparedDocument = field(repr=False)


@dataclass(frozen=True, slots=True)
class KnowledgeSeedCollection:
    domain: str
    collection_sha256: str
    sources: tuple[PreparedSeedSource, ...]


@dataclass(frozen=True, slots=True)
class SeedReferenceExcerpt:
    source_key: str
    version: str
    source_id: str
    chunk_id: str
    score: float
    text: str = field(repr=False)


@dataclass(frozen=True, slots=True)
class SeedReferenceSelection:
    domain: str
    collection_sha256: str
    excerpts: tuple[SeedReferenceExcerpt, ...]


def _match(pattern, value):
    return type(value) is str and pattern.fullmatch(value) is not None


def prepare_knowledge_seed_collection(
    *, domain: str, sources: tuple[SeedSourceInput, ...],
) -> KnowledgeSeedCollection:
    """Bind exact caller-supplied text to one explicit project scope."""
    if not _match(_PROJECT, domain):
        raise ValueError("seed library requires an explicit canonical project domain")
    if type(sources) is not tuple or not 1 <= len(sources) <= MAX_SEED_SOURCES:
        raise ValueError("invalid seed source count")
    seen_keys, seen_hashes = set(), set()
    prepared = []
    for source in sources:
        if (type(source) is not SeedSourceInput or not _match(_LABEL, source.source_key)
                or not _match(_LABEL, source.version) or not _match(_FILENAME, source.filename)
                or not _match(_SHA256, source.expected_sha256)
                or type(source.text) is not str or not 1 <= len(source.text) <= MAX_SEED_SOURCE_BYTES):
            raise ValueError("invalid seed source metadata or size")
        try:
            raw = source.text.encode("utf-8")
        except UnicodeEncodeError:
            raise ValueError("invalid seed source encoding") from None
        if len(raw) > MAX_SEED_SOURCE_BYTES or sha256(raw).hexdigest() != source.expected_sha256:
            raise ValueError("seed source size or digest mismatch")
        if source.source_key in seen_keys or source.expected_sha256 in seen_hashes:
            raise ValueError("duplicate seed source key or content")
        seen_keys.add(source.source_key)
        seen_hashes.add(source.expected_sha256)
        document = prepare_document_text(source.text, source.filename, domain=domain,
            max_bytes=MAX_SEED_SOURCE_BYTES, overlap_paragraphs=0, profile=ASSISTANT_NOTE_PROFILE)
        if not document.chunks:
            raise ValueError("seed source has no usable chunks")
        prepared.append(PreparedSeedSource(source.source_key, source.version, document))
    ordered = tuple(sorted(prepared, key=lambda source: source.source_key))
    manifest = ("knowledge-seed-collection-v1", domain, tuple(
        (source.source_key, source.version, source.document.source_name, source.document.content_hash)
        for source in ordered))
    canonical = json.dumps(manifest, ensure_ascii=True, separators=(",", ":")).encode("ascii")
    return KnowledgeSeedCollection(domain, sha256(canonical).hexdigest(), ordered)


def select_seed_references(
    collection: KnowledgeSeedCollection, *, domain: str, expected_collection_sha256: str,
    query: str, limit: int = MAX_SEED_CONTEXT_CHUNKS,
) -> SeedReferenceSelection:
    """Lexically rank same-project excerpts; scope matching is not authorization."""
    if (type(collection) is not KnowledgeSeedCollection or not _match(_PROJECT, domain)
            or domain != collection.domain or not _match(_SHA256, expected_collection_sha256)
            or expected_collection_sha256 != collection.collection_sha256):
        raise ValueError("seed collection scope or digest mismatch")
    if type(limit) is not int or not 1 <= limit <= MAX_SEED_CONTEXT_CHUNKS:
        raise ValueError("invalid seed reference limit")
    ranked = []
    for source in collection.sources:
        if source.document.domain != domain:
            raise ValueError("seed source scope mismatch")
        packet = build_document_context_packet(source.document, query, limit=MAX_SEED_CONTEXT_CHUNKS)
        for item in packet.chunks:
            chunk = item.chunk
            if chunk.domain != domain or chunk.source_id != packet.source_id:
                raise ValueError("seed chunk scope or source mismatch")
            excerpt = SeedReferenceExcerpt(source.source_key, source.version, packet.source_id,
                chunk.chunk_id, item.score, chunk.text)
            ranked.append((-item.score, source.source_key, chunk.chunk_index, excerpt))
    ranked.sort(key=lambda row: row[:3])
    remaining = MAX_SEED_CONTEXT_CHARACTERS
    selected = []
    for _, _, _, excerpt in ranked:
        if len(excerpt.text) > remaining:
            continue
        selected.append(excerpt)
        remaining -= len(excerpt.text)
        if len(selected) == limit:
            break
    return SeedReferenceSelection(domain, collection.collection_sha256, tuple(selected))

"""Disposable legacy/timeline composition. No production registration."""

from pipeline.memory_history_compat import choose_memory_evidence
from pipeline.memory_legacy_link import propose_legacy_link
from pipeline.memory_timeline_store import MemoryTimelineStore, TimelineDenied, _key


class LegacyBindingTimelineStore(MemoryTimelineStore):
    """Trusted callbacks must read the same borrowed SQLite transaction.

    `load_source` yields a currently visible legacy reference, not raw request
    data. `confirmed` is supplied by trusted ingress; it is not a credential.
    The class does not implement production principal or revocation wiring.
    """

    def __init__(self, connection, *, load_source, **kwargs):
        super().__init__(connection, **kwargs)
        self._load_source = load_source

    def initialize_bindings(self):
        """Explicit additional setup on an already initialized adapter."""
        with self._transaction(write=True):
            self._initialize_bindings_in_transaction()

    def _initialize_bindings_in_transaction(self):
        if not self._connection.in_transaction:
            raise RuntimeError("legacy schema requires an owned transaction")
        self._connection.execute("""
                CREATE TABLE IF NOT EXISTS memory_timeline_legacy_bindings_v1 (
                    namespace TEXT NOT NULL, legacy_id INTEGER NOT NULL, fact TEXT NOT NULL,
                    revision TEXT NOT NULL, operation TEXT NOT NULL, evidence_id TEXT NOT NULL,
                    PRIMARY KEY (namespace, legacy_id), UNIQUE (namespace, fact)
                )
        """)

    def _source(self, namespace, key):
        source = self._load_source(self._connection, namespace, key)
        if (source is None or source.active is not True or source.namespace != namespace
                or source.evidence.memory_id != key):
            return None
        return source

    def _binding(self, namespace, key):
        return self._connection.execute("""
            SELECT fact, revision, operation, evidence_id FROM memory_timeline_legacy_bindings_v1
            WHERE namespace=? AND legacy_id=?
        """, (namespace, key)).fetchone()

    def _has_anchor(self, namespace, fact, operation, evidence_id):
        return self._connection.execute("""
            SELECT 1 FROM memory_timeline_evidence_v1
            WHERE namespace=? AND fact=? AND operation=? AND id=?
        """, (namespace, fact, operation, evidence_id)).fetchone() is not None

    def link(self, review, *, confirmed):
        write = review.write
        namespace, fact = _key(write.namespace), _key(write.fact)
        key = review.source.evidence.memory_id
        with self._transaction(write=True):
            if (review != confirmed or self._authorize("link", namespace, fact) is not True):
                raise TimelineDenied("legacy link unavailable")
            current = self._source(namespace, key)
            if current is None or propose_legacy_link(current, trigger=review.trigger, write=write) != review:
                raise TimelineDenied("legacy link unavailable")
            binding = (fact, current.revision, write.operation, write.record_id)
            previous = self._binding(namespace, key)
            if previous is not None:
                if tuple(previous) != binding or not self._has_anchor(
                    namespace, fact, write.operation, write.record_id,
                ):
                    raise TimelineDenied("legacy link unavailable")
            # A matching existing bind may replay only while authority and source remain current.
            dated = self._append_in_transaction(
                namespace, fact, operation=write.operation, record_id=write.record_id,
                effective_at=write.effective_at, evidence_ref=write.evidence_ref,
            )
            if previous is None:
                self._connection.execute("""
                    INSERT INTO memory_timeline_legacy_bindings_v1 VALUES (?, ?, ?, ?, ?, ?)
                """, (namespace, key, *binding))
            return dated

    def select_legacy(self, namespace, key, *, historical, effective_as_of, known_as_of):
        namespace = _key(namespace)
        if type(key) is not int or key < 1:
            raise ValueError("invalid legacy memory ID")
        with self._transaction(write=False):
            source = self._source(namespace, key)
            if source is None:
                return None
            binding = self._binding(namespace, key)
            if binding is None:
                return choose_memory_evidence(
                    historical=historical, timeline_bound=False, undated=source.evidence, dated=None,
                )
            fact, revision, operation, evidence_id = binding
            if (source.revision != revision or not self._has_anchor(namespace, fact, operation, evidence_id)):
                return None
            selected = self._select_in_transaction(
                (namespace, fact), effective_as_of=effective_as_of, known_as_of=known_as_of,
            )
            return choose_memory_evidence(
                historical=historical, timeline_bound=True, undated=source.evidence, dated=selected,
            )

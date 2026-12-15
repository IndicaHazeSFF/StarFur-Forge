from dataclasses import replace
import unittest

from pipeline.memory_local_owner import (
    LocalOwnerAttestation, LocalOwnerIdentity, OwnerEnrollment, begin_enrollment_session,
    enrollment_session_current, propose_enrollment_change, recall_audience_key,
)


class MemoryLocalOwnerTests(unittest.TestCase):
    def setUp(self):
        self.identity = LocalOwnerIdentity("wsl", "distro-1", "uid-1000", "install-1", "store-1")
        self.proof = LocalOwnerAttestation(self.identity, "session-1", "local_terminal", True, True)
        self.current = self.change(None, "enroll")
        self.session = begin_enrollment_session(
            self.current, replace(self.proof, confirmed_action="enable_session"),
        )

    def change(self, current, action, **overrides):
        proof = replace(self.proof, **({"confirmed_action": action} | overrides))
        return propose_enrollment_change(current, proof, action=action)

    def test_recall_audience_binds_each_component_even_for_fresh_valid_sessions(self):
        def key(owner=self.identity, revision=1, session="chat-1", persona="murr", selection="choice-1"):
            current = OwnerEnrollment(owner, revision, True)
            proof = replace(self.proof, identity=owner, session=session, confirmed_action="enable_session")
            bound = begin_enrollment_session(current, proof)
            return recall_audience_key(bound, current, proof, persona=persona, selection=selection)

        original = key()
        self.assertRegex(original, r"^[a-f0-9]{64}$")
        self.assertEqual(original, key())
        variants = [
            key(revision=3), key(session="chat-2"), key(persona="other"), key(selection="choice-2"),
            *(key(owner=replace(self.identity, **{name: value})) for name, value in (
                ("account_namespace", "distro-2"), ("account", "uid-2"), ("platform", "windows"),
                ("installation", "install-2"), ("store", "store-2"),
            )),
        ]
        self.assertNotIn(None, variants)
        self.assertEqual(len(set([original, *variants])), len(variants) + 1)
        self.assertNotEqual(key(persona="a:b", selection="c"), key(persona="a", selection="b:c"))
        for invalid in (None, True, "", "a" * 97, "bad\n"):
            self.assertIsNone(key(persona=invalid))
            self.assertIsNone(key(selection=invalid))
        for proof in (replace(self.proof, session="chat-2"), replace(self.proof, ingress="shared_api")):
            self.assertIsNone(recall_audience_key(
                self.session, self.current, proof, persona="murr", selection="choice-1",
            ))

    def test_explicit_enroll_opt_in_and_revoke_never_restore_old_session(self):
        self.assertEqual(self.current, OwnerEnrollment(self.identity, 1, True))
        self.assertIsNone(begin_enrollment_session(self.current, self.proof))
        self.assertIsNone(self.change(self.current, "enroll"))
        self.assertTrue(enrollment_session_current(self.session, self.current, self.proof))
        revoked = self.change(self.current, "revoke")
        self.assertEqual(revoked, OwnerEnrollment(self.identity, 2, False))
        self.assertFalse(enrollment_session_current(self.session, revoked, self.proof))
        self.assertIsNone(begin_enrollment_session(
            revoked, replace(self.proof, confirmed_action="enable_session"),
        ))
        new = self.change(revoked, "enroll")
        self.assertEqual(new.revision, 3)
        self.assertFalse(enrollment_session_current(self.session, new, self.proof))
        fresh = replace(self.proof, session="session-2", confirmed_action="enable_session")
        self.assertTrue(enrollment_session_current(begin_enrollment_session(new, fresh), new, fresh))

    def test_lookalike_channels_or_unverified_local_flag_cannot_enroll_or_use(self):
        for changes in (
            {"ingress": "shared_api"}, {"ingress": "apartment_bearer"},
            {"ingress": "model"}, {"ingress": "persona"},
            {"ingress": "roleplay"}, {"ingress": "adventure"},
            {"ordinary_chat": False}, {"os_owner_verified": False}, {"os_owner_verified": 1},
        ):
            with self.subTest(changes=changes):
                self.assertIsNone(self.change(None, "enroll", **changes))
                self.assertIsNone(self.change(self.current, "revoke", **changes))
                proof = replace(self.proof, confirmed_action="enable_session", **changes)
                self.assertIsNone(begin_enrollment_session(self.current, proof))
                self.assertFalse(enrollment_session_current(self.session, self.current, proof))

    def test_different_account_namespace_install_store_or_platform_cannot_inherit(self):
        for field, value in (
            ("account_namespace", "distro-2"), ("account", "uid-1001"),
            ("installation", "install-2"), ("store", "store-2"), ("platform", "windows"),
        ):
            with self.subTest(field=field):
                other = replace(self.identity, **{field: value})
                proof = replace(self.proof, identity=other, confirmed_action="enable_session")
                self.assertFalse(enrollment_session_current(self.session, self.current, proof))
                self.assertIsNone(begin_enrollment_session(self.current, proof))
                self.assertIsNone(self.change(self.current, "revoke", identity=other))
        self.assertFalse(enrollment_session_current(
            self.session, self.current, replace(self.proof, session="new-conversation"),
        ))

    def test_invalid_or_wrong_action_evidence_fails_closed(self):
        self.assertIsNone(self.change(None, "enroll", confirmed_action="enable_session"))
        self.assertIsNone(self.change(None, "revoke"))
        self.assertIsNone(self.change(None, "enroll", identity=replace(self.identity, store="../data")))
        for revision in (0, -1, True, 1 << 63):
            malformed = replace(self.current, revision=revision)
            self.assertIsNone(self.change(malformed, "revoke"))
            self.assertFalse(enrollment_session_current(self.session, malformed, self.proof))
        self.assertIsNone(self.change(replace(self.current, revision=(1 << 63) - 1), "revoke"))
        last = self.change(replace(self.current, revision=(1 << 63) - 2), "revoke")
        self.assertEqual(last, OwnerEnrollment(self.identity, (1 << 63) - 1, False))
        self.assertIsNone(self.change(last, "enroll"))
        self.assertIsNone(propose_enrollment_change(None, {"local_terminal": True}, action="enroll"))

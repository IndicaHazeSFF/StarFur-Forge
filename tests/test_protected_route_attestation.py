from dataclasses import replace
import unittest

from pipeline.protected_route_attestation import (
    ObservedProtectedRoute, ProtectedRouteExpectation, admit_protected_route,
)


class ProtectedRouteAttestationTests(unittest.TestCase):
    def setUp(self):
        controls = frozenset({"context_cap", "output_cap", "deadline", "bounded_send", "verified_stop"})
        self.route = ProtectedRouteExpectation(
            "historical-recall", "fake-one", "transport-alpha", "model-v1", "a" * 64,
            "127.0.0.1", 11434, "instance-1", controls, (4096, 256, 60000, 1000),
        )
        self.state = ObservedProtectedRoute(
            self.route, ("127.0.0.1", 11434), True, True, True, True, True, True, controls,
        )

    def test_same_protected_task_accepts_two_explicit_adapters_without_fallback(self):
        def run(expected, evidence, send):
            seal = admit_protected_route(expected, evidence)
            return None if seal is None else send(seal, "synthetic task")

        second = replace(self.route, provider="fake-two", adapter_instance="transport-beta",
                         host="::1", port=11435)
        b = replace(self.state, exact_route=second, observed_peer=("::1", 11435))
        calls = []
        for route, observed in ((self.route, self.state), (second, b)):
            run(route, observed, lambda seal, prompt: calls.append((seal, prompt)))
        self.assertEqual([(s.provider, s.model, p) for s, p in calls], [
            ("fake-one", "model-v1", "synthetic task"), ("fake-two", "model-v1", "synthetic task"),
        ])
        self.assertNotEqual(calls[0][0].key(), calls[1][0].key())
        self.assertIsNone(run(self.route, b, lambda *_: self.fail("unexpected fallback")))

    def test_unknown_lan_dns_replacement_and_ambiguous_peers_deny(self):
        for host in ("localhost", "192.168.1.5", "0.0.0.0", "::", "127.0.0.1%1", "example.com"):
            route = replace(self.route, host=host)
            self.assertIsNone(admit_protected_route(route, replace(self.state, exact_route=route,
                                                                  observed_peer=(host, route.port))))
        for peer in (None, ("127.0.0.1", 11435), ("127.0.0.2", 11434), ("::ffff:127.0.0.1", 11434)):
            self.assertIsNone(admit_protected_route(self.route, replace(self.state, observed_peer=peer)))
        self.assertIsNone(admit_protected_route(self.route, None))
        for field, value in (("model", "model-v2"), ("adapter_instance", "new-process"), ("revision", "r2"),
                             ("weights_digest", "b"*64), ("task", "ordinary-chat"),
                             ("limits", (4096, 512, 60000, 1000))):
            changed = replace(self.route, **{field: value})
            self.assertIsNone(admit_protected_route(self.route, replace(self.state, exact_route=changed)))

    def test_cloud_proxies_fallback_retries_and_unenforced_budgets_are_not_attestation(self):
        for field in ("local_weights_verified", "cloud_disabled", "proxy_disabled", "redirects_disabled",
                      "fallback_disabled", "automatic_retry_disabled"):
            for value in (False, 1, None):
                with self.subTest(field=field, value=value):
                    self.assertIsNone(admit_protected_route(self.route, replace(self.state, **{field: value})))
        for control in self.route.controls:
            state = replace(self.state, enforced_controls=self.route.controls - {control})
            self.assertIsNone(admit_protected_route(self.route, state))
        missing_budget = replace(self.route, controls=self.route.controls - {"deadline"})
        self.assertIsNone(admit_protected_route(missing_budget, replace(self.state, exact_route=missing_budget)))

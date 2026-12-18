"""Synthetic observations only; never probes the host or starts a model."""
import unittest
from unittest.mock import patch
from pipeline.benchy_inventory import reconcile
from tests.test_benchy_catalog import declaration


class InventoryTests(unittest.TestCase):
    def setUp(self):
        self.d = declaration(1)
        self.o = dict(tag='fake1:q4', package_digest='1'*64, template_digest='4'*64,
                      quantization='q4_k_m', remote=False, busy=False, context_limit=4096,
                      output_limit=1024, thinking_modes=('off',), structured=True)

    def test_selected_claims_match_without_host_access(self):
        with patch('socket.socket', side_effect=AssertionError):
            self.assertEqual('declared_match', reconcile(self.d, self.o))

    def test_missing_unknown_and_extra_fields(self):
        for change in ({'remote':None}, {'busy':1}, {'context_limit':True},
                       {'thinking_modes':('off','off')}, {'structured':None}, {'raw':'secret'}):
            self.assertEqual('unknown', reconcile(self.d, {**self.o, **change}))
        self.assertEqual('unknown', reconcile(self.d, {}))

    def test_mismatch_remote_busy_and_capability(self):
        for change, result in (({'remote':True}, 'remote'), ({'busy':True}, 'busy'),
            ({'package_digest':'2'*64}, 'identity_mismatch'), ({'tag':'other:q4'}, 'identity_mismatch'),
            ({'template_digest':'3'*64}, 'identity_mismatch'), ({'quantization':'q8_0'}, 'identity_mismatch'),
            ({'context_limit':2048}, 'unsupported'), ({'output_limit':1}, 'unsupported'),
            ({'thinking_modes':('on',)}, 'unsupported'), ({'structured':False}, 'unsupported')):
            with self.subTest(change=change):
                self.assertEqual(result, reconcile(self.d, {**self.o, **change}))

    def test_unselected_model_cannot_be_declared(self):
        with self.assertRaises(ValueError):
            reconcile({}, self.o)

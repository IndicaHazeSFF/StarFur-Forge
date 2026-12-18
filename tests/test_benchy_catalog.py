import unittest
from dataclasses import replace

from pipeline.benchmark import BenchmarkModelProfile
from pipeline.benchy_catalog import ModelDeclaration, catalog


def declaration(n):
    return ModelDeclaration('model'+str(n), BenchmarkModelProfile('ollama', 'fake'+str(n)+':q4', 'q4_k_m', 4096),
                            str(n)*64, str(n+3)*64, 1024, ('off',), True, 'small')


class CatalogTests(unittest.TestCase):
    def test_three_synthetic_models_without_host_access(self):
        models = tuple(declaration(i) for i in (1, 2, 3))
        self.assertEqual(models, catalog(models))

    def test_duplicate_identifiers_and_tags_rejected(self):
        a, b = declaration(1), declaration(2)
        for changed in (replace(b, identifier=a.identifier), replace(b, profile=a.profile)):
            with self.assertRaises(ValueError):
                catalog((a, changed))

    def test_invalid_and_unknown_capabilities_fail_closed(self):
        a = declaration(1)
        for changes in ({'identifier':'../bad'}, {'package_digest':'a'*63}, {'template_digest':'Z'*64},
                        {'output_limit':True}, {'thinking_modes':()}, {'thinking_modes':('off','off')},
                        {'structured':None}, {'resource_class':'unknown'},
                        {'profile':BenchmarkModelProfile('ollama', 'alias', 'q4_k_m', 4096)},
                        {'profile':BenchmarkModelProfile('remote', 'test:q4', 'q4_k_m', 4096)}):
            with self.subTest(changes=changes), self.assertRaises(ValueError):
                replace(a, **changes)
        for entries in ((), [a], (a,)*33, (object(),)):
            with self.assertRaises(ValueError):
                catalog(entries)

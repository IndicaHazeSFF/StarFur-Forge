"""Compare one approved declaration with caller-supplied observations only.

No host access, model enumeration, approval, execution or provider calls.
Observations are claims; matching metadata does not attest a local model.
"""
from pipeline.benchy_catalog import ModelDeclaration


def reconcile(declaration, observation):
    """Return a closed status; malformed or incomplete observations fail closed."""
    if type(declaration) is not ModelDeclaration:
        raise ValueError('expected selected model declaration')
    fields = {'tag', 'package_digest', 'template_digest', 'quantization',
              'remote', 'busy', 'context_limit', 'output_limit', 'thinking_modes', 'structured'}
    if type(observation) is not dict or set(observation) != fields:
        return 'unknown'
    o = observation
    if (type(o['remote']) is not bool or type(o['busy']) is not bool or
        type(o['structured']) is not bool or type(o['context_limit']) is not int or
        type(o['output_limit']) is not int or type(o['thinking_modes']) is not tuple or
        not o['thinking_modes'] or any(type(v) is not str or v not in ('off', 'on', 'default')
                                       for v in o['thinking_modes']) or
        len(set(o['thinking_modes'])) != len(o['thinking_modes']) or
        any(type(o[k]) is not str for k in ('tag', 'package_digest', 'template_digest', 'quantization'))):
        return 'unknown'
    if o['remote']:
        return 'remote'
    if o['busy']:
        return 'busy'
    d = declaration
    if (o['tag'] != d.profile.model or o['package_digest'] != d.package_digest or
        o['template_digest'] != d.template_digest or o['quantization'] != d.profile.quantization):
        return 'identity_mismatch'
    if (o['context_limit'] < d.profile.context_size or o['output_limit'] < d.output_limit or
        not set(d.thinking_modes).issubset(o['thinking_modes']) or (d.structured and not o['structured'])):
        return 'unsupported'
    return 'declared_match'

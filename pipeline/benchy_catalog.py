"""Inert model declarations; not discovery, approval or execution."""
from dataclasses import dataclass
import re

from pipeline.benchmark import BenchmarkModelProfile

_ID = re.compile(r"[a-z0-9][a-z0-9_-]{0,63}\Z", re.ASCII)
_SHA = re.compile(r"[0-9a-f]{64}\Z", re.ASCII)
_TAG = re.compile(r"[a-z0-9][a-z0-9._-]{0,63}:[a-z0-9][a-z0-9._-]{0,63}\Z", re.ASCII)


@dataclass(frozen=True)
class ModelDeclaration:
    identifier: str
    profile: BenchmarkModelProfile
    package_digest: str
    template_digest: str
    output_limit: int
    thinking_modes: tuple[str, ...]
    structured: bool
    resource_class: str

    def __post_init__(self):
        if type(self.identifier) is not str or not _ID.fullmatch(self.identifier):
            raise ValueError('invalid model identifier')
        p = self.profile
        if type(p) is not BenchmarkModelProfile or p.provider != 'ollama' or not _TAG.fullmatch(p.model):
            raise ValueError('expected an explicit local Ollama tag')
        if p.quantization not in ('q4_k_m', 'q8_0', 'fp16', 'bf16') or p.context_size is None:
            raise ValueError('unknown profile capabilities')
        for value in (self.package_digest, self.template_digest):
            if type(value) is not str or not _SHA.fullmatch(value):
                raise ValueError('expected exact digest')
        if type(self.output_limit) is not int or not 1 <= self.output_limit <= 8192:
            raise ValueError('invalid output limit')
        if (type(self.thinking_modes) is not tuple or not self.thinking_modes
                or len(set(self.thinking_modes)) != len(self.thinking_modes)
                or any(type(v) is not str or v not in ('off', 'on', 'default') for v in self.thinking_modes)):
            raise ValueError('invalid thinking capabilities')
        if type(self.structured) is not bool or self.resource_class not in ('small', 'medium', 'large'):
            raise ValueError('invalid capability')


def catalog(entries: tuple[ModelDeclaration, ...]) -> tuple[ModelDeclaration, ...]:
    """Validate bounded immutable declarations without inspecting the host."""
    if type(entries) is not tuple or not 1 <= len(entries) <= 32 or any(type(e) is not ModelDeclaration for e in entries):
        raise ValueError('invalid model catalog')
    if len({e.identifier for e in entries}) != len(entries) or len({e.profile.model for e in entries}) != len(entries):
        raise ValueError('ambiguous model catalog')
    return entries

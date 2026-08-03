'''Audit dotenv files against a required-key schema.'''

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path


@dataclass
class ParsedEnv:
    values: dict[str, str] = field(default_factory=dict)
    duplicates: list[str] = field(default_factory=list)


@dataclass
class AuditResult:
    checked: int
    missing: list[str] = field(default_factory=list)
    empty: list[str] = field(default_factory=list)
    extra: list[str] = field(default_factory=list)
    duplicates: list[str] = field(default_factory=list)

    @property
    def has_findings(self) -> bool:
        return bool(self.missing or self.empty or self.extra or self.duplicates)

    def as_dict(self) -> dict[str, object]:
        return {
            'checked': self.checked,
            'missing': self.missing,
            'empty': self.empty,
            'extra': self.extra,
            'duplicates': self.duplicates,
        }


def _clean_value(raw: str) -> str:
    value = raw.strip()
    if len(value) >= 2 and value[0] == value[-1] and value[0] in (chr(34), chr(39)):
        return value[1:-1]
    return value


def parse_env_text(text: str) -> ParsedEnv:
    parsed = ParsedEnv()
    seen: set[str] = set()
    for line_no, raw_line in enumerate(text.splitlines(), start=1):
        line = raw_line.strip()
        if not line or line.startswith('#'):
            continue
        if line.startswith('export '):
            line = line[7:].lstrip()
        if '=' not in line:
            raise ValueError(f'line {line_no}: expected KEY=VALUE')
        key, raw_value = line.split('=', 1)
        key = key.strip()
        if not key:
            raise ValueError(f'line {line_no}: empty key')
        if key in seen:
            parsed.duplicates.append(key)
        seen.add(key)
        parsed.values[key] = _clean_value(raw_value)
    return parsed


def parse_env_file(path: Path) -> ParsedEnv:
    return parse_env_text(path.read_text(encoding='utf-8'))


def audit_files(env_path: Path, schema_path: Path, allow_extra: bool = False) -> AuditResult:
    schema = parse_env_file(schema_path)
    env = parse_env_file(env_path)
    required = set(schema.values)
    present = set(env.values)
    missing = sorted(required - present)
    empty = sorted(key for key in required & present if env.values[key] == '')
    extra = [] if allow_extra else sorted(present - required)
    duplicates = sorted(set(env.duplicates))
    return AuditResult(len(required), missing, empty, extra, duplicates)


def render_text(result: AuditResult) -> str:
    lines = [f'checked {result.checked} required keys']
    if result.missing:
        lines.append('missing: ' + ', '.join(result.missing))
    if result.empty:
        lines.append('empty: ' + ', '.join(result.empty))
    if result.extra:
        lines.append('extra: ' + ', '.join(result.extra))
    if result.duplicates:
        lines.append('duplicates: ' + ', '.join(result.duplicates))
    if not result.has_findings:
        lines.append('status: ok')
    else:
        lines.append('status: failed')
    return '\n'.join(lines)

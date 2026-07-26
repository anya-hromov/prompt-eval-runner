'''Case file loading and validation.'''

from dataclasses import dataclass
from pathlib import Path
import json


@dataclass(frozen=True)
class Case:
    '''One prompt case loaded from an INI file.'''

    name: str
    prompt: str
    payload: dict
    reply: str
    expected: str


class CaseError(ValueError):
    '''Raised when a case file cannot be parsed.'''


def _sections(lines):
    current = None
    body = {}
    for lineno, raw in enumerate(lines, 1):
        line = raw.strip()
        if not line or line.startswith(('#', ';')):
            continue
        if line.startswith('[') and line.endswith(']'):
            if current is not None:
                yield current, body
            current = line[1:-1].strip()
            if not current:
                raise CaseError(f'empty section name on line {lineno}')
            body = {}
            continue
        if current is None:
            raise CaseError(f'key outside section on line {lineno}')
        if '=' not in line:
            raise CaseError(f'missing equals sign on line {lineno}')
        key, value = line.split('=', 1)
        key = key.strip()
        if not key:
            raise CaseError(f'empty key on line {lineno}')
        body[key] = value.strip()
    if current is not None:
        yield current, body


def load_cases(path: Path) -> list[Case]:
    '''Load and validate every case in an INI file.'''
    text = path.read_text(encoding='utf-8')
    cases = []
    for name, body in _sections(text.splitlines()):
        missing = {'prompt', 'reply', 'expected'} - set(body)
        if missing:
            fields = ', '.join(sorted(missing))
            raise CaseError(f'case {name!r} missing: {fields}')
        payload_text = body.get('input', '{}')
        try:
            payload = json.loads(payload_text)
        except json.JSONDecodeError as exc:
            raise CaseError(f'case {name!r} input is not JSON: {exc.msg}') from exc
        if not isinstance(payload, dict):
            raise CaseError(f'case {name!r} input must be a JSON object')
        cases.append(
            Case(
                name=name,
                prompt=body['prompt'],
                payload=payload,
                reply=body['reply'],
                expected=body['expected'],
            )
        )
    if not cases:
        raise CaseError(f'no cases found in {path}')
    return cases

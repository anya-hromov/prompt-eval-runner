'''Command line entry point for the local prompt evaluation runner.'''

from __future__ import annotations

import argparse
from pathlib import Path

from .cases import Case, CaseError, load_cases
from .store import record_run


def exact(expected: str, actual: str) -> bool:
    return expected == actual


SCORERS = {'exact': exact}


def render_reply(case: Case) -> str:
    try:
        return case.reply.format_map(case.payload)
    except KeyError as exc:
        raise CaseError(f'case {case.name!r} reply references missing input key {exc.args[0]!r}') from exc


def evaluate(cases: list[Case], scorer_name: str) -> list[tuple[str, str, str, bool]]:
    scorer = SCORERS[scorer_name]
    rows = []
    for case in cases:
        actual = render_reply(case)
        rows.append((case.name, case.expected, actual, scorer(case.expected, actual)))
    return rows


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog='evalrun', description='Run local prompt cases and score exact matches.')
    parser.add_argument('cases', type=Path, help='INI file containing prompt cases')
    parser.add_argument('--scorer', choices=sorted(SCORERS), default='exact', help='scoring strategy')
    parser.add_argument('--db', type=Path, default=Path('evalrun.sqlite3'), help='SQLite database path')
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        cases = load_cases(args.cases)
    except (OSError, CaseError) as exc:
        parser.error(str(exc))
    rows = evaluate(cases, args.scorer)
    run_id = record_run(args.db, args.scorer, rows)
    passed = sum(1 for row in rows if row[3])
    print(f'run {run_id}: {passed}/{len(rows)} passed')
    for name, expected, actual, ok in rows:
        status = 'ok' if ok else 'fail'
        print(f'{status:4} {name}: expected={expected!r} actual={actual!r}')
    return 0 if passed == len(rows) else 1

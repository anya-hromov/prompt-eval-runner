import sqlite3
import tempfile
import unittest
from pathlib import Path

from evalrun.cases import CaseError, load_cases
from evalrun.cli import evaluate, main
from evalrun.store import latest_run, record_run


CASES = '''\
[greeting]
prompt = Greet Ada
input = {"name": "Ada"}
reply = Hello, Ada!
expected = Hello, Ada!

[math]
prompt = Add numbers
reply = 5
expected = 5

[wrong]
prompt = Pick a color
reply = red
expected = blue
'''


class CaseFileMixin:
    def write_cases(self, text: str) -> Path:
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        path = Path(tmp.name) / 'cases.ini'
        path.write_text(text, encoding='utf-8')
        return path


class CaseLoadingTest(CaseFileMixin, unittest.TestCase):
    def test_loads_cases_and_json_input(self):
        cases = load_cases(self.write_cases(CASES))
        self.assertEqual([case.name for case in cases], ['greeting', 'math', 'wrong'])
        self.assertEqual(cases[0].payload, {'name': 'Ada'})

    def test_rejects_missing_expected(self):
        path = self.write_cases('[broken]\nprompt = Hi\nreply = Hi\n')
        with self.assertRaises(CaseError):
            load_cases(path)


class ScoringTest(CaseFileMixin, unittest.TestCase):
    def test_exact_match(self):
        cases = load_cases(self.write_cases(CASES))
        rows = evaluate(cases, 'exact')
        self.assertEqual([row[3] for row in rows], [True, True, False])

    def test_cli_returns_failure_for_mismatch(self):
        path = self.write_cases(CASES)
        with tempfile.TemporaryDirectory() as tmp:
            db = Path(tmp) / 'results.sqlite3'
            self.assertEqual(main([str(path), '--db', str(db)]), 1)
            self.assertEqual(latest_run(db)['total'], 3)

    def test_missing_reply_placeholder_is_reported(self):
        path = self.write_cases('[bad]\nprompt = Hi\nreply = Hello, {name}\nexpected = Hello, Ada\n')
        with self.assertRaises(CaseError):
            evaluate(load_cases(path), 'exact')


class StoreTest(unittest.TestCase):
    def test_record_and_read_summary(self):
        with tempfile.TemporaryDirectory() as tmp:
            db = Path(tmp) / 'nested' / 'results.sqlite3'
            run_id = record_run(db, 'exact', [('one', 'a', 'a', True)])
            self.assertEqual(run_id, 1)
            summary = latest_run(db)
            self.assertEqual(summary['passed'], 1)
            with sqlite3.connect(db) as conn:
                count = conn.execute('SELECT COUNT(*) FROM results').fetchone()[0]
            self.assertEqual(count, 1)


if __name__ == '__main__':
    unittest.main()

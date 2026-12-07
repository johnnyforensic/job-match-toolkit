#!/usr/bin/env python3
"""Offline fixture-integrity checks, NOT a toolkit behavioral test."""
import json
from pathlib import Path

root = Path(__file__).resolve().parent
cases = json.loads((root / 'acceptance-cases.json').read_text())['cases']
assert len(cases) == 20
assert len({c['id'] for c in cases}) == 20
assert all(set(c) == {'id', 'title', 'input', 'expected'} for c in cases)
answers = json.loads((root / 'fixtures/02-interview.json').read_text())
ids = {a['id'] for a in answers['answers']}
assert len(ids) == 12
assert all(c['supersedes'] in ids for c in answers['correction_round'])
for name in ['01-resume.md', '03-job-a.md', '04-job-b.md', '05-resume-update.md', '06-no-resume.md']:
    assert 'SYNTHETIC' in (root / 'fixtures' / name).read_text()
assert (root / 'expected-outcomes.md').is_file()
print('PASS: fixture integrity (20 acceptance cases, 12 interview answers, 2 corrections).')
print('Toolkit behavioral tests: NOT RUN by this validator.')

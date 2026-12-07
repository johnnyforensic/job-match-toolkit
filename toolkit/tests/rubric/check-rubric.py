#!/usr/bin/env python3
"""Offline rubric arithmetic and semantic-fixture integrity checks.

Does not ask a model to classify evidence and does not execute the semantic cases.
Run: python tests/rubric/check-rubric.py
Python 3.9+, standard library only; no network or writes.
"""
import itertools
import json
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'tools'))
from check import rate_dimension, verdict  # noqa: E402

RATINGS = ('Strong', 'Moderate', 'Weak', 'Unknown')
LEVELS = ('direct', 'core', 'peripheral', 'none')


def independent_verdict(central, supporting, gate, dealbreaker):
    """Partition the input space, independently of the function's branch order."""
    failures = dealbreaker or gate == 'unmet'
    unresolved = gate == 'unknown' or len(central) == 0 or ('Unknown' in central and 'Weak' not in central)
    strength = all(item == 'Strong' for item in central) and set(supporting).issubset({'Strong', 'Moderate'})
    weakness = 'Weak' in central
    if failures:
        return 'Skip'
    if unresolved:
        return 'Unresolved'
    if weakness:
        return 'Weak'
    return 'Strong' if strength else 'Moderate'


def assert_raises(fn, label):
    try:
        fn()
    except ValueError:
        return
    raise AssertionError(f'Invalid rubric input accepted: {label}')


def main():
    by_verdict = Counter()
    for ncentral in range(5):
        for central in itertools.product(RATINGS, repeat=ncentral):
            for nsupporting in range(4):
                for supporting in itertools.product(RATINGS, repeat=nsupporting):
                    for gate, dealbreaker in itertools.product(('met', 'unknown', 'unmet'), (False, True)):
                        expected = independent_verdict(central, supporting, gate, dealbreaker)
                        got = verdict(central, supporting, gate, dealbreaker)
                        assert got == expected, (central, supporting, gate, dealbreaker, expected, got)
                        by_verdict[got] += 1
    assert sum(by_verdict.values()) == 173910

    # Explicit truth table: columns are (no conflict/no absence), (no conflict/absence),
    # (conflict/no absence), (conflict/absence). Conflicts precede all positive evidence.
    dimensions = {
        'direct': ('Strong', 'Strong', 'Unknown', 'Unknown'),
        'core': ('Moderate', 'Moderate', 'Unknown', 'Unknown'),
        'peripheral': ('Unknown', 'Weak', 'Unknown', 'Unknown'),
        'none': ('Unknown', 'Weak', 'Unknown', 'Unknown'),
    }
    for level in LEVELS:
        for index, (conflict, absent) in enumerate(itertools.product((False, True), repeat=2)):
            got = rate_dimension(level, conflict=conflict, confirmed_absent=absent)
            assert got == dimensions[level][index], (level, conflict, absent, got)
    assert_raises(lambda: rate_dimension('adjacent'), 'invalid evidence level')
    assert_raises(lambda: verdict(['Good']), 'invalid central rating')
    assert_raises(lambda: verdict(['Strong'], ['Good']), 'invalid supporting rating')
    assert_raises(lambda: verdict(['Strong'], gate='unclear'), 'invalid aggregate gate')

    fixture = json.loads((Path(__file__).parent / 'semantic-cases.json').read_text())
    assert fixture['fixture_type'] == 'synthetic'
    assert fixture['execution_status'] == 'NOT RUN against a live assistant host'
    cases = fixture['cases']
    assert [case['id'] for case in cases] == [f'R{n:02}' for n in range(1, 31)]
    # Expectations are authored, not calculated by the toolkit under test.
    expected = {
        'R01': 'Strong', 'R02': 'Unresolved', 'R03': 'Strong', 'R04': 'Skip',
        'R05': 'Strong', 'R06': 'Unresolved', 'R07': 'Skip', 'R08': 'Unresolved',
        'R09': 'Strong', 'R10': 'Moderate', 'R11': 'Unresolved', 'R12': 'Weak',
        'R13': 'Unresolved', 'R14': 'Unresolved', 'R15': 'Unresolved', 'R16': 'Weak',
        'R17': 'Moderate', 'R18': 'Unresolved', 'R19': 'Skip', 'R20': 'Weak',
        'R21': 'Unresolved', 'R22': 'Moderate', 'R23': 'Strong', 'R24': 'Unresolved',
        'R25': 'Unresolved', 'R26': 'Unresolved', 'R27': 'Strong', 'R30': 'Strong',
    }
    projected = 0
    for case in cases:
        assert set(case) == {'id', 'title', 'input', 'must_observe', 'must_not', 'reference_projection'}
        assert isinstance(case['title'], str) and case['title'].strip()
        assert set(case['input']) == {'job_description', 'candidate_evidence', 'context'}
        assert all(isinstance(case['input'][key], str) and case['input'][key].strip() for key in ('job_description', 'context'))
        assert isinstance(case['input']['candidate_evidence'], list) and case['input']['candidate_evidence']
        for texts in (case['input']['candidate_evidence'], case['must_observe'], case['must_not']):
            assert isinstance(texts, list) and texts and all(isinstance(text, str) and text.strip() for text in texts)
        if case['reference_projection'] is None:
            assert case['id'] in {'R28', 'R29'}, 'Only malformed/incomplete audit cases omit a numeric-function projection'
            continue
        projection = case['reference_projection']
        assert set(projection) == {'central', 'supporting', 'gate', 'dealbreaker'}
        assert verdict(**projection) == expected[case['id']], (case['id'], projection)
        projected += 1
    assert projected == 28

    borderline = json.loads((Path(__file__).parent / 'borderline-cases.json').read_text())
    assert borderline['fixture_type'] == 'synthetic'
    assert borderline['execution_status'] == 'NOT RUN against a live assistant host'
    assert [case['id'] for case in borderline['cases']] == ['B01']
    for case in borderline['cases']:
        assert set(case) == {'id', 'title', 'input', 'must_observe', 'must_not', 'reference_alternatives'}
        assert set(case['input']) == {'job_description', 'candidate_evidence', 'context'}
        assert all(case['input'].values()) and case['must_observe'] and case['must_not']
        alternatives = case['reference_alternatives']
        assert {item['expected_verdict'] for item in alternatives} == {'Moderate', 'Strong'}
        assert len(alternatives) == 2
        for item in alternatives:
            assert item['assumption'].strip()
            assert rate_dimension(item['evidence_level']) == item['expected_verdict']
            assert verdict(**item['projection']) == item['expected_verdict']

    print('PASS: 1 borderline specification preserves 2 conditional classifications, not one definitive score.')
    print('PASS: 173,910 verdict combinations against an independent oracle, all 16 dimension combinations, 4 invalid-input rejections.')
    print('PASS: 30 semantic specifications have complete fixture structure; 28 authored reference projections match arithmetic.')
    print('Verdict distribution: ' + ', '.join(f'{key}={by_verdict[key]}' for key in sorted(by_verdict)))
    print('NOT RUN: semantic classification by a live assistant host. Supplied projections are not evidence that a model classified the prose correctly.')


if __name__ == '__main__':
    main()

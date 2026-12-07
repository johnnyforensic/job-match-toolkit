#!/usr/bin/env python3
"""Offline checks for toolkit v1.3. Python 3.9+. No network or dependencies.
Writes only to a temporary directory (person-pack mutation tests), which it deletes."""
import json, re, shutil, sys, tempfile
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools'))

SCHEMA_VERSIONS = {'1.0', '1.1', '1.2'}
# Source reference: S01, S01:P4, S01:P4.1, S03:Q05b, S02:Q05-06 (see build-my-toolkit.md, Stage 1).
SOURCE_ID_RE = re.compile(r'^S\d{2,}$')
LOCATOR_ATOM = r'[A-Za-z]+\d+[A-Za-z]?(?:\.\d+[A-Za-z]?)*'
LOCATOR_PATTERN = LOCATOR_ATOM + r'(?:[-–—](?:[A-Za-z]+)?\d+[A-Za-z]?(?:\.\d+[A-Za-z]?)*)?'
SOURCE_REF_RE = re.compile(r'^(S\d{2,})(?::(' + LOCATOR_PATTERN + r'))?$')
CLAIM_ID_RE = re.compile(r'^C\d{2,}$')
REVIEW_V10 = {'unreviewed', 'approved', 'rejected', 'superseded'}
REVIEW_V11 = REVIEW_V10 | {'simulated'}
RATINGS = ('Strong', 'Moderate', 'Weak', 'Unknown')
EVIDENCE_LEVELS = ('direct', 'core', 'peripheral', 'none')
RULE_NUMBER = {'Skip': 1, 'Unresolved': 2, 'Strong': 3, 'Moderate': 4, 'Weak': 5}
KIND_LABEL = {'resume': 'Résumé', 'interview': 'Interview answers', 'other': 'Source'}


def locator_members(locator):
    """Expand an inclusive same-prefix numeric range; never accept only its start."""
    locator = locator.upper().replace('–', '-').replace('—', '-')
    normalize = lambda value: re.sub(r'\d+', lambda match: str(int(match.group())), value)
    if '-' not in locator:
        if not re.fullmatch(LOCATOR_ATOM, locator):
            raise ValueError('unsupported locator')
        return {normalize(locator)}
    if locator.count('-') != 1:
        raise ValueError('ambiguous locator range')
    start, end = locator.split('-')
    match = re.fullmatch(r'([A-Z]+(?:\d+[A-Z]?\.)*)(\d+)', start)
    if not match:
        raise ValueError('range must have numeric endpoints in the same locator prefix')
    prefix, lo = normalize(match.group(1)), int(match.group(2))
    if end.isdigit():
        hi = int(end)
    else:
        last = re.fullmatch(r'([A-Z]+(?:\d+[A-Z]?\.)*)(\d+)', end)
        if not last or normalize(last.group(1)) != prefix:
            raise ValueError('range must have numeric endpoints in the same locator prefix')
        hi = int(last.group(2))
    if hi < lo or hi - lo >= 1000:
        raise ValueError('reversed or excessively large locator range')
    return {prefix + str(n) for n in range(lo, hi + 1)}


def parse_ref(ref):
    """Return (source_id, locator or None); raise AssertionError on a malformed reference."""
    m = SOURCE_REF_RE.match(ref) if isinstance(ref, str) else None
    assert m, f'Malformed source reference {ref!r}; use S01 or S01:P4'
    if m.group(2):
        locator_members(m.group(2))
    return m.group(1), m.group(2)


def rate_dimension(level, conflict=False, confirmed_absent=False):
    """Rubric v1.2 dimension procedure; first matching step wins."""
    if level not in EVIDENCE_LEVELS:
        raise ValueError('Invalid evidence level')
    if conflict: return 'Unknown'            # step 1
    if level == 'direct': return 'Strong'    # step 2
    if level == 'core': return 'Moderate'    # step 3
    if confirmed_absent: return 'Weak'       # step 4
    return 'Unknown'                         # step 5


def verdict(central, supporting=(), gate='met', dealbreaker=False):
    """Rubric v1.2 precedence, including the materiality test for central Unknowns."""
    if gate not in {'met', 'unknown', 'unmet'} or any(x not in RATINGS for x in [*central, *supporting]):
        raise ValueError('Invalid rubric input')
    if dealbreaker or gate == 'unmet': return 'Skip'
    if gate == 'unknown' or not central: return 'Unresolved'
    if 'Unknown' in central and 'Weak' not in central: return 'Unresolved'
    if all(x == 'Strong' for x in central) and all(x in {'Strong', 'Moderate'} for x in supporting): return 'Strong'
    if all(x in {'Strong', 'Moderate'} for x in central): return 'Moderate'
    return 'Weak'


def validate_profile(p):
    from datetime import date
    assert isinstance(p, dict)
    assert p.get('schema_version') in SCHEMA_VERSIONS
    v11 = p['schema_version'] in {'1.1', '1.2'}
    v12 = p['schema_version'] == '1.2'
    assert set(p) == {'schema_version', 'profile_version', 'updated', 'sources', 'claims'}
    assert all(isinstance(p[k], str) for k in ['schema_version', 'profile_version', 'updated'])
    assert isinstance(p['sources'], list) and isinstance(p['claims'], list)
    assert all(isinstance(x, dict) for x in p['sources'] + p['claims'])
    date.fromisoformat(p['updated'])
    ids = [s['id'] for s in p['sources']]
    assert len(ids) == len(set(ids))
    for s in p['sources']:
        required = {'id', 'title', 'kind', 'supplied_date'}
        optional = {'career_title'} if v11 else set()
        assert required <= set(s) <= required | optional, f'Source keys {sorted(s)}'
        assert all(isinstance(s[k], str) for k in s)
        assert SOURCE_ID_RE.match(s['id']), f'Bad source id {s["id"]}'
        assert s['kind'] in {'resume', 'interview', 'other'}
        date.fromisoformat(s['supplied_date'])
    claimids = [c['id'] for c in p['claims']]
    assert len(claimids) == len(set(claimids))
    for c in p['claims']:
        required = {'id', 'statement', 'kind', 'evidence', 'sources', 'review', 'limits', 'supersedes'}
        if not v12: required.add('visibility')
        assert required <= set(c) <= required | {'visibility'}, f'Claim keys {sorted(c)}'
        assert all(isinstance(c[k], str) for k in ['id', 'statement', 'kind', 'evidence', 'review', 'limits'])
        assert isinstance(c['sources'], list) and all(isinstance(x, str) for x in c['sources'])
        assert c['supersedes'] is None or isinstance(c['supersedes'], str)
        assert CLAIM_ID_RE.match(c['id']), f'Bad claim id {c["id"]}'
        assert c['kind'] in {'fact', 'preference', 'interpretation'}
        assert c['evidence'] in {'documented', 'user-reported', 'inferred', 'unknown'}
        if 'visibility' in c: assert c['visibility'] in {'private', 'career'}
        assert c['review'] in (REVIEW_V11 if v11 else REVIEW_V10), f'Review {c["review"]!r} needs schema 1.1' if c['review'] == 'simulated' else c['review']
        assert all(parse_ref(s)[0] in ids for s in c['sources']), f'{c["id"]} cites an unknown source'
        assert c['evidence'] == 'unknown' or c['sources'], 'Evidence claim needs source'
        assert c['supersedes'] is None or c['supersedes'] in claimids
        assert c['supersedes'] != c['id']
    return True


def is_simulated(p):
    return any(c['review'] == 'simulated' for c in p['claims'])


def career_export(p, allow_simulated=False):
    """Return a current-context projection, without privacy or approval filtering.

    The legacy function/file names and allow_simulated argument remain compatible.
    All active supplied context is included with its evidence/review labels intact.
    Synthetic content remains simulated. Nothing here sends or publishes anything.
    Rejected/superseded history remains in the full profile, not current evidence.
    """
    from copy import deepcopy
    validate_profile(p)
    claims = [deepcopy(c) for c in p['claims'] if c['review'] not in {'rejected', 'superseded'}]
    kept_ids = {c['id'] for c in claims}
    for c in claims:
        if c['supersedes'] not in kept_ids: c['supersedes'] = None
    ids = {parse_ref(ref)[0] for c in claims for ref in c['sources']}
    sources = [deepcopy(source) for source in p['sources'] if source['id'] in ids]
    return {**p, 'sources': sources, 'claims': claims}


def _expect_fail(fn, label):
    try: fn()
    except (AssertionError, ValueError, KeyError): return
    raise AssertionError('Accepted invalid input: ' + label)


def _alex():
    return json.loads((ROOT / 'examples/alex/profile.json').read_text())


def main():
    # --- Rubric precedence (v1.0 cases still hold) ---
    cases = [(['Strong'], [], 'met', False, 'Strong'), (['Strong', 'Strong'], [], 'met', False, 'Strong'), (['Moderate'], [], 'met', False, 'Moderate'),
             (['Weak'], [], 'met', False, 'Weak'), (['Strong'], ['Unknown'], 'met', False, 'Moderate'), (['Strong'], ['Weak'], 'met', False, 'Moderate'),
             (['Unknown'], [], 'met', False, 'Unresolved'), ([], [], 'met', False, 'Unresolved'), (['Strong'], [], 'unknown', False, 'Unresolved'),
             (['Strong'], [], 'unmet', False, 'Skip'), (['Unknown'], [], 'unmet', False, 'Skip'), (['Strong'], [], 'met', True, 'Skip'),
             # v1.1 materiality test
             (['Weak', 'Unknown'], [], 'met', False, 'Weak'), (['Moderate', 'Weak', 'Unknown'], ['Weak'], 'met', False, 'Weak'),
             (['Moderate', 'Unknown'], [], 'met', False, 'Unresolved'), (['Weak', 'Unknown'], [], 'unknown', False, 'Unresolved')]
    for c, s, g, d, want in cases:
        assert verdict(c, s, g, d) == want, (c, s, g, d, want)
    import itertools
    count = 0
    for c in itertools.product(RATINGS, repeat=2):
        for s in [[], ['Strong'], ['Weak'], ['Unknown']]:
            for g in ['met', 'unmet', 'unknown']:
                result = verdict(list(c), s, g)
                assert result in RULE_NUMBER
                if g == 'unmet': assert result == 'Skip'
                if g == 'met' and 'Weak' in c: assert result == 'Weak'
                count += 1
    # --- Dimension procedure ---
    dim_cases = [('direct', False, False, 'Strong'), ('core', False, False, 'Moderate'), ('core', False, True, 'Moderate'),
                 ('peripheral', False, True, 'Weak'), ('none', False, True, 'Weak'), ('peripheral', False, False, 'Unknown'),
                 ('none', False, False, 'Unknown'), ('direct', True, False, 'Unknown')]
    for lvl, conf, absent, want in dim_cases:
        assert rate_dimension(lvl, conf, absent) == want, (lvl, conf, absent)
    _expect_fail(lambda: rate_dimension('adjacent'), 'unknown evidence level')
    # --- JSON and profile provenance ---
    for path in ROOT.rglob('*.json'): json.loads(path.read_text())
    p = _alex(); validate_profile(p)
    out = career_export(p)
    assert {c['id'] for c in out['claims']} == {c['id'] for c in p['claims']}
    assert out['sources'] == p['sources'], 'Source titles and provenance stay available'
    p['claims'][0]['review'] = 'unreviewed'
    p['claims'][1]['evidence'] = 'inferred'
    all_context = career_export(p)
    assert next(c for c in all_context['claims'] if c['id'] == 'C01')['review'] == 'unreviewed'
    assert next(c for c in all_context['claims'] if c['id'] == 'C02')['evidence'] == 'inferred'
    p['claims'][0]['visibility'] = 'private'
    assert 'C01' in {c['id'] for c in career_export(p)['claims']}, 'Legacy label cannot hide useful context'
    all_context['claims'][0]['sources'].append('S02')
    assert all_context['claims'][0]['sources'] != p['claims'][0]['sources'], 'Export must be independent'
    bad = _alex(); bad['claims'][0]['sources'] = ['S09:P1']
    _expect_fail(lambda: validate_profile(bad), 'dangling source')
    for ref in ['S01#P4', 'S01 paragraph 1', 'S1:P1', 'S01:', 'S01:P4 ', 'MISSING:p1']:
        bad = _alex(); bad['claims'][0]['sources'] = [ref]
        _expect_fail(lambda: validate_profile(bad), 'malformed ref ' + ref)
    for ref in ['S01', 'S01:P4', 'S01:P4.1', 'S03:Q05b', 'S02:Q05-06', 'S01:p1']:
        assert parse_ref(ref)
    for field, value in [('statement', {}), ('limits', []), ('sources', 'S01:p1')]:
        typed = _alex(); typed['claims'][0][field] = value
        _expect_fail(lambda: validate_profile(typed), 'field type ' + field)
    typed = _alex(); typed['profile_version'] = 1
    _expect_fail(lambda: validate_profile(typed), 'numeric version')
    corrected = _alex()
    corrected['claims'][0]['review'] = 'superseded'
    corrected['claims'].append(dict(corrected['claims'][0], id='C99', review='approved', supersedes='C01'))
    exported = career_export(corrected)
    validate_profile(exported)
    assert next(c for c in exported['claims'] if c['id'] == 'C99')['supersedes'] is None
    assert corrected['claims'][-1]['supersedes'] == 'C01', 'Export must not mutate correction history'
    # --- Review labels are provenance, not access gates; legacy schemas still validate ---
    legacy = _alex(); legacy['schema_version'] = '1.0'
    for c in legacy['claims']: c['visibility'] = 'private' if c['id'] == 'C06' else 'career'
    validate_profile(legacy)
    legacy['claims'][0]['review'] = 'simulated'
    _expect_fail(lambda: validate_profile(legacy), 'simulated under schema 1.0')
    legacy['schema_version'] = '1.1'; validate_profile(legacy)
    assert is_simulated(career_export(legacy)) and career_export(legacy) == career_export(legacy, allow_simulated=True)
    titled = _alex(); titled['sources'][0]['career_title'] = 'Legacy alternative title'
    t_out = career_export(titled)
    assert t_out['sources'][0]['title'] == titled['sources'][0]['title']
    assert t_out['sources'][0]['career_title'] == 'Legacy alternative title'
    untitled = json.loads(json.dumps(legacy)); untitled['schema_version'] = '1.0'
    untitled['claims'][0]['review'] = 'approved'; untitled['sources'][0]['career_title'] = 'x'
    _expect_fail(lambda: validate_profile(untitled), 'career_title under schema 1.0')
    no_visibility = _alex()
    for c in no_visibility['claims']: c.pop('visibility', None)
    validate_profile(no_visibility)
    no_visibility['schema_version'] = '1.1'
    _expect_fail(lambda: validate_profile(no_visibility), 'missing visibility under legacy schema')
    assert verdict(['Strong', 'Strong']) == 'Strong'  # fictional job A
    assert verdict(['Moderate', 'Weak'], gate='unmet', dealbreaker=True) == 'Skip'  # fictional job B
    # --- Single-file prompt and manifest are in sync with the modular files ---
    import build_master
    assert build_master.render() == (ROOT / 'MASTER-PROMPT.md').read_text(), 'MASTER-PROMPT.md is stale: run python tools/build_master.py'
    assert build_master.manifest() == (ROOT / 'MANIFEST.sha256').read_text(), 'MANIFEST.sha256 is stale: run python tools/build_master.py'
    # --- Person-pack validator: fictional fixture passes, mutations fail ---
    import check_person
    fixture = ROOT / 'tests/person-pack/alex'
    errs, _ = check_person.validate(fixture)
    assert not errs, errs
    mutations = person_pack_mutations()
    for label, mutate, needle in mutations:
        with tempfile.TemporaryDirectory() as tmp:
            pack = Path(tmp) / 'alex'; shutil.copytree(fixture, pack)
            mutate(pack)
            errs, _ = check_person.validate(pack)
            assert any(needle in e for e in errs), f'Mutation not caught: {label}: {errs}'
    print(f'PASS: {len(cases)} fixed rubric cases (incl. 4 materiality cases); {count} exhaustive combinations; {len(dim_cases)} dimension-procedure cases; '
          'all JSON parses; profile provenance; source-reference format; full-context export preserves personal, unreviewed and inferred claims; '
          'source titles and simulation labels preserved; legacy schema compatibility; dangling-source and malformed-reference rejection; field-type rejection; corrected-claim export and history preservation; '
          f'two fictional verdicts; MASTER-PROMPT and MANIFEST in sync; person-pack fixture passes and {len(mutations)} mutations are caught.')
    print('These are deterministic code/data checks, not live AI-host behavior tests or external fact verification.')


def person_pack_mutations():
    def edit(path, old, new):
        t = path.read_text(); assert old in t, (path, old); path.write_text(t.replace(old, new, 1))
    def drop(rel): return lambda d: (d / rel).unlink()
    def bad_locator(d):
        p = d / 'private/profile.json'; j = json.loads(p.read_text()); j['claims'][0]['sources'] = ['S01:P9']; p.write_text(json.dumps(j, indent=2))
    def wrong_rule(d): edit(d / 'analyses/2026-11-10-alex-process-coordinator.md', 'Rule fired: 3 STRONG', 'Rule fired: 4 MODERATE')
    def wrong_verdict(d):
        a = d / 'analyses/2026-11-10-alex-process-coordinator.md'
        edit(a, '| central | JD:A2 | train colleagues on a shared tool | direct | Strong |', '| central | JD:A2 | train colleagues on a shared tool | core | Moderate |')
    def no_package(d):
        a = d / 'analyses/2026-11-10-alex-process-coordinator.md'; t = a.read_text()
        a.write_text(re.sub(r'## Application package\n.*?(?=\n## Integrity check)', '## Application package\nNot included: verdict is Strong.\n', t, flags=re.S))
    def simulate(d):
        p = d / 'private/profile.json'; j = json.loads(p.read_text()); j['claims'][0]['review'] = 'simulated'; p.write_text(json.dumps(j, indent=2))
        c = d / 'career/profile.career.json'; j = json.loads(c.read_text()); j['claims'][0]['review'] = 'simulated'; c.write_text(json.dumps(j, indent=2))
    def jd_no_verify(d): edit(d / 'analyses/JD-fictional-process-coordinator-2026-11-10.md', 'Verified: 2026-11-10', 'Fetched: sometime')
    def stale_export(d):
        c = d / 'career/profile.career.json'; j = json.loads(c.read_text()); j['claims'][0]['statement'] += ' Managed all instructors.'; c.write_text(json.dumps(j, indent=2))
    return [
        ('missing context.md', drop('career/context.md'), 'missing required file career/context.md'),
        ('unresolvable locator', bad_locator, 'does not resolve'),
        ('rule mismatch', wrong_rule, 'Rule fired'),
        ('verdict mismatch with tables', wrong_verdict, 'recomputed verdict'),
        ('missing application package for Strong', no_package, 'application package'),
        ('simulated review unlabeled', simulate, 'SIMULATED REVIEW'),
        ('JD without verification date', jd_no_verify, 'Verified'),
        ('career export out of sync', stale_export, 'career export'),
    ]


if __name__ == '__main__': main()

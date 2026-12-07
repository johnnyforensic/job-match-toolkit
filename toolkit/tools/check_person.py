#!/usr/bin/env python3
"""Read-only, offline person-pack checks. Python 3.9+, no dependencies.

Usage: python tools/check_person.py <person-folder> [--quiet]
Exit 0 means the structural checks passed, NOT approval to share or proof of
factual accuracy, current job availability, or semantic evidence fit.
Unrecognized/malformed readiness data fails closed. Human review is required.
"""
import argparse
from datetime import date
import json
from pathlib import Path
import re
import sys
from urllib.parse import urlsplit

sys.path.insert(0, str(Path(__file__).resolve().parent))
import check

PRIVATE_REQUIRED = ['profile.json', 'interview-state.json', 'about-me.md', 'personal-constitution.md', 'review-notes.md']
CAREER_REQUIRED = ['profile.career.json', 'career-evidence.md', 'story-bank.md', 'professional-preferences.md', 'context.md']
ANALYSIS_HEADINGS = {
    'Recommendation': r'recommendation', 'Fit scorecard': r'fit scorecard', 'Gates': r'gates?\b', 'Dimensions': r'dimension',
    'Rule walk': r'rule walk|precedence|rule (that )?fired', 'Strengths': r'strength',
    'Gaps and bridges': r'gaps?\b', 'Verdict-changing questions': r'verdict-changing',
    'Personal alignment': r'personal alignment', 'Next steps': r'next steps',
    'Application package': r'application package', 'Integrity check': r'integrity check'}
STEP_RATING = {'1': 'Unknown', '2': 'Strong', '3': 'Moderate', '4': 'Weak', '5': 'Unknown'}
STEP_LEVELS = {'1': set(check.EVIDENCE_LEVELS), '2': {'direct'}, '3': {'core'}, '4': {'peripheral', 'none'}, '5': {'peripheral', 'none'}}
LOCATOR_LINE_RE = re.compile(r'^[#\s>*-]*(' + check.LOCATOR_PATTERN + r')(?=[\s:.,)]|$)')
CLAIM_CITE_RE = re.compile(r'(?<![A-Za-z0-9])C\d{2,}(?![A-Za-z0-9])')
CLAIM_RANGE_RE = re.compile(r'(?<![A-Za-z0-9])(C\d{2,})\s*[-–—]\s*(C?\d{2,})(?![A-Za-z0-9])')
JD_REF_RE = re.compile(r'(?<!\w)JD:(' + check.LOCATOR_PATTERN + r')(?![\w.\-–—])')
PLACEHOLDERS = {'', '-', '—', '–', 'tbd', 'todo', 'n/a', 'none', 'unknown', '[fill]', 'not supplied'}
PROFILE_ERRORS = (AssertionError, KeyError, ValueError, TypeError, AttributeError)


def words(text):
    return re.findall(r'[a-z0-9]+', text.lower().replace('’', "'"))


def substantive(text):
    return text.strip().lower() not in PLACEHOLDERS and not re.fullmatch(r'\[.*\]', text.strip())


def read_text(path, errors):
    try:
        return path.read_text(encoding='utf-8')
    except (OSError, UnicodeError) as exc:
        errors.append(f'{path.name}: cannot read UTF-8 text ({type(exc).__name__})')
        return None


def load_json(path, errors):
    raw = read_text(path, errors)
    if raw is None:
        return None
    try:
        def unique_keys(pairs):
            out = {}
            for key, value in pairs:
                if key in out:
                    raise ValueError(f'duplicate JSON key {key}')
                out[key] = value
            return out
        return json.loads(raw, object_pairs_hook=unique_keys)
    except (ValueError, TypeError) as exc:
        errors.append(f'{path.name}: cannot parse JSON ({exc})')
        return None


# Shared by source references, source headings and JD references.
locator_members = check.locator_members


def collect_locators(text, owner, errors):
    locs = set()
    for line in text.splitlines():
        match = LOCATOR_LINE_RE.match(line)
        if match:
            try:
                locs.update(locator_members(match.group(1)))
            except ValueError as exc:
                errors.append(f'{owner}: invalid locator heading ({exc})')
    return locs


def source_files(pack, errors):
    files = {}
    for path in sorted((pack / 'sources').glob('*.md')):
        match = re.match(r'^(S\d{2,})-', path.name)
        if not match:
            errors.append(f'sources/{path.name}: name must start with a source ID, e.g. S01-resume.md')
            continue
        sid = match.group(1)
        if sid in files:
            errors.append(f'sources/: two files for {sid}')
        text = read_text(path, errors)
        if text is None:
            continue
        first = text.splitlines()[:1]
        if not first or not re.match(rf'^#\s*{sid}\b', first[0]):
            errors.append(f'sources/{path.name}: first line must start with "# {sid}"')
        files[sid] = (path, collect_locators(text, f'sources/{path.name}', errors))
    return files


def check_refs(owner, refs, srcfiles, errors):
    for ref in refs:
        try:
            sid, loc = check.parse_ref(ref)
            members = locator_members(loc) if loc else set()
        except (AssertionError, ValueError) as exc:
            errors.append(f'{owner}: invalid reference ({exc})')
            continue
        if sid not in srcfiles:
            errors.append(f'{owner}: reference {ref} has no file in sources/')
        elif members - srcfiles[sid][1]:
            errors.append(f'{owner}: reference {ref} does not resolve fully in sources/{srcfiles[sid][0].name}')


def claim_citations(text, owner='', errors=None):
    ids = set(CLAIM_CITE_RE.findall(text))
    for match in CLAIM_RANGE_RE.finditer(text):
        start, end = match.groups()
        lo, hi = int(start[1:]), int(end.lstrip('C'))
        if hi < lo or hi - lo >= 1000:
            if errors is not None:
                errors.append(f'{owner}: invalid claim citation range')
            continue
        width = max(2, len(start) - 1)
        ids.update(f'C{n:0{width}d}' for n in range(lo, hi + 1))
    return ids


def first_word(cell):
    match = re.search(r'[A-Za-z/]+', cell.replace('*', ''))
    return match.group() if match else ''


def section(text, heading_re):
    # Match only the heading, not subsequent lines (no DOTALL in the heading).
    match = re.search(rf'^##\s+[^\n]*(?:{heading_re})[^\n]*\n(?P<body>[\s\S]*?)(?=^##\s|\Z)', text, re.I | re.M)
    return match.group('body').strip() if match else None


def table_after(text, heading_re, required=(), owner='', errors=None):
    lines = text.splitlines()
    start = next((i for i, line in enumerate(lines) if line.startswith('## ') and re.search(heading_re, line, re.I)), None)
    if start is None:
        return None
    rows, header, separator = [], None, False
    for line in lines[start + 1:]:
        if line.startswith('## '):
            break
        if not line.strip().startswith('|'):
            if header is not None:
                break
            continue
        cells = [cell.strip() for cell in line.strip().strip('|').split('|')]
        if header is None:
            header = [cell.lower() for cell in cells]
            if errors is not None and (len(header) != len(set(header)) or not set(required) <= set(header)):
                errors.append(f'{owner}: table needs unique columns including {", ".join(required)}')
            continue
        if all(re.fullmatch(r':?-{3,}:?', cell) for cell in cells):
            if separator or rows or len(cells) != len(header):
                if errors is not None:
                    errors.append(f'{owner}: malformed table separator')
            separator = True
            continue
        if errors is not None and (not separator or len(cells) != len(header)):
            errors.append(f'{owner}: table row width/separator mismatch')
        rows.append(dict(zip(header, cells)))
    if header is not None and not separator and errors is not None:
        errors.append(f'{owner}: table separator is missing')
    return rows


HEADER_KEYS = {
    'status', 'use', 'version', 'updated', 'claims used', 'claim reviews',
    'verdict', 'rule fired', 'rubric', 'toolkit', 'analysis date', 'job source',
    'jd capture', 'profile version', 'review mode', 'source url', 'source type',
    'verified', 'verification note', 'fetch attempt', 'posting status',
    'posted / updated', 'location and arrangement', 'pay',
    "fields not confirmed on the employer's page",
}
HISTORY_HEADINGS = {'claim history (not current evidence)', 'superseded claims (history only)'}


def current_claim_text(text):
    """Exclude only explicitly bounded history sections from current evidence.

    All IDs, including history, are still checked for existence separately.
    Gate/dimension tables never use this exemption.
    """
    current, history = [], False
    for line in text.splitlines():
        heading = re.match(r'^#{1,2}\s+(.+?)\s*#*\s*$', line)
        if heading:
            history = heading.group(1).casefold() in HISTORY_HEADINGS
        if not history:
            current.append(line)
    return '\n'.join(current)


def headers(text, owner, errors):
    """Read known preamble metadata only, before a section or horizontal rule."""
    preamble = re.split(r'^(?:##\s|\s*(?:---+|\*\*\*+|___+)\s*$)', text, maxsplit=1, flags=re.M)[0]
    out = {}
    for line in preamble.splitlines():
        for part in re.split(r'\s+·\s+(?=[A-Za-z][A-Za-z /-]*:)', line):
            match = re.match(r'^\s*\**([A-Za-z][A-Za-z /-]*?):\**\s*(.*?)\s*$', part)
            if match:
                key = match.group(1).lower()
                if key not in HEADER_KEYS:
                    continue
                if key in out:
                    errors.append(f'{owner}: duplicate header {key}')
                out[key] = match.group(2).strip().strip('*').strip()
    return out


def valid_date(value):
    try:
        return bool(re.fullmatch(r'\d{4}-\d{2}-\d{2}', value)) and date.fromisoformat(value) <= date.today()
    except (ValueError, TypeError):
        return False


def check_review_labels(owner, text, claims, errors):
    """Review labels follow the claims this document uses, not the whole pack."""
    fields = headers(text, owner, errors)
    ids = claim_citations(current_claim_text(text), owner, errors)
    used = {cid: claims[cid]['review'] for cid in ids if cid in claims
            and claims[cid]['review'] not in {'superseded', 'rejected'}}
    simulated = 'simulated' in used.values()
    unreviewed = 'unreviewed' in used.values()
    expected_mode = 'simulated' if simulated else 'real'
    if 'review mode' in fields and fields['review mode'].lower() != expected_mode:
        errors.append(f'{owner}: Review mode contradicts cited claim states; expected {expected_mode}')
    status = fields.get('status', '').upper()
    if simulated and status != 'SIMULATED REVIEW':
        errors.append(f'{owner}: simulated claims need exact "Status: SIMULATED REVIEW" header')
    elif not simulated and status == 'SIMULATED REVIEW':
        errors.append(f'{owner}: simulated status without cited simulated claims')
    if unreviewed and not simulated and status != 'PROVISIONAL':
        errors.append(f'{owner}: unreviewed claims need exact "Status: PROVISIONAL" header')
    if (simulated or unreviewed) and re.search(r'\ball (?:example )?claims approved\b|\ball reviewed\b', text, re.I):
        errors.append(f'{owner}: blanket approved/reviewed statement contradicts claim review states')
    # Keep individual real claims real in a mixed demonstration; a document
    # banner never changes the underlying claims' provenance.
    if simulated or unreviewed or 'claim reviews' in fields:
        raw = fields.get('claim reviews', '')
        found = re.findall(r'(C\d{2,})=(approved|unreviewed|simulated)', raw)
        listed = dict(found)
        remainder = re.sub(r'C\d{2,}=(?:approved|unreviewed|simulated)', '', raw)
        if (not raw or re.sub(r'[;,\s]', '', remainder) or len(found) != len(listed)
                or listed != used):
            errors.append(f'{owner}: Claim reviews must list each current cited claim and its exact review state, e.g. C01=unreviewed; C02=simulated')
    return fields, simulated



def check_jd(rel, text, errors, warnings=None):
    fields = headers(text, rel, errors)
    url = fields.get('source url', '')
    source_type = first_word(fields.get('source type', '')).lower()
    unverified = fields.get('verified', '').lower() == 'unverified'
    try:
        parsed = urlsplit(url)
    except ValueError:
        parsed = urlsplit('')
    has_url = parsed.scheme in {'http', 'https'} and bool(parsed.netloc) and not parsed.username and not parsed.password
    if not has_url and not (unverified and source_type == 'pasted' and url.lower() == 'not supplied'):
        errors.append(f'{rel}: JD capture needs "Source URL: https://..." without credentials, or "not supplied" for unverified pasted text')
    if source_type not in {'employer', 'aggregator', 'pasted'}:
        errors.append(f'{rel}: JD capture needs "Source type: employer|aggregator|pasted"')
    posting_status = fields.get('posting status', 'unknown').lower()
    if posting_status in {'closed', 'expired'}:
        errors.append(f'{rel}: posting is explicitly closed/expired; provisional mode cannot restore a current vacancy')
    elif posting_status not in {'open', 'unknown'}:
        errors.append(f'{rel}: Posting status must be open, unknown, or closed')
    observed_pattern = r'(\d{4}-\d{2}-\d{2}),?\s+HTTP\s+(\d{3})(?:\s+\([^\n]*\))?'
    verified = re.fullmatch(observed_pattern, fields.get('verified', ''), re.I)
    attempt = None
    if unverified:
        note = fields.get('verification note', '')
        if not substantive(note) or len(words(note)) < 4:
            errors.append(f'{rel}: unverified source needs "Verification note:" explaining what is unverified')
        if fields.get('fetch attempt'):
            attempt = re.fullmatch(observed_pattern, fields['fetch attempt'], re.I)
            if not attempt or not valid_date(attempt.group(1)) or not 100 <= int(attempt.group(2)) <= 599:
                errors.append(f'{rel}: Fetch attempt must record a valid actual date and HTTP status, or be omitted')
        if warnings is not None:
            detail = f'; recorded fetch attempt HTTP {attempt.group(2)}' if attempt else ''
            warnings.append(f'{rel}: unverified job source{detail}; current vacancy availability is not established')
    else:
        if not verified or not valid_date(verified.group(1)):
            errors.append(f'{rel}: JD capture needs a valid nonfuture "Verified: YYYY-MM-DD, HTTP <status>" or explicit "Verified: unverified"')
        elif not 200 <= int(verified.group(2)) < 300:
            errors.append(f'{rel}: JD verification HTTP {verified.group(2)} is not successful; use explicit unverified metadata and preserve this under Fetch attempt for a provisional analysis')
        if source_type == 'pasted':
            errors.append(f'{rel}: pasted text is unverified; use employer/aggregator only after actually checking that source')
        if fields.get('fetch attempt'):
            errors.append(f'{rel}: Fetch attempt belongs to explicit unverified mode; do not mix verification states')
    return {'url': url, 'date': verified.group(1) if verified else None,
            'http': verified.group(2) if verified else None, 'verified': not unverified,
            'source_type': source_type, 'locators': collect_locators(text, rel, errors)}


def check_jd_refs(owner, cell, jd, errors):
    refs = JD_REF_RE.findall(cell)
    if not refs:
        errors.append(f'{owner}: JD ref needs an actual JD locator')
    for ref in refs:
        try:
            if locator_members(ref) - jd.get('locators', set()):
                errors.append(f'{owner}: JD:{ref} does not resolve in the captured JD')
        except ValueError as exc:
            errors.append(f'{owner}: invalid JD locator ({exc})')


def check_package(owner, package, errors):
    names = ('Tailored résumé bullets', 'Cover letter', 'Outreach draft',
             'Interview preparation', 'Story deployment', 'Questions for the employer')
    parts = {}
    for name in names:
        matches = re.findall(rf'^###\s+{re.escape(name)}\s*\n([\s\S]*?)(?=^###?\s|\Z)', package, re.M | re.I)
        if len(matches) != 1 or not substantive(matches[0]):
            errors.append(f'{owner}: application package needs complete "{name}" subsection')
        else:
            parts[name] = matches[0].strip()
    bullets = parts.get('Tailored résumé bullets')
    if bullets and not re.search(r'^\s*(?:[-*]|\d+\.)\s+\S', bullets, re.M):
        errors.append(f'{owner}: tailored résumé bullets must contain draft bullets')
    letter = parts.get('Cover letter')
    if letter:
        paragraphs = [p for p in re.split(r'\n\s*\n', letter) if len(words(p)) >= 5]
        if len(paragraphs) < 3 or re.match(r'(?:cover[- ]letter )?opening:', letter, re.I):
            errors.append(f'{owner}: cover letter must be a complete multi-paragraph draft, not an opening')
    for name, minimum, maximum in [('Interview preparation', 5, 7), ('Questions for the employer', 3, 5)]:
        if name in parts:
            count = len(re.findall(r'^\s*(?:\d+\.|[-*])\s+\S', parts[name], re.M))
            if not minimum <= count <= maximum:
                errors.append(f'{owner}: {name} needs {minimum}–{maximum} listed questions')
    outreach = parts.get('Outreach draft', '')
    if outreach.lower().startswith('not included') and not re.match(r'Not included:\s*\S.+', outreach, re.I):
        errors.append(f'{owner}: omitted outreach needs a reason')


def check_analysis(rel, text, pack, simulated, errors, warnings, exported=None, profile=None, conflicts=None):
    exported = exported or {}
    conflicts = conflicts or set()
    fields = headers(text, rel, errors)
    verdict = fields.get('verdict', '')
    if verdict not in check.RULE_NUMBER:
        errors.append(f'{rel}: header needs exact "Verdict: Strong|Moderate|Weak|Skip|Unresolved"')
        return
    rule = re.fullmatch(r'(\d+)(?:\s+(Strong|Moderate|Weak|Skip|Unresolved))?', fields.get('rule fired', ''), re.I)
    if not rule or int(rule.group(1)) != check.RULE_NUMBER[verdict] or (rule.group(2) and rule.group(2).lower() != verdict.lower()):
        errors.append(f'{rel}: "Rule fired" must be {check.RULE_NUMBER[verdict]} {verdict}')
    if fields.get('rubric') not in {'v1.1', 'v1.2', 'v1.3'}:
        errors.append(f'{rel}: unsupported or missing Rubric; legacy rubric checks cannot be skipped')
    mode = fields.get('review mode', '').lower()
    if mode != ('simulated' if simulated else 'real'):
        errors.append(f'{rel}: exact "Review mode: {"simulated" if simulated else "real"}" required')
    if profile is not None and fields.get('profile version') != profile['profile_version']:
        errors.append(f'{rel}: Profile version is stale or does not match the career export')
    if not valid_date(fields.get('analysis date', '')):
        errors.append(f'{rel}: Analysis date must be a valid nonfuture ISO date')
    elif profile is not None and fields['analysis date'] < profile['updated']:
        errors.append(f'{rel}: analysis predates profile update; regenerate the analysis')
    cap = fields.get('jd capture', '').strip('`')
    target = pack / cap
    jd = {}
    if (not cap or Path(cap).is_absolute() or '..' in Path(cap).parts or
            not cap.startswith('analyses/JD-') or target.suffix != '.md' or not target.is_file()):
        errors.append(f'{rel}: "JD capture:" must name an existing analyses/JD-*.md inside the pack')
    else:
        captured = read_text(target, errors)
        if captured is not None:
            jd = check_jd(cap, captured, errors, warnings)
    src = fields.get('job source', '')
    url = re.search(r'https?://[^\s()]+', src)
    verified = re.search(r'\bverified\s+(\d{4}-\d{2}-\d{2}),?\s+HTTP\s+(\d{3})\b', src, re.I)
    if jd.get('verified') is False:
        if fields.get('status', '').upper() not in {'PROVISIONAL', 'SIMULATED REVIEW'}:
            errors.append(f'{rel}: unverified job source requires Status: PROVISIONAL (or SIMULATED REVIEW for tests)')
        if not re.search(r'\bunverified\b', src, re.I) or verified or re.search(r'\bHTTP\b', src, re.I):
            errors.append(f'{rel}: unverified Job source must say unverified without a verification date/HTTP claim')
        if jd.get('url', '').lower() == 'not supplied':
            if not re.match(r'^pasted text\b', src, re.I) or url:
                errors.append(f'{rel}: URL-free pasted capture needs "Job source: pasted text · unverified"')
        elif not url or url.group() != jd.get('url'):
            errors.append(f'{rel}: unverified Job source URL differs from JD capture')
        if not re.search(r'\bunverified\b', section(text, 'integrity check') or '', re.I):
            errors.append(f'{rel}: Integrity check must disclose unverified job availability')
    else:
        if not url or not verified or not valid_date(verified.group(1)):
            errors.append(f'{rel}: "Job source:" needs URL and "verified YYYY-MM-DD, HTTP <status>"')
        elif jd and (url.group() != jd.get('url') or verified.group(1) != jd.get('date') or verified.group(2) != jd.get('http')):
            errors.append(f'{rel}: Job source URL/date/HTTP status differs from JD capture')
        if verified and fields.get('analysis date', '') < verified.group(1):
            errors.append(f'{rel}: analysis predates JD verification')
    heads = [re.sub(r'^##\s+[\d.]*\s*', '', line) for line in text.splitlines() if line.startswith('## ')]
    for label, regex in ANALYSIS_HEADINGS.items():
        matching = [heading for heading in heads if re.search(regex, heading, re.I)]
        if len(matching) != 1:
            errors.append(f'{rel}: needs exactly one section "{label}"')
        elif not substantive(section(text, regex) or ''):
            errors.append(f'{rel}: section "{label}" must not be empty or a placeholder')
    if simulated and 'SIMULATED REVIEW' not in (section(text, 'integrity check') or ''):
        errors.append(f'{rel}: Integrity check must identify SIMULATED REVIEW')
    pkg = section(text, 'application package')
    if pkg is not None:
        if verdict in {'Strong', 'Moderate'} and (pkg.lower().startswith('not included') or len(pkg) < 200):
            errors.append(f'{rel}: verdict {verdict} requires an application package')
        if verdict in {'Strong', 'Moderate'} or re.search(r'requested by user', pkg, re.I):
            check_package(rel, pkg, errors)
        if verdict not in {'Strong', 'Moderate'} and not re.search(r'not included|requested by user', pkg, re.I):
            errors.append(f'{rel}: application package for {verdict} must say "Not included" or "Requested by user"')
    gates = table_after(text, r'^##\s+[\d.]*\s*gates?\b',
                        ('gate', 'jd ref', 'kind', 'candidate evidence', 'status'), f'{rel} Gates', errors) or []
    gate_section = section(text, r'gates?\b') or ''
    no_gates = re.search(r'^No applicable gates:\s*(.+)$', gate_section, re.M | re.I)
    if not gates and (not no_gates or not substantive(no_gates.group(1)) or len(words(no_gates.group(1))) < 4):
        errors.append(f'{rel}: missing Gates table; give explicit "No applicable gates: <reason>" instead')
    if gates and no_gates:
        errors.append(f'{rel}: Gates table contradicts No applicable gates declaration')
    gstat = []
    for row in gates:
        owner = f'{rel} gate {row.get("gate", "?")}'
        status = row.get('status', '').lower()
        kind = row.get('kind', '').lower()
        if status not in {'met', 'unknown', 'unmet', 'n/a'}:
            errors.append(f'{owner}: gate status must be exactly met/unknown/unmet/n/a')
            continue
        for column in ('gate', 'kind', 'candidate evidence'):
            if not substantive(row.get(column, '')):
                errors.append(f'{owner}: {column} needs explicit content')
        check_jd_refs(owner, row.get('jd ref', ''), jd, errors)
        if not re.match(r'^(user dealbreaker|mandatory (?:condition|non-substitutable)|preferred|unclear)(?:\b|$)', kind):
            errors.append(f'{owner}: Kind must identify user dealbreaker, mandatory non-substitutable condition, preferred, or unclear')
        if kind.startswith('preferred') and status != 'n/a':
            errors.append(f'{owner}: preferred criterion cannot be a gate; use n/a and assess it as a dimension')
        if kind.startswith('unclear') and status != 'unknown':
            immaterial = re.search(r'Ambiguity immaterial:\s*(.+)', row.get('candidate evidence', ''), re.I)
            if status not in {'met', 'n/a'} or not immaterial or len(words(immaterial.group(1))) < 4:
                errors.append(f'{owner}: unclear material gate must be unknown; met/n/a needs Ambiguity immaterial: <reason>')
        ids = claim_citations(' '.join(row.values()), owner, errors)
        if status in {'met', 'unmet'} and not ids:
            errors.append(f'{owner}: met/unmet needs candidate claim evidence')
        if status in {'met', 'unmet'}:
            for cid in ids:
                if cid not in exported or exported[cid]['evidence'] not in {'documented', 'user-reported'}:
                    errors.append(f'{owner}: {cid} is not current documented/user-reported gate evidence')
        if ids & conflicts and status != 'unknown':
            errors.append(f'{owner}: unresolved claim conflict requires unknown gate status')
        gstat.append(status)
    gate = 'unmet' if 'unmet' in gstat else 'unknown' if 'unknown' in gstat else 'met'
    db = re.findall(r'^User dealbreaker violated:\**\s*(yes|no)\s*$', gate_section, re.M | re.I)
    if len(db) != 1:
        errors.append(f'{rel}: needs one "User dealbreaker violated: yes|no" under Gates')
    if db and db[0].lower() == 'yes' and not any(row.get('kind', '').lower().startswith('user dealbreaker') and row.get('status', '').lower() == 'unmet' for row in gates):
        errors.append(f'{rel}: violated user dealbreaker needs an explicit unmet gate with evidence')
    if db and db[0].lower() == 'no' and any(row.get('kind', '').lower().startswith('user dealbreaker') and row.get('status', '').lower() == 'unmet' for row in gates):
        errors.append(f'{rel}: dealbreaker declaration contradicts unmet user dealbreaker')
    dims = table_after(text, r'^##\s+[\d.]*\s*dimension',
                       ('dimension', 'role', 'jd ref', 'core', 'evidence level', 'rating', 'step', 'claims', 'limits'),
                       f'{rel} Dimensions', errors) or []
    central, supporting, seen = [], [], set()
    for row in dims:
        name = row.get('dimension', '')
        owner = f'{rel} dimension {name or "?"}'
        if name.lower() in seen:
            errors.append(f'{owner}: duplicate dimension')
        seen.add(name.lower())
        for column in ('dimension', 'core', 'limits'):
            if not substantive(row.get(column, '')):
                errors.append(f'{owner}: {column} needs explicit content')
        check_jd_refs(owner, row.get('jd ref', ''), jd, errors)
        role, rating = row.get('role', '').lower(), row.get('rating', '')
        if role == 'n/a':
            continue
        if role not in {'central', 'supporting'} or rating not in check.RATINGS:
            errors.append(f'{owner}: dimension row needs exact Role central/supporting and Rating Strong/Moderate/Weak/Unknown')
            continue
        (central if role == 'central' else supporting).append(rating)
        level, step = row.get('evidence level', '').lower(), row.get('step', '')
        if level not in check.EVIDENCE_LEVELS or step not in STEP_RATING:
            errors.append(f'{owner}: dimension rows need exact Evidence level and Step 1–5')
        elif STEP_RATING[step] != rating or level not in STEP_LEVELS[step]:
            errors.append(f'{owner}: rating {rating} is inconsistent with evidence level {level} and step {step}')
        ids = claim_citations(row.get('claims', ''), owner, errors)
        if (level in {'direct', 'core', 'peripheral'} or step in {'1', '4'}) and not ids:
            errors.append(f'{owner}: evidence-bearing dimension needs candidate Claims citations')
        for cid in ids:
            if cid not in exported:
                errors.append(f'{owner}: {cid} is not usable exported evidence')
            elif level in {'direct', 'core'} and exported[cid]['evidence'] not in {'documented', 'user-reported'}:
                errors.append(f'{owner}: {cid} lacks documented/user-reported evidence for {level}')
        if ids & conflicts and (rating != 'Unknown' or step != '1'):
            errors.append(f'{owner}: unresolved claim conflict requires Unknown and step 1')
    if not dims:
        errors.append(f'{rel}: no dimension table found')
    scorecard = table_after(text, r'^##\s+[\d.]*\s*fit scorecard',
                            ('dimension', 'role', 'rating', 'why'), f'{rel} Fit scorecard', errors) or []
    score_keys = lambda rows: sorted((row.get('dimension', '').lower(), row.get('role', '').lower(), row.get('rating', '')) for row in rows if row.get('role', '').lower() != 'n/a')
    if not scorecard or score_keys(scorecard) != score_keys(dims):
        errors.append(f'{rel}: Fit scorecard must match the Dimensions evidence table')
    for row in scorecard:
        if not substantive(row.get('why', '')):
            errors.append(f'{rel}: Fit scorecard needs a useful Why for each dimension')
    try:
        recomputed = check.verdict(central, supporting, gate, bool(db and db[0].lower() == 'yes'))
        if recomputed != verdict:
            errors.append(f'{rel}: recomputed verdict {recomputed} differs from header {verdict}')
    except ValueError as exc:
        errors.append(f'{rel}: {exc}')
    vq = section(text, 'verdict-changing')
    if vq is not None and verdict == 'Unresolved' and not re.search(r'\|\s*\d+\s*\|', vq) and not re.search(r'^\s*\d+\.', vq, re.M):
        errors.append(f'{rel}: Unresolved must list the verdict-changing questions')


def validate_state(state, profile, srcfiles, errors, owner='context/interview-state.json'):
    req = {'schema_version', 'checkpoint', 'profile_version', 'topics', 'pending_conflicts', 'next_questions'}
    if not isinstance(state, dict) or set(state) != req:
        errors.append(f'{owner}: keys must be {sorted(req)}')
        return [], False
    if state['schema_version'] != '1.0':
        errors.append(f'{owner}: schema_version must be 1.0')
    for field in ('checkpoint', 'profile_version'):
        if not isinstance(state[field], str) or not state[field].strip():
            errors.append(f'{owner}: {field} must be a nonempty string')
    if state['profile_version'] != profile['profile_version']:
        errors.append(f'{owner}: profile_version is stale')
    for field in ('pending_conflicts', 'next_questions'):
        if not isinstance(state[field], list) or not all(isinstance(item, str) and item.strip() for item in state[field]):
            errors.append(f'{owner}: {field} must be an array of nonempty strings')
    if not isinstance(state['topics'], dict):
        errors.append(f'{owner}: topics must be an object')
    else:
        for name, topic in state['topics'].items():
            if not isinstance(topic, dict) or set(topic) != {'status', 'sources'}:
                errors.append(f'{owner} topic {name}: needs status and sources only')
                continue
            if not isinstance(topic['status'], str) or topic['status'] not in {'pending', 'answered', 'skipped', 'unknown'}:
                errors.append(f'{owner} topic {name}: bad status')
            if not isinstance(topic['sources'], list) or not all(isinstance(ref, str) for ref in topic['sources']):
                errors.append(f'{owner} topic {name}: sources must be a string array')
            else:
                check_refs(f'interview-state topic {name}', topic['sources'], srcfiles, errors)
    pending = state['pending_conflicts'] if isinstance(state['pending_conflicts'], list) else []
    return [entry for entry in pending if isinstance(entry, str)], True


def validate(pack):
    pack = Path(pack)
    errors, warnings = [], []
    if not pack.is_dir():
        return ['person folder does not exist or is not a directory'], warnings
    # Never read through symlinks or out-of-pack JD paths.
    if pack.is_symlink() or any(path.is_symlink() for path in pack.rglob('*')):
        return ['person pack must not contain symbolic links'], warnings
    storage = 'context' if (pack / 'context').is_dir() else 'private'
    if (pack / 'context').is_dir() and (pack / 'private').is_dir():
        errors.append('both context/ and legacy private/ exist; choose one authoritative full profile')
    for sub in ('sources', storage):
        if not (pack / sub).is_dir():
            errors.append(f'missing folder {sub}/')
    has_career = (pack / 'career').is_dir()
    for filename in PRIVATE_REQUIRED:
        if not (pack / storage / filename).is_file():
            errors.append(f'missing required file {storage}/{filename}')
    if has_career:
        for filename in CAREER_REQUIRED:
            if not (pack / 'career' / filename).is_file():
                errors.append(f'missing required file career/{filename}')
    else:
        warnings.append('no career/ folder: personal-only pack, career checks skipped')
    priv = load_json(pack / storage / 'profile.json', errors)
    if priv is None:
        return errors, warnings
    try:
        check.validate_profile(priv)
        if not priv['profile_version'].strip():
            raise ValueError('profile_version cannot be empty')
    except PROFILE_ERRORS as exc:
        errors.append(f'{storage}/profile.json: invalid profile ({type(exc).__name__}: {exc})')
        return errors, warnings
    srcfiles = source_files(pack, errors)
    if not srcfiles:
        errors.append('sources/ has no source files')
    for src in priv['sources']:
        if src['id'] not in srcfiles:
            errors.append(f'{storage}/profile.json: source {src["id"]} has no file in sources/')
    for claim in priv['claims']:
        check_refs(f'{storage}/profile.json {claim["id"]}', claim['sources'], srcfiles, errors)
        if not claim['statement'].strip():
            errors.append(f'{storage}/profile.json {claim["id"]}: statement is empty')
    state = load_json(pack / storage / 'interview-state.json', errors)
    pending, _ = validate_state(state, priv, srcfiles, errors, f'{storage}/interview-state.json') if state is not None else ([], False)
    simulated = check.is_simulated(priv)
    claims = {claim['id']: claim for claim in priv['claims']}
    exported, car = {}, None
    if has_career:
        car = load_json(pack / 'career/profile.career.json', errors)
        if car is not None:
            try:
                check.validate_profile(car)
                want = check.career_export(priv, allow_simulated=simulated)
                def canonical(profile):
                    return {**profile, 'claims': sorted(profile['claims'], key=lambda item: item['id']),
                            'sources': sorted(profile['sources'], key=lambda item: item['id'])}
                if canonical(car) != canonical(want):
                    errors.append(f'career/profile.career.json: career export out of sync with {storage}/profile.json (including metadata; regenerate with check.career_export)')
                # Expected export is authority, even if the supplied export is tampered with.
                exported = {claim['id']: claim for claim in want['claims']}
                for cid, claim in exported.items():
                    if claim['supersedes'] in exported:
                        errors.append(f'career/profile.career.json: {cid} supersedes still-active {claim["supersedes"]}; resolve correction review states')
            except PROFILE_ERRORS as exc:
                errors.append(f'career/profile.career.json: invalid profile ({type(exc).__name__}: {exc})')
    conflict_ids = set()
    unscoped = False
    for conflict in pending:
        ids = claim_citations(conflict, 'pending_conflicts', errors)
        if not ids or ids - set(claims):
            unscoped = True
        conflict_ids.update(ids & set(exported))
    scan = sorted((pack / 'career').rglob('*')) if has_career else []
    scan += sorted((pack / storage).glob('*.md'))
    scan += sorted((pack / 'analyses').rglob('*')) if (pack / 'analyses').is_dir() else []
    analyses = []
    for path in scan:
        if not path.is_file():
            continue
        rel = path.relative_to(pack).as_posix()
        if path.suffix not in {'.md', '.json', '.txt'}:
            errors.append(f'{rel}: unsupported context file type; cannot validate it')
            continue
        text = read_text(path, errors)
        if text is None:
            continue
        is_analysis = path.is_relative_to(pack / 'analyses') if sys.version_info >= (3, 9) else 'analyses' in path.relative_to(pack).parts[:1]
        if is_analysis and path.name.startswith('JD-') and path.suffix == '.md':
            check_jd(rel, text, errors, warnings)
            continue  # Raw third-party captures are checked separately.
        if is_analysis:
            if path.suffix != '.md':
                errors.append(f'{rel}: analyses must be Markdown')
            else:
                analyses.append((rel, text))
        current_ids = claim_citations(current_claim_text(text), rel, errors) if path.suffix == '.md' else claim_citations(text, rel, errors)
        for cid in sorted(claim_citations(text, rel, errors)):
            if cid not in claims:
                errors.append(f'{rel}: cites unknown claim {cid}')
            elif cid in current_ids and claims[cid]['review'] in {'superseded', 'rejected'}:
                errors.append(f'{rel}: cites {cid}, which is not current context evidence ({claims[cid]["review"]})')
        if path.suffix == '.md':
            fields, document_simulated = check_review_labels(rel, text, claims, errors)
            # Existing explicitly versioned documents must never silently go stale.
            version = fields.get('version', fields.get('profile version'))
            if version is not None and version != priv['profile_version']:
                errors.append(f'{rel}: document version is stale relative to the profile')
            if fields.get('updated', priv['updated']) != priv['updated']:
                errors.append(f'{rel}: document Updated date is stale relative to the profile')
    if analyses and not has_career:
        errors.append('analyses exist but career/ export is missing')
    if analyses and unscoped:
        errors.append('pending_conflicts must identify affected claim IDs before analysis readiness can be checked')
    for rel, text in analyses:
        document_simulated = any(claims[cid]['review'] == 'simulated' for cid in claim_citations(current_claim_text(text)) if cid in claims)
        check_analysis(rel, text, pack, document_simulated, errors, warnings, exported, priv, conflict_ids)
    return list(dict.fromkeys(errors)), list(dict.fromkeys(warnings))


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('person_folder')
    parser.add_argument('--quiet', action='store_true', help='suppress success summary (errors/warnings remain visible)')
    args = parser.parse_args(sys.argv[1:] if argv is None else argv[1:])
    errors, warnings = validate(args.person_folder)
    for warning in warnings:
        print('WARN ', warning)
    for error in errors:
        print('ERROR', error)
    if not args.quiet or errors or warnings:
        print(f'{"PASS" if not errors else "FAIL"}: {args.person_folder} ({len(errors)} errors, {len(warnings)} warnings)')
        print('Offline structural checks only; human evidence review and live job verification remain required.')
    return 0 if not errors else 1


if __name__ == '__main__':
    sys.exit(main())

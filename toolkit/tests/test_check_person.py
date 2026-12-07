#!/usr/bin/env python3
"""Offline structural regression tests; exclusively fictional fixture data.

Run: python -B -m unittest discover -s tests -p 'test_*.py' -v
This does not run AI hosts, prove semantic fit, or fetch/verify external jobs.
"""
from contextlib import redirect_stdout
import io
import json
from pathlib import Path
import re
import shutil
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools'))
import check
import check_person as validator

ANALYSIS = 'analyses/2026-11-10-alex-process-coordinator.md'
JD = 'analyses/JD-fictional-process-coordinator-2026-11-10.md'


class PersonPackTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.pack = Path(self.temp.name) / 'alex'
        shutil.copytree(ROOT / 'tests/person-pack/alex', self.pack)
        self.storage = 'context' if (self.pack / 'context').is_dir() else 'private'

    def json_edit(self, rel, fn):
        path = self.pack / rel
        value = json.loads(path.read_text())
        result = fn(value)
        path.write_text(json.dumps(value if result is None else result, indent=2))

    def profile_edit(self, fn, regenerate=True):
        self.json_edit(f'{self.storage}/profile.json', fn)
        if regenerate:
            profile = json.loads((self.pack / self.storage / 'profile.json').read_text())
            (self.pack / 'career/profile.career.json').write_text(json.dumps(check.career_export(profile, allow_simulated=True), indent=2))

    def state_edit(self, fn):
        self.json_edit(f'{self.storage}/interview-state.json', fn)

    def edit(self, rel, old, new):
        path = self.pack / rel
        text = path.read_text()
        self.assertIn(old, text)
        path.write_text(text.replace(old, new, 1))

    def append(self, rel, text):
        path = self.pack / rel
        path.write_text(path.read_text() + '\n' + text + '\n')

    def errors(self):
        return validator.validate(self.pack)[0]

    def assert_clean(self):
        self.assertEqual([], self.errors())

    def assert_error(self, needle):
        errors = self.errors()
        self.assertTrue(any(needle in error for error in errors), (needle, errors))

    def label_review_states(self):
        """Regenerate truthful fixture document labels after a review-state edit."""
        profile = json.loads((self.pack / self.storage / 'profile.json').read_text())
        states = {claim['id']: claim['review'] for claim in profile['claims']}
        for path in self.pack.rglob('*.md'):
            if path.parent.name == 'sources' or path.name.startswith('JD-'):
                continue
            text = path.read_text()
            text = re.sub(r'^Claim reviews:.*\n?', '', text, flags=re.M)
            ids = {cid for cid in validator.claim_citations(validator.current_claim_text(text))
                   if cid in states and states[cid] not in {'superseded', 'rejected'}}
            if not ids:
                continue
            simulated = any(states[cid] == 'simulated' for cid in ids)
            provisional = any(states[cid] == 'unreviewed' for cid in ids)
            status = 'SIMULATED REVIEW' if simulated else 'PROVISIONAL' if provisional else 'REVIEWED'
            text = re.sub(r'^Status:.*\n?', '', text, flags=re.M)
            lines = text.splitlines()
            lines[1:1] = ['Status: ' + status, 'Claim reviews: ' + '; '.join(cid + '=' + states[cid] for cid in sorted(ids))]
            text = '\n'.join(lines) + '\n'
            if simulated or provisional:
                text = text.replace('All reviewed;', 'Review states are recorded above;')
                text = text.replace('Reviewed within this fictional scenario', 'Recorded within this fictional scenario')
            if path.relative_to(self.pack).as_posix() == ANALYSIS:
                text = re.sub(r'Review mode: (?:real|simulated)', 'Review mode: ' + ('simulated' if simulated else 'real'), text)
                if simulated:
                    text = text.replace('## Integrity check\n', '## Integrity check\nSIMULATED REVIEW: demonstration only; each claim retains its individual review state.\n')
            path.write_text(text)

    def retire_unused_claim(self, state='superseded'):
        # C07 is not used in the structural analysis audit. Remove active prose
        # references before adding correction history explicitly.
        for path in self.pack.rglob('*.md'):
            if path.parent.name != 'sources':
                path.write_text(path.read_text().replace('C01–C07', 'C01–C06').replace('C07', 'C06'))
        self.profile_edit(lambda profile: profile['claims'][6].update(review=state))

    def test_superseded_id_allowed_in_explicit_history(self):
        self.retire_unused_claim()
        self.append('career/career-evidence.md', '## Superseded claims (history only)\nC07: superseded; retained only as correction history.')
        self.assert_clean()

    def test_superseded_range_allowed_in_explicit_history(self):
        self.retire_unused_claim()
        self.append('career/career-evidence.md', '## Claim history (not current evidence)\nC06–C07: current C06 remains; C07 is superseded.')
        self.assert_clean()

    def test_superseded_range_outside_history_still_fails(self):
        self.retire_unused_claim()
        self.append('career/context.md', 'Current evidence: C06–C07.')
        self.assert_error('C07, which is not current')

    def test_unknown_interior_id_in_history_range_still_fails(self):
        self.append('career/career-evidence.md', '## Superseded claims (history only)\nC07–C09: historical claims.')
        self.assert_error('unknown claim C08')

    def test_history_exemption_ends_at_next_section(self):
        self.retire_unused_claim()
        self.append('career/career-evidence.md', '## Claim history (not current evidence)\nC07: superseded.\n## Current skills\nC07 proves current skills.')
        self.assert_error('C07, which is not current')

    def test_rejected_history_is_retained_but_not_current(self):
        self.retire_unused_claim('rejected')
        self.append('career/career-evidence.md', '## Claim history (not current evidence)\nC07: rejected, not current evidence.')
        self.assert_clean()
        self.append('career/context.md', 'Current evidence C07.')
        self.assert_error('C07, which is not current')

    def test_range_spelling_variants_resolve_every_member(self):
        for dash in '-–—':
            for end in ('25', 'Q25'):
                token = 'Q21' + dash + end
                with self.subTest(token=token):
                    errors = []
                    self.assertEqual({'Q21', 'Q22', 'Q23', 'Q24', 'Q25'}, validator.collect_locators('## ' + token + ' Answers', 'fixture', errors))
                    self.assertEqual([], errors)
                    self.assertEqual(('S02', token), check.parse_ref('S02:' + token))

    def test_grouped_repeated_prefix_reference_in_saved_profile(self):
        self.edit('sources/S02-interview.md', 'Q21 ', 'Q21–Q25 ')
        self.profile_edit(lambda profile: profile['claims'][5].update(sources=['S02:Q21–Q25']))
        self.assert_clean()
        self.profile_edit(lambda profile: profile['claims'][5].update(sources=['S02:Q24']))
        self.assert_clean()

    def test_locator_ranges_reject_cross_prefix_and_subsection(self):
        for token in ('Q21-P25', 'Q25–Q21', 'P4.1-P5.3', 'Q1-Q1001', 'Q21–Q25–Q29'):
            with self.subTest(token=token):
                with self.assertRaises((AssertionError, ValueError)):
                    check.parse_ref('S02:' + token)

    def test_dotted_locator_ranges(self):
        for token in ('P4.1-P4.3', 'P04.01–3'):
            self.assertEqual({'P4.1', 'P4.2', 'P4.3'}, validator.locator_members(token))

    def test_jd_repeated_prefix_range_requires_all_members(self):
        jd = {'locators': {'A1', 'A3'}}
        errors = []
        validator.check_jd_refs('fixture', 'JD:A1–A3', jd, errors)
        self.assertTrue(any('does not resolve' in e for e in errors))
        jd['locators'].add('A2'); errors = []
        validator.check_jd_refs('fixture', 'JD:A1–A3', jd, errors)
        self.assertEqual([], errors)

    def test_raw_posting_word_lines_are_not_headers(self):
        self.append(JD, 'Word: first\nWord: second\nPay: source wording\nPay: more source wording\nVerified: not metadata')
        self.assert_clean()

    def test_unknown_repeated_preamble_fields_are_ignored(self):
        self.edit(JD, 'Source URL:', 'Word: first\nWord: second\nSource URL:')
        self.assert_clean()

    def test_true_duplicate_jd_metadata_still_fails(self):
        self.edit(JD, 'Source type: employer', 'Source type: employer\nSource type: employer')
        self.assert_error('duplicate header source type')

    def test_section_boundary_protects_metadata_from_posting(self):
        self.edit(JD, '\n---\n', '\n## Posting text\n')
        self.append(JD, 'Verified: unverified\nSource URL: not supplied')
        self.assert_clean()

    def test_unreviewed_claim_cannot_keep_reviewed_headers(self):
        self.profile_edit(lambda profile: profile['claims'][0].update(review='unreviewed'))
        self.assert_error('unreviewed claims need exact "Status: PROVISIONAL"')

    def test_unrelated_simulated_claim_does_not_relabel_story(self):
        self.profile_edit(lambda profile: profile['claims'][5].update(review='simulated'))
        self.assertFalse(any('story-bank.md' in error for error in self.errors()))

    def test_unused_simulated_claim_does_not_relabel_any_document(self):
        self.profile_edit(lambda profile: profile['claims'].append(dict(profile['claims'][0], id='C08', review='simulated', statement='Invented test-only unused scheduling detail.')))
        self.assert_clean()

    def test_latest_rubric_header_is_supported(self):
        self.edit(ANALYSIS, 'Rubric: v1.2', 'Rubric: v1.3')
        self.assert_clean()

    def test_simulated_nonanalysis_document_cannot_claim_real_review(self):
        self.profile_edit(lambda profile: profile['claims'][0].update(review='simulated'))
        self.label_review_states()
        self.edit('career/context.md', 'Status: SIMULATED REVIEW', 'Status: SIMULATED REVIEW\nReview mode: real')
        self.assert_error('Review mode contradicts cited claim states')

    def test_real_nonanalysis_document_cannot_claim_simulated_review(self):
        self.edit('career/context.md', 'Status: REVIEWED', 'Status: REVIEWED\nReview mode: simulated')
        self.assert_error('Review mode contradicts cited claim states')

    def test_mixed_real_unreviewed_and_simulated_claims_keep_states(self):
        self.profile_edit(lambda profile: (profile['claims'][0].update(review='unreviewed'), profile['claims'][5].update(review='simulated')) and None)
        self.label_review_states()
        self.assert_clean()
        profile = json.loads((self.pack / 'career/profile.career.json').read_text())
        self.assertEqual('unreviewed', profile['claims'][0]['review'])
        self.assertEqual('simulated', profile['claims'][5]['review'])
        self.assertEqual('approved', profile['claims'][1]['review'])

    def test_per_claim_review_label_cannot_promote_unreviewed(self):
        self.profile_edit(lambda profile: profile['claims'][0].update(review='unreviewed'))
        self.label_review_states()
        self.edit('career/context.md', 'C01=unreviewed', 'C01=approved')
        self.assert_error('Claim reviews must list')

    def test_simulated_banner_cannot_relabel_real_claims(self):
        self.profile_edit(lambda profile: profile['claims'][5].update(review='simulated'))
        self.label_review_states()
        self.edit('career/context.md', 'C01=approved', 'C01=simulated')
        self.assert_error('Claim reviews must list')

    def test_duplicate_per_claim_review_entry_fails(self):
        self.profile_edit(lambda profile: profile['claims'][0].update(review='unreviewed'))
        self.label_review_states()
        self.edit('career/context.md', 'C01=unreviewed', 'C01=unreviewed; C01=unreviewed')
        self.assert_error('Claim reviews must list')

    def test_history_claim_does_not_require_current_review_label(self):
        self.retire_unused_claim()
        self.append('career/career-evidence.md', '## Claim history (not current evidence)\nC07: superseded.')
        self.profile_edit(lambda profile: profile['claims'][0].update(review='unreviewed'))
        self.label_review_states()
        self.assert_clean()

    def test_baseline(self):
        self.assert_clean()

    def test_context_and_legacy_storage_aliases(self):
        other = 'private' if self.storage == 'context' else 'context'
        (self.pack / self.storage).rename(self.pack / other)
        self.assert_clean()

    def test_two_authoritative_storage_folders_fail(self):
        other = 'private' if self.storage == 'context' else 'context'
        shutil.copytree(self.pack / self.storage, self.pack / other)
        self.assert_error('both context/ and legacy private/')

    def test_personal_context_and_contact_information_are_allowed(self):
        self.append('career/context.md', 'Lives in Maple Hollow. Fictional contact: alex@example.org, 555-123-4567. Personal commitment: C06.')
        self.append(ANALYSIS, 'Personal context can help the job seeker: C06.')
        self.assert_clean()

    def test_unreviewed_current_evidence_is_usable(self):
        self.profile_edit(lambda profile: [claim.update(review='unreviewed') for claim in profile['claims']] and None)
        self.label_review_states()
        self.assert_clean()

    def test_inferred_context_is_retained_but_cannot_be_direct_evidence(self):
        self.profile_edit(lambda profile: profile['claims'][0].update(evidence='inferred'))
        self.assert_error('lacks documented/user-reported evidence')
        exported = json.loads((self.pack / 'career/profile.career.json').read_text())
        self.assertIn('C01', {claim['id'] for claim in exported['claims']})

    def test_rejected_claim_cannot_support_unchanged_analysis(self):
        self.profile_edit(lambda profile: profile['claims'][0].update(review='rejected'))
        self.assert_error('not current context evidence')

    def test_empty_current_export_does_not_bypass_evidence_check(self):
        self.profile_edit(lambda profile: [claim.update(review='rejected') for claim in profile['claims']] and None)
        self.assertEqual([], json.loads((self.pack / 'career/profile.career.json').read_text())['claims'])
        self.assert_error('not current context evidence')

    def test_unknown_claim_in_range_is_detected(self):
        self.append('career/context.md', 'Claims C01–C09.')
        self.assert_error('unknown claim C08')

    def test_range_includes_rejected_interior_claim(self):
        self.profile_edit(lambda profile: profile['claims'][1].update(review='rejected'))
        self.append('career/context.md', 'Claims C01–C03.')
        self.assert_error('C02, which is not current')

    def test_export_metadata_is_checked(self):
        self.json_edit('career/profile.career.json', lambda profile: profile.update(profile_version='999', updated='1999-01-01'))
        self.assert_error('including metadata')

    def test_analysis_profile_version_is_checked(self):
        self.edit(ANALYSIS, 'Profile version: 1.0', 'Profile version: 999')
        self.assert_error('Profile version is stale')

    def test_context_version_is_checked(self):
        self.edit('career/context.md', 'Version: 1.0', 'Version: 999')
        self.assert_error('document version is stale')

    def test_session_profile_version_is_checked(self):
        self.state_edit(lambda state: state.update(profile_version='999'))
        self.assert_error('profile_version is stale')

    def test_invalid_profile_date_is_reported_without_exception(self):
        self.json_edit(f'{self.storage}/profile.json', lambda profile: profile.update(updated='not-a-date'))
        self.assert_error('invalid profile')

    def test_duplicate_json_key_is_rejected(self):
        path = self.pack / self.storage / 'profile.json'
        path.write_text(path.read_text().replace('{', '{"profile_version":"duplicate",', 1))
        self.assert_error('duplicate JSON key')

    def test_session_types_fail_closed(self):
        path = self.pack / self.storage / 'interview-state.json'
        original = path.read_text()
        for key, bad in [('schema_version', 'INVALID'), ('checkpoint', 17), ('topics', []),
                         ('pending_conflicts', False), ('next_questions', 7)]:
            with self.subTest(key=key):
                path.write_text(original)
                self.state_edit(lambda state: state.update({key: bad}))
                self.assert_error(key)

    def test_malformed_topic_status_does_not_crash(self):
        self.state_edit(lambda state: state.update(topics={'demo': {'status': [], 'sources': []}}))
        self.assert_error('bad status')

    def test_citation_range_end_is_checked(self):
        self.profile_edit(lambda profile: profile['claims'][0].update(sources=['S01:P1-999']))
        self.assert_error('does not resolve fully')

    def test_grouped_source_heading_resolves_each_endpoint(self):
        self.profile_edit(lambda profile: profile['claims'][1].update(sources=['S02:Q05-06']))
        self.assert_clean()

    def test_source_range_interior_is_checked(self):
        self.edit('sources/S01-resume.md', '\nP2 ', '\nUnnumbered ')
        self.profile_edit(lambda profile: profile['claims'][0].update(sources=['S01:P1-3']))
        self.assert_error('does not resolve fully')

    def test_reversed_locator_range_is_rejected(self):
        self.profile_edit(lambda profile: profile['claims'][0].update(sources=['S01:P3-1']), regenerate=False)
        self.assert_error('reversed')

    def test_missing_gates_is_not_treated_as_met(self):
        path = self.pack / ANALYSIS
        text = path.read_text()
        text = re.sub(r'(## Gates\n).*?(User dealbreaker violated: no)', r'\1\2', text, flags=re.S)
        path.write_text(text)
        self.assert_error('missing Gates table')

    def test_explicit_justified_no_gate_state_is_supported(self):
        path = self.pack / ANALYSIS
        text = re.sub(r'(## Gates\n).*?(User dealbreaker violated: no)',
                      r'\1No applicable gates: The captured role has no material eligibility conditions.\n\n\2', path.read_text(), flags=re.S)
        path.write_text(text)
        self.assert_clean()

    def test_missing_dimension_claims_fails(self):
        self.edit(ANALYSIS, '| 2 | C01, C02 |', '| 2 | |')
        self.assert_error('needs candidate Claims')

    def test_missing_dimension_core_fails(self):
        self.edit(ANALYSIS, '| coordinate recurring schedules and improve a workflow |', '| |')
        self.assert_error('core needs explicit content')

    def test_dimension_jd_locator_must_resolve(self):
        self.edit(ANALYSIS, '| central | JD:A1 |', '| central | JD:A99 |')
        self.assert_error('JD:A99 does not resolve')

    def test_malformed_dimension_columns_fail(self):
        self.edit(ANALYSIS, '| Claims | Limits |', '| Omitted | Limits |')
        self.assert_error('table needs unique columns')

    def test_table_row_width_fails(self):
        self.edit(ANALYSIS, '| 2 | C01, C02 |', '| 2 | EXTRA | C01, C02 |')
        self.assert_error('table row width')

    def test_missing_gate_candidate_evidence_fails(self):
        self.edit(ANALYSIS, "Role states no overnight travel; C05 confirms the candidate's boundary", '')
        self.assert_error('candidate evidence needs explicit content')

    def test_preferred_unmet_cannot_create_skip(self):
        self.edit(ANALYSIS, '| mandatory condition |', '| preferred |')
        self.assert_error('preferred criterion cannot be a gate')

    def test_unclear_met_cannot_be_assumed_met(self):
        self.edit(ANALYSIS, '| mandatory condition |', '| unclear |')
        self.assert_error('unclear material gate must be unknown')

    def test_immaterial_unclear_gate_can_be_met(self):
        self.edit(ANALYSIS, '| mandatory condition |', '| unclear |')
        self.edit(ANALYSIS, 'Hybrid local work is fine (C05)',
                  'Ambiguity immaterial: Candidate meets either interpretation of local hybrid work (C05)')
        self.assert_clean()

    def test_inferred_claim_cannot_confirm_gate(self):
        self.profile_edit(lambda profile: next(claim for claim in profile['claims'] if claim['id'] == 'C05').update(evidence='inferred'))
        self.assert_error('not current documented/user-reported gate evidence')

    def test_dealbreaker_declaration_must_match_table(self):
        self.edit(ANALYSIS, 'User dealbreaker violated: no', 'User dealbreaker violated: yes')
        self.assert_error('violated user dealbreaker needs an explicit unmet gate')

    def test_conflict_on_used_core_evidence_cannot_stay_strong(self):
        self.state_edit(lambda state: state.update(pending_conflicts=['C01 conflicts with C02 on scope; unresolved.']))
        self.assert_error('unresolved claim conflict requires Unknown')

    def test_unrelated_personal_conflict_does_not_block_fit(self):
        self.state_edit(lambda state: state.update(pending_conflicts=['C06: timing of personal commitment is unsettled.']))
        self.assert_clean()

    def test_unscoped_conflict_requires_scoping(self):
        self.state_edit(lambda state: state.update(pending_conflicts=['Unclear dates; affected claims not identified.']))
        self.assert_error('identify affected claim IDs')

    def test_conflicted_gate_must_be_unknown(self):
        self.state_edit(lambda state: state.update(pending_conflicts=['C05: travel boundary contradicts a later answer.']))
        self.assert_error('unresolved claim conflict requires unknown gate')

    def make_unverified(self, pasted=True, attempt=None):
        capture = self.pack / JD
        text = re.sub(r'^Verified:.*$', 'Verified: unverified\nVerification note: Supplied text has not been checked for current availability.', capture.read_text(), flags=re.M)
        if pasted:
            text = re.sub(r'^Source URL:.*$', 'Source URL: not supplied', text, flags=re.M)
            text = re.sub(r'^Source type:.*$', 'Source type: pasted', text, flags=re.M)
        if attempt:
            text = text.replace('Verified: unverified', 'Verified: unverified\nFetch attempt: ' + attempt)
        capture.write_text(text)
        path = self.pack / ANALYSIS
        text = path.read_text().replace('Status: REVIEWED', 'Status: PROVISIONAL', 1)
        source = 'pasted text' if pasted else 'https://example.org/fictional/elm-process-coordinator'
        text = re.sub(r'^Job source:.*$', 'Job source: ' + source + ' · unverified', text, flags=re.M)
        text = text.replace('## Integrity check\n', '## Integrity check\nUnverified job text: current availability has not been established.\n')
        path.write_text(text)

    def test_pasted_unverified_text_can_pass_provisionally_with_warning(self):
        self.make_unverified()
        errors, warnings = validator.validate(self.pack)
        self.assertEqual([], errors)
        self.assertTrue(any('unverified job source' in warning for warning in warnings))

    def test_unchecked_url_can_pass_provisionally(self):
        self.make_unverified(pasted=False)
        self.assert_clean()

    def test_failed_fetch_is_preserved_and_not_promoted_to_verified(self):
        self.make_unverified(pasted=False, attempt='2026-11-10, HTTP 404')
        errors, warnings = validator.validate(self.pack)
        self.assertEqual([], errors)
        self.assertTrue(any('recorded fetch attempt HTTP 404' in warning for warning in warnings))

    def test_unverified_source_requires_provisional_status(self):
        self.make_unverified()
        self.edit(ANALYSIS, 'Status: PROVISIONAL', 'Status: REVIEWED')
        self.assert_error('requires Status: PROVISIONAL')

    def test_unverified_source_requires_integrity_disclosure(self):
        self.make_unverified()
        self.edit(ANALYSIS, 'Unverified job text: current availability has not been established.', '')
        self.assert_error('Integrity check must disclose unverified')

    def test_unverified_source_requires_explanation(self):
        self.make_unverified()
        self.edit(JD, 'Verification note: Supplied text has not been checked for current availability.', 'Verification note:')
        self.assert_error('Verification note')

    def test_unverified_analysis_cannot_claim_http_verification(self):
        self.make_unverified()
        self.edit(ANALYSIS, 'Job source: pasted text · unverified', 'Job source: pasted text · unverified, HTTP 200')
        self.assert_error('without a verification date/HTTP claim')

    def test_unverified_source_urls_must_match(self):
        self.make_unverified(pasted=False)
        self.edit(ANALYSIS, 'Job source: https://example.org/fictional/elm-process-coordinator', 'Job source: https://example.org/different')
        self.assert_error('unverified Job source URL differs')

    def test_observed_attempt_requires_a_real_valid_date(self):
        self.make_unverified(pasted=False, attempt='2999-12-31, HTTP 404')
        self.assert_error('Fetch attempt must record a valid actual date')

    def test_confirmed_closed_posting_cannot_pass_provisionally(self):
        self.make_unverified(pasted=False, attempt='2026-11-10, HTTP 404')
        self.edit(JD, 'Verified: unverified', 'Posting status: closed\nVerified: unverified')
        self.assert_error('explicitly closed/expired')

    def test_url_free_capture_must_be_pasted_text(self):
        self.make_unverified()
        self.edit(JD, 'Source type: pasted', 'Source type: employer')
        self.assert_error('not supplied')

    def test_404_jd_is_not_verified(self):
        self.edit(JD, 'HTTP 200', 'HTTP 404')
        self.assert_error('not successful')
        self.assert_error('differs from JD capture')

    def test_job_source_url_must_match_capture(self):
        self.edit(JD, 'https://example.org/fictional/elm-process-coordinator', 'https://example.org/fictional/another-role')
        self.assert_error('differs from JD capture')

    def test_job_source_date_must_match_capture(self):
        self.edit(JD, 'Verified: 2026-11-10', 'Verified: 2026-11-09')
        self.assert_error('differs from JD capture')

    def test_invalid_jd_date_is_rejected(self):
        self.edit(JD, 'Verified: 2026-11-10', 'Verified: 2026-99-99')
        self.assert_error('valid nonfuture')

    def test_duplicate_authoritative_header_is_rejected(self):
        self.edit(ANALYSIS, 'Verdict: Strong', 'Verdict: Strong\nVerdict: Weak')
        self.assert_error('duplicate header verdict')

    def test_legacy_rubric_cannot_skip_evidence_checks(self):
        path = self.pack / ANALYSIS
        path.write_text(re.sub(r'Rubric: v1\.[12]', 'Rubric: v1.0', path.read_text()))
        self.assert_error('legacy rubric checks cannot be skipped')

    def test_substring_cannot_supply_simulation_mode(self):
        self.profile_edit(lambda profile: (profile.update(schema_version='1.2'), profile['claims'][0].update(review='simulated')) and None)
        self.edit(ANALYSIS, 'Profile version: 1.0', 'Profile version: 1.0 simulated')
        self.append(ANALYSIS, 'SIMULATED REVIEW')
        self.assert_error('Status: SIMULATED REVIEW')
        self.assert_error('Review mode: simulated')

    def test_simulated_private_context_labels_are_checked(self):
        self.profile_edit(lambda profile: (profile.update(schema_version='1.2'), profile['claims'][0].update(review='simulated')) and None)
        self.assertTrue(any(self.storage + '/about-me.md' in error and 'SIMULATED REVIEW' in error for error in self.errors()))

    def test_analysis_requires_context_export(self):
        shutil.rmtree(self.pack / 'career')
        self.assert_error('career/ export is missing')

    def test_jd_path_cannot_escape_pack(self):
        self.edit(ANALYSIS, 'JD capture: ' + JD, 'JD capture: ../outside.md')
        self.assert_error('inside the pack')

    def test_symlink_is_rejected_before_reading(self):
        (self.pack / 'career/linked.md').symlink_to(self.pack / 'career/context.md')
        self.assert_error('symbolic links')

    def test_nested_context_files_are_validated(self):
        directory = self.pack / 'career/nested'
        directory.mkdir()
        (directory / 'draft.md').write_text('A draft citing a nonexistent claim C99.')
        self.assert_error('unknown claim C99')

    def test_invalid_utf8_is_reported(self):
        (self.pack / 'career/context.md').write_bytes(b'\xff\xfe')
        self.assert_error('cannot read UTF-8')

    def test_missing_package_subsection_fails(self):
        self.edit(ANALYSIS, '### Cover letter', '### Letter opening only')
        self.assert_error('Cover letter')

    def test_cover_letter_opening_does_not_count_as_full_letter(self):
        path = self.pack / ANALYSIS
        text = re.sub(r'(### Cover letter\n).*?(?=\n### Outreach draft)', r'\1Opening: I am interested in this role.\n', path.read_text(), flags=re.S)
        path.write_text(text)
        self.assert_error('complete multi-paragraph draft')

    def test_scorecard_cannot_disagree_with_audit(self):
        self.edit(ANALYSIS, '| central | Strong | Recurring scheduling', '| central | Weak | Recurring scheduling')
        self.assert_error('Fit scorecard must match')

    def test_rejected_claim_in_gate_is_not_evidence(self):
        self.profile_edit(lambda profile: next(claim for claim in profile['claims'] if claim['id'] == 'C05').update(review='rejected'))
        self.assert_error('C05, which is not current')

    def test_quiet_success_exit_code(self):
        output = io.StringIO()
        with redirect_stdout(output):
            code = validator.main(['check_person.py', str(self.pack), '--quiet'])
        self.assertEqual(0, code)
        self.assertEqual('', output.getvalue())

    def test_bad_profile_type_is_reported(self):
        self.json_edit(f'{self.storage}/profile.json', lambda _: ['not', 'a', 'profile'])
        self.assert_error('invalid profile')

    def test_bad_export_type_is_reported_without_crash(self):
        self.json_edit('career/profile.career.json', lambda _: ['bad export'])
        self.assert_error('invalid profile')

    def test_no_semantic_fit_guarantee(self):
        # A syntactically complete but wrong core can pass. This explicitly
        # records the human-review limit rather than claiming semantic safety.
        self.edit(ANALYSIS, 'coordinate recurring schedules and improve a workflow', 'design interplanetary propulsion systems')
        self.assert_clean()


if __name__ == '__main__':
    unittest.main(verbosity=2)

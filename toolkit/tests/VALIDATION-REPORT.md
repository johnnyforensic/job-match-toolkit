# Validation report
Date: 2026-11-10 · Toolkit 1.3
Environment: Python 3.12.14. Offline checks only, using fictional fixtures. The original 1.2 package remains unchanged.

## Executed for 1.3
- `python -B -m unittest discover -s tests -p 'test*.py' -v`: PASS, 97 tests. The 26 added tests cover historical versus current claims and ranges; repeated-prefix/dotted/range resolution; raw posting metadata boundaries; genuine unreviewed, mixed and unused synthetic claim labels; and the v1.3 rubric header. The existing genuine-unreviewed positive case now includes truthful provisional/per-claim labels; review still does not gate use.
- `python -B tools/check.py`: PASS. All 16 fixed rubric cases, 192 combinations, 8 dimension cases, profile/provenance/export/legacy checks, eight deliberately invalid person-pack mutations and master/manifest synchronization.
- `python -B tests/rubric/check-rubric.py`: PASS. All 173,910 verdict combinations, all 16 dimension combinations, four invalid inputs, the unchanged 30 R-series semantic specifications and their 28 authored arithmetic projections. New B01 preserves two conditional Moderate/Strong projections, not one definitive prose-classification answer.
- `python -B tests/acceptance/validate-fixtures.py`: PASS. Integrity of all 20 existing acceptance cases, 12 fictional answers and two corrections. Not a conversation execution pass.
- `python -B tools/check_person.py tests/person-pack/alex`: PASS, zero errors and zero warnings. The fictional reviewed-scenario fixture remains supported, including the prior v1.2 rubric header; a separate regression confirms the v1.3 header.
- JSON Schema Draft 2020-12 checks: both schemas valid; all seven shipped profile/session JSON documents pass with date-format validation. Profile shape/version remains 1.2; the source-reference pattern now accepts the expanded range syntax. The optional installed jsonschema package is test-only, not a runtime dependency.
- All six Python files compile and parse using Python 3.9 grammar. Runtime execution was on Python 3.12.14, not every advertised version or operating system.
- `python -B tools/build_master.py`: rebuilt the master prompt from all 18 embedded files and regenerated the toolkit manifest after changes, followed by all standard checks. Root SHA256SUMS and the clean ZIP are generated after final verification; cache files are omitted.
- An independent code review reproduced a contradictory Review mode: real accepted in a simulated non-analysis document. Restored document-level mode consistency and added both-direction regression coverage, then reran the final suite.
- Independent reproduction notes are in `tests/DRY-RUN-FIXES.md`. The former R13 numbering discrepancy is explicitly unresolved: the existing migration scenario was not silently replaced with the externally reported office-operations scenario.

## Limits unchanged
- No fresh-assistant/cross-provider run of T01–T20, R01–R30 or B01 was performed. They remain behavioral specifications, not behavioral passes. The new conditional projections establish arithmetic only.
- No real candidate data, real employer verification, external sending or automatic application is part of this release.
- Structural checks cannot establish claim truth, semantic equivalence, draft quality, unstated scope, complete citation coverage or whether a purportedly genuine source was invented. Review and simulation labels must be grounded in actual provenance.
- Full supplied personal context remains available for analysis and drafts. No approval or privacy barrier was added. External sending remains separate and must never be inferred from a drafting request.
- Only blank templates, generic instructions and fictional fixture data belong in the package. Checksums detect changed bytes; they are not an authenticity signature.

# Earlier release reports
The following records describe earlier releases and do not expand the 1.3 verification claims.

# Validation report
Date: 2026-11-10 · Toolkit 1.2 · Final integration
Environment: Python 3.12.14. The checks are offline; no real candidate or employer was contacted.

## Executed for 1.2
- `python -B tools/build_master.py`: rebuilt the complete master prompt from 18 embedded files and regenerated the toolkit SHA-256 manifest using the supplied builder.
- `python -B tools/check.py`: PASS. 16 fixed rubric cases, 192 combinations, 8 dimension cases, JSON/provenance/reference checks, full-context export and legacy-schema compatibility, source-title and review-label preservation, correction-history isolation, master/manifest sync, fictional person pack and eight deliberate mutations.
- `python -B -m unittest discover -s tests -p 'test*.py' -v`: PASS, 71 tests. Includes full-context access, optional legacy visibility, genuine unreviewed evidence use, personal claims/contact details, inferred-context preservation, actual-evidence limits, metadata/source/audit/package checks and malformed inputs. Eleven provisional-source cases cover pasted text, unchecked URLs, explicit warnings, preserved failed-fetch status, required provisional labels/disclosure, mismatches, future dates and confirmed-closed postings.
- `python -B tests/rubric/check-rubric.py`: PASS. All 173,910 verdict combinations against an independent expected-verdict oracle; all 16 dimension combinations; four invalid-input rejections; structure of 30 semantic specifications; 28 authored reference projections. The projections test arithmetic, not model classification.
- `python -B tests/acceptance/validate-fixtures.py`: PASS. Structure of 20 acceptance cases, 12 fictional answers and two corrections. This checks fixture integrity only.
- `python -B tools/check_person.py tests/person-pack/alex`: PASS, zero errors and zero warnings for the fictional reviewed-scenario fixture.
- JSON Schema Draft 2020-12 validation with the installed test-only `jsonschema` package: both schemas valid and all seven profile/session documents pass, including date-format checks. No dependency is required for the standard checks above.
- All six Python files compile and parse with Python 3.9 grammar. Execution was tested on Python 3.12, not across every supported Python version or operating system.
- The worked example exactly includes the saved Alex fixture. Its section order matches the narrative-first template, three résumé entries have exact original/rewrite pairs, the complete letter keeps evidence notes outside the draft, and all six practice questions include dimension, evidence, answer angle and boundary.
- Active source instructions, generated master and both portable skill wrappers were audited for obsolete personal-context barriers and machine-specific installation paths. Previous exclusions appear only in clearly labeled historical records or as explicit statements that they were removed. Reusable candidate/employer data is fictional; no real-person pack is included.

## Important limits
- No fresh AI-host conversation run of revised T01–T20 or the 30 rubric semantic cases was performed. These remain specifications, not behavioral passes. The historical same-agent walkthrough used earlier privacy expectations.
- No cross-provider test, real-candidate/employer verification, external action, deployed interface or automatic application was tested.
- A clearly provisional analysis may use pasted or unverified job text, with matching truthful metadata and an explicit warning. That pass establishes structural consistency, not current job availability. Verified-mode metadata remains strict, and an explicitly closed/expired posting is rejected in either mode. The fictional fixture's modeled HTTP/date values are not actual fetch results.
- Structural validation cannot establish the truth/relevance of evidence, detect every misleading paraphrase or contradiction, establish draft quality, enforce an AI provider's data handling, or guarantee model obedience. Full access does not turn interpretations into qualifications or drafts into permission to send.
- Only blank templates and fictional candidate/employer fixtures belong in this distributable. Real-person inputs are not part of this package. Checksums detect changed bytes; they are not an authenticity signature.

# Historical validation records
The 1.0/1.1 records below describe old versions and are not evidence that revised 1.2 behavioral requirements passed.

## 1.1 re-validation
Executed and passed:
- `python tools/check.py`: 16 fixed rubric cases (4 new materiality cases); 192 exhaustive combinations; 8 dimension-procedure cases; source-reference format and malformed-reference rejection; simulated review never exported as approval; career_title export without copying raw titles; MASTER-PROMPT and MANIFEST in sync; the fictional person-pack fixture (tests/person-pack/alex) passes `tools/check_person.py`, and 12 deliberate mutations (missing context.md, private text, private ID, private term, unresolvable locator, rule mismatch, verdict mismatch, missing package, unlabeled simulated review, unverified JD, contact detail, stale export) are each caught.
- `python tests/acceptance/validate-fixtures.py`: unchanged, passes.
- JSON Schema Draft 2020-12 (jsonschema, test-only dependency): profile schema 1.1 and session schema valid; templates, the Alex example, the fixture pack and a real simulated test pack conform.
- `tools/check_person.py` on a real test pack (sample résumé plus synthetic answers) after format-only fixes: pass, one legacy-rubric warning for the first analysis.

Not executed in 1.1: fresh-session or cross-provider model tests.

## 1.0 validation

Executed and passed:
- `python tools/check.py`: 12 fixed rubric cases; 192 exhaustive combinations; JSON parsing; profile source links; career export excludes private, unreviewed and inferred claims; dangling-source rejection; invalid field-type rejection; corrected-claim exports retain valid references without mutating private history; both Alex job verdicts.
- `python tests/acceptance/validate-fixtures.py`: 20 case definitions, 12 interview answers, two corrections and referenced fixture integrity.
- JSON Schema Draft 2020-12 validation with the environment's installed jsonschema library: profile and session schemas valid; blank templates and Alex examples conform, including ISO date checks. This dependency is not needed to use the toolkit.
- Same-agent semantic acceptance walkthrough of all six independent fixture inputs, with actual outputs and case comparison saved in ACCEPTANCE-WALKTHROUGH.md.

Not executed:
- Fresh-session, blind or cross-provider model tests.
- Real candidate/employer verification or external applications.
- Hosted application/UI tests: no hosted application is included.

The code validates deterministic rules and structures. It cannot prove the meaning of a claim, enforce AI-provider privacy, or guarantee model obedience. Review generated exports and application claims before use.

Independent review: a separate reviewer inspected rubric, privacy and usability and reproduced a corrected-claim export bug. It was fixed, regression-tested and rechecked. Review also improved field-type validation, startup dependencies and question/strength limits.

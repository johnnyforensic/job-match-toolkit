# Changelog

## 1.3 · 10 November 2026
Fixes independently reproduced during review of the reported dry run. Full supplied context remains available; no privacy or approval barrier was reintroduced.

- Explicit history-only sections can retain superseded/rejected IDs without treating them as current evidence. Current prose, drafts, gates and dimensions still cannot reuse those claims. Inclusive ranges check every ID, including unknown historical IDs.
- Source and JD locators accept numeric same-prefix ranges with either endpoint style (`Q21–25`, `Q21–Q25`), all three dash forms and dotted subsections. Every member resolves; cross-prefix, reversed and oversized ranges fail.
- Metadata parsing stops at section/rule boundaries and ignores non-metadata labels. Raw posting lines cannot override metadata or create duplicate-header errors; actual duplicate metadata remains invalid.
- Review status follows the claims used by each document. Genuine unreviewed information stays PROVISIONAL/real; invented claims stay simulated. Mixed documents retain exact per-claim labels and demonstration-only status without relabeling genuine claims. Unrelated synthetic claims no longer contaminate the whole pack’s label.
- Clarified borderline Moderate/Strong judgment and added fictional B01 with two conditional projections. The existing R13 is a different compound-migration case and was not changed. No matching external R13 definition was supplied or found in the older local archive.
- Added 26 person-pack regression tests (97 total), kept all original 30 semantic cases, 20 acceptance specifications and rating/verdict arithmetic. Profile schema remains 1.2 because its shape is unchanged; source-reference syntax is expanded. See tests/DRY-RUN-FIXES.md and tests/VALIDATION-REPORT.md for checks and limits.

## 1.2 · 10 November 2026
Full supplied context is available to analysis and drafts, while external sending remains a separate action.

- Removed the private/career-safe permission split, approved-only export, automatic title redaction, private-term blacklist and contact/personal-claim leakage failures. Explicit user exclusions remain respected; no application or outreach is sent automatically.
- Schema 1.2 makes legacy visibility optional. Version 1.0/1.1 profiles remain supported. `career_export()` and `profile.career.json` retain their names for compatibility but now preserve every current claim with its source, uncertainty and review labels, including personal, inferred, unknown and unreviewed context. Only rejected/superseded claims are excluded from current evidence; correction history remains in the full profile.
- New packs use `context/`; legacy `private/` storage remains supported. Folder names do not restrict the assistant's access. The exporter is not an employer-sharing approval mechanism.
- Corrected review semantics: genuine answers remain unreviewed/PROVISIONAL when review is skipped. Invented real-person test answers are simulated and labeled. Fictional scenario fixtures remain clearly identified as fictional, never real-person facts.
- Reworked the interview, startup instructions, compact context, templates and full master prompt to use the complete supplied picture.
- Added narrative-first job analyses, role-specific scorecards, fuller strengths/gaps and culture discussion, complete supported application drafts, interview preparation and story-deployment guidance. Kept evidence/rubric audit detail available.
- Clarified rubric evidence classification, strict versus preferred gates, experience duration, uncertainty materiality and conflicts. Added 30 semantic specifications and an exhaustive deterministic rubric runner without changing rating/verdict arithmetic.
- Added an explicitly provisional path for pasted or unverified job descriptions, with honest source metadata and verification warnings rather than fabricated URLs, dates or HTTP success. Verified-job checks remain strict.
- Strengthened saved-person validation of claims, sources, dates, versions, gates, dimensions, scorecards, full packages and malformed inputs. Added a focused unittest suite. Removed four obsolete privacy-blocking mutation tests; retained eight evidence/structure mutation checks and added positive full-context acceptance tests.
- Updated existing acceptance cases T12/T19 and related fixture answer A09 transparently; T02 names unauthorized external disclosure. All 20 case IDs remain. The old same-agent walkthrough is historical, not a pass under the revised expectations. See tests/VALIDATION-REPORT.md for executed checks and untested model behavior.

Earlier entries below describe previous behavior, not current instructions.

## 1.1 · 10 November 2026
Fixes from the first end-to-end test (a sample résumé, synthetic answers and one real posting). The v1.0 kit is preserved unchanged outside this folder as a backup.

Rubric (rubric.md, tools/check.py)
- Added a deterministic dimension-rating procedure: classify evidence as direct / core / peripheral / none, then apply five ordered steps. Adjacent documented or user-reported evidence that covers the core of a requirement is Moderate. Unknown is reserved for no relevant evidence (or only peripheral evidence with nothing confirming absence) and for unresolved conflicts. Weak needs confirmed absence, never silence. New reference function `rate_dimension()`.
- Materiality test: a central Unknown no longer forces Unresolved when another central dimension is already Weak, because no answer could raise the verdict. An unknown gate still forces Unresolved (it could turn Weak into Skip). `verdict()` updated; four new fixed cases.
- Every analysis lists verdict-changing questions with the gate or dimension each resolves and its conditional outcome; mandatory under Unresolved.

Source references (build-my-toolkit.md, schemas/profile.schema.json, tools/check.py)
- Stated the format: `S01`, `S01:P4`, `S01:P4.1`, `S03:Q05b`, `S02:Q05-06`. `S01#P4` and free text are rejected. Schema and check.py enforce the same pattern.

Profile schema 1.1 (1.0 profiles remain valid)
- New review status `simulated` for tests and demos. It never counts as approval: `career_export()` drops it unless called with `allow_simulated=True`, and every output built from it must say SIMULATED REVIEW.
- Optional source `career_title`. `career_export()` no longer replaces every title with "Approved source S01": it uses an approved `career_title`, or a neutral kind label such as "Résumé S01". Raw titles are still never copied automatically, because file names and titles can carry private details.

Person-pack validator (tools/check_person.py, new)
- Validates `<person>/sources, private, career, analyses`: required files (including career/context.md), claim schema, every source reference resolving to a real line in a source file, interview-state references, career export in sync with the private profile, no private claim IDs, private claim text (5-word overlap), private terms or contact details in career files or analyses, SIMULATED REVIEW labels, JD capture fields, and analysis shape. It re-computes the verdict from the saved gate and dimension tables and checks each rating against its evidence level and step.
- Replaces per-person validator scripts such as the one written for the first test.
- A fictional fixture pack (tests/person-pack/alex) must pass, and check.py confirms 12 deliberate mutations are caught.

Job match (job-match-skill.md, templates/)
- Full output shape: header block (verdict, rule fired, rubric, job source and verification, JD capture, profile version, review mode), recommendation, gates, dimensions with core/evidence level/step/claims, rule walk, strengths, gaps, verdict-changing questions, personal alignment, next steps, application package only for Strong or Moderate, integrity check.
- Job sources: prefer the employer's careers or applicant-tracking page over aggregators; record final URL, HTTP status, verification date, and which fields could not be confirmed. Expired or redirected postings are not analyzed.
- New templates: context.md, job-analysis.md, job-description.md, private-terms.txt. Status lines include SIMULATED REVIEW.

Privacy (PRIVACY.md)
- Exclusion notes give counts only and must not name or describe excluded private facts.

Maintenance
- tools/build_master.py regenerates MASTER-PROMPT.md and MANIFEST.sha256; check.py fails if either is stale.

## 1.0 · 10 November 2026
Initial release.

# Reported dry-run findings: reproduction and fixes

Toolkit 1.3 · 10 November 2026. All reproduction data is a temporary copy of the fictional Alex fixture. No real-person inputs, live postings or external actions were used. The reported findings were treated as hypotheses, not assumed verified. The original 1.2 distribution was preserved.

## 1. Superseded claim history versus current citations: reproduced

In 1.2, after marking C06 superseded and appending an explicit history-only section to career-evidence.md, the validator rejected the historical mention as “not current context evidence.” This conflicted with instructions to retain correction history.

1.3 distinguishes `## Claim history (not current evidence)` and `## Superseded claims (history only)` sections from current evidence. These sections end at the next level-one or level-two heading. Unknown IDs are still errors, including interior IDs in ranges. Current statements, résumé/story drafts and gate/dimension tables still cannot use superseded or rejected claims as evidence. The full profile keeps the correction link; the current export does not revive the retired claim. Updated career-evidence, review-notes and compact-context templates make this boundary explicit.

Tests include historical single IDs and ranges, a rejected-history case, an unknown range interior, an active range containing a retired claim and the transition back to a current section. This is structural separation, not semantic proof that history is never paraphrased elsewhere.

## 2. Combined Q21–Q25 source heading: reproduced

In 1.2, `collect_locators('## Q21–Q25 Personal context', ...)` returned only Q21. The grammar accepted abbreviated endpoints such as Q21–25 but not the repeated prefix, silently leaving later questions unresolved.

1.3 shares one locator parser between source references, source headings and JD references. Q21–25 and Q21–Q25 each expand to Q21, Q22, Q23, Q24 and Q25. ASCII hyphen, en dash and em dash are supported. Dotted numeric ranges work within the same subsection. Cross-prefix/subsection, reversed, oversized and malformed ranges are rejected. Reference resolution checks every member, not just endpoints. The profile JSON schema and generator instructions use the same expanded syntax; semantic range validation is performed by the Python checker.

## 3. Untagged Word: posting lines treated as headers: reproduced

In 1.2, repeated `Word:` lines after the capture's horizontal rule produced “duplicate header word.” The parser scanned until a level-two heading but did not stop at the template's horizontal rule, and accepted arbitrary labels as metadata.

1.3 stops metadata at a section heading or horizontal rule and parses only recognized metadata names. The template now uses `## Posting text`. Repeated raw Word:, Pay: or Verified: lines below that boundary remain source text, not metadata. Actual duplicate Source type: or Verdict: fields in the preamble still fail. A capture must retain its explicit metadata/content boundary, even when raw posting lines are not individually tagged.

## 4. Reported “R13” Moderate/Strong judgment: numbering mismatch, not independently reproduced

The supplied 1.2 suite's R13 is “Compound core cannot discard its hard part,” about migration design, rollout ownership, rollback decisions and technical incidents. Its authored reference is Unknown/Unresolved. It is not an office-operations Moderate/Strong case. No matching older R13 definition was found in the supplied local archive. The external report's exact numbered scenario therefore remains unverified; the existing R13 was not rewritten or declared wrong.

The broader concern is valid: deterministic arithmetic follows classification, but ambiguous task scope can admit more than one explained classification. The rubric now requires stating the alternatives and the missing fact separating them. New fictional B01 in `tests/rubric/borderline-cases.json` offers conditional core/Moderate and direct/Strong office-operations classifications. Neither is a unique unconditional expected score. Its two projections test only downstream arithmetic. No fresh assistant classification of B01 or R01–R30 has been run.

## 5. Simulated versus genuine unreviewed status: reproduced

Two 1.2 behaviors were reproduced:

- Marking only personal-context C06 simulated forced SIMULATED REVIEW onto story-bank.md, which used only C02/C03.
- Marking genuine C01 unreviewed left REVIEWED document headers accepted with zero errors.

1.3 derives document status from current claims actually cited/declared in that document. Genuine unreviewed information stays PROVISIONAL and real; actual synthetic evidence stays simulated. A mixed document using any simulated claim is SIMULATED REVIEW and demonstration-only, without changing the underlying genuine claims' states. An unused simulated claim elsewhere in the pack does not relabel unrelated documents.

When a document uses any unreviewed or simulated current claim, its preamble lists every current used claim's exact profile status: for example `Claim reviews: C01=unreviewed; C02=simulated; C03=approved`. Missing, incorrect or duplicate mappings fail. Rejected/superseded history is not treated as current evidence. Personal context is checked by the same provenance rules as professional context; this is not a privacy or permission filter. Supplied context remains usable without a separate disclosure-approval step inside analysis and drafts.

The checker cannot discover a substantive claim omitted from all citations or establish whether a source is genuine. Authors must cite all used claims and preserve the provided/invented distinction honestly. The standalone fictional fixture can still model a completed review inside its clearly labeled fictional scenario; that is not real-person approval.

## Verification

See `VALIDATION-REPORT.md` for final commands and coverage. The standard suite has 97 passing person-pack tests, including 26 added regressions; all existing deterministic arithmetic and fixture-integrity checks pass. These checks do not establish live-host behavior, factual truth, job availability, semantic equivalence or draft quality.

# Rubric 1.3 verification update
Date: 2026-11-10.

- PASS: all 173,910 classified verdict combinations, 16 dimension combinations and four invalid inputs.
- PASS: unchanged R01–R30 fixture structure and 28 authored projections.
- PASS: new fictional B01 structure and its two explicitly conditional Moderate/Strong projections.
- NOT RUN: fresh assistant classification of any semantic scenario. No unique score is asserted for B01 without choosing and stating its scope assumption.
- Existing R13 describes compound migration ownership, not the externally reported office-operations case; it remains unchanged. See `../DRY-RUN-FIXES.md`.
- No changes to `rate_dimension()` or `verdict()` arithmetic. Full-package checks are recorded in `../VALIDATION-REPORT.md`.

## Earlier 1.2 report

# Rubric revision verification

Date: 2026-11-10. Scope: revised v1.2 `rubric.md` and this `tests/rubric/` suite.

## Executed

`python tests/rubric/check-rubric.py` — PASS.

- 173,910 combinations: central counts 0–4, supporting counts 0–3, all four ratings, all three aggregate gate states, and both dealbreaker states. Every combination matched the independent expected-verdict oracle.
- All 16 evidence-level × conflict × confirmed-absence combinations matched the explicit dimension truth table.
- Four invalid rubric inputs rejected.
- All 30 semantic case definitions have required, nonempty fields and unique sequential IDs.
- The 28 explicitly authored reference projections agree with the verdict arithmetic. Two malformed/readiness scenarios deliberately have no arithmetic projection.

`python -m py_compile tests/rubric/check-rubric.py` — PASS.

## Not executed by this report

- Live assistant classification of the 30 semantic scenarios.
- The separate T01–T20 conversation acceptance suite.
- Cross-host/provider tests or real-candidate analysis.
- Full-package checks after all concurrent edits and regenerated master/manifest. See the final package validation report for those results.

## Interpretation

The rating and verdict functions were not changed by the rubric revision. In particular, central Weak + central Unknown still yields Weak unless a material gate is unknown; a confirmed independent hard failure still yields Skip. One or two Strong central dimensions can still qualify for Strong. This preserves v1.1 scoring semantics while clarifying how evidence, gates and uncertainty should be classified.

The new semantic specifications cover loose/preferred/strict six-year language, equivalents, precision and overlap in duration, the core versus related activities, conflicts, materiality, personal context, simulation labels and incomplete audit evidence. Code passes do **not** establish that a model will classify those scenarios correctly. No hiring odds, real-world factual verification or behavioral pass is claimed.

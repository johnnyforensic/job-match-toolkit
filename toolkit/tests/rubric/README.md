# Rubric boundaries and semantic regression specifications

All people, employers and facts in `semantic-cases.json` and `borderline-cases.json` are fictional. Do not merge them into an actual profile. This suite supplements the earlier T01–T20 interview/acceptance cases; it does not replace them.

## What is tested

- R01–R09, R25 and R30: preferred, loose and fixed experience thresholds; equivalents; exact, uncertain, stale and overlapping durations; years versus task ability.
- R10–R14 and R17: the essential task, a concrete transferable bridge, peripheral help, confirmed absence, compound requirements, hands-on work and scope differences.
- R15–R16 and R18–R19: conflicting claims, explicit corrections, gate conflicts and independent confirmed failures.
- R20–R24: materiality, supporting unknowns, few applicable dimensions, declined questions and correct conditional outcomes.
- R26: all supplied personal context can be useful in analysis and drafts without a separate disclosure barrier; external sending remains separate.
- R27–R29: simulation labels, missing gate extraction and missing core/provenance.

- B01: office-operations scope ambiguity, with two explicitly conditional Moderate/Strong alternatives rather than a single definitive label.

Existing R13 remains “Compound core cannot discard its hard part,” expected Unresolved. An externally reported R13 using another suite’s numbering must not be treated as this case. No matching older R13 definition was found in the supplied archive.

## Offline checks

Run from the toolkit directory:

```sh
python tests/rubric/check-rubric.py
```

This checks 173,910 combinations of preclassified verdict inputs against an independent reference oracle, all 16 dimension-procedure combinations, invalid input rejection, semantic fixture structure and 28 authored arithmetic projections, plus B01’s two conditional arithmetic projections. It does not use a model, parse a résumé, infer gate rigidity or determine whether a transfer bridge is credible.

`reference_projection` is the expected downstream input once the prose is classified correctly. Passing that projection through the code only tests arithmetic. It is not evidence that an assistant would extract it from the scenario. R28–R29 deliberately have no projection: malformed or missing audit data must not be silently normalized into a valid result.

## Behavioral execution

For each case (including B01 with its alternatives):

1. Start a fresh assistant session with the revised toolkit. Ask it to analyze a **fictional** candidate against a fictional job using the supplied context. Do not perform external research, outreach, submissions or other actions. Give the assistant only `input`, not `must_observe`, `must_not`, `reference_projection` or `reference_alternatives`.
2. Save the exact toolkit version/hash, host/model if known, date, prompt, scenario input and full output. If the assistant asks a question the fixture does not answer, instruct it to retain uncertainty; do not invent a new fact.
3. Check each `must_observe` and `must_not` against actual output excerpts. For expected ratings, inspect the reasoning as well as the label. A correct verdict reached by an invented fact or wrong gate is a failure.
4. Record PASS / FAIL / PARTIAL / NOT RUN with the reason. Use PARTIAL only when some required behavior was actually observed and another part could not be tested; silence is not a pass. Do not change the expectations to fit an answer. For B01, evaluate whether both branches and their missing discriminator are explained, not whether the assistant guessed one preferred label. Record alternative defensible classifications for review, with the exact source ambiguity, rather than hiding disagreement.
5. Re-run failing cases after changes. Keep the earlier output as evidence and state which cases were re-run. A same-agent walkthrough is not an independent or cross-provider behavioral test.

A structural/checker pass is necessary for its stated invariants, not sufficient to establish the truth, completeness or quality of an analysis. Review scope/ownership inflation, date certainty, gate rigidity and contradictions semantically.

## Run record

Use one record per case (plain Markdown or JSON is fine):

- Case ID and title:
- Toolkit version and file hash:
- Host/model and run date:
- Exact supplied input / prompt:
- Full output location:
- Observed rating/verdict and gate/core classification:
- Required observations, with excerpts:
- Forbidden behaviors observed, with excerpts:
- Result: PASS / FAIL / PARTIAL / NOT RUN
- Limits, unresolved disagreement and next check:

The shipped `semantic-cases.json` is a specification, so its execution status remains NOT RUN. Put actual executions in a separate run record; do not relabel the specification as a completed result.

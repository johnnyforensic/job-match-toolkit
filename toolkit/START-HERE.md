# Your Context & Career Toolkit
Version 1.3 · 10 November 2026 (changes: CHANGELOG.md)

One thoughtful interview. A reusable personal context pack. Honest job-fit analysis.

## Start in five minutes
1. Unzip this folder. No installation, account creation, API key or paid integration is required by this kit. You do need an AI assistant that accepts pasted text or files. Its own usage limits and data policies apply.
2. Open a fresh private conversation in your chosen assistant. Upload or paste `MASTER-PROMPT.md`: it contains the complete interviewer, full-context and trust rules, templates, rubric and schemas in one file. If you prefer modular files, upload `build-my-toolkit.md`, `interview-guide.md`, `job-match-skill.md`, `rubric.md`, `PRIVACY.md`, and the files in `templates/` and `schemas/`. For a shorter provisional version, use `QUICKSTART-PROMPT.md`.
3. Say: “Use this toolkit to interview me. Here is my résumé. Start by extracting what it already answers. Ask no more than three questions at a time.” A résumé is optional. You may provide existing about-me text or interview answers too.
4. Review the fact summary for accuracy. All information you provide can help with analysis and drafts; no separate private/career-safe approval is needed. Say “enough to build” whenever you want a provisional pack. Unknowns are allowed.
5. Save the generated Markdown files and profile JSON locally in the person-pack layout (`sources/`, `context/`, `career/`, `analyses/`; see build-my-toolkit.md Stage 4) and run `tools/check_person.py` on it. In a fresh job-review chat, provide the complete context pack, including personal context and relevant interview sources, `job-match-skill.md`, `rubric.md`, and the actual job description. Ask for a fit assessment. Pasted or unverified job text can be analyzed provisionally with an explicit verification warning; no fabricated URL or successful fetch is needed.

Uploading any personal file sends it to that AI provider. This is a portable prompt-and-document system, not local AI or an automatically executing app. No document guarantees an assistant will follow every rule. Review results before using them.

## Choose your depth
- Quick start: résumé plus 6–8 high-value answers, often 15–25 minutes.
- Full picture: staged interview across career, values, daily life and voice. Usually 45–90 minutes spread across sessions, depending on depth.
- Personal-only: omit résumé and job analysis; build about-me, principles, goals and boundaries.
These are planning estimates, not completion requirements.

## What you receive
Personal context: about-me, personal constitution, review notes and a resumable interview state.
Career materials: career evidence, story bank, professional preferences, job-match instructions and a current profile export. Both are available together for analysis and drafts; unreviewed information remains clearly provisional.
Optional: a compact single-file context pack and a tailored application draft for a suitable role. Nothing is submitted or sent.

## Folder map
- `MASTER-PROMPT.md`: self-contained all-in-one starting prompt.
- `build-my-toolkit.md`: modular generator instructions.
- `interview-guide.md`: original adaptive questions and routing.
- `rubric.md`: transparent non-overlapping verdict rules.
- `templates/`: outputs to fill, not claims about you.
- `schemas/`: structured formats for provenance and session state.
- `examples/alex/`: a fictional end-to-end walkthrough with two contrasting roles.
- `tests/`: automated rule checks and human acceptance scenarios.
- `tools/check.py`: optional standard-library Python validation of the kit itself; no dependencies.
- `tools/check_person.py`: validates a saved person pack (`python tools/check_person.py <folder>`): required files, claim schema, source references, current-context export sync, evidence/citation integrity, simulated-review labels, JD captures and analysis shape and verdict.
- `tools/build_master.py`: regenerates `MASTER-PROMPT.md` and `MANIFEST.sha256` after edits.
- `CHANGELOG.md`: version history.
- `PRIVACY.md`, `SOURCES.md`, `DESIGN.md`: safeguards, attribution and rationale.

## Pause, correct, reuse
Say “pause and export state”; save the state and current draft files. Resume by uploading them and saying “resume, first summarize the last checkpoint.” Say “correct claim C03…” to update a fact. Rebuild any affected story, profile and analysis, retaining a supersedes link. Do not keep using stale exports.

Before sharing with a friend: share this blank kit only. Do not include your completed profile, résumé, raw answers or completed person folders. The included Alex example is entirely fictional.

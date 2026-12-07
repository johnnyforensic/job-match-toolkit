# Context & Career Toolkit 1.3

Start with **toolkit/START-HERE.md**. To use the toolkit in any file-capable AI assistant, upload or paste **toolkit/MASTER-PROMPT.md** and provide your own optional résumé or other context. No toolkit installation, account, API key or paid integration is required. The assistant you choose has its own limits and data policies.

## Getting started

Open [START HERE](toolkit/START-HERE.md) or download the [single-file master prompt](toolkit/MASTER-PROMPT.md). The two optional skills are in [skills/](skills/).

**Keep your real profile outside this repository.** Completed profiles, interview answers, résumés, and analyses can contain sensitive information. Use a separate private folder, not a public fork or checkout.

## Included

- `toolkit/`: the complete modular toolkit, generated single-file prompt, blank templates, schemas, fictional examples and offline tests.
- `skills/career-toolkit-interview/SKILL.md`: optional interview workflow for hosts that support installed skills.
- `skills/job-fit-analysis/SKILL.md`: optional job-analysis workflow for hosts that support installed skills.

The skills use the supplied toolkit folder rather than a machine-specific path. Follow your assistant's supported skill-installation process if you want to install them; otherwise the single-file prompt is sufficient. No installer or automatic network action is included.

All supplied personal and career context can inform analysis and drafts. Sources, uncertainty and factual limits remain visible. Nothing is automatically sent or submitted. Keep completed real-person packs separate from this blank distribution. Included people, employers, résumés and interviews are fictional examples, not evidence about you.

## Optional local checks

Python 3.9+ is required only for the offline checks. Run these commands from the `toolkit/` directory:

```sh
python tools/check.py
python -m unittest discover -s tests -p 'test*.py' -v
python tests/rubric/check-rubric.py
python tests/acceptance/validate-fixtures.py
python tools/check_person.py tests/person-pack/alex
```

After editing embedded toolkit instructions, run `python tools/build_master.py` to rebuild the master prompt and toolkit manifest, then rerun the checks. The root `SHA256SUMS` covers this release's files in both `toolkit/` and `skills/`; it is a distribution checksum, not an authenticity signature.

Deterministic and structural checks have been run. Fresh-assistant execution of the 20 interview acceptance cases, 30 original rubric semantic scenarios and the new conditional borderline scenario has not been run. See `toolkit/tests/VALIDATION-REPORT.md` for exact coverage and limits. A passing validator is not proof of evidence truth, model behavior, live job availability or draft quality.

Release 1.3 fixes correction-history citations, grouped source ranges, posting metadata parsing and per-claim review labels. See `toolkit/tests/DRY-RUN-FIXES.md` for reproduced findings and the external R13 numbering discrepancy. Profile schema 1.2 remains compatible.

## License

The original toolkit files are released under the [MIT License](LICENSE). Third-party works cited for inspiration are not included or relicensed. See [sources and attribution](toolkit/SOURCES.md).

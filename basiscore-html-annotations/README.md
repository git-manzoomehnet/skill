# BasisCore HTML Annotations

Current development version: **v0.3.0-dev.31**.

Design-aware HTML annotation and static BasisCore Server BC/INC conversion. The skill reads the whole frontend, records reviewed dynamic regions and shared components, and requests only project-specific IDs before conversion. It preserves original external CSS/JS.

## Start here

- [SKILL.md](SKILL.md) — current agent instructions
- [Persian README](README.fa.md) — راهنمای فارسی
- [Current workflow](references/PROJECT_WORKFLOW_dev31.md) — dev.31 rules
- [Changelog](CHANGELOG.md) — development history

```sh
python -m pip install -r requirements.txt
python -m unittest discover -s tests -v
```

Use `scripts/project_workflow.py analyze FRONT plan.json REVIEW` to create annotations and requirements from a reviewed semantic plan. Use `scripts/project_workflow.py convert REVIEW project-requirements.json OUTPUT` after supplying the IDs. The AI authors the plan; the client does not need to author selectors. Static checks are not live BasisCore runtime certification.

## Repository hygiene

This public-preparation distribution keeps synthetic/anonymized regression fixtures, omits obsolete v0.1 examples and client-specific generated evidence, and preserves the dev.31 engine and standard BasisCore field identifiers. Do not commit credentials, private project uploads or real production IDs. Example custom IDs are placeholders. Review publishing rights before pushing. Development tags follow `v0.3.0-dev.N`. No public license has been selected by the owner in this revision.

## Public distribution verification

All 157 regression tests passed after anonymization and cleanup. The tests and runtime templates remain included. No live BasisCore runtime test was performed. This is a best-effort confidentiality cleanup, not a legal or security certification.

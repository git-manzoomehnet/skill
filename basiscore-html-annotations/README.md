# BasisCore HTML Annotations

Current development version: **v0.3.0-dev.36**.

Design-aware HTML annotation and static BasisCore Server BC/INC conversion. The skill reads the whole frontend, records reviewed dynamic regions and shared components, and requests only project-specific IDs before conversion. It preserves original external CSS/JS.

## Start here

- [dev.36 URL policy](references/PROJECT_WORKFLOW_dev36.md) — mandatory root-relative internal asset and page URLs; preserve absolute/social URLs.
- [dev.35 native Paging and Comments](references/PROJECT_WORKFLOW_dev35.md) — mandatory overlay; separate comment endpoints and design-based annotation.

- [dev.34 JSON-LD rules](references/PROJECT_WORKFLOW_dev34.md) — mandatory semantic Single role; ownerid for About/Contact, query.id for Show.

- [dev.33 Open Graph rules](references/PROJECT_WORKFLOW_dev33.md) — mandatory overlay; existing `dev32` plan key remains compatible.

- [SKILL.md](SKILL.md) — current agent instructions
- [Persian README](README.fa.md) — راهنمای فارسی
- [Current workflow](references/PROJECT_WORKFLOW_dev32.md) — mandatory dev.32 rules; [AGENTS.md](AGENTS.md)
- [Changelog](CHANGELOG.md) — development history

```sh
python -m pip install -r requirements.txt
python -m unittest discover -s tests -v
```

Use `scripts/run_project.py analyze FRONT plan.json REVIEW` to create annotations and requirements from a reviewed semantic plan. Use `scripts/run_project.py convert REVIEW project-requirements.json OUTPUT` after supplying the IDs. The AI authors the plan; the client does not need to author selectors. Static checks are not live BasisCore runtime certification.

## Repository hygiene

This public-preparation distribution keeps synthetic/anonymized regression fixtures, omits obsolete v0.1 examples and client-specific generated evidence, and preserves the prior engine and standard BasisCore field identifiers. Do not commit credentials, private project uploads or real production IDs. Example custom IDs are placeholders. Review publishing rights before pushing. Development tags follow `v0.3.0-dev.N`. No public license has been selected by the owner in this revision.

## Public distribution verification

See generated/dev35-tests.txt for actual regression results. The tests and runtime templates remain included. No live BasisCore runtime test was performed. This is a best-effort confidentiality cleanup, not a legal or security certification.

Use `python scripts/run_project.py verify OUTPUT` before packaging. The portable contract includes plan, answers, actual BC/INC files and SHA-256 manifest. Form adapter reference assets are optional; actual runtime/host must be verified. Open Graph is implemented in dev.33; native Paging and Comments are implemented in dev.35. Separate Twitter Cards and unsupported routing/auth variants remain pending. Offline browser mock results: generated/dev35-browser-mock.txt.

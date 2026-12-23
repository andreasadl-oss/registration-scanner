# registration-scanner

## Agent skills

### Issue tracker

Issues live in GitHub Issues on `andreasadl-oss/registration-scanner`. See `docs/agents/issue-tracker.md`.

### Triage labels

The five default labels: `needs-triage`, `needs-info`, `ready-for-agent`, `ready-for-human`, `wontfix`. See `docs/agents/triage-labels.md`.

### Domain docs

Single-context: one root `GLOSSARY.md` and `docs/adr/`, both created when first needed. See `docs/agents/domain.md`.

### Registries

Before working on a registry source, a normaliser, the Linker or date comparisons, read `docs/registries.md`: what each registry's dates mean, the maintainer's decisions, and what must happen before data are collected or published at scale.

### CI and publishing

Before changing a workflow, a hand-check entry or what the public site shows, read `docs/ci.md`. Run `pytest` and `ruff check .` before pushing.

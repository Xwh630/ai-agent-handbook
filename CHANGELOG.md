# Changelog

All notable changes to this project are documented here. The project follows
Semantic Versioning for the CLI contract and date-based verification notes for
content that changes with the surrounding ecosystem.

## v2.0.0 - 2026-12-11

This release changes the project from a framework-oriented tutorial collection
into an evidence-driven operating manual for production agents.

### Added

- An eight-dimension reliability model spanning outcome, context, state,
  recovery, authority, observability, evaluation, and unit economics.
- An E0-E4 evidence ladder that separates declarations, run artifacts, adversarial
  tests, and continuous verification.
- `handbook assess` and `handbook report` commands for deterministic, offline
  project assessment and review artifacts.
- A machine-readable `handbook.contract` format with strict validation and
  path-boundary protections.
- A runnable reference project and weak fixture for exercising the scoring model.
- Black-box, malformed-input, evidence-integrity, and path-safety test coverage.
- A content architecture that separates canonical doctrine, implementation notes,
  snapshots, and historical material.

### Changed

- The public reading path now starts with decisions and evidence rather than
  framework names.
- The original Harness five-pillar material remains as implementation guidance,
  while the reliability contract becomes the top-level model.
- Evaluation guidance now treats traces, adversarial cases, CI provenance, and
  freshness as first-class evidence instead of describing a generic eval pyramid.
- Project governance, roadmap, and maintenance operations are shorter, current,
  and testable.

### Deprecated

- `handbook doctor` remains supported for compatibility but is explicitly a
  heuristic five-pillar scan, not a production certification.
- Framework chapters are retained as a reference implementation atlas and may be
  condensed or retired when their maintenance cost exceeds their decision value.
- Static stars and "trending" lists are treated as dated snapshots, never as a
  stable recommendation.

### Security

- Untrusted contracts cannot execute commands.
- Evidence paths are restricted to the project root.
- Symbolic-link escapes, oversized inputs, malformed contracts, and unsupported
  evidence types fail closed with stable reason codes.

See [the v2 release evidence](docs/release-checklist-v2.md) before publishing a
release artifact.


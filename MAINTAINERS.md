# Maintainer Handbook

This file is the operating guide for people who maintain the handbook. It replaces
the old project-owner scratch notes.

## Editorial contract

A page earns its place when it helps a reader make a decision that ordinary API
documentation does not answer. Prefer one canonical explanation with links over
repeating the same primer in several framework chapters.

Every chapter should contain:

1. the decision or failure mode the chapter addresses;
2. the smallest useful mental model;
3. one executable or auditable artifact;
4. the limits of the evidence;
5. links to adjacent canonical material.

Version-sensitive claims need a verification date and a primary source. Forecasts
must be labelled as forecasts. Stars, prices, benchmark results, release status,
and compatibility claims must never be invented or silently refreshed from memory.

See [Content architecture](docs/content-architecture.md) for the canonical map and
retirement policy.

## Release contract

The package version, GitHub release tag, CLI output schema, and chapter count must
agree. A release candidate is not ready until:

```bash
python -m compileall -q src scripts tests
python -m unittest discover -s tests -v
python scripts/check_docs_consistency.py
python scripts/build_docs.py
mkdocs build --strict
python -m build
```

The commands may be run through `uv`, `pipx`, or a virtual environment, but they
must run from a clean checkout. A skipped security contract test blocks release.

## Versioning

- Patch releases correct facts, links, examples, or output without changing the
  contract.
- Minor releases add compatible evidence kinds, commands, policy packs, or
  chapters.
- Major releases change the contract schema, evidence semantics, or public command
  behavior in a way that can change a gate result.
- `doctor` compatibility is maintained even after the evidence model becomes the
  primary path.

## Freshness and retirement

- Weekly Radar notes are observations, not canonical truth.
- Framework field notes are reviewed when their upstream release line changes.
- Duplicate framework introductions are removed when the canonical chapter covers
  the same decision.
- A retired page moves to a documented historical location for one release before
  deletion when external links justify the transition.
- Translation work follows canonical pages, not pages scheduled for retirement.

## Security and privacy

- Never execute commands supplied by a scanned project.
- Never commit credentials, private traces, personal paths, customer data, or
  unredacted model prompts.
- Run the assessor against untrusted content as a read-only tool. Validation is
  not a sandbox and does not establish runtime safety.
- Report vulnerabilities through the repository's security channel rather than a
  public issue.

## Decision log

Material architecture decisions belong in a short ADR under `docs/decisions/`.
Each ADR records context, decision, alternatives, consequences, and the evidence
that would justify revisiting it. Do not keep multiple long-lived roadmaps that
contradict each other.


# Roadmap

This roadmap follows one rule: a new capability is complete only when it produces
evidence that can be checked by someone other than its author.

## v2.0 - Reliability contract and evidence gate

Status: release candidate.

- Eight reliability dimensions with one canonical explanation.
- E0-E4 evidence levels and deterministic JSON output.
- `handbook assess` and `handbook report`.
- Strict contracts, bounded file reads, and path containment.
- A runnable reference project plus weak and malicious fixtures.
- CI gates with tested exit codes.
- A decision-first README and content map.

Release gate:

```bash
python -m unittest discover -s tests -v
python scripts/check_docs_consistency.py
mkdocs build --strict
python -m build
```

## v2.1 - Evidence provenance and freshness

The next risk is not missing evidence. It is stale or self-reported evidence.

- Risk tiers with non-compensable minimum levels for authority, recovery, and
  evaluation.
- JUnit XML, trace schema, and CI-run provenance adapters.
- Evidence freshness windows and revision binding.
- Machine-readable `next_action` and remediation plans.
- Comparison between two assessment runs, including regressions and exemptions.
- Redaction rules for traces that contain prompts, user data, or tool outputs.

Exit criteria:

- An old green run cannot silently satisfy a current gate.
- A critical dimension cannot be averaged away by strong economics or speed.
- Every failing control names the smallest evidence-producing next action.

## v2.2 - Policy packs and organization controls

- Risk-class policy packs for internal copilots, customer-facing agents, coding
  agents, and agents with payment or destructive tools.
- SARIF output for code scanning and review interfaces.
- Waiver records with owner, scope, expiry, and compensating control.
- Baseline drift reports for teams that already have an agent in production.
- Adapters for at least one TypeScript and one Go project, using artifacts rather
  than source-language heuristics.

Exit criteria:

- A platform team can enforce the same policy across repositories.
- A waiver has a visible owner and expiry.
- Language choice no longer determines whether reliable evidence can be assessed.

## v3.0 - Continuous reliability graph

- Link contracts, traces, evals, incidents, releases, and rollback events into one
  queryable evidence graph.
- Detect recurring failure signatures and recommend regression cases.
- Compare candidates by task distribution and risk, not by a universal leaderboard.
- Generate review packets for real incidents while preserving privacy and consent.
- Support independent attestations from controlled CI/signing systems.

Exit criteria:

- Evidence expires and regresses automatically as code and models change.
- Incident review produces a new test without hand-copying logs.
- A reviewer can trace a release decision back to the exact evidence used.

## Non-goals

- A model or framework popularity leaderboard.
- A universal "production-ready" certificate based on a static score.
- Automatic execution of untrusted repository commands.
- A replacement for security review, compliance audit, sandboxing, or human
  approval.
- Adding chapters solely to increase chapter count.

## How priorities are chosen

A proposal rises when it:

1. prevents a concrete failure mode;
2. makes a disputed decision auditable;
3. reduces maintenance burden;
4. can be tested without credentials or paid model calls;
5. has a clear owner and retirement path.

Proposals that mainly add more prose, more logos, or more undated trend data do not
enter the roadmap.

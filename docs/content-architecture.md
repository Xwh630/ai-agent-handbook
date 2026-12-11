# Content architecture

The handbook is organized as a decision system, not as a list of frameworks.

The central question is:

> What evidence shows that this agent can complete the task within its stated
> authority, budget, and failure boundaries?

Frameworks are implementation choices. They appear only after the reader knows which
guarantee or trade-off they need.

## Canonical map

| Decision | Canonical home | What it owns |
|---|---|---|
| "How do I start without building the wrong mental model?" | [Quickstart](v2-quickstart.md), chapter 00 | First runnable path and terminology |
| "What is an agent, independent of a vendor?" | Chapter 01 | Perception, decision, action, state, tools |
| "What must a production agent prove?" | Chapter 25 | Reliability contract and evidence ladder |
| "How do I supply context without poisoning it?" | Chapter 27 | Context budgets, provenance, isolation, compaction |
| "How do I know a change made it worse?" | Chapter 30 | Evaluation design, traces, adversarial cases, regression gates |
| "How do I package repeatable team knowledge?" | Chapter 26 | Skills, progressive disclosure, safe resources |
| "How do tools and remote agents connect?" | Chapters 11 and 13 | MCP, A2A boundaries, orchestration patterns |
| "How do I diagnose and replay failures?" | Chapter 16 | Structured events, redaction, replay, operator workflow |
| "How do I keep a working agent economical?" | Chapters 15 and 29 | Budgets, unit economics, paid capability boundaries |

Everything in this table is **canonical**. A new page should link to it rather than
repeat its explanation.

## Reference implementation atlas

The framework chapters from 03-10 and the tool chapters from 19-24 are useful, but
they answer a secondary question:

> Given a team, language, deployment surface, and risk class, which implementation
> is the least surprising choice?

They belong in a reference atlas with dated snapshots and decision-focused
summaries. A framework's popularity is not a reason to put its logo on the front
page.

Each retained framework page should include:

- the specific job it is best at;
- what it deliberately does not solve;
- a minimal artifact that can run or be inspected;
- supported languages and deployment boundaries;
- the date and source of version-sensitive claims;
- links back to the canonical reliability dimensions.

## Information types

Use one of four labels in review and navigation:

| Label | Lifetime | Example |
|---|---|---|
| Canonical | Long-lived; reviewed when semantics change | Reliability contract, context engineering |
| Executable | Tested with the package and fixtures | CLI, reference project, samples |
| Snapshot | Dated observation | Radar issue, stars table, release landscape |
| Historical | Kept for attribution or migration | Retired framework walkthrough |

A snapshot must never be used as a permanent recommendation. A historical page
must not appear in the beginner path.

## Redundancy retirement policy

Retire or merge a page when another canonical page already answers the same
decision and the older page mainly repeats setup steps, definitions, or examples.

The first retirement candidates are:

- framework introductions that repeat the general agent loop;
- duplicate "install, configure key, run demo" sections;
- output-schema explanations repeated in several chapters;
- undated popularity or benchmark tables;
- roadmaps and maintainer notes that conflict with the current release.

Retirement means removing a page from the primary learning path first. Preserve
temporary redirects or historical copies when public links require them.

## Change discipline

1. State the decision the change improves.
2. Link the canonical home rather than duplicating concepts.
3. Add or update an artifact that proves the claim.
4. Date and source facts that can change.
5. Run the documentation and evidence gates.
6. Remove superseded explanations in the same change.

The target is not the largest handbook. The target is the shortest path from a
real engineering decision to trustworthy evidence.


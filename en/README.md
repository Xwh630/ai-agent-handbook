# AI Agent Handbook

**Model capability sets the ceiling. Reliability engineering sets the floor.**

This is the English entry point for an evidence-driven Chinese handbook about
building agents that can operate within explicit outcome, context, state,
recovery, authority, observability, evaluation, and cost boundaries.

The Chinese edition is canonical. English chapters are being translated
incrementally; see [translation status](TRANSLATION_STATUS.md).

## Agent ROS

Agent ROS is an eight-dimensional reliability model with five evidence levels:

```text
outcome · context · state · recovery
authority · observability · evaluation · economics

E0 undeclared → E1 declared → E2 exercised
→ E3 adversarially tested → E4 continuously verified
```

The overall level is the weakest dimension, not an average. Static assessment
does not execute commands from the scanned project and is not a security
certification.

Read the canonical specification in Chinese:

- [Agent ROS contract and CLI](../docs/agent-ros.md)
- [Five-minute quickstart](../docs/v2-quickstart.md)
- [Reliability chapter](../chapters/25-harness-engineering.md)
- [Evaluation chapter](../chapters/30-agent-evals.md)

## Run the evidence check

```bash
git clone https://github.com/Xwh630/ai-agent-handbook.git
cd ai-agent-handbook

PYTHONPATH=src python -m agent_handbook.cli assess \
  examples/12-agent-ros-reference
```

Expected result:

```text
E3 · 85/100
eight dimensions at E3
```

The intentionally weak fixture must fail an E2 gate:

```bash
PYTHONPATH=src python -m agent_handbook.cli assess \
  examples/13-weak-agent --min-level E2 --exit-code
```

## Available English chapters

- [Quickstart](chapters/00-quickstart.md)
- [Fundamentals](chapters/01-fundamentals.md)
- [Harness Engineering](chapters/25-harness-engineering.md)
- [Agent Skills](chapters/26-agent-skills.md)
- [Context Engineering](chapters/27-context-engineering.md)
- [Glossary](chapters/99-glossary.md)

## Scope

The repository also contains a framework and tooling implementation atlas. Those
pages are reference material; they do not replace the reliability decisions and
evidence defined by Agent ROS.

## Contribute

Translation should follow canonical pages, not pages scheduled for retirement.
Read [CONTRIBUTING.md](../CONTRIBUTING.md) and
[content architecture](../docs/content-architecture.md) before starting.

License: [MIT](../LICENSE).

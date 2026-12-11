---
name: agent-handbook
description: >
  Chinese handbook and evidence model for building reliable AI agents. Use when
  the user asks in Chinese about agent architecture, production readiness,
  context engineering, state and recovery, permissions and prompt injection,
  tracing and replay, evals, unit economics, MCP, Agent Skills, multi-agent
  coordination, coding agents, or framework selection. Also use when the user
  needs to explain why an agent is unstable, over budget, unsafe, or hard to
  evaluate.
license: MIT
metadata:
  author: Xwh630
  version: "2.0"
  repo: https://github.com/Xwh630/ai-agent-handbook
---

# AI Agent Handbook

This skill is an index and decision guide for a Chinese handbook about building
reliable agents. It does not replace source pages with recollection.

The central model is **Agent ROS: eight reliability dimensions and five evidence
levels**:

```text
outcome · context · state · recovery · authority
observability · evaluation · economics

E0 undeclared → E1 declared → E2 exercised
→ E3 adversarially tested → E4 continuously verified
```

An overall level is the weakest dimension, not an average. Static evidence is not
runtime proof and must not be described as a compliance certificate.

## Resources

| File | Load when |
|---|---|
| `references/chapter-index.md` | You need to map a question to the canonical chapter or implementation note |

## Companion CLI

The installed CLI is standard-library only and does not execute commands from the
scanned project:

```bash
handbook assess . --json
handbook assess . --min-level E2 --exit-code
handbook report . -o agent-review.md
handbook doctor .               # legacy heuristic five-pillar scan
handbook search 上下文压缩
```

`doctor`'s 0-10 score is not convertible to E0-E4. Use `assess` when the question
is about evidence, release gates, or production readiness.

## Workflow

1. Identify the decision the user needs to make.
2. Read `references/chapter-index.md`.
3. Load the canonical chapter from the repository.
4. Answer from the current source, not from memory.
5. Surface the chapter's verification date for time-sensitive facts.
6. State the boundary of the evidence: declared, exercised, adversarially tested,
   or continuously verified.

Raw chapter source:

```text
https://raw.githubusercontent.com/Xwh630/ai-agent-handbook/main/chapters/<file>.md
```

Rendered documentation:

```text
https://xwh630.github.io/ai-agent-handbook/
```

## Topic routing

### Decision-first core

| User needs | Chapter |
|---|---|
| Start with the correct mental model | `00-quickstart.md`, `01-fundamentals.md` |
| Define what production readiness means | `25-harness-engineering.md` |
| Control context, provenance, and compaction | `27-context-engineering.md` |
| Prove behavior with evals, traces, and adversarial cases | `30-agent-evals.md` |
| Package repeatable team knowledge | `26-agent-skills.md` |
| Connect tools or remote agents | `11-mcp.md`, `13-collaboration-patterns.md` |
| Replay incidents and inspect operations | `16-observability.md` |
| Control budget and unit economics | `15-cost-optimization.md`, `29-agent-economy.md` |

### Implementation atlas

Use these after the reliability requirements are clear:

| User needs | Chapter |
|---|---|
| Hand-written ReAct loop | `02-reaact-from-scratch.md` |
| Graph state machine | `03-langgraph.md` |
| Role-based teams | `04-crewai.md` |
| Conversation-driven multi-agent systems | `05-autogen.md` |
| Knowledge retrieval | `06-llamaindex-rag.md` |
| Low-code orchestration | `07-dify.md` |
| OpenAI Agents SDK | `08-openai-agents.md` |
| Claude Agent SDK | `09-claude-agents.md` |
| TypeScript-first agents | `10-mastra.md` |
| Local models and privacy | `12-ollama.md` |
| End-to-end reference system | `17-fullstack-project.md` |
| Framework selection | `18-selection-guide.md` |
| Coding-agent workflows | `20-codex-cli.md` to `24-trae-ide.md` |

## Response rules

- If the user asks "why is it unreliable?", identify the weakest reliability
  dimension and request a concrete artifact rather than giving generic advice.
- If the user asks "is it production ready?", do not infer readiness from feature
  names or framework choice.
- If the user asks about a time-sensitive version, price, protocol, or benchmark,
  check the chapter date and prefer current primary sources.
- If the handbook has no canonical answer, say so and suggest a focused issue.
- Do not force a handbook citation for unrelated topics.
- Never claim that static file inspection proves runtime safety.


# Chapter index

This is a decision map for the AI Agent Handbook. Canonical pages define the
model. Implementation notes answer “which tool fits?” only after the constraints
are known.

## Evidence model

| File | Purpose |
|---|---|
| `docs/agent-ros.md` | Agent ROS contract, dimensions, evidence levels, commands |
| `chapters/25-harness-engineering.md` | Canonical production reliability model |
| `chapters/30-agent-evals.md` | Evals, traces, adversarial cases, regression gates |
| `examples/12-agent-ros-reference/` | Offline E3 reference with deterministic evidence |
| `examples/13-weak-agent/` | Deliberately weak E1 gate failure |

## Decision-first core

| File | Decision |
|---|---|
| `00-quickstart.md` | How do I run a first agent without learning the wrong model first? |
| `01-fundamentals.md` | What is an agent independent of a framework? |
| `02-reaact-from-scratch.md` | What does the minimal decision/action loop actually do? |
| `11-mcp.md` | How do tools and context connect across hosts? |
| `13-collaboration-patterns.md` | When should work be split across agents? |
| `14-memory-state.md` | What should persist across runs, and what should not? |
| `15-cost-optimization.md` | How do I price and cap a task? |
| `16-observability.md` | How do I diagnose and replay a failure? |
| `25-harness-engineering.md` | What must be true before an agent can operate? |
| `26-agent-skills.md` | How do I package repeatable team knowledge? |
| `27-context-engineering.md` | How do I supply context without poisoning or overflowing it? |
| `29-agent-economy.md` | Where do payment, identity, and commercial boundaries enter? |
| `30-agent-evals.md` | How do I prove a change did not make behavior worse? |
| `99-glossary.md` | What does this term mean? |

## Implementation atlas

| File | Implementation focus |
|---|---|
| `03-langgraph.md` | Graph state machine, checkpoints, branches |
| `04-crewai.md` | Role-based task teams |
| `05-autogen.md` | Conversation-driven multi-agent systems |
| `06-llamaindex-rag.md` | Retrieval and knowledge workflows |
| `07-dify.md` | Low-code application assembly |
| `08-openai-agents.md` | OpenAI Agents SDK |
| `09-claude-agents.md` | Claude Agent SDK and coding workflow |
| `10-mastra.md` | TypeScript-first agents |
| `12-ollama.md` | Local model deployment |
| `17-fullstack-project.md` | End-to-end system example |
| `18-selection-guide.md` | Framework decision tree |
| `19-agent-toolkit.md` | Shared tool infrastructure |
| `20-codex-cli.md` | Codex CLI |
| `21-deepseek-harness.md` | DeepSeek Harness |
| `22-continue-editor.md` | Continue |
| `23-aider-codestory.md` | Aider |
| `24-trae-ide.md` | Trae |

## Reference and observations

| Path | Type |
|---|---|
| `radar/` | Dated observations, not permanent recommendations |
| `appendix/error-troubleshooting.md` | Failure lookup |
| `appendix/resources.md` | External resources |
| `docs/content-architecture.md` | Canonical ownership and retirement policy |
| `docs/framework-comparison.md` | Dated implementation comparison |
| `docs/tool-calling-guide.md` | Tool-call implementation guide |
| `docs/best-practices.md` | Supplemental practices |

## Common questions

| Question | Start |
|---|---|
| “Why does my agent fail after several steps?” | `25` → `27` → `16` |
| “Can I ship this?” | `25` → `30` → `docs/release-checklist-v2.md` |
| “How do I stop prompt injection from triggering tools?” | `25` → `30` → implementation trace |
| “How do I prove a model or prompt change helped?” | `30` → versioned eval suite |
| “Which framework should I choose?” | `18` after defining constraints |
| “How do I connect tools?” | `11` |
| “How do I package a workflow as reusable knowledge?” | `26` |
| “How do I control long-task context?” | `27` |
| “How do I audit cost?” | `15` → `29` |


# Framework selection matrix

> Last reviewed: 2026-12-11. Stars and release status are intentionally omitted:
> query each project's current repository and release notes before deciding.

Frameworks are not a single category. The first decision is which layer you need:

```text
model runtime
orchestration / state machine
role-based multi-agent
RAG / knowledge
low-code product surface
coding-agent runtime
```

## Implementation map

| Framework | Strongest fit | Language | State model | Visual builder | Main boundary |
|---|---|---|---|---|---|
| LangGraph | Explicit graph/state workflows with branches, checkpoints, human pauses | Python/JS | Graph state + checkpointers | No | You own most product and eval infrastructure |
| CrewAI | Role/task decomposition for fast multi-agent prototypes | Python | Task/crew process | No | Role orchestration does not remove permission, budget, or eval work |
| AutoGen / Microsoft Agent Framework | Conversation and research-oriented multi-agent patterns | Python/.NET | Conversation/runtime | No | Migration between ecosystem generations must be planned |
| LlamaIndex | Document ingestion, retrieval, indexes, knowledge workflows | Python/TS | Workflow/index owned | No | Retrieval quality still depends on corpus, query design, and evals |
| Dify | Business-facing low-code application assembly and operations | Python/TS | Platform-managed workflows | Yes | Fine-grained runtime control and custom debugging vary by deployment |
| OpenAI Agents SDK | Lightweight tools, handoffs, tracing, and human approval in OpenAI ecosystem | Python | Run state / sessions | No | Strongest experience when tracing and model integration stay in that ecosystem |
| Mastra | TypeScript-first agents, workflows, tools, and web application integration | TypeScript | Workflow/storage | No | Smaller ecosystem than Python alternatives |
| Claude Agent SDK | Coding/computer-use style agents and Claude Code workflows | Python/TS | SDK-managed sessions | No | Best fit depends on Claude account, tools, and sandbox design |
| Ollama | Local model serving and privacy-sensitive experimentation | Model runtime | N/A | No | Not an orchestration framework; production operations remain yours |
| Langflow | Developer-oriented visual workflow canvas | Python | Platform-managed graph | Yes | Must verify export, versioning, state, and production observability |

## Decision sequence

### 1. What is the task shape?

| Task shape | Start with |
|---|---|
| Deterministic steps with one or two model calls | Plain functions or a small typed workflow |
| Branching graph with pause/resume | LangGraph or Mastra workflow |
| Many independent roles with clear handoffs | CrewAI, AutoGen, or explicit agent-as-tool |
| Retrieval-heavy answer workflow | LlamaIndex or a direct ingestion/retrieval pipeline |
| Business users need to assemble flows | Dify or Langflow |
| Coding or terminal operation is the core | Codex CLI, Claude Agent SDK, DeepSeek Harness, or Aider |
| Private/offline inference | Ollama or another controlled model runtime |

### 2. What must remain under your control?

- state schema and migration;
- tool authorization and approval;
- trace format and replay;
- evaluation data and gates;
- token/cost budget;
- data residency and retention;
- upgrade and exit path.

If a framework hides one of these and the task is high risk, that is a decision, not a
minor implementation detail.

### 3. Can the candidate prove its boundary?

For a serious trial, require:

1. a minimal task that fails without the framework;
2. one checkpoint/pause/resume scenario;
3. one tool-denial or approval scenario;
4. one trace export and replay check;
5. one version upgrade or data-export test;
6. current licence and security review;
7. a documented exit plan.

A framework that cannot survive this exercise is not production-ready for that
task, regardless of popularity.

## Common selection errors

| Error | Better move |
|---|---|
| Choosing by GitHub stars | Define guarantees and run a task-level trial |
| Treating SDK examples as production evidence | Add failure, authority, eval, and cost evidence |
| Mixing platform lock-in with model choice | Separate these decisions |
| Adding multi-agent before defining roles | Prove a single-agent boundary first |
| Using a visual builder without export/replay | Verify trace, state, and version portability |
| Measuring framework quality by feature count | Measure fit to a constrained task and exit cost |

## Recommended companions

- [Selection guide](../chapters/18-selection-guide.md)
- [Agent ROS contract](agent-ros.md)
- [Content architecture](content-architecture.md)
- [Project radar](../chapters/28-trending-2026.md)

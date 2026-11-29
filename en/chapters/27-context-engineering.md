# Chapter 27: Context Engineering — Making Trade-offs Within Finite Attention

> In 2026, the most expensive lesson in the agent space is this: **no matter how strong the model is, if the context you feed it is wrong, it's all wasted.**
>
> The definition from Anthropic's Applied AI team is widely quoted: **Context Engineering is the art and science of finding the minimal set of high-signal tokens under a finite attention budget to maximize expected behavior.**
>
> This chapter answers three questions: why context fails, where your tokens actually go, and how to get hands-on and cut these three budgets down.

---

## 27.1 How Is It Different from Prompt Engineering?

A one-line distinction:

| | Prompt Engineering | Context Engineering |
|---|---|---|
| Focus | **How to say it** | **What to show it** |
| Typical action | Tweak wording, add few-shot examples, adjust tone | Filter information, compress history, trim the toolset |
| When it acts | A single call | Across the agent's entire lifecycle |
| Failure mode | The model misreads the intent | The model never "saw" the key information |
| Analogy | Polishing a single question | **Deciding who gets into the meeting room** |

> 🏛️ **An analogy**: Prompt Engineering is polishing the speech you deliver in a meeting; Context Engineering is deciding **which ten people sit in the room and which documents sit on the table**.
>
> No matter how polished the speech, if the key decision-maker isn't in the room and the table is piled with three hundred irrelevant printouts, the meeting won't produce results.

### Why It Only Became a Standalone Discipline in 2026

Three conditions matured at the same time:

1. **The context window is no longer the bottleneck** — from 4K to 200K and even 1M, there's now room to fit things
2. **But the model can't "read it all"** — a bigger window doesn't mean stronger attention; in long contexts the model's recall of information in the middle drops significantly
3. **And every turn costs money** — an agent is a multi-turn loop, and the context budget is **compounded on every turn**

> ⚠️ This is why treating "a longer context" as the solution is wrong. **Context is not a warehouse; it's attention.**

---

## 27.2 Root Cause: Context Rot

### Mechanism

The core of the Transformer is the attention mechanism, whose computational complexity is **O(n²)** — an association must be established between every pair of tokens in the sequence.

```
Context length    Pairwise relations attention can build
─────────────────────────────────────────────────
   1,000  →   ~1,000,000 pairs
  10,000  →  ~100,000,000 pairs
 100,000  →  ~10,000,000,000 pairs
```

**The longer the context, the thinner the same "total attention" gets spread.** Each token receives less attention, and the model's ability to capture information is diluted — that's **Context Rot**.

```
┌────────────────────────────────────────────────────────┐
│                                                        │
│  Information density  ▲                                │
│            │  ███                                      │
│            │  ███                                      │
│            │  ███        ▓▓▓                           │
│            │  ███        ▓▓▓        ░░░                │
│            │  ███        ▓▓▓        ░░░      ···       │
│            └──────────────────────────────────────────▶│
│               2K        20K        100K     context length │
│                                                        │
│   Each new piece of information brings diminishing     │
│   marginal returns, while the carrying cost of each    │
│   old piece keeps accumulating.                        │
└────────────────────────────────────────────────────────┘
```

### Three Observable Symptoms

| Symptom | What it looks like | Often misdiagnosed as |
|------|------|-----------|
| **Middle lost** | Details in the middle of a long document get ignored | "The model's comprehension isn't good enough" |
| **Instruction drift** | The further in, the more it deviates from the original constraints | "The system prompt is badly written" |
| **Runaway cost** | The same task gets more expensive the longer it runs | "This model is too expensive" |

---

## 27.3 Where Do Your Tokens Go? Anatomy of a Typical Turn

This is the most striking table in the chapter. The composition of input tokens in a typical agent turn:

| Component | Share |
|------|------|
| Conversation history + history tool outputs | **46%** |
| Retrieved documents | **24%** |
| Tool definitions / Schema | **18%** |
| System prompt | 9% |
| **The question the user actually asked** | **3%** |

```
┌─────────────────────────────────────────────────────────────┐
│ ████████████████████████████  46%  conversation history & tool outputs │
│ ███████████████              24%  retrieved documents       │
│ ███████████                  18%  tool definitions          │
│ █████                         9%  system prompt             │
│ ██                            3%  ← the user's actual question │
└─────────────────────────────────────────────────────────────┘
```

**Two conclusions:**

1. **The question the user actually cares about is only 3%.** The other 97% is "the background paid for so that the model can answer that 3%."
2. **History output is the single largest expense (46%)**, and it's **cumulative** — at turn 100, you're paying for all the redundancy of turns 1 through 99.

> 💡 **The first step in optimizing context isn't "write it better" — it's "throw more away."**

---

## 27.4 First Cut: Shrink the Toolset (Highest ROI)

If your agent could do only one thing to optimize context, **cut the toolset**.

### A Real Order of Magnitude

| | Before | After | Change |
|---|---|---|---|
| Tool count | 46 | 15 (relevant ones) | −67% |
| Tool definition tokens | ~6,900 | ~2,250 | **−67%** |

Key point: **this cost isn't one-time; it's paid every single turn.**

### Why This Happens

Tool definitions (JSON Schema + description) must be sent in full in every request, otherwise the model doesn't know these tools exist. A tool's schema averages 100–200 tokens, so 46 tools means several thousand tokens of permanent overhead.

Worse still, **too many tools make the model choose wrong** — the more options there are, the more easily semantically similar tools get confused.

```
46 tools                            15 tools
┌────────────────────┐            ┌────────────────────┐
│ search_files       │            │ search_files       │
│ search_web         │            │ read_file          │
│ search_code        │  ← confusion│ edit_file         │
│ search_docs        │            │ run_command        │
│ grep_files         │            └────────────────────┘
│ find_in_files      │              clear responsibilities,
│ locate_symbol      │              clear choices
│ ... 39 more        │              save ~4,650 tokens/turn
└────────────────────┘
```

### Four Practical Suggestions

1. **Load tools dynamically by task** — don't register all tools at once; group them by task type
2. **Merge semantically overlapping tools** — `search_files` / `grep_files` / `find_in_files` are often three descriptions of the same thing
3. **Keep descriptions short but exclusive** — stating "when not to use it" is more effective than repeating what it does
4. **Prefer skills over tools to carry variety** — this is exactly the value of **Chapter 26** Skills: keep N domains of knowledge resident at ~100 tokens each, instead of N tool definitions resident

> 🔗 **This is the chapter's connection point to the previous one**: Skills' progressive disclosure is essentially a context engineering technique — replacing the burden of 46 resident tools with 15 tools plus a few 100-token catalog entries.

---

## 27.5 Anthropic's Three-Pronged Approach

For long tasks (spanning dozens of turns and hundreds of thousands of tokens), the official recommendation is three techniques:

### 27.5.1 Compaction

**How**: As the context window approaches its limit, have the model summarize the history once and replace the original history with the summary.

```
Before: [turn1 raw][turn2 raw]...[turn50 raw]           ← 100% context
                    ↓ summarize
After:  [decision summary][turn49][turn50]              ← 15% context
```

**The three kinds of information you must preserve when summarizing**:

| Keep | Discard |
|------|------|
| Architecture decisions and their rationale | Duplicate tool call outputs |
| Unresolved bugs | Abandoned attempts and dead ends |
| Key implementation details (interface signatures, config items) | Large chunks of raw file content (re-read when needed) |

> ⚠️ **The most common mistake**: treating "summarize as completely as possible" as the goal. The goal of compaction is **to preserve the information needed for follow-up actions**, not to write meeting minutes.

### 27.5.2 Structured Note-taking

**How**: Have the agent write key state to persistent storage **outside** the context (files, databases), and read it back when needed.

```
In-context                         Out-of-context (persistent)
┌─────────────────┐              ┌──────────────────────┐
│ Current turn    │    write →   │ notes/task-state.md  │
│ conversation    │    ← read    │ notes/decisions.md   │
│                 │              │ notes/progress.json  │
└─────────────────┘              └──────────────────────┘
```

**Why it goes further than Compaction**: Compaction is **lossy and limited in how often you can do it** (each summary loses a bit more information), while notes are **lossless and survive session resets**.

**Typical usage**: give the agent a fixed note-file path and require it, in the system prompt, to "update progress after every milestone."

### 27.5.3 Sub-Agent Architecture

**How**: Let sub-agents dig deep in a **clean context**, returning only a 1,000–2,000-token condensed summary to the main agent.

```
Main Agent (keeps its context lean)
    ├── Sub-agent A: reads 50 files    → returns a 1.5K-token conclusion
    ├── Sub-agent B: runs 100 searches → returns a 1.5K-token conclusion
    └── Sub-agent C: debugs one module → returns a 1.5K-token conclusion

Main agent's context growth: 4.5K tokens
If done alone, context growth: possibly 200K+ tokens and it wouldn't fit
```

**Official data**: Anthropic reports that its multi-agent research system scored **90.2% higher** than a single-agent Opus 4 on research benchmarks.

> 💡 **Why it isn't just "more hands, more power"**: the real gain is **context isolation**. Each sub-agent can fill its own window with high-signal information without being polluted by the noise of other tasks.

### How to Choose Among the Three

| Scenario | First choice | Reason |
|------|------|------|
| A single task spanning many turns | Compaction | Simple and direct, no architecture changes needed |
| Needs to continue across sessions | Structured Note-taking | Notes survive context resets |
| Parallelizable tasks, broad exploration | Sub-Agent | Context isolation, biggest gain |
| Long-running in production | **All three combined** | They solve problems at different layers |

---

## 27.6 Six Tactics You Can Apply Right Away

| Tactic | What to do | Where it saves |
|------|--------|--------|
| **① Toolset convergence** | 46 → 15 relevant tools | −67% tool definitions per turn |
| **② Output trimming** | Truncate / filter fields before tools return | History output (that 46% block) |
| **③ References instead of inlining** | Write long content to files, keep only the path in context | Avoid repeatedly carrying the same content |
| **④ Layered retrieval** | Read the directory/index first, then the full text only on a hit | Retrieved documents (that 24% block) |
| **⑤ Structured notes** | Persist key state to disk, read back on demand | Cross-session accumulation |
| **⑥ Periodic compaction** | Summarize at a threshold, keep decisions and open items | Long-tail redundancy |

**Suggested priority**: ① → ② → ④ → ⑥ → ③ → ⑤
(The top-left has the highest ROI: toolset convergence requires almost no code changes.)

---

## 27.7 Measurement: Is Your Context Healthy?

Don't go by feel. Collect these four metrics on an ongoing basis:

| Metric | Healthy threshold | Notes |
|------|---------|------|
| **Input tokens per turn** | Depends on the task, but needs an upper-bound budget | A sudden spike means something is leaking |
| **User question share** | The lower, the more dangerous | Reference 3%; below 1% means too much information |
| **Tool definition share** | < 20% | Above that, it's time to cut tools |
| **Context growth rate / turn** | Should be far below tokens per turn | Close to 1.0 means there's almost no recycling mechanism |

**A 5-minute health check**: run a typical task, dump the complete input of the last turn, and tally the share of each segment. The first time you do this, you'll usually find one segment taking an unexpectedly large proportion.

---

## 27.8 Anti-pattern Checklist

| ❌ Anti-pattern | Why it's wrong | ✅ Alternative |
|----------|---------|------------|
| "Longer context is better, stuff it all in" | Context Rot — middle information gets ignored | Layered, on-demand loading |
| Register all tools at once | Pays 6,900 tokens every turn and picks tools wrong | Load dynamically by task, keep it to 15 |
| Re-feed complete raw output | One big output pollutes every later turn | Output trimming — return only necessary fields |
| Append history forever, refuse to let go | Cost compounds every turn, blows up eventually | Compact at a threshold |
| Use context as a database | Lost on restart, and eats the budget | Notes / files / real storage |
| "Keep every detail" when compacting | That's not compaction | Keep only decisions, open items, key interfaces |

---

## 27.9 A Wild Piece of Evidence

There's a project on GitHub called **`caveman`**, 109K stars, gaining 505 a day.

What it does is absurdly simple: **rewrite prompts into "caveman speak" to compress tokens** (`Please analyze` → `Me look`), achieving a 65% compression rate.

> **When a joke project can earn a hundred thousand stars, you know how much token cost already hurts.**

Context Engineering became a standalone discipline in 2026 not because academia suddenly got interested — but because **the bill got too expensive**.

There's another, more "serious" piece of evidence: [x1xhlol/system-prompts-and-models-of-ai-tools](https://github.com/x1xhlol/system-prompts-and-models-of-ai-tools) (144.1K ⭐) collects the **real system prompts** of products like Cursor, Devin, Claude Code, and CodeBuddy, with 34,000 forks. Reading through them one by one, you'll find that a large chunk of these battle-tested prompts is doing exactly what this chapter is about — **managing attention**: declaring tool format constraints, injection order, giving-up phrases, and forbidden behaviors. After reading them, looking back at this chapter's six tactics gives you the reassuring feeling that "great minds think alike." For a more systematic guide, see [Chapter 28](../../chapters/28-trending-2026.md).

---

## 27.10 Summary

| Remember this | Why |
|-----------|--------|
| Context is not a warehouse, it's attention | The n² attention mechanism means fitting more ≠ seeing clearly |
| The user's question is only 3% | Context Engineering's goal is to cut the redundancy in the remaining 97% |
| Cut the toolset first | Highest ROI — one saving repeated every turn |
| Compaction keeps decisions, notes survive sessions, Sub-Agent isolates | The three solve different layers; combine them in production |
| Measure, then optimize | Keep the four metrics running, don't go by feel |

> **Back to the big picture**: [Chapter 25 Harness Engineering](25-harness-engineering.md) gave you the five pillars of an agent; **Chapter 26 Skills** solves "what knowledge to load"; **this chapter** solves "how that knowledge actually takes effect within finite attention."
>
> The complete form of the three combined is what a production-grade agent looks like in 2026.

---

> 📖 Chapter 27 · Last verified: 2026-10-06
> Found something outdated or wrong? Open an [Issue](https://github.com/Xwh630/ai-agent-handbook/issues/new?title=第27章：) to let me know.

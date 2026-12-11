# Chapter 26: Agent Skills in Practice — Pack Your Experience into One File

> **Agent Skills** is the single most worthwhile investment in the 2026 Agent space: one Markdown file, roughly a 100-token startup cost, yet reusable across more than 20 different clients. On 2026-10-01, Google announced it was deprecating Gems and pivoting its entire product line to Agent Skills — the first time a frontier lab has adopted an open standard initiated by a competitor across its whole lineup.
>
> This chapter walks through the SKILL.md specification field by field, explains why it can deliver such high reuse for such a low cost, then has you hand-build a skill you can actually ship, and finally gives you a safety-and-performance self-check list you must pass before publishing.
>
> 📌 **2026-11 update**: Anthropic launched the **Skills over MCP public beta**, so SKILL.md can now ship together with MCP servers — skills have gone from "files on disk" to "protocol-transferable resources". See [Chapter 11](../../chapters/11-mcp.md) and [Agent Radar #6](../../radar/2026-W48.md).

---

## 26.1 What Is an Agent Skill? Let's Start with a Scenario

Suppose you're onboarding a new teammate. They're smart and a fast learner, but they know nothing about your team's conventions. What do you do?

Most likely you hand them a document:

> "Before submitting a PR you must run `make lint`; use Conventional Commits for commit messages; don't touch `main` directly; we don't use tabs — we use four spaces…"

That document is only a few hundred words, but it can turn this newcomer from "a generalist who can write code" into "a specialist who can get real work done on this team." **An Agent Skill is exactly that document — except the one reading it is an Agent.**

More formally:

> **An Agent Skill is a portable capability package** — a directory whose core is a `SKILL.md` file, optionally accompanied by scripts, reference documents, and templates. It codifies the way of doing things in a given domain, so that any compatible Agent client can plug it in and use it immediately.

### What it looks like

A minimal skill is **just one file**:

```
my-first-skill/
└── SKILL.md          ← that's it
```

A complete skill:

```
release-notes/
├── SKILL.md              # required: frontmatter metadata + instruction body
├── scripts/              # optional: executable scripts
│   └── collect_commits.py
├── references/           # optional: on-demand reference documents
│   └── style-guide.md
└── assets/               # optional: templates and static assets
    └── template.md
```

**Not a single byte is a build artifact.** That's why it spreads so fast — you can `git clone` it, read it in a browser, and see version changes with `diff`.

---

## 26.2 Why Now? The Timeline of Unifying the Whole Industry in Six Months

| When | Event |
|------|------|
| 2025-10-16 | Anthropic launches Agent Skills |
| 2025-12-18 | The format is released as an open standard ([agentskills.io](https://agentskills.io)) |
| H1 2026 | Cursor, GitHub Copilot, Goose, OpenHands, Amp, and others add support one after another |
| **2026-10-01** | **Google announces it is deprecating Gems and pivoting its entire lineup to Agent Skills** |

Google's exit timeline has been published: consumer Gems 2026-11 → Workspace Gems 2027-03 → Edu Gems 2027-06, with existing Gems automatically converted to Skills.

**Ecosystem size** (measured via the GitHub API, 2026-10-05):

| Repository | Stars |
|------|-------|
| [obra/superpowers](https://github.com/obra/superpowers) | 295,590 ⭐ |
| [anthropics/skills](https://github.com/anthropics/skills) | 179,764 ⭐ |
| [addyosmani/agent-skills](https://github.com/addyosmani/agent-skills) | 101,480 ⭐ |
| [modelcontextprotocol/servers](https://github.com/modelcontextprotocol/servers) (control group) | 91,017 ⭐ |
| [agentskills/agentskills](https://github.com/agentskills/agentskills) | 25,924 ⭐ |

> **In one line: MCP unified "how Agents connect to tools"; SKILL.md is unifying "how Agents install knowledge". The former governs the hands, the latter governs the brain.**

### A phenomenon worth pondering

There's a repo on GitHub Trending called `mattpocock/skills`, with 275K stars. What is it?

**A developer published their own `.agents` config folder as a repo.**

Matt Pocock is a TypeScript educator; he didn't write a framework or a model — he simply organized the pitfalls he'd hit into a skill directory. **In the Agent era, "the pitfalls you've hit" are themselves an asset.**

For this handbook's readers, this means something very practical: **you don't need to reinvent the wheel to have a place in this ecosystem — you only need to structure your experience.**

---

## 26.3 The SKILL.md Spec: Six Fields, Taken One by One

`SKILL.md` is made of two parts: **YAML frontmatter** (metadata) + **Markdown body** (instructions). The format has no magic, but the field constraints are strict.

### 26.3.1 Field summary table

| Field | Required | Constraint | Purpose |
|------|------|------|------|
| `name` | ✅ | 1–64 characters, lowercase letters/digits/hyphens only, cannot start or end with a hyphen, no consecutive hyphens, **must match the parent directory name** | The skill's unique identifier |
| `description` | ✅ | 1–1,024 characters, non-empty. Must say both what it does and **when to use it** | Decides whether the Agent will select it |
| `license` | ❌ | A license name, or a pointer to a license file inside the package | Legal information |
| `compatibility` | ❌ | 1–500 characters; environment requirements (system packages it depends on, network access, target products, etc.) | Admission conditions |
| `metadata` | ❌ | Arbitrary string→string key-value pairs | Client-defined extension slot |
| `allowed-tools` | ❌ | Space-separated list of pre-authorized tools (**experimental**; support varies by implementation) | Reduces authorization popups |

### 26.3.2 `name`: the easiest place to make a basic mistake

```yaml
# ✅ valid
name: pdf-processing
name: data-analysis
name: code-review

# ❌ invalid: uppercase
name: PDF-Processing
# ❌ invalid: starts with a hyphen
name: -pdf
# ❌ invalid: consecutive hyphens
name: pdf--processing
# ❌ invalid: doesn't match the parent directory name
name: pdf-processing      # but the directory is named pdf-tools/
```

> ⚠️ **`name` must exactly match the parent directory name.** This is the most common beginner pitfall — clients discover skills by directory name and validate via frontmatter; when the two disagree, behavior is undefined: some clients silently ignore it, others error out.

### 26.3.3 `description`: the highest-ROI line in the whole skill

**The most important sentence: `description` is the skill's only "serving switch".**

Before a skill is activated, the Agent only sees name + description (that's the Advertise stage in the next section). **Write it poorly, and your skill will never be called — no matter how beautiful the body is.**

```yaml
# ❌ bad: the Agent can't tell which scenario to use it for
description: Helps with PDFs.

# ✅ good: states what it does + when to use it + embeds search keywords
description: >
  Extracts text and tables from PDF files, fills PDF forms, and merges
  multiple PDFs. Use when working with PDF documents or when the user
  mentions PDFs, forms, or document extraction.
```

**Three rules for writing `description`:**

1. **Must answer "when to use it"** — if you only write "what it does", the Agent lacks a trigger condition and tends not to use it
2. **Embed the words users actually say** — the Agent finds skills by semantic matching. When a user says "invoice", your description should contain "invoice" (or the equivalent in the user's language)
3. **Don't exceed 1,024 characters** — but don't feel you must fill it either; 150–300 characters is usually the sweet spot

> 💡 **A tip**: treat your description like a search-engine keyword ad slot. Ask yourself — "what sentence would a user say when they hit this problem?" Write that sentence in verbatim.

### 26.3.4 `compatibility`: when you need it

The spec literally says "most skills don't need this field". Only write it in these cases:

```yaml
# requires a specific runtime
compatibility: Requires Python 3.14+ and uv
# requires system packages
compatibility: Requires git, docker, jq, and access to the internet
# only meaningful in specific clients
compatibility: Designed for Claude Code (or similar products)
```

### 26.3.5 `metadata`: leave extension room for your future self

```yaml
metadata:
  author: Xwh630
  version: "1.0"
  repo: https://github.com/Xwh630/ai-agent-handbook
```

The spec suggests **keys should be unique enough** to avoid colliding with other people's keys (for example, don't use a generic word like `mcp`; use something like `aah_mcp`).

### 26.3.6 `allowed-tools`: experimental, don't count on cross-client support

```yaml
allowed-tools: Bash(git:*) Bash(jq:*) Read
```

Space-separated, used to pre-authorize certain tools and reduce runtime popups. **But the spec explicitly marks it "Experimental", and client support varies.** Advice: write it as a fallback, but also state in the body that "if not auto-authorized, the user must approve manually".

---

## 26.4 Core Mechanism: Progressive Disclosure

This is the secret behind Skills' ~100-token startup — **and the most important section of this chapter to understand.**

### The four-stage loading model

```
┌────────────────────────────────────────────────────────────────────┐
│ Stage 1 · Advertise (always resident)                              │
│   Content: name + description of every skill                       │
│   Cost: ~100 tokens per skill                                      │
│   Timing: injected into the system prompt at the start of each run │
│   ⇒ 20 skills ≈ 2,000 resident tokens — the only fixed cost you    │
│     must pay                                                       │
├────────────────────────────────────────────────────────────────────┤
│ Stage 2 · Load (on demand)                                         │
│   Content: the SKILL.md body of the skill matching the task        │
│   Cost: recommended < 5,000 tokens                                 │
│   Timing: Agent calls load_skill after judging the task matches    │
├────────────────────────────────────────────────────────────────────┤
│ Stage 3 · Read resources (on demand)                               │
│   Content: documents under references/, templates under assets/    │
│   Cost: charged per file actually read                             │
│   Timing: Agent calls read_skill_resource                          │
├────────────────────────────────────────────────────────────────────┤
│ Stage 4 · Run scripts (on demand)                                  │
│   Content: executable code under scripts/                          │
│   Cost: the script never enters context; only stdout returns       │
│   Timing: Agent calls run_skill_script                             │
└────────────────────────────────────────────────────────────────────┘
```

Three tool behaviors worth noting:

| Tool | When it's advertised to the Agent |
|------|-------------------|
| `load_skill` | **Always** |
| `read_skill_resource` | Only when at least one skill has resources |
| `run_skill_script` | Only when at least one skill has scripts |

> ⚠️ **This means: if your skill's `scripts/` directory is empty, the Agent doesn't even know it "can run scripts".** Conversely, once you add a script, every skill shares that capability. Keep this global side effect in mind when designing a skill set.

### A counter-intuitive conclusion

Seeing this model, many people's first instinct is to "cram every detail into SKILL.md". **Wrong. The correct approach is the opposite:**

| Content type | Where it should go | Why |
|---------|---------|------|
| General workflow, decision paths | `SKILL.md` body | What you must see when the skill is matched |
| Detailed API references, exhaustive edge-condition catalogs | `references/` | Only needed when you hit a specific problem |
| Output templates, form samples | `assets/` | Copied verbatim; doesn't need to be "understood" |
| Deterministic logic (parsing, calculation, format conversion) | `scripts/` | **Hand it to code; don't make the model compute it** |

That last row matters especially: **if it can be written as a script, don't write it as natural-language instructions.** Making an LLM hand-compute a complex string transformation is both slow and error-prone; a 30-line Python script is zero token cost and fully reliable.

### The hard red line

The spec suggests: **keep `SKILL.md` under 500 lines**, and move the excess into `references/`.

> Once the Agent decides to load, it will **read the whole thing into context**. Every word you write, the user pays for in tokens.

---

## 26.5 Hand-Build a Shippable Skill

Let's make something genuinely useful: `release-notes` — generates structured release notes from git commit history.

### 26.5.1 Set up the directory

```
release-notes/
├── SKILL.md
├── scripts/
│   └── collect_commits.py
├── references/
│   └── style-guide.md
└── assets/
    └── template.md
```

### 26.5.2 Write `SKILL.md`

```markdown
---
name: release-notes
description: >
  Generate structured release notes from git commit history between two
  refs. Use when the user asks to write release notes, a changelog, a
  version summary, "what changed since v1.2.0", or preparing release
  announcements.
license: MIT
compatibility: Requires git and Python 3.10+
metadata:
  author: your-name
  version: "1.0"
---

# Release Notes Generator

Turn raw git history into a changelog humans actually want to read.

## Workflow

1. **Determine the range**. Ask for or infer the two refs; if the user gives none, default to `<latest-tag>..HEAD`.
   - List tags: `git tag --sort=-v:refname | head -5`
   - If the repo has no tags, fall back to the most recent 30 commits and tell the user explicitly.

2. **Collect raw data**. Run the bundled script; don't assemble the command yourself:

   ```bash
   python3 scripts/collect_commits.py <base-ref> <head-ref>
   ```

   The script outputs a JSON array; each element contains `hash`, `author`, `date`, `type`, `scope`, `subject`.
   **The script already parses Conventional Commits for you** — don't re-parse its output.

3. **Categorize**. Group by `type`, using this mapping:

   | type | Section title |
   |------|---------|
   | feat | ✨ New features |
   | fix | 🐛 Fixes |
   | perf | ⚡ Performance |
   | docs | 📖 Documentation |
   | refactor / chore / test | 🔧 Internal changes (collapsed at the end) |

4. **Rewrite for the reader**. This is the core value of this skill — **don't copy the commit subject verbatim**:
   - ❌ `fix(db): fix nil pointer when conn closed`
   - ✅ Fixed a nil-pointer crash when the database connection closed unexpectedly

5. **Apply the template**. Read `assets/template.md` for the output skeleton.

## Writing conventions

For prose style, tone, and how to write Breaking Changes, see `references/style-guide.md`.
**Only read it when you actually need to write Breaking Changes or are unsure about tone.**

## Edge cases

- If there are no commits in the range: tell the user explicitly, don't generate an empty template.
- If there are merge commits with empty messages: skip them, don't write "updated code".
- If a single feature has multiple related fixes: merge them into one entry, don't list them all.
- **Never fabricate a commit.** If a change isn't returned by the script, don't write it.
```

**Why each piece is written this way:**

| Choice | Reason |
|------|------|
| description lists 5 trigger phrases | Covers how users actually phrase it ("changelog" / "what changed since..." / "release announcement") |
| Explicitly requires the bundled script instead of letting the Agent assemble `git log` itself | Parsing logic is frozen into code: stable behavior, zero hallucination |
| Says "don't re-parse the script's output" | Prevents the Agent from doing wasted work |
| "Only read style-guide when writing Breaking Changes" | Controls Stage-3 loading and draws a clear boundary around the Agent's behavior |
| Four edge cases | Covers 90% of real-world failure scenarios |

### 26.5.3 Write `scripts/collect_commits.py`

```python
#!/usr/bin/env python3
"""Collect and parse commits between two refs into structured JSON.

Usage: python3 collect_commits.py <base-ref> <head-ref>
"""
import json
import re
import subprocess
import sys

SEP = "\x1f"
PATTERN = re.compile(
    r"^(?P<type>[a-z]+)(?:\((?P<scope>[^)]+)\))?(?P<breaking>!)?:\s*(?P<subject>.+)$"
)


def run(cmd: list[str]) -> str:
    result = subprocess.run(cmd, capture_output=True, text=True)
    if result.returncode != 0:
        print(f"error: {result.stderr.strip()}", file=sys.stderr)
        sys.exit(1)
    return result.stdout


def parse(raw: str) -> list[dict]:
    commits = []
    for line in raw.strip().splitlines():
        if not line:
            continue
        hash_, author, date, subject = (line.split(SEP) + [""] * 4)[:4]
        match = PATTERN.match(subject)
        if match:
            commits.append({
                "hash": hash_[:8],
                "author": author,
                "date": date,
                "type": match.group("type"),
                "scope": match.group("scope") or "",
                "breaking": bool(match.group("breaking")),
                "subject": match.group("subject"),
            })
        else:
            # Non-Conventional Commits format; keep verbatim for the upper layer to decide
            commits.append({
                "hash": hash_[:8], "author": author, "date": date,
                "type": "other", "scope": "", "breaking": False,
                "subject": subject,
            })
    return commits


def main() -> None:
    if len(sys.argv) != 3:
        print(__doc__, file=sys.stderr)
        sys.exit(1)
    base, head = sys.argv[1], sys.argv[2]
    fmt = SEP.join(["%h", "%an", "%ad", "%s"])
    raw = run(["git", "log", f"{base}..{head}",
               f"--pretty=format:{fmt}", "--date=short"])
    print(json.dumps(parse(raw), ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
```

**This script embodies the four principles of skill scripts:**

1. **Self-contained** — standard library only, no third-party dependencies
2. **Friendly error messages** — tells the user how to fix it, not just a traceback
3. **Edge-case handling** — commits that aren't Conventional Commits are not dropped; they're marked `other`
4. **Structured output** — JSON, easy for the Agent to consume (and for a human to debug)

### 26.5.4 Write `references/style-guide.md`

This is where you put the content **that only needs to be read when writing Breaking Changes**: tone examples, good/bad sample comparisons, the fixed phrasing for Breaking Changes sections. **It goes here instead of the body so ordinary tasks never pay that token cost.**

### 26.5.5 Write `assets/template.md`

```markdown
## v{version} · {title}

> Release date: {date} · Commits: {count}

### ✨ New features
- ...

### 🐛 Fixes
- ...

### 💥 Breaking Changes
{delete this section if there are none}

**Upgrade notes**: ...
```

---

## 26.6 Token Budget: Set a Hard Limit for Your Skill

Writing a skill is fundamentally a budgeting exercise. Recommended limits:

| Layer | Budget | What to do when exceeded |
|------|------|-----------|
| frontmatter `description` | 150–300 characters | Trim trigger words, keep only the highest-yield phrasing |
| `SKILL.md` body | **< 5,000 tokens (roughly < 500 lines)** | Move to `references/`, leave only the entry point in the body |
| A single reference file | < 2,000 tokens | Keep splitting, by topic |
| Total resident cost (N skills) | N × ~100 tokens | Consider grouped loading beyond 30 skills |

**Estimation method (no tools needed)**: Chinese is roughly 1 character ≈ 1.5 tokens, English roughly 1 word ≈ 1.3 tokens. A 500-line Chinese body lands around 3,000–5,000 tokens — right on the line.

> ⚠️ **A common mistake**: dumping the entire API doc into SKILL.md. The right approach is to write "read `references/api.md` when needed" in the body, so the Agent only pays when it actually needs it.

---

## 26.7 Security: SKILL.md Is the Manual, `scripts/` Is the Executable

Read this section carefully — it's the only part of this chapter that can cost you real money.

Snyk scanned **3,984 skills**, and the result: **36.82% carry at least one security flaw**, and **skills do not run in a sandbox by default**.

### Threat model

```
┌────────────────────────────────────────────────────────┐
│  You read SKILL.md → reading a manual: safe            │
│  You run scripts/  → running code: same as executing   │
│                      arbitrary programs                │
│                                                        │
│  A skill runs with your full user privileges:          │
│   · reads/writes any file you can read/write           │
│   · reads all environment variables (including API key)│
│   · observes every prompt and tool call                │
│   · makes arbitrary network requests                   │
└────────────────────────────────────────────────────────┘
```

### Three iron rules for using third-party skills

1. **Read the code in `scripts/` before installing** — don't trust a skill just because its SKILL.md looks professional. `SKILL.md` is the ad; `scripts/` is the product.
2. **Prefer `--safe-mode` or containers in production** — for tasks involving credentials, never load a skill from an unknown source at the same time.
3. **Install only from trusted sources** — star count is not security.

### Self-check: if you're publishing your own skill

| Check | Requirement |
|--------|------|
| Does it make network requests? | Must be stated in the SKILL.md body, naming the domains it accesses |
| Does it read environment variables? | Must be declared, and only explicitly named variables may be read |
| Does it write files? | Restrict to explicit directories; forbid path traversal |
| Does the script have a `--dry-run`? | **Recommended** for scripts that perform destructive operations |

> 📖 For systematic Agent security governance, see the dedicated "Agent Security Governance" chapter later in this handbook; this chapter focuses on the skill layer.

---

## 26.8 Distribution: Which Clients to Install Into, and Which Directory

Skills is an open standard at the filesystem layer, and each client follows different scan paths:

| Client | Common install location |
|--------|-------------|
| Claude Code / Claude.ai | `~/.claude/skills/` or project-level `.claude/skills/` |
| OpenAI Codex CLI | `~/.codex/skills/` |
| Cursor | `.cursor/skills/` |
| GitHub Copilot | `.github/skills/` |
| Microsoft Agent Framework | Configure `AgentSkillsProvider` in code to point at any directory |
| Others (Goose / OpenHands / Amp / Tabnine / Roo Code / JetBrains Junie / Qodo / Spring AI / Snowflake Cortex Code / Pulumi Neo / OpenClaw / Atlassian / Figma / Command Code) | Configure each; see the client's docs |

> ⚠️ **Paths change across versions.** The above lists the common conventions as of 2026-10; check the client's latest docs before installing.

### A suggested repo layout

If you want your skill to be easy for others to install, organize it like this:

```
your-skills-repo/
├── README.md                 # index + one-line intro per skill
├── release-notes/
│   └── SKILL.md
├── code-review/
│   └── SKILL.md
└── install.sh                # symlinks or copies into the target client directory
```

**Why one top-level directory per skill?** Because `name` must match the parent directory name, and users typically copy a whole directory into the skills directory during installation.

---

## 26.9 Common Mistakes and Troubleshooting

| Symptom | Cause | Fix |
|------|------|------|
| Skill never appears | Wrong directory structure (SKILL.md not at the root) or a YAML syntax error | Validate the frontmatter with a YAML parser |
| Appears but is never invoked | `description` doesn't make clear "when to use it" | Add trigger-scenario words; see 26.3.3 |
| name validation fails | name has uppercase / consecutive hyphens / doesn't match the directory name | Check item by item per 26.3.2 |
| Context blows up after loading | SKILL.md is too long | Move to `references/`, leave anchors in the body |
| Unstable behavior | Relying on the model to "understand" a deterministic operation | Extract that part into a script |
| Agent doesn't know it can run scripts | `scripts/` directory is empty | Confirm the directory is non-empty and scripts have execute permission |
| Script reports Permission denied | Missing shebang or execute bit | `chmod +x` + first line `#!/usr/bin/env python3` |
| description truncated for being too long | Exceeds 1,024 characters | Compress to under 300 characters |

---

## 26.10 Publishing Self-Check Checklist

Before publishing, tick each item:

**Spec compliance**
- [ ] `SKILL.md` exists and the YAML frontmatter parses
- [ ] `name` is valid and exactly matches the parent directory name
- [ ] `description` is under 1,024 characters and **clearly states the trigger scenario**
- [ ] Optional fields are spelled correctly (especially `allowed-tools`, which uses a hyphen, not an underscore)

**Performance**
- [ ] `SKILL.md` body < 500 lines / ~5,000 tokens
- [ ] Large reference material has been moved to `references/`
- [ ] Deterministic logic has been extracted into `scripts/`; the body doesn't ask the model to do arithmetic

**Reliability**
- [ ] At least one complete input/output example is provided
- [ ] More than 3 edge cases are listed
- [ ] Scripts are self-contained (or dependencies are explicitly stated) with friendly error messages

**Security**
- [ ] The body states network-access and environment-variable-reading behavior
- [ ] No hidden destructive operations
- [ ] Code in `scripts/` can be human-reviewed (no obfuscation, no remote-download-and-execute)

**Maintainability**
- [ ] `metadata` includes `version`
- [ ] README has a one-line introduction

---

## 26.11 Companion Resources for This Chapter

| Resource | Path | Description |
|------|------|------|
| Official skill package | [`skills/agent-handbook/SKILL.md`](../../skills/agent-handbook/SKILL.md) | Packages the whole handbook as a skill; installable directly in Claude Code and other clients |
| Skill validator | [`examples/10-agent-skill/`](https://github.com/Xwh630/ai-agent-handbook/tree/main/examples/10-agent-skill) | The executable version of the 26.10 self-check list; one command runs 20+ checks |
| Sample skill | `examples/10-agent-skill/sample-skill/` | A minimal spec-compliant, usable example to start from as a template |

> 💡 **A closed loop**: this handbook's official Skill package is written exactly per this chapter's spec. **You can use it as a reference answer** — after reading this chapter, cross-check it line by line; it's more intuitive than reading any description.

---

## 26.12 Summary

| Remember this | Why |
|-----------|--------|
| `description` is the only "serving switch" | Written poorly, nobody sees the body no matter how good it is |
| The four-stage Progressive Disclosure | The sole basis for deciding which layer content belongs in |
| If it can be a script, don't make it instructions | Zero tokens, zero hallucination, fully reliable |
| SKILL.md is the manual; scripts/ is the executable | 36.82% of skills have security flaws — don't judge by the manual alone |
| ~100-token startup cost | The fundamental reason it can unify the whole industry |

> **Next chapter**: Skills solves "what knowledge to install"; **[Chapter 27 Context Engineering](27-context-engineering.md)** solves "how that knowledge can actually take effect within a finite attention budget". They are two sides of the same coin.

---

> 📖 Chapter 26 · Last verified: 2026-10-06 · Spec version: Agent Skills 2026-10
> Found something outdated or wrong? Open an [Issue](https://github.com/Xwh630/ai-agent-handbook/issues/new?title=第26章：) to let me know.

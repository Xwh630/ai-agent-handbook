<div align="center">

# 🤖 AI Agent Handbook

**A 31-chapter, production-focused AI Agent guide + a CLI that scores any Agent project.**

Not "how to use a framework" — but how to see which pillar your Agent project is missing before it breaks in production.

[![GitHub Stars](https://img.shields.io/github/stars/Xwh630/ai-agent-handbook?style=flat-square&color=E24B4A)](https://github.com/Xwh630/ai-agent-handbook)
[![GitHub Release](https://img.shields.io/github/v/release/Xwh630/ai-agent-handbook?style=flat-square&color=1D9E75)](https://github.com/Xwh630/ai-agent-handbook/releases)
[![Last Commit](https://img.shields.io/github/last-commit/Xwh630/ai-agent-handbook?style=flat-square&color=378ADD)](https://github.com/Xwh630/ai-agent-handbook/commits/main)
[![License: MIT](https://img.shields.io/badge/license-MIT-yellow?style=flat-square)](../LICENSE)
[![📖 Online Docs](https://img.shields.io/badge/%F0%9F%93%96-Online_Docs-1D9E75)](https://xwh630.github.io/ai-agent-handbook/)

> **Full edition: Simplified Chinese** · English edition is being translated ([progress](TRANSLATION_STATUS.md))

</div>

---

## ⚡ 30-second: give your Agent project a health check

```bash
uvx agent-handbook doctor .
```

Zero-install via `uvx`. `doctor` statically scans your code and scores it 0–10 against the five
pillars that decide whether an Agent survives production: **task boundaries, context management,
state persistence, failure recovery, and permission controls**.

```text
🩺 Harness health check · my-agent
   Scanned 12 Python files

Pillar          Score  Status      Evidence
--------------------------------------------------------------------
task boundary   ●●     ✅ solid    main.py:76
context mgmt    ●●     ✅ solid    main.py:52
state persist   ●○     ⚠️  weak    (missing checkpoint)
failure recov   ●●     ✅ solid    run.py:74
permission      ○○     ❌ missing  (no allowlist)
--------------------------------------------------------------------
Total 7/10 · Grade B · Fix the two weak pillars before going live
```

Most "Agent runs in demo but dies in production" failures are not the model — they're one of
those five missing pillars. `doctor` turns the methodology into a checklist you can screenshot.

| Command | What it does |
|---------|--------------|
| `handbook doctor .` | 0–10 five-pillar health check + fixes |
| `handbook doctor . --md` | Markdown report you can paste into an issue / PR |
| `handbook search "context rot"` | full-text search across all 31 chapters |
| `handbook new my-agent` | scaffold an Agent that ships with all five pillars |
| `handbook stars` / `list` / `open 25` | framework star table / chapter index / open a chapter |

Zero dependencies, pure standard library, works offline (chapter data ships with the package).

### Put it in CI: drop below a score, fail the PR

```yaml
- uses: Xwh630/ai-agent-handbook@main
  with:
    min-score: 6
```

It posts the `--md` report as a PR comment and a Job Summary, so reviewers can see exactly which
pillar a change touched.

> 💡 PyPI publishing in progress. Until then: `pip install "git+https://github.com/Xwh630/ai-agent-handbook.git"`.

---

## 📖 What this handbook covers

31 chapters across frameworks **and** the production engineering that frameworks don't teach:

- **Frameworks & platforms** — LangGraph, CrewAI, AutoGen/MAF, LlamaIndex, Dify, OpenAI Agents SDK,
  Claude Agent SDK, Mastra (TypeScript), Ollama, plus a framework-selection decision tree (Ch. 18).
- **Coding Agents** — Codex CLI, DeepSeek Harness, Continue, Aider, Trae IDE, and a reusable Agent
  toolkit (Ch. 19).
- **The production pillars (2026's dividing line)** — Harness Engineering (Ch. 25), Agent Skills /
  SKILL.md (Ch. 26), Context Engineering (Ch. 27), Token cost optimization (Ch. 15), observability
  (Ch. 16).
- **What's hot right now** — 2026 trending projects (Ch. 28), Agent economy & monetization (Ch. 29),
  Agent evals (Ch. 30), plus the weekly [Agent Radar](../radar/README.md) news digest.

## 🌐 Language

| Language | Link |
|----------|------|
| 🇨🇳 简体中文 (full 31 chapters) | [中文 README](../README.md) |
| 🇺🇸 English (in progress) | This page · [translation status](TRANSLATION_STATUS.md) |

---

## 🎯 Framework overview (stars snapshotted 2026-11-27)

| Framework | Stars | Language | Best for |
|-----------|------:|----------|----------|
| [LangGraph](https://github.com/langchain-ai/langgraph) | 45.5K | Python/TS | Complex workflows, production systems |
| [CrewAI](https://github.com/crewAIInc/crewAI) | 61.3K | Python | Rapid prototyping, role-based teams |
| [AutoGen / MAF](https://github.com/microsoft/autogen) | 62.0K | Python/.NET | Multi-agent research, iterative solving |
| [Dify](https://github.com/langgenius/dify) | 162.0K | Python/TS | Low-code product validation |
| [LlamaIndex](https://github.com/run-llama/llama_index) | 53.0K | Python | RAG, knowledge bases |
| [OpenAI Agents SDK](https://github.com/openai/openai-agents-python) | 30.9K | Python | Lightweight, OpenAI ecosystem |
| [Mastra](https://github.com/mastra-ai/mastra) | 29.9K | TypeScript | TS-first agents |
| [Ollama](https://github.com/ollama/ollama) | 188.3K | Go | Private, offline inference |
| [MCP](https://github.com/modelcontextprotocol/specification) | 9.8K | Protocol | Standardized tool connectivity |

---

## 🚀 Quick start

```bash
git clone https://github.com/Xwh630/ai-agent-handbook.git
cd ai-agent-handbook
pip install -r requirements.txt
cp .env.example .env          # add any one of DeepSeek / Zhipu / OpenAI key

cd examples/01-react-agent && python main.py
```

No Python? `docker compose up -d && docker compose run dev bash`.

## 🗺️ Reading paths

- 🌱 **New to agents** → Ch. 0 → Ch. 1 → Ch. 2 → Ch. 7 (Dify)
- 💻 **You can code** → Ch. 2 → pick a framework → Ch. 25
- 🏗️ **Going to production** → Ch. 25 → Ch. 27 → Ch. 26 → Ch. 15

---

## 🤝 Contributing

We welcome PRs in both Chinese and English. The English translation has room to grow — if you can
translate a chapter, see [TRANSLATION_STATUS.md](TRANSLATION_STATUS.md) and pick an untranslated one.

1. Fork the repo
2. Create a branch (`git checkout -b feature/amazing`)
3. Commit, push, and open a PR

## 📄 License

MIT — see [LICENSE](../LICENSE).

---

<div align="center">

**⭐ If this handbook saves you from one production incident, a star helps the next developer find it.**

[Report Bug](https://github.com/Xwh630/ai-agent-handbook/issues) · [Request Feature](https://github.com/Xwh630/ai-agent-handbook/discussions) · [Online Docs](https://xwh630.github.io/ai-agent-handbook/)

</div>

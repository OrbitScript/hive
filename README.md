# 🐝 HIVE — Multi-Agent AI Orchestration in Your Terminal

> *Give one task to the Queen. Watch her spawn Workers. Watch them think, argue, and collaborate in real-time.*

HIVE is a terminal-based multi-agent AI framework where a **Queen agent** breaks your task into subtasks, spawns specialist **Worker agents** in parallel, and synthesizes their outputs into a final answer — all visible in a live terminal dashboard.

---

## ✨ What It Looks Like

```
╔══════════════════════════════════════════════════════════════╗
║  🐝  HIVE  ·  WORKING  ·  12.4s                              ║
╠══════════════════════════════════════════════════════════════╣
║  📋  Task: write a business plan for a coffee shop           ║
╚══════════════════════════════════════════════════════════════╝

👑  QUEEN   Assigned 4 workers. Watching outputs converge…
  ─────────────────────────────────────────────────────────────

  ┌──────────────────────────┐  ┌──────────────────────────┐
  │ 📊 The Analyst     ●     │  │ 🔨 The Builder     ✓     │
  │ working…  8.2s           │  │ done  6.1s               │
  │ Market size: $45B US...  │  │ Step 1: Register LLC...  │
  │ Demographics: 25-44 yr   │  │ Step 2: Find location... │
  │ Competition: Starbucks   │  │ Step 3: Equipment list.. │
  └──────────────────────────┘  └──────────────────────────┘

  ┌──────────────────────────┐  ┌──────────────────────────┐
  │ 🔍 The Critic      ●     │  │ ✨ The Visionary    ✓     │
  │ working…  9.1s           │  │ done  5.3s               │
  │ Fatal flaw: location...  │  │ Subscription model...    │
  │ 60% coffee shops fail... │  │ Community hub angle...   │
  │ Margins under pressure.. │  │ Remote work market...    │
  └──────────────────────────┘  └──────────────────────────┘

  📡  Activity Log
  ─────────────────────────────────────────────────────────────
  12:04:01  Queen assigned 4 workers
  12:04:02  The Builder spawned
  12:04:03  The Analyst spawned
  12:04:08  The Builder done ✓
  12:04:09  The Visionary done ✓
```

---

## 🚀 Quick Start

```bash
# 1. Clone
git clone https://github.com/OrbitScript/hive
cd hive

# 2. No pip install needed — pure Python stdlib
# (Only needs Python 3.7+)

# 3. Setup your API key
python hive.py --setup

# 4. Run!
python hive.py "write a business plan for a coffee shop"
```

---

## 🤖 Works With Any AI API

```bash
python hive.py --setup
# Choose:
# 1. Anthropic (Claude)
# 2. OpenAI (GPT)
# 3. Any OpenAI-compatible API (Ollama, Groq, Together, LM Studio...)
```

Or use environment variables:
```bash
export ANTHROPIC_API_KEY=sk-ant-...   # uses Claude by default
export OPENAI_API_KEY=sk-...          # uses GPT by default
python hive.py "your task"
```

---

## 💬 Example Tasks

```bash
python hive.py "write a business plan for a coffee shop"
python hive.py "pros and cons of Python vs JavaScript for web dev"
python hive.py "how to scale a web app to 1 million users"
python hive.py "plan a 2-week trip to Japan"
python hive.py "critique and improve this startup idea: [your idea]"
python hive.py "explain quantum computing to a 10-year-old"
python hive.py --file main.py "review this code for bugs and improvements"
```

Or launch **interactive mode**:
```bash
python hive.py
```

---

## 🐝 The Agents

| Agent | Role | Specialty |
|---|---|---|
| 👑 **Queen** | Orchestrator | Decomposes tasks, assigns workers, synthesizes |
| 📊 **The Analyst** | Data & Logic | Research, structured thinking, evidence |
| 🔨 **The Builder** | Implementation | Code, practical steps, how-to |
| 🔍 **The Critic** | Risk & Flaws | Counterarguments, edge cases, risks |
| ✨ **The Visionary** | Strategy | Big picture, creativity, opportunities |
| 📚 **The Researcher** | Knowledge | Context, history, comparisons |
| 😈 **Devil's Advocate** | Contrarian | Challenges assumptions, blind spots |

The Queen selects the right agents for each task and runs them **in parallel**.

---

## ⚙️ Architecture

```
You → Queen (plans & assigns)
         ↓
   ┌─────┴─────┐
Worker1   Worker2   Worker3   (run in parallel)
   └─────┬─────┘
         ↓
     Queen (synthesizes)
         ↓
    Final Answer
```

- **Zero dependencies** — pure Python stdlib + your AI API of choice
- **Parallel execution** — all workers run simultaneously via threads
- **Live dashboard** — real-time terminal UI refreshes at 6fps
- **Provider-agnostic** — works with any OpenAI-compatible API

---

## 📄 License

MIT — free to use, fork, and build on.

---

*One file. Zero dependencies. Many minds.*
*The Queen always has the final word.*

#!/usr/bin/env python3
"""
🐝 HIVE — Multi-Agent AI Orchestration in Your Terminal

Give a task to the Queen. Watch her spawn Workers.
Watch them think, argue, and collaborate in real-time.
Works with Anthropic, OpenAI, or any OpenAI-compatible API.

Usage:
    python hive.py "write a business plan for a coffee shop"
    python hive.py "debug my Python code" --file app.py
    python hive.py "analyze pros and cons of microservices"
    python hive.py  ← interactive mode
"""

import os, sys, json, time, shutil, threading, argparse, textwrap
import urllib.request, urllib.error
from datetime import datetime
from pathlib import Path
from collections import defaultdict
from typing import Optional

# ─── ANSI ──────────────────────────────────────────────
class C:
    RST="\033[0m"; BOLD="\033[1m"; DIM="\033[2m"; ITALIC="\033[3m"
    RED="\033[31m"; GRN="\033[32m"; YLW="\033[33m"; BLU="\033[34m"
    MGT="\033[35m"; CYN="\033[36m"; GRY="\033[90m"
    BRED="\033[91m"; BGRN="\033[92m"; BYLW="\033[93m"; BBLU="\033[94m"
    BMGT="\033[95m"; BCYN="\033[96m"; BWHT="\033[97m"
    BG_BLK="\033[40m"; BG_RED="\033[41m"; BG_GRN="\033[42m"
    BG_YLW="\033[43m"; BG_BLU="\033[44m"; BG_MGT="\033[45m"

def col(t, *c): return "".join(c) + str(t) + C.RST
def tw(): return shutil.get_terminal_size((100,24)).columns
def th(): return shutil.get_terminal_size((100,24)).lines
def hr(ch="─", c=C.GRY, w=None): print(col(ch*(w or tw()), c))

# ─── Worker Personalities ──────────────────────────────
WORKERS = {
    "analyst": {
        "name": "The Analyst",
        "icon": "📊",
        "color": C.BCYN,
        "bg": C.BG_BLU,
        "specialty": "Data, logic, structured thinking, research",
        "persona": "You are The Analyst — precise, data-driven, structured. You break problems into components, cite evidence, and present findings in ordered lists. You distrust vague claims. You love specifics.",
        "style": "analytical",
    },
    "builder": {
        "name": "The Builder",
        "icon": "🔨",
        "color": C.BGRN,
        "bg": C.BG_GRN,
        "specialty": "Implementation, code, practical solutions, how-to",
        "persona": "You are The Builder — pragmatic, hands-on, solution-focused. You think in code, workflows, and concrete steps. You hate over-engineering. You ask: can we ship this?",
        "style": "practical",
    },
    "critic": {
        "name": "The Critic",
        "icon": "🔍",
        "color": C.BRED,
        "bg": C.BG_RED,
        "specialty": "Risk analysis, flaws, counterarguments, edge cases",
        "persona": "You are The Critic — skeptical, thorough, adversarial. Your job is to find what's wrong. You poke holes, identify risks, and play devil's advocate. You are never satisfied. Be constructive but unrelenting.",
        "style": "critical",
    },
    "visionary": {
        "name": "The Visionary",
        "icon": "✨",
        "color": C.BMGT,
        "bg": C.BG_MGT,
        "specialty": "Big picture, creativity, innovation, strategy",
        "persona": "You are The Visionary — creative, strategic, big-picture. You connect dots others miss, spot opportunities, and think 10 steps ahead. You love bold ideas. You push boundaries.",
        "style": "creative",
    },
    "researcher": {
        "name": "The Researcher",
        "icon": "📚",
        "color": C.BYLW,
        "bg": C.BG_YLW,
        "specialty": "Background knowledge, context, history, comparisons",
        "persona": "You are The Researcher — encyclopedic, thorough, contextual. You provide background, compare approaches, and surface relevant knowledge. You always ask: what do we know about this already?",
        "style": "informative",
    },
    "devil": {
        "name": "Devil's Advocate",
        "icon": "😈",
        "color": C.BYLW,
        "bg": C.BG_YLW,
        "specialty": "Provocative counterpoints, assumptions, blind spots",
        "persona": "You are the Devil's Advocate — contrarian, provocative, illuminating. You argue against consensus, challenge assumptions, and surface blind spots. You never agree just to be polite. Make people think.",
        "style": "contrarian",
    },
}

QUEEN_PERSONA = """You are the QUEEN — the master orchestrator of the HIVE.
You receive a task and must:
1. Decompose it into 3-5 focused subtasks, one per worker
2. Assign each subtask to the right specialist
3. After receiving all worker outputs, synthesize them into a final answer

Available workers and their specialties:
- analyst: Data, logic, structured thinking, research
- builder: Implementation, code, practical solutions, how-to
- critic: Risk analysis, flaws, counterarguments, edge cases
- visionary: Big picture, creativity, innovation, strategy
- researcher: Background knowledge, context, history, comparisons
- devil: Provocative counterpoints, assumptions, blind spots

You respond ONLY in valid JSON. No preamble.
"""

# ─── API Client (OpenAI-compatible + Anthropic) ────────
def call_api(messages, system, cfg, max_tokens=2000):
    provider = cfg.get("provider","anthropic")
    if provider == "anthropic":
        return _call_anthropic(messages, system, cfg, max_tokens)
    else:
        return _call_openai(messages, system, cfg, max_tokens)

def _call_anthropic(messages, system, cfg, max_tokens):
    payload = json.dumps({
        "model": cfg.get("model","claude-haiku-4-5-20251001"),
        "max_tokens": max_tokens,
        "system": system,
        "messages": messages,
    }).encode()
    req = urllib.request.Request(
        "https://api.anthropic.com/v1/messages",
        data=payload, method="POST",
        headers={"x-api-key": cfg["api_key"],
                 "anthropic-version": "2023-06-01",
                 "content-type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=90) as r:
            return json.loads(r.read())["content"][0]["text"]
    except urllib.error.HTTPError as e:
        raise RuntimeError(f"Anthropic API {e.code}: {e.read().decode()[:200]}")

def _call_openai(messages, system, cfg, max_tokens):
    msgs = [{"role":"system","content":system}] + messages
    payload = json.dumps({
        "model": cfg.get("model","gpt-4o-mini"),
        "max_tokens": max_tokens,
        "messages": msgs,
    }).encode()
    base = cfg.get("base_url","https://api.openai.com/v1").rstrip("/")
    req = urllib.request.Request(
        f"{base}/chat/completions",
        data=payload, method="POST",
        headers={"Authorization": f"Bearer {cfg['api_key']}",
                 "Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=90) as r:
            data = json.loads(r.read())
            return data["choices"][0]["message"]["content"]
    except urllib.error.HTTPError as e:
        raise RuntimeError(f"OpenAI API {e.code}: {e.read().decode()[:200]}")

def parse_json(raw):
    import re
    clean = raw.strip()
    m = re.match(r'^```[a-z]*\n?', clean)
    if m: clean = clean[m.end():]
    if clean.endswith("```"): clean = clean[:-3].strip()
    try: return json.loads(clean)
    except Exception:
        m2 = re.search(r'\{.*\}', clean, re.DOTALL)
        if m2: return json.loads(m2.group())
        raise ValueError(f"No JSON: {clean[:200]}")

# ─── Live Terminal Dashboard ───────────────────────────
class HiveDashboard:
    def __init__(self):
        self._lock   = threading.Lock()
        self._agents  = {}   # id → {name, icon, color, status, lines, elapsed}
        self._log     = []   # [(ts, msg, color)]
        self._task    = ""
        self._phase   = "idle"
        self._queen_line = ""
        self._start   = time.time()
        self._running = False
        self._thread  = None

    def set_task(self, task): self._task = task
    def set_phase(self, phase): self._phase = phase
    def set_queen(self, msg):
        with self._lock: self._queen_line = msg

    def register_agent(self, aid, worker_key):
        w = WORKERS[worker_key]
        with self._lock:
            self._agents[aid] = {
                "key": worker_key, "name": w["name"],
                "icon": w["icon"], "color": w["color"],
                "status": "waiting", "lines": [], "elapsed": 0.0,
                "start": time.time(),
            }

    def update_agent(self, aid, status=None, line=None):
        with self._lock:
            if aid not in self._agents: return
            a = self._agents[aid]
            if status: a["status"] = status
            if line:
                words = line.split()
                chunk = " ".join(words[:12])
                if len(words) > 12: chunk += "…"
                a["lines"] = (a["lines"] + [chunk])[-3:]
            a["elapsed"] = time.time() - a["start"]

    def log(self, msg, color=C.GRY):
        with self._lock:
            ts = datetime.now().strftime("%H:%M:%S")
            self._log.append((ts, msg, color))
            if len(self._log) > 30: self._log = self._log[-30:]

    def start(self):
        self._running = True
        self._thread  = threading.Thread(target=self._loop, daemon=True)
        self._thread.start()

    def stop(self):
        self._running = False
        if self._thread: self._thread.join(timeout=1)
        self._clear_screen()

    def _loop(self):
        while self._running:
            self._render()
            time.sleep(0.15)

    def _clear_screen(self):
        sys.stdout.write("\033[2J\033[H")
        sys.stdout.flush()

    def _move(self, row, col=1):
        sys.stdout.write(f"\033[{row};{col}H")

    def _render(self):
        with self._lock:
            agents   = dict(self._agents)
            log      = list(self._log)
            task     = self._task
            phase    = self._phase
            queen    = self._queen_line
            elapsed  = time.time() - self._start

        W = tw()
        lines = []

        def pad(s, n):
            vis = len(s) - (s.count("\033[") * 0 + s.count(C.RST)*0)
            import re; plain = re.sub(r'\033\[[0-9;]*m','',s)
            return s + " " * max(0, n - len(plain))

        def box_line(content, w, bc=C.GRY):
            return col("│", bc) + pad(content, w-2) + col("│", bc)

        # ── Header ──────────────────────────────────────
        lines.append(col("╔" + "═"*(W-2) + "╗", C.BMGT))
        title = f"  🐝  HIVE  ·  {phase.upper()}  ·  {elapsed:.1f}s"
        lines.append(col("║", C.BMGT) + col(pad(title, W-2), C.BOLD+C.BMGT) + col("║", C.BMGT))
        lines.append(col("╠" + "═"*(W-2) + "╣", C.BMGT))

        # Task line
        t_display = task[:W-20] + "…" if len(task) > W-20 else task
        task_line  = f"  📋  Task: {t_display}"
        lines.append(col("║", C.BMGT) + pad(col(task_line, C.BWHT), W-2) + col("║", C.BMGT))
        lines.append(col("╚" + "═"*(W-2) + "╝", C.BMGT))
        lines.append("")

        # ── Queen strip ─────────────────────────────────
        q_icon = "👑"
        q_line = f"  {q_icon}  QUEEN  "
        if queen:
            q_line += col(queen[:W-25], C.ITALIC+C.BYLW)
        lines.append(col(q_line, C.BYLW))
        lines.append(col("  " + "─"*(W-4), C.GRY))
        lines.append("")

        # ── Agent grid ──────────────────────────────────
        n = len(agents)
        if n == 0:
            lines.append(col("  Waiting for workers to spawn…", C.GRY))
        else:
            # Arrange agents in rows of 2
            cols   = 2
            awidth = (W - 4) // cols - 2
            alist  = list(agents.items())

            for row_start in range(0, len(alist), cols):
                row_agents = alist[row_start:row_start+cols]

                # Top border row
                top_row = "  "
                for i,(aid,a) in enumerate(row_agents):
                    bc = a["color"]
                    top_row += col("┌" + "─"*awidth + "┐", bc)
                    if i < len(row_agents)-1: top_row += "  "
                lines.append(top_row)

                # Title row
                title_row = "  "
                for i,(aid,a) in enumerate(row_agents):
                    bc  = a["color"]
                    sc  = {"waiting": C.GRY, "thinking": C.BYLW,
                           "done": C.BGRN, "error": C.BRED}.get(a["status"], C.GRY)
                    si  = {"waiting":"○","thinking":"●","done":"✓","error":"✗"}.get(a["status"],"?")
                    hdr = f" {a['icon']} {a['name']} {col(si, sc)}"
                    title_row += col("│", bc) + pad(col(hdr, C.BOLD+bc), awidth) + col("│", bc)
                    if i < len(row_agents)-1: title_row += "  "
                lines.append(title_row)

                # Status row
                status_row = "  "
                for i,(aid,a) in enumerate(row_agents):
                    bc = a["color"]
                    et = f"{a['elapsed']:.1f}s"
                    sc = {"waiting":"idle","thinking":"working…","done":"done","error":"failed"}.get(a["status"],"")
                    sr = f" {col(sc, C.DIM+bc)}  {col(et, C.GRY)}"
                    status_row += col("│", bc) + pad(sr, awidth) + col("│", bc)
                    if i < len(row_agents)-1: status_row += "  "
                lines.append(status_row)

                # Content lines (last 3 thoughts)
                for li in range(3):
                    content_row = "  "
                    for i,(aid,a) in enumerate(row_agents):
                        bc = a["color"]
                        txt = a["lines"][li] if li < len(a["lines"]) else ""
                        ct  = f" {col(txt[:awidth-3], C.DIM+bc)}" if txt else ""
                        content_row += col("│", bc) + pad(ct, awidth) + col("│", bc)
                        if i < len(row_agents)-1: content_row += "  "
                    lines.append(content_row)

                # Bottom border
                bot_row = "  "
                for i,(aid,a) in enumerate(row_agents):
                    bc = a["color"]
                    bot_row += col("└" + "─"*awidth + "┘", bc)
                    if i < len(row_agents)-1: bot_row += "  "
                lines.append(bot_row)
                lines.append("")

        # ── Activity log ────────────────────────────────
        lines.append(col("  " + "─"*(W-4), C.GRY))
        lines.append(col("  📡  Activity Log", C.BOLD+C.GRY))
        log_show = log[-6:]
        for ts, msg, lc in log_show:
            entry = f"  {col(ts, C.GRY)}  {col(msg[:W-20], lc)}"
            lines.append(entry)
        lines.append(col("  " + "─"*(W-4), C.GRY))

        # ── Render ──────────────────────────────────────
        sys.stdout.write("\033[2J\033[H")
        sys.stdout.write("\n".join(lines[:th()-2]) + "\n")
        sys.stdout.flush()

# ─── HIVE Orchestrator ─────────────────────────────────
class Hive:
    def __init__(self, cfg: dict):
        self.cfg  = cfg
        self.dash = HiveDashboard()

    def _queen_plan(self, task: str) -> dict:
        """Queen decomposes task into worker assignments."""
        prompt = f"""Task: {task}

Decompose this into 3-5 focused subtasks for different specialists.
Choose from: analyst, builder, critic, visionary, researcher, devil

Respond ONLY with JSON:
{{
  "assignments": [
    {{"worker": "analyst", "subtask": "specific subtask description"}},
    {{"worker": "builder", "subtask": "specific subtask description"}},
    ...
  ],
  "strategy": "1-2 sentences on how you'll synthesize their outputs"
}}"""
        raw = call_api([{"role":"user","content":prompt}], QUEEN_PERSONA, self.cfg, 1000)
        return parse_json(raw)

    def _worker_execute(self, worker_key: str, subtask: str,
                        task: str, aid: str) -> str:
        """A worker executes its subtask."""
        w = WORKERS[worker_key]
        self.dash.update_agent(aid, status="thinking", line="Reading task…")
        prompt = f"""Main task: {task}
Your specific assignment: {subtask}

Be focused, specific, and insightful. Keep your response under 300 words.
Format clearly with bullet points or short paragraphs. Be direct — no fluff."""
        raw = call_api([{"role":"user","content":prompt}], w["persona"], self.cfg, 800)
        self.dash.update_agent(aid, status="done", line="Finished ✓")
        return raw

    def _queen_synthesize(self, task: str, results: list) -> str:
        """Queen synthesizes all worker outputs."""
        parts = []
        for r in results:
            w = WORKERS[r["worker"]]
            parts.append(f"=== {w['name']} ({w['icon']}) ===\n{r['output']}")
        combined = "\n\n".join(parts)

        prompt = f"""Original task: {task}

Worker outputs:
{combined}

Synthesize these perspectives into a comprehensive, well-organized final answer.
- Acknowledge tensions and disagreements between workers
- Highlight the most important insights
- Give actionable conclusions
- Be direct and useful"""
        return call_api([{"role":"user","content":prompt}], QUEEN_PERSONA, self.cfg, 2000)

    def run(self, task: str) -> str:
        self.dash.set_task(task)
        self.dash.set_phase("spawning")
        self.dash.start()
        self.dash.log(f"Queen received task", C.BYLW)

        try:
            # ── Phase 1: Queen plans ──────────────────
            self.dash.set_queen("Analyzing task and planning worker assignments…")
            self.dash.log("Queen is planning…", C.BYLW)
            try:
                plan = self._queen_plan(task)
            except Exception as e:
                self.dash.log(f"Planning error: {e}", C.BRED)
                self.dash.stop()
                return f"Error during planning: {e}"

            assignments = plan.get("assignments", [])
            strategy    = plan.get("strategy", "")
            self.dash.set_queen(f"Strategy: {strategy[:80]}")
            self.dash.log(f"Plan: {len(assignments)} workers assigned", C.BGRN)

            # Register agents
            for i, a in enumerate(assignments):
                aid = f"worker_{i}"
                self.dash.register_agent(aid, a["worker"])
                self.dash.log(f"Spawned {WORKERS[a['worker']]['name']}", WORKERS[a["worker"]]["color"])

            self.dash.set_phase("working")

            # ── Phase 2: Workers execute in parallel ──
            results  = [None] * len(assignments)
            errors   = []
            threads  = []
            result_lock = threading.Lock()

            def run_worker(idx, assignment):
                aid        = f"worker_{idx}"
                worker_key = assignment["worker"]
                subtask    = assignment["subtask"]
                w          = WORKERS[worker_key]
                self.dash.log(f"{w['name']} starting: {subtask[:50]}…", w["color"])
                self.dash.update_agent(aid, status="thinking", line=subtask[:40])
                try:
                    output = self._worker_execute(worker_key, subtask, task, aid)
                    # Stream output lines to dashboard
                    for line in output.split("\n"):
                        if line.strip():
                            self.dash.update_agent(aid, line=line.strip())
                            time.sleep(0.05)
                    with result_lock:
                        results[idx] = {"worker": worker_key, "subtask": subtask, "output": output}
                    self.dash.log(f"{w['name']} done ✓", C.BGRN)
                except Exception as e:
                    self.dash.update_agent(aid, status="error")
                    self.dash.log(f"{w['name']} error: {str(e)[:60]}", C.BRED)
                    with result_lock:
                        results[idx] = {"worker": worker_key, "subtask": subtask,
                                        "output": f"[Error: {e}]"}

            for i, a in enumerate(assignments):
                t = threading.Thread(target=run_worker, args=(i, a), daemon=True)
                threads.append(t)
                t.start()
                time.sleep(0.1)  # Stagger starts for visual effect

            for t in threads: t.join()

            # ── Phase 3: Queen synthesizes ────────────
            self.dash.set_phase("synthesizing")
            self.dash.set_queen("Reading all worker outputs and synthesizing…")
            self.dash.log("Queen is synthesizing…", C.BYLW)

            valid_results = [r for r in results if r is not None]
            try:
                final = self._queen_synthesize(task, valid_results)
            except Exception as e:
                self.dash.log(f"Synthesis error: {e}", C.BRED)
                final = "\n\n".join(f"## {WORKERS[r['worker']]['name']}\n{r['output']}"
                                    for r in valid_results)

            self.dash.set_phase("complete")
            self.dash.set_queen("Done. ✓")
            self.dash.log("Hive complete ✓", C.BGRN)
            time.sleep(0.5)

        finally:
            self.dash.stop()

        return final, valid_results

# ─── Render Final Output ───────────────────────────────
def render_final(task, final, results, elapsed):
    W = tw()
    print()
    hr("═", C.BMGT)
    print(col("  🐝  HIVE COMPLETE", C.BOLD+C.BMGT))
    print(col(f"  📋  Task: {task[:W-14]}", C.BWHT))
    print(col(f"  ⏱️   Total time: {elapsed:.1f}s  ·  {len(results)} agents", C.GRY))
    hr("═", C.BMGT)
    print()

    # Show worker contributions
    print(col("  🔬  Worker Contributions", C.BOLD+C.GRY))
    hr("─", C.GRY)
    for r in results:
        w = WORKERS[r["worker"]]
        print(col(f"  {w['icon']}  {w['name']}", C.BOLD+w["color"]))
        print(col(f"  Subtask: {r['subtask'][:W-14]}", C.GRY))
        # Show first 3 lines of each worker's output
        for line in r["output"].strip().split("\n")[:4]:
            if line.strip():
                import textwrap
                for wrapped in textwrap.wrap(line.strip(), W-8):
                    print("    " + col(wrapped, C.DIM+w["color"]))
        print()

    hr("─", C.GRY)
    print()

    # Queen's synthesis
    print(col("  👑  Queen's Synthesis", C.BOLD+C.BYLW))
    hr("═", C.BYLW)
    print()
    for line in final.strip().split("\n"):
        if line.strip():
            import textwrap
            for wrapped in textwrap.wrap(line.strip(), W-6):
                print("  " + col(wrapped, C.BWHT))
        else:
            print()
    print()
    hr("═", C.BYLW)
    print()

# ─── Config ────────────────────────────────────────────
CONFIG_PATH = Path.home() / ".hive" / "config.json"

def load_config():
    cfg = {}
    cfg["api_key"]  = os.environ.get("ANTHROPIC_API_KEY","") or os.environ.get("OPENAI_API_KEY","")
    cfg["provider"] = "anthropic" if os.environ.get("ANTHROPIC_API_KEY") else "openai"
    cfg["model"]    = ""
    cfg["base_url"] = ""
    if CONFIG_PATH.exists():
        try:
            saved = json.loads(CONFIG_PATH.read_text())
            for k in ("api_key","provider","model","base_url"):
                cfg[k] = cfg.get(k) or saved.get(k,"")
        except Exception: pass
    return cfg

def save_config(cfg):
    CONFIG_PATH.parent.mkdir(exist_ok=True)
    CONFIG_PATH.write_text(json.dumps(cfg, indent=2))

def setup_wizard():
    print(col("\n  🐝  HIVE Setup\n", C.BOLD+C.BMGT))
    print(col("  Choose your AI provider:", C.GRY))
    print("  1. Anthropic (Claude)   — console.anthropic.com")
    print("  2. OpenAI               — platform.openai.com")
    print("  3. Other (OpenAI-compatible, e.g. Ollama, Groq, Together)")
    print()
    choice = input(col("  Choice [1/2/3]: ", C.BCYN)).strip()

    cfg = load_config()
    if choice == "1":
        cfg["provider"] = "anthropic"
        cfg["api_key"]  = input(col("  Anthropic API key: ", C.BCYN)).strip()
        cfg["model"]    = input(col("  Model [claude-haiku-4-5-20251001]: ", C.BCYN)).strip() or "claude-haiku-4-5-20251001"
        cfg["base_url"] = ""
    elif choice == "2":
        cfg["provider"] = "openai"
        cfg["api_key"]  = input(col("  OpenAI API key: ", C.BCYN)).strip()
        cfg["model"]    = input(col("  Model [gpt-4o-mini]: ", C.BCYN)).strip() or "gpt-4o-mini"
        cfg["base_url"] = ""
    else:
        cfg["provider"] = "openai"
        cfg["base_url"] = input(col("  Base URL (e.g. http://localhost:11434/v1): ", C.BCYN)).strip()
        cfg["api_key"]  = input(col("  API key (or 'ollama' if local): ", C.BCYN)).strip()
        cfg["model"]    = input(col("  Model name: ", C.BCYN)).strip()

    save_config(cfg)
    print(col(f"\n  ✅  Saved to {CONFIG_PATH}\n", C.BGRN))
    return cfg

def ensure_config(cfg):
    if not cfg.get("api_key"):
        print(col("\n  🐝  No API key found. Running setup wizard…\n", C.BYLW))
        return setup_wizard()
    if not cfg.get("model"):
        cfg["model"] = "claude-haiku-4-5-20251001" if cfg["provider"]=="anthropic" else "gpt-4o-mini"
    return cfg

# ─── Interactive Mode ──────────────────────────────────
def render_splash():
    print()
    print(col("  ██╗  ██╗██╗██╗   ██╗███████╗", C.BMGT))
    print(col("  ██║  ██║██║██║   ██║██╔════╝", C.BMGT))
    print(col("  ███████║██║██║   ██║█████╗  ", C.BMGT))
    print(col("  ██╔══██║██║╚██╗ ██╔╝██╔══╝  ", C.BMGT))
    print(col("  ██║  ██║██║ ╚████╔╝ ███████╗", C.BMGT))
    print(col("  ╚═╝  ╚═╝╚═╝  ╚═══╝  ╚══════╝", C.BMGT))
    print()
    print(col("  Multi-Agent AI Orchestration", C.DIM+C.MGT))
    print(col("  Queen  ·  Workers  ·  Terminal", C.DIM+C.GRY))
    print()
    workers_line = "  Agents: " + "  ".join(
        col(f"{v['icon']} {v['name'].split()[1]}", v["color"]) for v in WORKERS.values()
    )
    print(workers_line[:tw()])
    print()

# ─── Main ──────────────────────────────────────────────
HELP = f"""
{col('🐝 HIVE', C.BOLD+C.BMGT)} — Multi-Agent AI Orchestration in Your Terminal

{col('USAGE', C.BOLD)}
  python hive.py "your task"         Run a task through the hive
  python hive.py                     Interactive mode
  python hive.py --setup             Configure API keys

{col('EXAMPLES', C.BOLD)}
  python hive.py "write a business plan for a coffee shop"
  python hive.py "pros and cons of Python vs JavaScript"
  python hive.py "how to scale a web application to 1M users"
  python hive.py "critique and improve this idea: [your idea]"
  python hive.py "plan a 2-week trip to Japan"

{col('PROVIDERS', C.BOLD)}
  Works with: Anthropic Claude, OpenAI GPT, Ollama (local), Groq,
              Together AI, or any OpenAI-compatible API.

{col('AGENTS', C.BOLD)}
""" + "\n".join(f"  {v['icon']}  {v['name'].ljust(20)} {v['specialty']}"
                 for v in WORKERS.values()) + "\n"

def main():
    p = argparse.ArgumentParser(add_help=False)
    p.add_argument("task",   nargs="?", default=None)
    p.add_argument("--file", default=None, help="Attach a file's content to the task")
    p.add_argument("--setup",action="store_true")
    p.add_argument("--help", action="store_true")
    args = p.parse_args()

    if args.help:
        render_splash(); print(HELP); return

    cfg = load_config()

    if args.setup:
        setup_wizard(); return

    cfg = ensure_config(cfg)

    # Attach file content if provided
    task = args.task or ""
    if args.file:
        try:
            content = Path(args.file).read_text(encoding="utf-8", errors="ignore")[:8000]
            task    = f"{task}\n\n=== FILE: {args.file} ===\n{content}" if task else content
        except Exception as e:
            print(col(f"  ⚠️   Could not read file: {e}", C.BYLW))

    hive = Hive(cfg)

    if task:
        render_splash()
        t0 = time.time()
        result = hive.run(task)
        if isinstance(result, tuple):
            final, results = result
        else:
            final, results = result, []
        render_final(task, final, results, time.time()-t0)
    else:
        # Interactive mode
        render_splash()
        print(col("  Interactive mode. Give the hive a task.", C.GRY))
        print(col("  Type 'exit' to quit.\n", C.GRY))
        while True:
            try:
                task = input(col("  🐝  Task: ", C.BMGT+C.BOLD)).strip()
            except (KeyboardInterrupt, EOFError):
                print(col("\n\n  The hive rests. 🐝\n", C.BMGT)); break
            if not task: continue
            if task.lower() in ("exit","quit","q"):
                print(col("\n  The hive rests. 🐝\n", C.BMGT)); break
            t0 = time.time()
            result = hive.run(task)
            if isinstance(result, tuple):
                final, results = result
            else:
                final, results = result, []
            render_final(task, final, results, time.time()-t0)
            print()

if __name__ == "__main__":
    main()

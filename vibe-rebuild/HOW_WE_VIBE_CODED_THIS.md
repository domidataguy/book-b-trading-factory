# How We Vibe-Coded GraphGuard-96 (Build Log & 2-Minute Demo Script)

> **Core Thesis:** Use AI aggressively at **build time** to write, test, and refactor deterministic engineering systems — then put AI inside a **read-only box at runtime** so no LLM hallucination can ever move a stop price, size a trade, or flip a broker lock off `paper_only`.

---

## 1. Build-Time Vibe Coding vs. Bounded Runtime AI Triage

Many "AI trading bots" fail because they ask an LLM at runtime to invent ticker picks, limit prices, or share quantities from raw headlines. **GraphGuard-96** draws a hard architectural line between **Build-Time Vibe Coding** and **Runtime AI Triage**:

| Dimension | Build-Time Vibe Coding | Bounded Runtime AI Triage |
| :--- | :--- | :--- |
| **Tools Used** | Cursor, Google Antigravity, Grok Build, OpenCode | `Tavily` (72h news / 5d earnings) + `Ollama Cloud` (`deepseek-v4.1-flash`) |
| **What AI Produces** | Pure Python (`pandas`, `NetworkX`, `matplotlib`), `pytest` guardrails, sanitized `n8n` JSON workflows, and `book_b_manifest.yaml` | Plain-English *Pullback Diagnosis*, *5-Day Catalyst Check*, risk badge (`🟢 / 🟡 / 🔴`), and optional YELLOW tail check |
| **Execution Authority** | **None directly** — every artifact is gated by `113` automated `pytest` checks (`112` offline + `1` live-VM probe check) and secret-hygiene diffs | **Strictly read-only** — zero write access to `qty`, `limit_px`, `stop_px`, `EconomicGraphGuard`, Gate-3 booleans, or `paper_only` lock |
| **Failure Mode Handling** | Failing tests block merge/push immediately | Timeout or missing API key gracefully degrades to deterministic fallback text without halting execution |

### Why "One Manifest, Three Gates"?
1. **One Manifest (`book_b_manifest.yaml` + `vibe-rebuild/1_ONE_SHOT_MANIFEST.md`):** Locks the language contract (plain English, HTML captions, zero raw enum leakage), broker safety (`paper-api.alpaca.markets` only), and Gate-1 benchmark figures before a single line of orchestration is wired.
2. **Gate 1 (Walk-Forward A/B Ablation):** Proves in 10-year `T-close -> T+1-open` simulation that adding point-in-time `NetworkX` supply-chain orthogonality (`Rule A` + `Rule B`) improves OOS CAGR (`+14.91%/yr` vs. `+11.85%/yr` 4-slot baseline) while keeping OOS MaxDD (`-16.45%`) controlled and eliminating hidden sector clustering.
3. **Gate 2 (Forward Alpaca Paper + HKT Human-in-the-Loop):** Runs the exact same Python core daily via `n8n`, delivers `1280×920` English visual cards during HKT lunchtime (`12:30–14:00 HKT`), and falls back to a deterministic `14:00 HKT` EV decider when the operator is away.
4. **Gate 3 (Real-Money Readiness Gate):** Enforces 6 hard statistical and operational booleans (`63` trading days, `20` closed trades, `6` orthogonal Slot 5–6 trades, PF `>= 1.20x`, mean slippage `<= 15 bps`, MaxDD `<= 8.0%`, `0` ops errors) before human review is ever unlocked.

---

## 2. Key Build-Time Pivots & Lessons Learned

* **Zero-Rewrite Adapter (`--cli-check`):** Instead of re-implementing supply-chain rules inside n8n JavaScript nodes, `gate1_ab_backtest.py` exposes `EconomicGraphGuard` directly via Python import and `--cli-check` JSON CLI. Backtest math and daily live paper math cannot drift.
* **Point-in-Time Anti-Time-Travel Edges:** Early graph prototypes linked power utilities (`VST`) to AI chips (`NVDA`) across the entire 10-year history — a subtle lookahead leak. Dating every edge (`valid_from` / `valid_to`) and locking a unit test (`test_point_in_time_anti_time_travel_pre_2023`) guarantees `VST` is independent in 2021 and capped post-May 2023.
* **Visual Card Hygiene Traps Caught by Tests:**
  * Matplotlib treats pairs of `$` signs as LaTeX math unless `text.parse_math = False` is set explicitly.
  * Tight stops cause Target/Limit/Stop price tags to collide on the chart axis; adding a 1D constrained spacing solver (`solve_label_positions`) with automated bounding-box assertions solved overlap permanently.
  * Telegram HTML captions silently reject unescaped `<`/`>` or ugly `SNAKE_CASE` enums; a dedicated `caption_issues()` linter now runs inside `pytest`.
* **Timezone-Clean 4-Workflow Split:** Separating US market schedules (`Workflow 1` & `Workflow 2` in `America/New_York`) from HKT lunchtime human decisions (`Workflow 3` in `Asia/Hong_Kong`) and the 4x/day health telemetry (`Workflow 4` in `Asia/Hong_Kong`) eliminated DST edge-case bugs across all `147` n8n nodes.
* **Clean-Clone Offline Reproducibility:** Removing hardcoded `/opt/book-b` assumptions (`BASE_DIR = Path(__file__).resolve().parent`) and adding synthetic fixtures when gitignored `engine/state/` CSVs are absent lets any peer verify all `113` tests (`112` offline + `1` live-VM probe check) in under a minute on a laptop with `.env.example` only.

---

## 3. Timed 2-Minute Video Walkthrough — Voiceover & Caption Cues

Designed for a steady 3-tab screen recording (~3–4 second pauses on each view so on-screen captions stay readable):

| Timestamp | Screen / Tab View | Voiceover Script | On-Screen Caption Cue |
| :--- | :--- | :--- | :--- |
| **0:00 – 0:15** | **Tab 1 — GitHub `README.md`** (top title + Gate-1 chart) | *"This is GraphGuard-96 — One Manifest, Three Gates: a vibe-coded deterministic equity swing desk. Notice `book-b` in the filenames is simply our isolated strategy sleeve ID inside a multi-book desk."* | **GraphGuard-96** · One Manifest, Three Gates · Deterministic 96-Stock Desk |
| **0:15 – 0:28** | **Tab 1 — `README.md` Quickstart** (scroll slowly) | *"Anyone — including our instructor and classmates — can clone this repo offline with `.env.example` only, pass all 113 pytest guardrails (112 offline + 1 live-VM probe check), run the synthetic 96-stock ablation, and render a 1280×920 English decision card in under 5 minutes."* | **5-Min Offline Quickstart** · 99 Pytest Guardrails · Zero Live Secrets |
| **0:28 – 0:42** | **Tab 1 — `vibe-rebuild/`** (open `1_ONE_SHOT_MANIFEST.md` & `2_STEP_BY_STEP_VIBE_PROMPTS.md`) | *"Inside `vibe-rebuild/`, we packaged a single one-shot manifest plus five modular prompts for Cursor, Google Antigravity, Grok Build, or OpenCode — covering EMA20 pullback math, point-in-time NetworkX Rules A and B, PNG cards, bounded AI triage, and sanitized n8n templates."* | **Peer-Rebuildable Pack** · 1 Manifest + 5 Modular Vibe Prompts |
| **0:42 – 1:02** | **Tab 2 — n8n `Book B Telegram Callback` Canvas** (fit to screen, pause ~3s) | *"Switching to our live paper orchestration in n8n: here is the Telegram Approval Gate canvas. When I tap Approve or Reject during HKT lunch, it fires an instant callback toast in parallel with colored badge updates, logs to Sheets, and routes whole-share limit orders strictly to Alpaca Paper."* | **n8n Callback Gate** · Parallel Instant-Toast + Colored Badge HTTP Nodes |
| **1:02 – 1:15** | **Tab 2 — n8n Workflows List** (`4/4` active schedules, pause ~3s) | *"Returning to the workflow list, all 4 of 4 schedules are active across US Eastern and Hong Kong timezones — separating post-close scans, Telegram callbacks plus T+1 slippage audits, the 12:30 to 14:00 HKT lunch and EV auto-fallback window, and the 4x/day sheet health telemetry."* | **4/4 Active Workflows (147 Nodes)** · ET Post-Close + HKT Lunch Gate |
| **1:15 – 1:27** | **Tab 3 — Google Sheet `account_state`** (pause 3s) | *"Finally, our hybrid paper ledger in Google Sheets. `account_state` tracks daily NLV, SGOV T-Bill cash sweep excluded from equity slots, QQQ regime, and Gate-3 readiness progress."* | **Ledger Tab 1: `account_state`** · NLV · SGOV Sweep · Gate-3 Progress |
| **1:27 – 1:39** | **Tab 3 — Google Sheet `grok_live_feed`** (Row 2 newest-first, pause 4s) | *"Clicking `grok_live_feed`, Row 2 always surfaces newest-first runtime telemetry — showing bounded Tavily and Ollama Cloud risk triage alongside deterministic audit entries."* | **Ledger Tab 2: `grok_live_feed`** · Row 2 Newest-First Runtime Telemetry |
| **1:39 – 1:49** | **Tab 3 — Google Sheet `daily_orders`** (pause 3s) | *"`daily_orders` records every staged signal, whole-share limit and stop price, human or 14:00 HKT auto-fallback actor, and realized T+1 fill slippage against our 15-basis-point budget."* | **Ledger Tab 3: `daily_orders`** · Immutable Prices · T+1 Slippage Audit |
| **1:49 – 2:00** | **Tab 3 — Google Sheet `vm_health_snapshot`** (`17/17 HEALTHY`, pause 3s) | *"And `vm_health_snapshot` confirms 17 of 17 operational health checks green. Build-time AI wrote the code; runtime deterministic math and 113 tests guard the risk. Thanks for watching!"* | **Ledger Tab 4: `vm_health_snapshot`** · 17/17 HEALTHY · Paper-Only Lock |

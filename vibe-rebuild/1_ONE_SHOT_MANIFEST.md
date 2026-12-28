# GraphGuard-96 — One-Shot Vibe Coding Manifest

> **How to use this manifest (Victor Lee & Classmates):** Paste this entire file into **Cursor**, **Google Antigravity**, **Grok Build**, or **OpenCode** as your initial build spec to recreate **GraphGuard-96** (internal sleeve ID `book-b`) from a blank folder. All broker calls stay strictly `paper_only` (`https://paper-api.alpaca.markets`), and all offline verification runs with `.env.example` placeholders only (zero real API keys, tokens, webhook URLs, IPs, or private CSV/state files).

---

## 1. Goal

Build **GraphGuard-96 — One Manifest, Three Gates**, a deterministic 96-stock US equity swing-trading desk that separates **deterministic runtime math** from **bounded read-only AI risk triage**:

* **Gate 1 (Walk-Forward Backtest & Supply-Chain Graph Guard):** Run a 10-year `T-close signal -> T+1-open execution` A/B ablation across 96 US equities comparing `V1_Baseline_4Slot`, `V1_1_Naive_6Slot_NoGraph`, and `V1_2_Graph_Orthogonal_6Slot` using a point-in-time `NetworkX` economic graph (`116` nodes, `213` dated edges).
  * **Rule A (Same-Chain Concentration Cap):** At most `2` concurrent holdings sharing any 1-hop `MACRO_DRIVER` / `ANCHOR_BELLWETHER` hub or direct 1-hop peer edge.
  * **Rule B (Orthogonal Slot 5–6 Unlock):** Slots `1–4` require Rule A only; Slots `5–6` additionally require shortest-path distance `> 2` hops to **every** open holding and projected gross exposure `<= 90%` (with `10%` cash reserve vs. `2%` in base slots).
  * **Zero-Rewrite Adapter:** The exact same `EconomicGraphGuard`, `BacktestConfig`, and `load_and_prepare_market_data` functions power both Gate-1 backtesting and Gate-2 daily post-close scanning (`--cli-check`).
* **Gate 2 (Forward Alpaca Paper Ops + HKT Human-in-the-Loop):** After US market close (`16:20 ET`, or `13:20 ET` on early closes), score the weekly `W-FRI` Top-12 relative-strength leaders, evaluate `EMA20` pullback triggers, fetch bounded read-only 72-hour news & 5-day earnings summaries (`Tavily` + `Ollama Cloud`), stage whole-share `DAY` `LIMIT` orders (`0.75%` equity risk cap, `15%` max single-position weight, `[2%, 8%]` stop clamp, `SGOV` cash sweep excluded from equity slot counts), send `1280×920` English Telegram cards during the `12:30–14:00 HKT` lunch window, and run a deterministic `14:00 HKT` Expected-Value (`EV`) auto-fallback for unanswered candidates.
* **Gate 3 (6-Gate Real-Money Promotion Scorecard):** Deterministically evaluate graduation eligibility from paper to human real-money review across 6 hard gates (`>= 63` paper trading days, `>= 20` closed equity trades, `>= 6` orthogonal Slot 5–6 trades, net positive return & profit factor `>= 1.20x`, mean fill slippage `<= 15.0 bps`, and max paper drawdown `<= 8.0%` with `0` operational errors).

### Hard Safety Invariants
1. **Paper-Only Broker Lock:** Every broker adapter must assert `paper-api.alpaca.markets` (`broker_mode = "paper_only"`). Never contact live brokerage endpoints.
2. **Zero AI Pricing/Sizing Authority:** LLMs (`Ollama Cloud`) may only emit read-only English risk summaries (`pullback_reason_en`, `catalyst_check_en`, `coach_action_en`) and optional tail-risk flags. They can never alter `qty`, `limit_px`, `stop_px`, or Gate-3 booleans.
3. **Anti-Time-Travel Graph Integrity:** Every edge in `economic_graph.json` carries `valid_from` / `valid_to`; queries on date `as_of_date` include only edges where `valid_from <= as_of_date <= valid_to`.
4. **Immutable Historical Data / Clean-Clone Safety:** Never commit `.env`, live credentials, webhook URLs, server IPs, or runtime `engine/state/` CSV/JSON snapshots.

---

## 2. Cards / Ledger

### A. 1280×920 English Telegram Visual Cards (`engine/render_telegram_cards.py`)
Render dark-slate (`#0F172A` canvas, `#1E293B` cards, `#334155` borders) `1280×920` PNG cards paired with Telegram `HTML` captions (`parse_mode="HTML"`, `appendAttribution=false`, enforced `<= 650` chars, well below Telegram's `1,024`-char photo caption limit):

1. **`morning_dashboard`** — Daily overview: Total Account NLV (USD/HKD), Cumulative Net P&L, Gate-3 Readiness %, `12:30 HKT` queued candidates, QQQ Regime (`QQQ >= 0.99 * SMA50`), Account Allocation (`SGOV` + Cash vs. Equity), Open Equity Holdings (or Top-6 Weekly Leaders Watchlist), and the **Live Paper vs. Gate-1 OOS Parity** panel.
2. **`status_dashboard`** — Live `/status` response card identical in layout to `morning_dashboard`, stamped with live `Asia/Hong_Kong` timestamp and real-time Gate-1 tracking Z-score.
3. **`lunch_decision`** — Per-candidate `12:30–14:00 HKT` approval card:
   * Risk tier pill (`● Green — Low Risk`, `◆ Yellow — Caution`, `▼ Red — High Risk`), whole-share `LIMIT` order size, `+9.0%` trim target, worst-case stop risk, `SGOV` funding note, and deterministic EV score.
   * 60-day `Close / EMA20 / SMA50` price chart with green target / red stop shading and a non-overlapping right-hand price-pill solver (`solve_label_positions`).
   * Before vs. After portfolio impact table (NLV, Open Stock Slots `x / 6`, `SGOV` + Cash Reserve %, Max Portfolio Risk %, Reward/EV, 5-Day Earnings & 1-Hop Check, Gate-3 Readiness %).
   * Bottom **AI Risk Coach** strip with `coach_action_en` badge (`● Recommend Approve` / `◆ Review Carefully` / `▼ Recommend Skip`) + plain-English `Pullback` and `Catalyst & Risk` bullets.

**Strict English Caption & Typography Contract:**
* `matplotlib.rcParams["text.parse_math"] = False` and `axes.unicode_minus = False` so `$` dollar signs never trigger LaTeX math mode.
* Zero CJK characters, zero unescaped `<`/`>`/`&`, zero raw `snake_case` field names, and zero `ALL_CAPS` enum codes in any rendered PNG label or Telegram caption.

**Live Paper vs. Gate-1 OOS Parity Benchmarks (`2022–2026`, `Graph V1.2`, `281` trades, `$50k` start, `15 bps` 1-way cost, `3.0%` sweep):**
* Annual Return Pace: `+14.91%/yr` (`+0.0552%/day` drift, `±0.938% * sqrt(N)` volatility band -> `On Pace |Z| <= 1.0`, `Watch 1.0 < |Z| <= 2.0`, `Drift Alert |Z| > 2.0`).
* Payoff Quality: `1.61x` Profit Factor / `48.75%` Win Rate.
* Downside Cap: `-16.45%` historical OOS MaxDD vs. `-8.0%` live Gate-2 hard cap.
* Activity & Cash Patience: `~1.13 trades/week`, `38.57%` average equity invested (`~61.43%` T-Bill cash patience).
* Execution Cost Budget: `<= 15.0 bps` mean realized `T+1` fill slippage.

### B. Google Sheets Operational Ledger (`Book B Signal Queue (Hybrid Paper)`)
Six structured tabs keep state transparent and auditable without exposing secrets:
1. **`account_state`** — Daily post-close equity NLV, settled cash, `SGOV` sweep position, open equity slots (ex-`SGOV`), QQQ regime flag, and Gate-3 readiness score.
2. **`candidate_pool`** — Weekly `W-FRI` Top-12 relative-strength leaders with `comp_score`, `rs20`, `rs60`, `EMA20` pullback status, and 1-hop graph context.
3. **`daily_orders`** — Staged orders (`signal_id`, `ticker`, `qty`, `limit_px`, `stop_px`, `risk_tier`, `slot_tier`, `comp_score`, `status`, `decision_actor`, `telegram_message_id`, `client_order_id`, `fill_px`, `slippage_bps`).
4. **`grok_live_feed`** — Newest-first runtime telemetry log (Row 2 = latest event) capturing scan outcomes, Telegram decisions, and auto-fallback runs.
5. **`grok_activity_log`** — Append-only structured audit trail (`SKIP_HOLIDAY_OR_ALREADY_RAN`, staged signals, human/auto decisions, T+1 fill/expiry audits, Gate-3 briefings).
6. **`vm_health_snapshot`** — Automated operational health scorecard (`17/17 HEALTHY` metrics covering cron/scheduler liveness, Python engine health, paper-only lock, and disk/state hygiene).

---

## 3. Tools

| Layer | Technology / File | Responsibility |
| :--- | :--- | :--- |
| **Core Math & Backtest** | Python 3.12, `pandas`, `numpy`, `engine/gate1_ab_backtest.py` | Indicators (`EMA20`, `SMA50`, `RS20`, `RS60`, `ATR14`), Top-12 weekly rotation, T-close -> T+1-open A/B simulator, `--synthetic-self-test`, `--cli-check` |
| **Economic Topology** | `networkx`, `engine/economic_graph.json` | 116-node (96 equities + 20 macro/anchor hubs), 213-edge point-in-time graph enforcing Rules A & B |
| **Daily Paper Scanner** | `requests`, `engine/gate2_daily_scan.py` | NYSE holiday/early-close calendar, incremental Alpaca SIP/IEX bar sync, `SGOV` exclusion, daily candidate staging |
| **14:00 HKT EV Fallback** | `engine/gate2_auto_decider.py` | Deterministic veto hierarchy (`RED`/earnings -> DD/ops -> risk budget -> GREEN/YELLOW EV thresholds -> daily cluster cap max 2) |
| **Gate-3 Evaluator** | `engine/gate3_readiness_service.py` | 6-gate real-money readiness booleans + optional read-only Ollama Cloud narrative with deterministic offline fallback |
| **Visual Card Renderer** | `matplotlib`, `Pillow`, `engine/render_telegram_cards.py` | Read-only `1280×920` dark-slate English PNG cards, pill collision solver, Gate-1 parity Z-score, HTML caption validator |
| **Evidence Exporter** | `engine/export_homework_snapshot.py` | Automated forward paper evidence snapshot (`JSON` + `Markdown`) with holiday-skip proof and parity summary |
| **Read-Only AI Triage** | `Tavily` API + `Ollama Cloud` (`deepseek-v4.1-flash`) | 72h news & 5-day earnings English summaries across 1-hop graph peers (zero order authority) |
| **Orchestration Runtime** | `n8n` (3 workflows, `105` total nodes in `workflows/`) | WF1 (`32` nodes, `America/New_York`) post-close scan; WF2 (`35` nodes, `America/New_York`) Telegram callback + instant toast + `/status` + T+1 audit; WF3 (`38` nodes, `Asia/Hong_Kong`) HKT lunch window, 14:00 auto-fallback & snapshot checkpoints |
| **Test Suite & Config** | `pytest`, `engine/test_*.py`, `.env.example`, `book_b_manifest.yaml` | 99 offline automated tests + machine-readable v1.4.0 contract + placeholder-only env template |

---

## 4. Done Checklist

A peer rebuild is **DONE** only when every box below passes on a clean offline laptop clone (`.env.example` only, no live keys or private CSVs):

- [ ] **Clean-Clone Unit Suite Passes:** `(cd engine && pytest -v)` exits `0` with all **99** tests passing across:
  - `test_gate1_graph.py` (96-equity load, Rule A shared-hub cap, pre-2023 vs. post-2023 anti-time-travel check, Rule B Slots 5–6 unlock & 7th-slot cap)
  - `test_gate2_auto_decider.py` (all veto layers, EV score formula, orthogonal `+0.15` bonus, daily cluster cap, price/qty immutability)
  - `test_gate3_readiness.py` (Day-2 baseline, 63-day/20-trade graduation, `-8%` circuit breaker, offline deterministic fallback)
  - `test_render_telegram_cards.py` (1280×920 PNG dimensions, `$` mathtext safety, pill non-overlap solver, zero CJK/enum leakage, exact Gate-1 parity Z-score)
- [ ] **Synthetic Backtest Smoke Test Passes:** `python engine/gate1_ab_backtest.py --graph engine/economic_graph.json --synthetic-self-test` completes cleanly and prints the 3-variant ablation table and `GATE 1 VERDICT`.
- [ ] **Offline PNG Card Render Passes:** `python engine/render_telegram_cards.py --mode lunch_decision --ticker MOD --qty 10 --ref-close 252.92 --stop-px 238.00 --risk-tier GREEN --comp-score 0.98125 --slot-tier BASE_1_4 --target-us-open-date 2026-12-29 --skip-broker --out-png /tmp/graphguard96_sample_card.png` exits `0`, produces a `1280×920` PNG, and outputs a valid HTML-escaped JSON caption with zero warnings.
- [ ] **Sanitized n8n Templates Validate:** All JSON files under `workflows/` parse cleanly and contain only placeholder IDs (`REPLACE_WITH_GOOGLE_SHEET_ID`, `YOUR_TELEGRAM_CHAT_ID`) with zero real credentials.
- [ ] **Zero-Secret Hygiene Verified:** `git status` and `git diff` contain zero real API keys, tokens, webhook URLs, IP addresses, or private CSV/state files (`engine/state/` and `.env` remain gitignored).

# GraphGuard-96 — 5-Step Modular Vibe Coding Prompts

> **How to use this prompt pack:** Run Prompts **1 -> 5** in order inside **Cursor**, **Google Antigravity**, **Grok Build**, or **OpenCode**. Each prompt builds one bounded module and finishes with an exact offline verification command before you move to the next step. Keep `.env.example` placeholder-only — never paste live API keys, tokens, webhook URLs, or IPs into prompts or commits.

---

## Prompt 1 — Pandas EMA20 Pullback Math & Weekly Top-12 Simulator

**Target files:** `engine/gate1_ab_backtest.py`, `requirements.txt`

```text
Build the deterministic quantitative indicator and walk-forward backtest engine in
`engine/gate1_ab_backtest.py` (Python 3.12, pandas, numpy) for a 96-stock US equity swing desk:

1. Market data & anti-lookahead indicators (`load_and_prepare_market_data`):
   - Load 96-stock OHLCV CSV and benchmark CSV (`QQQ`), setting `Volume < 1000` to NaN.
   - Compute daily panels:
     - `ema20 = close.ewm(span=20, adjust=False, min_periods=20).mean()`
     - `sma50 = close.rolling(50, min_periods=50).mean()`
     - `rs20` and `rs60`: 20-day and 60-day relative return vs. `QQQ` (`pct_change(n, fill_method=None)`).
     - `atr14`: 14-day rolling mean of True Range (`max(H-L, |H-prevC|, |L-prevC|)`).
     - `low3 = low.rolling(3, min_periods=1).min()`
   - Define the 6-condition EMA20 pullback trigger `pb_signal`:
     `(sma50 > sma50.shift(5)) & (ema20 > sma50 * 0.98) & (low3 <= ema20 * 1.02) & (low3 >= ema20 * 0.97) & (close > ema20) & (close > high.shift(1))`

2. Weekly Top-12 leader rotation & regime filter (`simulate_variant`):
   - Green regime iff `QQQ_close >= 0.99 * QQQ_sma50`.
   - Every `W-FRI` period-end trading day, compute composite rank:
     `comp_score = 0.55 * rs20.rank(pct=True) + 0.45 * rs60.rank(pct=True)`
     filtered to `Close >= 0.97 * SMA50`, and select the `nlargest(12)` leaders.

3. Strict `T-close signal -> T+1-open execution` accounting (`BacktestConfig`):
   - Initial capital `$50,000`, `15.0 bps` one-way execution cost, `3.0%` annual SGOV cash-sweep
     yield on idle cash above a `30%` NLV buffer.
   - Whole-share sizing capped by min of: `0.75%` equity risk per trade (`px - stop_px`),
     `15%` max single-position weight, and available cash above reserve (`2%` base slots 1-4,
     `10%` expanded slots 5-6).
   - Clamp stop distance to `[2%, 8%]` using `stop_ref = close - 2.2 * atr14`.
   - EOD exits/trims staged for next open: if untrimmed, exit on `close < stop` or `close < sma50`,
     or trim 50% at `+9%` gain and raise stop to breakeven; if trimmed, exit on `close < stop` or `close < ema20`.
   - Support 3 ablation modes (`V1_BASELINE_4SLOT`, `V1_1_NAIVE_6SLOT`, `V1_2_GRAPH_6SLOT`)
     and a `--synthetic-self-test` CLI flag that generates deterministic synthetic OHLCV across all
     96 graph tickers so anyone can run a full walk-forward smoke test offline with zero CSV files.
```

**Verify Prompt 1:**
```bash
python engine/gate1_ab_backtest.py --graph engine/economic_graph.json --synthetic-self-test
```

---

## Prompt 2 — NetworkX Rules A & B + Pytest Anti-Time-Travel Checks

**Target files:** `engine/economic_graph.json`, `engine/gate1_ab_backtest.py` (`EconomicGraphGuard` + `--cli-check`), `engine/test_gate1_graph.py`

```text
Add a point-in-time NetworkX economic topology guard (`EconomicGraphGuard`) and anti-time-travel
unit tests to prevent hidden supply-chain concentration and lookahead bias:

1. Point-in-time graph schema (`engine/economic_graph.json`):
   - Exactly `96` tradable US equity nodes (`node_type: "TRADABLE_EQUITY"`, `tradable: true`)
     plus non-tradable `MACRO_DRIVER` and `ANCHOR_BELLWETHER` hub nodes (`116` total nodes, `213` edges).
   - Every edge carries `valid_from` and `valid_to` (`YYYY-MM-DD`) so structural regime shifts
     (such as hyperscaler AI power/cooling linkages beginning post-May 2023) do not leak backward
     into pre-2023 backtest dates.

2. Deterministic guard rules (`EconomicGraphGuard.evaluate_candidate`):
   - `get_graph_asof(as_of_date)` caches undirected NetworkX graphs containing only edges active on `as_of_date`.
   - **Rule A1 (Shared Hub Cap):** Block (`RULE_A_SHARED_HUB_CAP`) if `>= 2` current holdings already
     connect to any 1-hop `MACRO_DRIVER` or `ANCHOR_BELLWETHER` hub adjacent to the candidate.
   - **Rule A2 (Direct Edge Cap):** Block (`RULE_A_DIRECT_EDGE_CAP`) if `>= 2` current holdings have
     a direct 1-hop commercial/peer edge to the candidate.
   - **Base Slots 1-4:** If `untrimmed_open_count < 4` and Rule A passes, allow with `slot_tier = "BASE_1_4"`.
   - **Rule B (Orthogonal Slots 5-6 Unlock):** If `4 <= untrimmed_open_count < 6`, require Rule A,
     `projected_gross_exposure <= 0.90` (`RULE_B_GROSS_EXPOSURE_CAP`), and shortest-path distance `> 2`
     hops to EVERY open holding (`RULE_B_INSUFFICIENT_ORTHOGONALITY`), returning `ORTHOGONAL_5_6`.
   - Block any 7th slot (`MAX_EXPANDED_SLOTS_FULL`) and any duplicate holding (`ALREADY_HELD`).
   - Expose `get_1hop_context(ticker, as_of_date)` and a `--cli-check` JSON CLI adapter so n8n and
     `gate2_daily_scan.py` call the exact same Python guard with zero rule drift.

3. Pytest anti-time-travel suite (`engine/test_gate1_graph.py`):
   - Assert exact 96 tradable equities loaded.
   - Assert Rule A blocks `VST` on `2025-06-15` when holding `["NVDA", "VRT"]` via `MACRO:HYPERSCALER_AI_CAPEX`.
   - Assert anti-time-travel allows `VST` on `2021-06-15` when holding `["NVDA", "ANET"]` (pre-2023).
   - Assert Rule B blocks correlated `TSM` and `CRWD` for Slot 5, unlocks `LLY` (Slot 5) and `GE` (Slot 6),
     and hard-blocks a 7th position `MA`.
```

**Verify Prompt 2:**
```bash
(cd engine && pytest -v test_gate1_graph.py)
python engine/gate1_ab_backtest.py --graph engine/economic_graph.json --cli-check \
  --as-of 2026-12-22 --candidate LLY --holdings NVDA,VRT,PANW,ZS \
  --untrimmed-count 4 --projected-exposure 0.72
```

---

## Prompt 3 — 1280×920 English PNG Card Renderer & Live-vs-Backtest Parity

**Target files:** `engine/render_telegram_cards.py`, `engine/test_render_telegram_cards.py`

```text
Build a read-only `1280x920` dark-slate English visual dashboard & Telegram decision-card renderer
in `engine/render_telegram_cards.py` (matplotlib Agg + Pillow) with comprehensive pytest coverage:

1. Safety & portability contract:
   - Resolve `BASE_DIR = Path(__file__).resolve().parent` (works identically in `/opt/book-b` and on
     clean laptop clones).
   - Strictly read-only: never places orders, never writes to `state/` or `data/`, refuses any
     broker URL without `paper-api.alpaca.markets`, and supports `--skip-broker` offline mode.
   - Set `matplotlib.rcParams["text.parse_math"] = False` and `axes.unicode_minus = False` so `$`
     prices never invoke LaTeX mathtext.

2. Three visual card modes (`--mode`):
   - `morning_dashboard`: NLV (USD + HKD), Cumulative Net P&L, Gate-3 Readiness %, Queued count,
     QQQ Regime, Account Allocation (SGOV + Cash vs. Equities), Holdings/Top-6 Leaders table, and
     a **Live Paper vs. Gate-1 OOS Parity** panel comparing live performance against:
     `+14.91%/yr` CAGR (`+0.0552%/day` drift, plain-English `±0.94% * sqrt(days)` normal band; use zero statistical-score jargon),
     `-16.45%` historical OOS MaxDD vs `-8.0%` live cap, `15.0 bps` slippage budget,
     `38.57%` avg invested (`~61.4%` T-Bill cash patience), and `1.61x` PF / `48.75%` win rate.
   - `status_dashboard`: Same layout with live `Asia/Hong_Kong` timestamp for Telegram `/status`.
   - `lunch_decision`: Per-candidate card with colored risk pill (`GREEN`/`YELLOW`/`RED`),
     order size, `+9.0%` trim target, worst-case stop risk, SGOV funding requirement, 60-day
     `Close / EMA20 / SMA50` chart with non-overlapping right-hand price pills (`solve_label_positions`),
     Before-vs-After impact table, and bottom **AI Risk Coach** strip (`coach_action_en`, `Pullback`,
     `Catalyst & Risk`).

3. Strict English caption validator & clean-clone tests (`test_render_telegram_cards.py`):
   - Emit single-line JSON to stdout with `png_path`, `width`, `height`, `mode`, `html_caption`,
     `caption_length`, `account_source`, and `parity`.
   - Enforce HTML-escaped captions `<= 650` chars with zero CJK characters, zero raw `snake_case`,
     and zero `ALL_CAPS` enum codes.
   - Provide inline synthetic `TOP12` and OHLCV fixtures whenever `engine/state/` is absent so
     all card tests pass 100% offline on a clean clone.
```

**Verify Prompt 3:**
```bash
(cd engine && pytest -v test_render_telegram_cards.py)
python engine/render_telegram_cards.py \
  --mode lunch_decision --ticker MOD --qty 10 --ref-close 252.92 --stop-px 238.00 \
  --risk-tier GREEN --comp-score 0.98125 --slot-tier BASE_1_4 \
  --target-us-open-date 2026-12-29 --skip-broker --out-png /tmp/graphguard96_sample_card.png
```

---

## Prompt 4 — Bounded Read-Only Tavily/Ollama Risk Note + 14:00 HKT EV Auto-Decider

**Target files:** `engine/gate2_auto_decider.py`, `engine/gate3_readiness_service.py`, `engine/vm_health_probe.py`, `engine/test_gate2_auto_decider.py`, `engine/test_gate3_readiness.py`, `engine/test_vm_health_probe.py`

```text
Implement the bounded AI risk-triage boundary, the deterministic `14:00 HKT` Expected-Value
auto-fallback decider, and the 6-gate Gate-3 real-money promotion service:

1. Bounded Read-Only AI Risk Coach contract:
   - `Tavily` searches 72-hour news and 5-day earnings across the candidate and its 1-hop
     `economic_graph.json` peers.
   - `Ollama Cloud` (`deepseek-v4.1-flash`, `temperature: 0.1`) returns strict JSON containing
     `risk_tier` (`GREEN` / `YELLOW` / `RED`), `earnings_within_5d`, `pullback_reason_en`,
     `catalyst_check_en`, `coach_action_en`, and optional `ollama_tail_verdict` (`OK` / `VETO`).
   - Hard boundary: AI outputs NEVER alter `qty`, `ref_close` (`limit_px`), `stop_px`, or
     `broker_mode = "paper_only"`.

2. Deterministic `14:00 HKT` Auto-Fallback Decider (`engine/gate2_auto_decider.py`):
   - Decide unanswered `PENDING_APPROVAL` BUY orders using strict veto precedence:
     (a) Veto `RED` tier or `earnings_within_5d == True` (`AUTO_REJECTED_2PM_RED_OR_EARNINGS`).
     (b) Veto if `abs(max_paper_dd_pct) >= 6.0` or `ops_error_count > 0` (`AUTO_REJECTED_2PM_DRAWDOWN_GUARD`).
     (c) Veto if `qty <= 0`, `ref_close <= 0`, `stop_pct <= 0` or `> 8.01%`, or per-trade risk
         `> 0.76%` of NLV (`AUTO_REJECTED_2PM_RISK_BUDGET_GUARD`).
     (d) Approve `GREEN` iff `comp_score >= 0.80` (`AUTO_APPROVED_2PM_GREEN_POSITIVE_EV`).
     (e) Approve `YELLOW` iff `comp_score >= 0.88`, `stop_pct <= 6.5%`, and `ollama_tail_verdict == "OK"`
         (`AUTO_APPROVED_2PM_YELLOW_HIGH_RR`); otherwise `AUTO_REJECTED_2PM_YELLOW_LOSS_GUARD`.
   - Compute deterministic EV score:
     `ev_score = 0.50 * comp_score + 0.35 * min(1.0, (0.09 / stop_pct) / 2.25) + (0.15 if slot_tier == "ORTHOGONAL_5_6" else 0.0)`
   - Rank approvals by `(-ev_score, -comp_score, ticker)` and enforce daily cluster cap
     (`max_approvals = 2`; excess candidates become `AUTO_REJECTED_2PM_DAILY_CLUSTER_CAP`).
   - Preserve exact incoming `qty`, `limit_px`, and `stop_px` verbatim.

3. 6-Gate Gate-3 Readiness Evaluator (`engine/gate3_readiness_service.py`):
   - Evaluate `G3_1` (`>= 63` trading days), `G3_2` (`>= 20` closed trades), `G3_3` (`>= 6` orthogonal
     Slot 5-6 trades), `G3_4` (net positive & PF `>= 1.20x`), `G3_5` (mean slippage `<= 15.0 bps` across
     `>= 20` fills), and `G3_6` (`max_dd <= 8.0%` & `0` ops errors).
   - Provide `render_deterministic_fallback_brief` when `OLLAMA_API_KEY` is unset so all tests run offline.

4. Read-Only Engine VM Health Probe (`engine/vm_health_probe.py`) + 14 tests (`engine/test_vm_health_probe.py`):
   - Never writes files and never contacts the broker. Default `--base-dir` is the module directory.
   - `classify`: CRITICAL if disk used `> 85%`, RAM available `< 200` MB, ops errors `> 0`,
     broker mode is not `paper_only`, the venv is missing, or data CSVs are missing.
     WARN if disk used `> 75%` or RAM available `< 350` MB. Otherwise HEALTHY.
   - `--json` prints the health report. Cover classification, missing data, non-paper mode,
     log error markers, and corrupt readiness JSON. `test_live_probe_json_is_healthy` is the
     live-VM check and is skipped on a clean clone without `state/` and `data/`.
```

**Verify Prompt 4:**
```bash
(cd engine && pytest -v test_gate2_auto_decider.py test_gate3_readiness.py test_vm_health_probe.py)
python engine/gate3_readiness_service.py --demo-day2
```

---

## Prompt 5 — Sanitized 4-Workflow n8n Orchestration JSON Templates

**Target files:** `workflows/01_book_b_post_close_scan_and_risk_cards.json`, `workflows/02_book_b_telegram_approval_and_drift_audit.json`, `workflows/03_book_b_hkt_lunchtime_and_homework_snapshot.json`, `workflows/04_book_b_4x_daily_sheet_health_telemetry.json`, `workflows/book_b_n8n_workflows_sanitized.json`, `.env.example`

```text
Create four sanitized, import-ready n8n workflow JSON templates (and a combined 4-workflow bundle)
with strict secret hygiene (zero real API keys, tokens, webhook URLs, sheet IDs, or server IPs):

1. Workflow 1 — Post-Close Scan & Tiered Risk Cards (`America/New_York`, 37 nodes):
   - Triggers at `16:20 ET` (regular close) and `13:20 ET` (Dec 24 early close).
   - Executes `gate2_daily_scan.py`, logs holiday/duplicate skips (`SKIP_HOLIDAY_OR_ALREADY_RAN`),
     syncs `account_state` & `candidate_pool` in Google Sheets, calls read-only `Tavily` earnings/news
     and `Ollama Cloud` classifier, appends staged candidates to `daily_orders`, logs to
     `grok_activity_log`, and runs the daily Gate-3 readiness audit branch.

2. Workflow 2 — Telegram Approval Gate & T+1 Drift Audit (`America/New_York`, 47 nodes):
   - `Telegram Callback Trigger` routes both inline button callbacks (`APPROVE` / `REJECT` / `DRY_RUN`)
     and `/status` commands.
   - Fires an immediate `Answer Callback Query` toast in parallel with colored badge card updates
     and `daily_orders` / `grok_activity_log` HTTP updates; approved orders submit whole-share `DAY`
     `LIMIT` orders strictly to `https://paper-api.alpaca.markets`.
   - `/status` invokes `render_telegram_cards.py --mode status_dashboard` and sends the `1280x920`
     PNG with an HTML caption (`appendAttribution: false`).
   - Scheduled `09:40 ET` and `16:05 ET` T+1 audits fetch Alpaca orders by `client_order_id`,
     compute `slippage_bps`, update `daily_orders` (`FILLED` / `EXPIRED`), sync `positions_meta.json`,
     and notify Telegram.

3. Workflow 3 — HKT Lunchtime Window, 14:00 Auto-Fallback & Homework Checkpoints (`Asia/Hong_Kong`, 51 nodes):
   - `12:30 HKT`: renders `lunch_decision` PNG cards for pending candidates and saves `telegram_message_id`.
   - `13:45 HKT`: sends a concise reminder for any still-pending candidates.
   - `14:00 HKT`: batch-reads Sheet state, runs optional `Ollama` YELLOW tail check, invokes
     `gate2_auto_decider.py`, submits any needed `SGOV` funding sell + approved paper `LIMIT` orders,
     and updates `daily_orders` & `grok_activity_log`.
   - Scheduled evidence checkpoints (`2027-01-07 08:30 HKT` draft, `2027-01-08 05:30 HKT` final)
     run `export_homework_snapshot.py`.

4. Workflow 4 — 4x/Day Sheet Health Telemetry (`Asia/Hong_Kong`, 12 nodes):
   - Schedules `25 5 * * 2-6`, `20 12 * * 1-5`, `5 14 * * 1-5`, `45 22 * * 1-5`, and `0 12 * * 0,6`, plus a manual trigger.
   - Checks the Engine VM probe, n8n local healthz, core workflows active, ngrok tunnel healthz,
     and the Alpaca Paper clock.
   - Overwrites `vm_health_snapshot!A1:E18` and appends a `VM_HEALTH` row to `vm_telegram_log`.
     Sends a Telegram alert only when the rollup is WARN or CRITICAL.

5. Callback feedback on Workflow 2 and the 14:00 HKT badges on Workflow 3:
   - A `noop` callback is answered with `Decision already recorded` and stops.
   - A real callback fans out in parallel to an `Answer Callback Query` toast
     (`⏳ Recording decision...`) and a `Swap Processing Button` that replaces Approve/Skip
     with one `⏳ Processing...` button whose `callback_data` is `noop`.
   - After the decision, stamp the card caption, then lock one badge with Bot API
     `style: "success"` or `style: "danger"`. If the styled edit is rejected, write the same
     badge without `style`.

6. Sanitization requirements:
   - Replace every Google Sheet ID with `REPLACE_WITH_GOOGLE_SHEET_ID` and every Telegram chat ID
     with `YOUR_TELEGRAM_CHAT_ID`.
   - Store credential references as n8n placeholder stubs only; never embed tokens, webhook URLs,
     or host IP addresses.
```

**Verify Prompt 5:**
```bash
python3 -c '
import json, glob
for p in sorted(glob.glob("workflows/*.json")):
    d = json.load(open(p))
    print(p, "OK", len(d) if isinstance(d, list) else len(d.get("nodes", [])))
'
(cd engine && pytest -v)
```

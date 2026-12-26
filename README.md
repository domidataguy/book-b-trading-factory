# Book B — 96-Stock Deterministic Trading Factory (Economic Graph V1.2)

A manifest-first quantitative swing-trading pipeline combining a **unit-tested Python + `NetworkX` economic topology engine** with **`n8n` workflow orchestration**, **read-only `Tavily` + `Ollama Cloud` risk triage (`🟢 / 🟡 / 🔴`)**, **daily `Ollama Cloud` Gate-3 real-money readiness briefings**, **Google Sheets state tracking**, and a **Telegram human-in-the-loop approval gate** live on **Alpaca Paper**.

![Gate 1 10-Year Walk-Forward A/B Backtest](assets/01_gate1_ab_backtest_chart.png)

## 1. Architectural Boundary: Deterministic Math vs. Bounded AI Runtime

* **Build-Time Vibe Coding, Deterministic Runtime Math (`engine/`):** Price indicators (`EMA20`, `SMA50`, `RS20`, `RS60`, `ATR14`), position sizing, `NetworkX` supply-chain graph rules (`Rule A` & `Rule B`), and Gate-3 real-money promotion booleans run strictly in deterministic Python validated by `pytest` (`53/53` unit tests passing across `test_gate1_graph.py`, `test_gate2_auto_decider.py`, and `test_gate3_readiness.py`).
* **Portable AI Replication Manifest (`book_b_manifest.yaml` & `docs/REPLICATION_MANIFEST.md`):** Drop-in specification enabling **Grok Build**, **Google Antigravity**, **OpenCode**, or **Cursor** to replicate the 6-slot trading factory, `n8n` runtime, and readiness auditor without rewriting strategy math.
* **Read-Only LLM Risk Triage & Daily Readiness Service (`Ollama Cloud`):**
  1. **Pre-Trade Risk Cards:** `Tavily` checks 72-hour news and 5-day earnings calendars across staged candidates and 1-hop commercial neighbors while `Ollama Cloud` assigns a `🟢 / 🟡 / 🔴` risk badge without permission to alter share quantity, limit price, stop price, or slot tier.
  2. **Daily Gate-3 Real-Money Readiness Briefing (`engine/gate3_readiness_service.py`):** Evaluates six hard deterministic promotion gates (`>= 63` paper trading days, `>= 20` closed equity trades, `>= 6` `ORTHOGONAL_5_6` trades, net positive return with `PF >= 1.20`, mean `slippage_bps <= 15.0`, and paper MaxDD `<= 8.0%` with `0` ops errors) and uses `Ollama Cloud` (`OLLAMA_API_KEY`) to report daily graduation progress toward real-money deployment.

## 2. Gate 1 Walk-Forward A/B Ablation Proof (2017–2026)

*Modeled parameters: `$50,000` initial capital, `15 bps` one-way execution cost, `3.0%` annualized cash-sweep yield above a `30%` NLV buffer, cleaned 2026 `listed_only` 96-stock US universe (`3,008` trading days, `233,810` stock rows), In-Sample `2017-01-03..2021-12-31`, Out-of-Sample `2022-01-03..2026-12-17`.*

| Variant | OOS CAGR (%) | OOS Max DD (%) | OOS Sharpe | OOS Profit Factor | End NLV ($) | Gate 1 Verdict (`MaxDD <= 16.5%`) |
| :--- | ---: | ---: | ---: | ---: | ---: | :--- |
| **V1 Baseline (Fixed 4-Slot)** | 11.85 | -14.90 | 0.63 | 1.46 | 170,525.75 | Baseline Reference |
| **V1.1 Naive (6-Slot, No Graph)** | 13.16 | -20.13 | 0.60 | 1.40 | 226,164.62 | **FAIL** (Breached `-16.5%` OOS DD Cap) |
| **Graph V1.2 (`NetworkX` 6-Slot)** | **14.91** | **-16.45** | **0.80** | **1.61** | **217,610.04** | **PASS -> Promoted to Gate 2 Paper** |

* **Rule A (Same-Chain Concentration Cap):** Blocked `301` entries over 10 years where adding a candidate would exceed 2 concurrent positions sharing a 1-hop macro driver, anchor bellwether, or direct commercial edge.
* **Rule B (Orthogonal Slot 5–6 Unlock):** Blocked `520` correlated expansion attempts (`<= 2` hops) while unlocking `232` orthogonal `ORTHOGONAL_5_6` trades (`> 2` hops), generating `$81,785.95` in net realized PnL (`+3.47%` mean return per trade vs. `+1.78%` on `BASE_1_4`).

## 3. Repository Structure

```text
book-b-trading-factory/
├── book_b_manifest.yaml             # Portable Vibe Coding manifest (Grok Build / Antigravity)
├── engine/
│   ├── economic_graph.json          # Point-in-time 96-equity + macro/anchor NetworkX topology
│   ├── gate1_ab_backtest.py         # Shared 10Y A/B walk-forward engine & --cli-check adapter
│   ├── gate2_daily_scan.py          # Incremental Alpaca bar sync, SGOV sweep & EOD JSON scanner
│   ├── gate2_auto_decider.py        # 14:00 HKT EV & tail-risk auto-fallback decision engine
│   ├── export_homework_snapshot.py  # Automated Gate-2 forward paper evidence & Jan 8 exporter
│   ├── gate3_readiness_service.py   # Deterministic Gate-3 promotion evaluator + Ollama daily brief
│   ├── test_gate1_graph.py          # Pytest suite: 96-stock bijection, anti-time-travel, Rules A/B
│   ├── test_gate2_auto_decider.py   # Pytest suite (45 tests): EV ranking, cluster cap & vetoes
│   └── test_gate3_readiness.py      # Pytest suite: Gate-3 readiness thresholds & circuit breaker
├── workflows/
│   ├── 01_book_b_post_close_scan_and_risk_cards.json          # n8n Workflow 1 (31 nodes, America/New_York)
│   ├── 02_book_b_telegram_approval_and_drift_audit.json       # n8n Workflow 2 (28 nodes, America/New_York)
│   ├── 03_book_b_hkt_lunchtime_and_homework_snapshot.json     # n8n Workflow 3 (36 nodes, Asia/Hong_Kong)
│   └── book_b_n8n_workflows_sanitized.json                 # Combined sanitized workflow bundle
├── docs/
│   ├── SYSTEM_DESIGN_MANIFEST.md    # End-to-end architecture, data schema & safety specification
│   └── REPLICATION_MANIFEST.md      # One-shot Grok Build / Antigravity prompt & Gate-3 contract
├── assets/                          # Backtest chart & live Gate 2 runtime screenshots
└── requirements.txt
```

## 4. Quickstart & Verification

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt

(cd engine && pytest -v)

python engine/gate1_ab_backtest.py --graph engine/economic_graph.json --synthetic-self-test

python engine/gate3_readiness_service.py --demo-day2
```

## 5. Importing the Sanitized `n8n` Workflows

1. In `n8n`, import `workflows/01_book_b_post_close_scan_and_risk_cards.json` and `workflows/02_book_b_telegram_approval_and_drift_audit.json`.
2. Bind your own credentials (`SSH Private Key`, `Google Sheets OAuth2`, `Tavily` Bearer Header Auth, `Ollama Cloud` Bearer Header Auth, `Telegram API`, and `Alpaca Paper` Custom Header Auth) and replace `REPLACE_WITH_GOOGLE_SHEET_ID` and `YOUR_TELEGRAM_CHAT_ID`.

> **Disclaimer:** Educational Vibe Coding coursework and paper-trading engineering prototype only. All signals and analytics operate strictly against simulated paper accounts (`paper-api.alpaca.markets`) during Gate 2 and do not constitute financial or investment advice.

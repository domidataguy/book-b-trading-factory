# Book B — 96-Stock Deterministic Trading Factory (Economic Graph V1.2)

A manifest-first quantitative swing-trading pipeline combining a unit-tested **Python + NetworkX** economic topology engine with a 3-workflow **`n8n`** orchestration runtime, read-only **Tavily + Ollama Cloud** English risk-coach triage (`🟢 / 🟡 / 🔴`), **1280×920 English visual decision & live-vs-backtest benchmark dashboards**, Google Sheets state tracking, and an HKT lunchtime (`12:30–14:00 HKT`) Telegram human-in-the-loop gate with an Expected-Value (`EV`) `14:00 HKT` auto-fallback live on **Alpaca Paper**.

![Gate 1 Walk-Forward A/B Ablation](assets/01_gate1_ab_backtest_chart.png)

## 1. Architectural Boundary: Deterministic Math vs. English Visual Decision UX

* **Deterministic Runtime Math (`engine/`):** Price indicators (`EMA20`, `SMA50`, `RS20`, `RS60`, `ATR14`), whole-share `DAY` `LIMIT` sizing (`0.75%` equity risk cap), `NetworkX` supply-chain graph rules (`Rule A` & `Rule B`), `14:00 HKT` Expected-Value fallback scoring, same-window Live-vs-Backtest benchmarking, and Gate-3 real-money promotion booleans execute in deterministic Python validated by `pytest`.
* **English Visual Dashboards & Backtest Benchmark Comparison (`render_telegram_cards.py`):** Renders `1280×920` dark-slate English PNG cards and HTML-escaped captions (`<= 1,024` chars, `appendAttribution = false`) comparing live Alpaca Paper performance against the 5 decision-relevant Gate-1 Out-of-Sample (`2022–2026`, `Graph V1.2`, `281` trades) benchmarks: **`+14.91%/yr` CAGR**, **`1.61x` Profit Factor (`48.8%` win rate)**, **`-16.45%` historical MaxDD** (`-8.0%` live paper cap), **`~1.1 trades/week` (`~61%` average T-Bill cash patience)**, and **`15.0 bps` (`0.15%`) slippage budget**.
* **Read-Only English Risk Coach (`Ollama Cloud` `deepseek-v4.1-flash`):** Summarizes 72-hour `Tavily` news and 5-day earnings across 1-hop `economic_graph.json` peers into plain-English *Pullback Diagnosis* and *5-Day Catalyst Check* lines with no authority over entry prices, stop levels, or share quantities.

## 2. Repository Structure

```text
├── book_b_manifest.yaml             # Machine-readable replication & safety contract (v1.4.0, English UX)
├── engine/
│   ├── economic_graph.json          # Point-in-time 96-equity + macro/anchor NetworkX topology (116 nodes, 213 edges)
│   ├── gate1_ab_backtest.py         # Shared 10Y A/B walk-forward engine & --cli-check adapter
│   ├── gate2_daily_scan.py          # Incremental Alpaca SIP bar sync, SGOV sweep exclusion & EOD scanner
│   ├── gate2_auto_decider.py        # 14:00 HKT EV maximization & tail-risk veto fallback engine
│   ├── gate3_readiness_service.py   # 6-gate (63-day / 20-trade) real-money promotion evaluator
│   ├── render_telegram_cards.py     # 1280x920 English visual PNG dashboards & Backtest Benchmark renderer
│   ├── export_homework_snapshot.py  # Automated Jan 7 / Jan 8 forward paper evidence exporter
│   └── test_*.py                    # Automated pytest suites (graph, 14:00 EV decider, Gate-3, English PNG cards)
├── workflows/
│   ├── 01_book_b_post_close_scan_and_risk_cards.json       # n8n Workflow 1 (America/New_York, post-close scan & brief)
│   ├── 02_book_b_telegram_approval_and_drift_audit.json    # n8n Workflow 2 (America/New_York, callbacks, /status & T+1 drift)
│   ├── 03_book_b_hkt_lunchtime_and_homework_snapshot.json  # n8n Workflow 3 (Asia/Hong_Kong, 12:30-14:00 lunch & Jan 8 export)
│   └── book_b_n8n_workflows_sanitized.json                 # Combined sanitized 3-workflow bundle
├── docs/
│   ├── SYSTEM_DESIGN_MANIFEST.md    # End-to-end architecture, English UX, backtest parity & safety spec
│   └── REPLICATION_MANIFEST.md      # Drop-in AI agent replication prompt (Grok / Antigravity / OpenCode)
├── assets/
│   └── 01_gate1_ab_backtest_chart.png
└── requirements.txt
```

## 3. Quick Verification (Local Smoke Test)

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
(cd engine && pytest -v)
python engine/gate1_ab_backtest.py --graph engine/economic_graph.json --synthetic-self-test
```

## 4. Known Boundaries
* Gate-1 10-year walk-forward results (`14.91%` OOS CAGR, `-16.45%` OOS MaxDD on `$50,000` initial capital, `15 bps` one-way cost, `3.0%` sweep yield) reflect the cleaned 2026 `listed_only` 96-stock universe, motivating mandatory Gate-2 forward Alpaca Paper validation (`63` trading days, `20` closed trades, `<= 15 bps` mean slippage) prior to Gate-3 review.

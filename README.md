# GraphGuard-96 — One Manifest, Three Gates: A Vibe-Coded Deterministic Equity Swing Desk

A manifest-first quantitative swing-trading pipeline combining a unit-tested **Python + NetworkX** economic topology engine with a 4-workflow **`n8n`** orchestration runtime, read-only **Tavily + Ollama Cloud** English risk-coach triage (`🟢 / 🟡 / 🔴`), **1280×920 English visual decision & live-vs-backtest benchmark dashboards**, Google Sheets state tracking, and an HKT lunchtime (`12:30–14:00 HKT`) Telegram human-in-the-loop gate with an Expected-Value (`EV`) `14:00 HKT` auto-fallback live on **Alpaca Paper** (`paper_only`).[^book-b]

> **Peer-Rebuildable Vibe Coding Package:** Want to rebuild GraphGuard-96 from scratch in **Cursor**, **Google Antigravity**, **Grok Build**, or **OpenCode**? Start with [`vibe-rebuild/1_ONE_SHOT_MANIFEST.md`](vibe-rebuild/1_ONE_SHOT_MANIFEST.md), follow the 5 modular prompts in [`vibe-rebuild/2_STEP_BY_STEP_VIBE_PROMPTS.md`](vibe-rebuild/2_STEP_BY_STEP_VIBE_PROMPTS.md), and read the build log & demo script in [`vibe-rebuild/HOW_WE_VIBE_CODED_THIS.md`](vibe-rebuild/HOW_WE_VIBE_CODED_THIS.md).
>
> **Capstone Walkthrough Video (4K UHD + Synced `.vtt`):** Watch or download the high-resolution `3840×2160` (`30 fps`, `02:10`) walkthrough and speech-paced subtitles on Google Drive: [GraphGuard-96 Capstone Demo Folder](https://drive.google.com/drive/folders/1x8ee0kVrwcyeTRBT4DfqSlm9sPnD-KVC) · [4K Master MP4](https://drive.google.com/file/d/1vwDNJtsszkO8v1RKsFtBDXK9CX44IzAJ/view) · [Synced WebVTT (`.vtt`)](https://drive.google.com/file/d/1K4Jxz6S8wvQ0wueIwIKcpgvrGsI7nnOZ/view).

![Gate 1 Walk-Forward A/B Ablation](assets/01_gate1_ab_backtest_chart.png)

## 1. 5-Minute Offline Laptop Quickstart

Runs 100% offline on a clean clone using only `.env.example` — **no real API keys, broker credentials, or private CSV/state files required**.

```bash
# 1. Clone and create an isolated Python environment
git clone https://github.com/domidataguy/book-b-trading-factory.git
cd book-b-trading-factory
cp .env.example .env
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt

# 2. Clean-clone unit & guardrail check (113 tests: graph anti-time-travel, 14:00 EV decider, Gate-3, PNG cards, VM health probe; 112 pass + 1 live-only probe check skipped without VM state/data)
(cd engine && pytest -v)

# 3. Synthetic 96-stock Gate-1 walk-forward A/B ablation smoke test (no external CSVs needed)
python engine/gate1_ab_backtest.py --graph engine/economic_graph.json --synthetic-self-test

# 4. Render a sample 1280x920 English Telegram decision card offline (--skip-broker)
python engine/render_telegram_cards.py \
  --mode lunch_decision \
  --ticker MOD \
  --qty 10 \
  --ref-close 252.92 \
  --stop-px 238.00 \
  --risk-tier GREEN \
  --comp-score 0.98125 \
  --slot-tier BASE_1_4 \
  --target-us-open-date 2026-12-29 \
  --skip-broker \
  --out-png /tmp/graphguard96_sample_card.png
```

Expected outputs:
* `pytest -v` collects **113** tests across `test_gate1_graph.py`, `test_gate2_auto_decider.py`, `test_gate3_readiness.py`, `test_render_telegram_cards.py`, and `test_vm_health_probe.py`: all 113 pass on the Engine VM, and a clean clone passes 112 with the 1 live-VM probe check skipped.
* `--synthetic-self-test` prints the 3-variant walk-forward ablation table (`V1_Baseline_4Slot` vs. `V1_1_Naive_6Slot_NoGraph` vs. `V1_2_Graph_Orthogonal_6Slot`) and a `GATE 1 VERDICT`.
* `render_telegram_cards.py` writes a `1280×920` dark-slate PNG to `/tmp/graphguard96_sample_card.png` and emits a validated JSON payload with an HTML-escaped English caption (`<= 650` chars, zero CJK or raw enum leakage).

## 2. Architectural Boundary: Deterministic Math vs. Bounded Runtime AI

* **Deterministic Runtime Math (`engine/`):** Price indicators (`EMA20`, `SMA50`, `RS20`, `RS60`, `ATR14`), whole-share `DAY` `LIMIT` sizing (`0.75%` equity risk cap), `NetworkX` point-in-time supply-chain graph rules (`Rule A` & `Rule B`), `14:00 HKT` Expected-Value fallback scoring, same-window Live-vs-Backtest benchmarking, and Gate-3 real-money promotion booleans execute in deterministic Python validated by `pytest`.
* **English Visual Dashboards & Backtest Benchmark Comparison (`render_telegram_cards.py`):** Renders `1280×920` dark-slate English PNG cards and HTML-escaped captions (`<= 1,024` chars Telegram limit, enforced `<= 650` chars, `appendAttribution = false`) comparing live Alpaca Paper performance against the 5 decision-relevant Gate-1 Out-of-Sample (`2022–2026`, `Graph V1.2`, `281` trades) benchmarks: **`+14.91%/yr` CAGR**, **`1.61x` Profit Factor (`48.75%` win rate)**, **`-16.45%` historical MaxDD** (`-8.0%` live paper cap), **`~1.1 trades/week` (`~61.4%` average T-Bill cash patience)**, and **`15.0 bps` (`0.15%`) slippage budget**.
* **Read-Only English Risk Coach (`Ollama Cloud` `deepseek-v4.1-flash`):** Summarizes 72-hour `Tavily` news and 5-day earnings across 1-hop `economic_graph.json` peers into plain-English *Pullback Diagnosis* and *5-Day Catalyst Check* lines with **zero authority** over entry prices, stop levels, share quantities, or broker mode.

## 3. Repository Structure

```text
├── .env.example                     # Sanitized placeholder-only env template (no live secrets)
├── book_b_manifest.yaml             # Machine-readable replication & safety contract (v1.4.0, English UX)
├── vibe-rebuild/                    # Peer-rebuildable Vibe Coding capstone package
│   ├── 1_ONE_SHOT_MANIFEST.md       # Single drop-in manifest (Goal -> Cards/Ledger -> Tools -> Done)
│   ├── 2_STEP_BY_STEP_VIBE_PROMPTS.md # 5 modular prompts for Cursor / Antigravity / Grok Build / OpenCode
│   └── HOW_WE_VIBE_CODED_THIS.md    # Build-Time Vibe Coding vs. Runtime AI Triage + 2-min demo cues
├── engine/
│   ├── economic_graph.json          # Point-in-time 96-equity + macro/anchor NetworkX topology (116 nodes, 213 edges)
│   ├── gate1_ab_backtest.py         # Shared 10Y A/B walk-forward engine & --cli-check adapter
│   ├── gate2_daily_scan.py          # Incremental Alpaca SIP bar sync, SGOV sweep exclusion & EOD scanner
│   ├── gate2_auto_decider.py        # 14:00 HKT EV maximization & tail-risk veto fallback engine
│   ├── gate3_readiness_service.py   # 6-gate (63-day / 20-trade) real-money promotion evaluator
│   ├── render_telegram_cards.py     # 1280x920 English visual PNG dashboards & Backtest Benchmark renderer
│   ├── export_homework_snapshot.py  # Automated Jan 7 / Jan 8 forward paper evidence exporter
│   ├── vm_health_probe.py           # Read-only Engine VM & pipeline health probe (JSON, paper_only)
│   └── test_*.py                    # 113 automated pytest checks (graph, 14:00 EV decider, Gate-3, English PNG cards, VM health probe)
├── workflows/                       # Sanitized 4-workflow / 147-node n8n orchestration templates
│   ├── 01_book_b_post_close_scan_and_risk_cards.json       # Workflow 1 (37 nodes, America/New_York)
│   ├── 02_book_b_telegram_approval_and_drift_audit.json    # Workflow 2 (47 nodes, America/New_York)
│   ├── 03_book_b_hkt_lunchtime_and_homework_snapshot.json  # Workflow 3 (51 nodes, Asia/Hong_Kong)
│   ├── 04_book_b_4x_daily_sheet_health_telemetry.json      # Workflow 4 (12 nodes, Asia/Hong_Kong)
│   └── book_b_n8n_workflows_sanitized.json                 # Combined sanitized 4-workflow bundle
├── docs/
│   ├── SYSTEM_DESIGN_MANIFEST.md    # End-to-end architecture, English UX, backtest parity & safety spec
│   └── REPLICATION_MANIFEST.md      # Concise AI agent replication contract (v1.4)
├── assets/
│   └── 01_gate1_ab_backtest_chart.png
└── requirements.txt
```

## 4. Known Boundaries

* Gate-1 10-year walk-forward results (`14.91%` OOS CAGR, `-16.45%` OOS MaxDD on `$50,000` initial capital, `15 bps` one-way cost, `3.0%` sweep yield) reflect the cleaned 2026 `listed_only` 96-stock universe, motivating mandatory Gate-2 forward Alpaca Paper validation (`63` trading days, `20` closed trades, `6` orthogonal Slot 5–6 trades, `<= 15 bps` mean slippage, `<= 8.0%` live drawdown) prior to human Gate-3 review.
* All broker endpoints are locked to `paper_only` (`https://paper-api.alpaca.markets`); private credentials, webhook URLs, server IPs, and runtime CSV/state files are excluded from version control.

[^book-b]: In multi-strategy trading desks, a 'Book' is an isolated strategy ledger; `book-b` is the internal sleeve ID separating this deterministic 96-stock NetworkX engine from parallel paper experiments.

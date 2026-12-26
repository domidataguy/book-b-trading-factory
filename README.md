# Book B — 96-Stock Deterministic Trading Factory (Economic Graph V1.2)

A manifest-first quantitative swing-trading pipeline combining a **unit-tested Python + `NetworkX` economic topology engine** with **`n8n` workflow orchestration**, **read-only `Tavily` + `Ollama Cloud` risk triage (`🟢 / 🟡 / 🔴`)**, **Google Sheets state tracking**, and a **Telegram human-in-the-loop approval gate** connected to **Alpaca Paper**.

![Gate 1 10-Year Walk-Forward A/B Backtest](assets/01_gate1_ab_backtest_chart.png)

## 1. Architectural Boundary: Deterministic Math vs. Read-Only AI Triage

* **Build-Time AI, Deterministic Runtime Math (`engine/`):** Price indicators (`EMA20`, `SMA50`, `RS20`, `RS60`, `ATR14`), position sizing, and `NetworkX` supply-chain graph rules run strictly in deterministic Python validated by `pytest` (`4/4` unit and point-in-time anti-time-travel checks).
* **Read-Only LLM Risk Summarization (`workflows/`):** `Tavily` searches 72-hour news and 5-day earnings calendars across staged candidates and their 1-hop commercial neighbors, while `Ollama Cloud` assigns a traffic-light risk badge (`🟢 / 🟡 / 🔴`) and formats a concise Traditional Chinese / Cantonese risk note without permission to alter share quantity, limit price, stop price, or slot tier.
* **Human-in-the-Loop Execution (`paper_only`):** Orders wait in `PENDING_APPROVAL` until approved via Telegram inline callback buttons, routing whole-share `DAY` `LIMIT` orders exclusively to Alpaca Paper and logging next-session (`T+1`) fill drift (`slippage_bps`).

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
├── engine/
│   ├── economic_graph.json          # Point-in-time 96-equity + macro/anchor NetworkX topology
│   ├── gate1_ab_backtest.py         # Shared 10Y A/B walk-forward engine & --cli-check adapter
│   ├── gate2_daily_scan.py          # Incremental Alpaca bar sync, SGOV sweep & EOD JSON scanner
│   └── test_gate1_graph.py          # Pytest suite (universe bijection, anti-time-travel, Rules A/B)
├── workflows/
│   ├── 01_book_b_post_close_scan_and_risk_cards.json       # n8n Workflow 1 (23 nodes, sanitized)
│   ├── 02_book_b_telegram_approval_and_drift_audit.json    # n8n Workflow 2 (28 nodes, sanitized)
│   └── book_b_n8n_workflows_sanitized.json                 # Combined sanitized workflow bundle
├── docs/
│   └── SYSTEM_DESIGN_MANIFEST.md    # End-to-end architecture, data schema & safety specification
├── assets/                          # Backtest chart & live Gate 2 runtime screenshots
└── requirements.txt
```

## 4. Quickstart & Verification

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt

(cd engine && pytest -v test_gate1_graph.py)

python engine/gate1_ab_backtest.py --graph engine/economic_graph.json --synthetic-self-test

python engine/gate1_ab_backtest.py --graph engine/economic_graph.json --cli-check --as-of 2026-12-23 --candidate LLY --holdings NVDA,VRT,PANW,ZS --untrimmed-count 4 --projected-exposure 0.72
```

## 5. Importing the Sanitized `n8n` Workflows

1. In `n8n`, import `workflows/01_book_b_post_close_scan_and_risk_cards.json` and `workflows/02_book_b_telegram_approval_and_drift_audit.json`.
2. Bind your own credentials (`SSH Private Key` to the Python engine host, `Google Sheets OAuth2`, `Tavily` Bearer Header Auth, `Ollama Cloud` Bearer Header Auth, `Telegram API`, and `Alpaca Paper` Custom Header Auth) and replace `REPLACE_WITH_GOOGLE_SHEET_ID` and `YOUR_TELEGRAM_CHAT_ID`.

> **Disclaimer:** Educational Vibe Coding coursework and paper-trading engineering prototype only. All signals and analytics operate strictly against simulated paper accounts (`paper-api.alpaca.markets`) and do not constitute financial or investment advice.

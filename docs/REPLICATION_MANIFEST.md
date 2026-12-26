# Vibe Coding Replication Manifest & Daily Gate-3 Readiness Service

This document packages the **Book B — 96-Stock Deterministic Trading Factory (`Graph V1.2`)** so that AI engineering environments—such as **Grok Build**, **Google Antigravity**, **OpenCode**, or **Cursor**—can replicate the complete trading factory from `book_b_manifest.yaml` while running a **daily Ollama Cloud paper-trading readiness service** that tracks deterministic promotion criteria toward real-money execution (**Gate 3**).

---

## 1. Operational Status: Live Gate 2 Paper Trading Active

* **Gate 1 (10-Year Walk-Forward A/B Proof — Passed):** `Graph V1.2` delivered `14.91%` Out-of-Sample CAGR (`+3.06%/yr` over the 4-slot V1 baseline), `0.80` OOS Sharpe, `1.61` Profit Factor, and `-16.45%` OOS Max Drawdown (within the `<= 16.5%` risk cap) on `$50,000` modeled initial capital with `15 bps` one-way execution cost (`4/4` `test_gate1_graph.py` checks passed).
* **Gate 2 (Forward Alpaca Paper Validation — Active Daily Service):** Automated post-close `n8n` orchestration runs `engine/gate2_daily_scan.py`, reconciles `SGOV` cash-sweep shares separately from equity slots, logs state to the 5-Tab Google Sheets ledger, triages 1-hop supply-chain news and 5-day earnings collisions into `🟢 / 🟡 / 🔴` Telegram approval cards, and routes approved whole-share `DAY` `LIMIT` orders strictly to `https://paper-api.alpaca.markets`.

---

## 2. One-Shot Replication Prompt for Grok Build / Google Antigravity

Load `book_b_manifest.yaml` and `engine/economic_graph.json` into **Grok Build** or **Google Antigravity** and execute:

```text
Read book_b_manifest.yaml and engine/economic_graph.json as strict ground truth.
Replicate the Book B 96-Stock Deterministic Trading Factory (Graph V1.2) following these exact boundaries:
1. Build and verify the deterministic Python + NetworkX engine (gate1_ab_backtest.py, gate2_daily_scan.py, gate3_readiness_service.py) with no LLM authority over indicator math, Rule A (max 2 holdings per shared 1-hop macro/anchor/commercial edge, counting trimmed runners), Rule B (Slots 5-6 unlocked strictly at >2 hops with <=90% gross exposure and >=10% cash reserve), or share sizing.
2. Import the sanitized n8n workflows in workflows/ and bind credentials for SSH, Google Sheets (5-tab schema), Tavily Search, Ollama Cloud (OLLAMA_API_KEY), Telegram Bot inline callbacks, and Alpaca Paper (paper-api.alpaca.markets).
3. Schedule engine/gate3_readiness_service.py --call-ollama --send-telegram after daily T+1 fill reconciliation so Ollama Cloud delivers a daily Gate-3 Real-Money Readiness Briefing grounded in the 6 deterministic Python promotion gates.
4. Run pytest -v across engine/test_gate1_graph.py and engine/test_gate3_readiness.py and halt if any test fails.
```

---

## 3. Deterministic Gate 2 -> Gate 3 (Real-Money) Promotion Contract

Rather than letting an LLM guess when to deploy real capital, `engine/gate3_readiness_service.py` enforces **six hard deterministic gates** calibrated to `Graph V1.2`'s historical OOS cadence (`~56.7` trades/year, or `~14` trades per 63-day trading quarter):

| Gate ID | Deterministic Criterion | Required Threshold | Engineering Purpose |
| :--- | :--- | :--- | :--- |
| **`G3_1`** | Minimum Paper Window | **`>= 63` US trading days** (~1 quarter) | Spans multiple weekly `W-FRI` Top-12 rotations and macro/earnings cycles |
| **`G3_2`** | Closed Equity Sample | **`>= 20` closed round-trips** | Prevents premature graduation on a small cluster of lucky trades |
| **`G3_3`** | Orthogonal Graph Proof | **`>= 6` `ORTHOGONAL_5_6` trades** | Validates `NetworkX` Rule B (`> 2` hops) expansion slots in forward markets |
| **`G3_4`** | Forward Net Profitability | **Net Return `> 0%` & PF `>= 1.20`** | Confirms positive forward expectancy net of paper fills |
| **`G3_5`** | Execution Drift Parity | **Mean `slippage_bps <= 15.0` bps** | Confirms live `T+1` fill drift stays within Gate 1's modeled `15 bps` friction |
| **`G3_6`** | Risk & Ops Hygiene | **Paper MaxDD `<= 8.0%` & `0` ops errors** | Enforces half-cap circuit breaker (vs `16.5%` 10Y cap) and clean ledger sync |

* **Verdict States:**
  * `ACCUMULATING_GATE2_EVIDENCE`: Active paper-trading evidence collection while sample or duration thresholds remain open.
  * `HOLD_PAPER_CIRCUIT_BREAKER`: Triggered automatically if paper drawdown exceeds `8.0%` or an operational error occurs; blocks promotion regardless of elapsed days.
  * `READY_FOR_HUMAN_GATE3_REVIEW`: Unlocked only when all six boolean gates evaluate to `True`. Switching `paper_only` to live broker credentials still requires explicit human operator sign-off.

---

## 4. Running the Daily `Ollama Cloud` Readiness Service

```bash
python engine/gate3_readiness_service.py --demo-day2

export OLLAMA_API_KEY="your_ollama_cloud_api_key"
export OLLAMA_MODEL="gpt-oss:120b"
export TELEGRAM_BOT_TOKEN="your_telegram_bot_token"
export TELEGRAM_CHAT_ID="your_telegram_chat_id"

python engine/gate3_readiness_service.py --state-json /opt/book-b/state/gate2_readiness_state.json --call-ollama --send-telegram
```

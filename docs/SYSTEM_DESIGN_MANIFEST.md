# System Design Manifest — Book B Deterministic Trading Factory (`Graph V1.2`)

## 1. Objective & Operational Value
* **Problem Statement:** Tracking daily pullbacks across 96 high-beta US equities, checking hidden multi-tier supply-chain concentration, and screening upcoming earnings announcements manually takes roughly 45 minutes per session and risks inconsistent execution, while delegating price/sizing math directly to an LLM risks numerical hallucination.
* **Target Operational Outcome (Illustrative Workflow Benchmark):** Compress daily post-close screening, topology verification, and 1-hop news/earnings triage from an estimated ~45 minutes of manual chart/calendar review to ~3 minutes (~93% reduction, saving ~3.5 hours/week) via automated Telegram review cards.
* **3-Gate Capital Promotion Pipeline:**
  * **Gate 1 (Completed — Historical Proof):** 10-year walk-forward A/B ablation (`2017–2026`) verifying Out-of-Sample CAGR improvement over the 4-slot V1 baseline while keeping OOS Max Drawdown `<= 16.5%`.
  * **Gate 2 (Active — Live Forward Paper Validation):** Dual-VM `n8n` + Python runtime executing against Alpaca Paper to measure real-time execution drift (`slippage_bps`) and human-in-the-loop earnings-gap filtering.
  * **Gate 3 (Locked — Production Guarded):** Disabled during Gate 2 via strict `paper-api.alpaca.markets` endpoint enforcement.

## 2. Dual-VM Runtime Topology
1. **Compute Host (`Python 3.12` + `pandas` + `NetworkX`):**
   * Stores immutable Gate 1 audit data separately from incremental working state (`state/`).
   * `gate2_daily_scan.py` appends finalized split-adjusted daily bars after market close, masks micro-volume anomalies (`Volume < 1000`), reconciles open Alpaca Paper holdings (`SGOV` treated strictly as liquid cash-sweep rather than an equity risk slot), and calls `gate1_ab_backtest.py` (`EconomicGraphGuard`) with zero duplicated indicator math.
2. **Orchestrator Host (`n8n` — 2 Workflows, 60 Nodes Total):**
   * **Workflow 1 (`01_book_b_post_close_scan_and_risk_cards.json`, 32 nodes):** Holiday-aware US post-close schedule (`16:20 ET` regular close; `13:20 ET` early close; holiday idempotency skip) -> SSH JSON scan -> updates `account_state` and `candidate_pool` in Google Sheets -> queries `Tavily` (72h news + 5-day earnings window across candidate and top 1-hop commercial neighbors) -> calls `Ollama Cloud` (`temperature=0.1`) to assign a 3-tier badge (`🟢 / 🟡 / 🔴`) -> stages `PENDING_APPROVAL` rows in `daily_orders` and dispatches interactive Cantonese Telegram cards.
   * **Workflow 2 (`02_book_b_telegram_approval_and_drift_audit.json`, 28 nodes):** Verifies operator `CHAT_ID` and signal expiry on Telegram `callback_query` webhooks -> marks `REJECTED` with zero broker impact or submits whole-share `DAY` `LIMIT` orders (`ref_close * 1.005` for buys, `ref_close * 0.995` for sells) to Alpaca Paper -> polls `T+1` fills at `09:40 ET` and `16:05 ET` to record `slippage_bps` and update runner metadata.

## 3. Deterministic Strategy & Graph Topology Specification
* **Regime & Leader Selection:** Active when `QQQ_Close >= 0.99 * QQQ_SMA50`. Rebalances Top-12 leaders on `W-FRI` period closes using `0.55 * pct_rank(RS20) + 0.45 * pct_rank(RS60)` subject to `Close >= 0.97 * SMA50`.
* **Pullback Trigger & Exits:** Enters `T+1` on `EMA20` pullback resumption (`SMA50` rising over 5 bars, `EMA20 >= 0.98 * SMA50`, 3-day low within `0.97..1.02 * EMA20`, `Close > EMA20`, `Close > prior High`). Initial stop clamped to `2%..8%` (`2.2 * ATR14`); trims `50%` at `+9%` gain (raising runner stop to breakeven) and trails remaining shares on `EMA20`.
* **Economic Graph Rules (`economic_graph.json`):**
  * **Rule A (Same-Chain Cap = 2):** Counts all open equities (including trimmed runners) sharing any active point-in-time (`valid_from <= as_of <= valid_to`) 1-hop `MACRO_DRIVER`, `ANCHOR_BELLWETHER`, or direct commercial/peer edge.
  * **Rule B (Orthogonal Expansion Slots 5–6):** Requires `untrimmed_open_count` in `{4, 5}`, shortest undirected path strictly `> 2` hops to every open holding, `projected_gross_exposure <= 0.90`, and a `10%` minimum cash reserve (`2%` in Slots 1–4).

## 4. 3-Tier Risk Badge Policy (`🟢 / 🟡 / 🔴`)
* **`🔴` Red (`裂口高危預警：建議拒絕`):** Candidate or core 1-hop customer/supplier reports earnings within 5 US trading days, or faces an active guidance cut / regulatory probe / trading halt headline. Designed to intercept overnight earnings-gap losses beyond the `2%–8%` stop without overfitting core Python parameters.
* **`🟡` Yellow (`留意鏈上動態：審慎覆核`):** Candidate utilizes an `ORTHOGONAL_5_6` expansion slot, 1-hop commercial neighbor has notable 72-hour news without an earnings collision, or 1-day move `>= 1.5x ATR14`.
* **`🟢` Green (`標準合規訊號：正常執行`):** `BASE_1_4` slot passing `Rule A`, clean 72-hour news, and no 5-day earnings collision.

## 5. Known Boundaries & V1.3 Roadmap
* **Survivorship & Regime Boundaries:** Historical 10-year data reflects a cleaned 2026 `listed_only` universe (stripping pre-listing OTC/SPAC bars), which typically yields more optimistic historical returns than delisted-inclusive point-in-time constituents—motivating mandatory Gate 2 forward paper validation.
* **Planned V1.3 Enhancements (Post-30–50 Gate 2 Paper Trades):** Evaluate requiring a positive 5-day `QQQ_SMA50` slope before unlocking `ORTHOGONAL_5_6` slots to reduce bear-market bounce whipsaws (observed in 2022–2023Q1), and compare end-of-day vs. resting broker stop-limit execution using recorded `slippage_bps`.

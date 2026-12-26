# Book B — System Design Manifest (Graph V1.2 & English Visual Runtime)

## 1. Deterministic Core vs. English Visual Decision Aid
1. **Zero-Rewrite Python Core (`gate1_ab_backtest.py` & `gate2_daily_scan.py`):** Identical indicator, whole-share `DAY` `LIMIT` sizing, and `NetworkX` point-in-time topology rules govern the 10-year walk-forward backtest and daily Alpaca Paper scans (`paper_only`).
2. **English Visual Dashboards (`render_telegram_cards.py`):** Renders `1280×920` English PNG cards and HTML captions (`parse_mode="HTML"`, `appendAttribution=false`, `<= 1,024` chars) for `morning_dashboard`, `lunch_decision`, and `/status` (`status_dashboard`).
3. **Read-Only English Risk Coach (`Ollama Cloud` `deepseek-v4.1-flash`):** Summarizes 72-hour `Tavily` news and 5-day earnings across 1-hop `economic_graph.json` peers into plain-English *Pullback Reason* and *5-Day Catalyst Check* lines with no authority over pricing or sizing.

## 2. Live Paper vs. Gate-1 Out-of-Sample Backtest Benchmark
Every English Morning Dashboard, `/status` card, and `jan8_homework_summary.md` compares live forward Alpaca Paper results against the 5 core Gate-1 Out-of-Sample (`2022–2026`, `Graph V1.2`, `281` trades, `$50k` start, `15 bps` 1-way cost, `3.0%` sweep) reference figures:
* **Same-Window Return Pace:** Live cumulative USD/`%` return vs. backtest same-day compound pace (`+14.91%/yr` = `+0.0552%/day`) and normal volatility band (`±0.938% * sqrt(N)`).
* **Downside Safety:** Live MaxDD vs. `-8.0%` Gate-2 hard cap and `-16.45%` historical OOS MaxDD.
* **Trade Activity & Cash Patience:** Live trade count and `SGOV` sweep `%` vs. `~1.1 trades/week` (`~61.4%` average T-Bill cash waiting for setups).
* **Fill Slippage Cost:** Realized `T+1` `slippage_bps` vs. `15.0 bps` (`0.15%`) budget.
* **Win Rate & Payoff:** Realized closed-trade payoff vs. `1.61x` Profit Factor (`48.75%` win rate).

#!/usr/bin/env python3
"""
Deterministic Gate 2 -> Gate 3 (Real-Money) Readiness Evaluator & Daily Ollama Cloud Service.

Core Safety Contract:
- Go-live eligibility is computed deterministically in Python across six hard gates.
- Ollama Cloud operates strictly as a read-only daily narrative briefing generator and does not
  override gate booleans, broker endpoints, or paper_only execution locks.
"""
from __future__ import annotations

import argparse
import json
import os
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Dict, List, Optional

import requests


@dataclass(frozen=True)
class Gate3Thresholds:
    min_trading_days: int = 63
    min_closed_trades: int = 20
    min_orthogonal_trades: int = 6
    min_profit_factor: float = 1.20
    max_mean_slippage_bps: float = 15.0
    max_drawdown_cap_pct: float = 8.0
    max_ops_errors: int = 0


def evaluate_gate3_readiness(
    as_of_date: str,
    daily_nlvs: List[float],
    closed_trades: List[Dict[str, object]],
    fill_slippages_bps: List[float],
    ops_error_count: int = 0,
    cfg: Gate3Thresholds = Gate3Thresholds(),
) -> Dict[str, object]:
    if not daily_nlvs or float(daily_nlvs[0]) <= 0:
        raise ValueError("daily_nlvs must include at least a positive Day-0 baseline NLV.")

    trading_days = max(0, len(daily_nlvs) - 1)
    start_nlv = float(daily_nlvs[0])
    current_nlv = float(daily_nlvs[-1])
    net_return_pct = ((current_nlv / start_nlv) - 1.0) * 100.0

    peak = float(daily_nlvs[0])
    worst_dd_pct = 0.0
    for raw_v in daily_nlvs:
        v = float(raw_v)
        if v > peak:
            peak = v
        dd = ((v / peak) - 1.0) * 100.0
        if dd < worst_dd_pct:
            worst_dd_pct = dd

    n_trades = len(closed_trades)
    n_ortho = sum(1 for t in closed_trades if str(t.get("slot_tier", "")) == "ORTHOGONAL_5_6")
    pnls = [float(t.get("net_pnl", 0.0)) for t in closed_trades]
    gross_win = sum(p for p in pnls if p > 0)
    gross_loss = abs(sum(p for p in pnls if p <= 0))

    if n_trades == 0:
        pf: Optional[float] = None
    elif gross_loss < 1e-9:
        pf = 99.99 if gross_win > 0 else 0.0
    else:
        pf = round(gross_win / gross_loss, 2)

    mean_slip: Optional[float] = (
        round(sum(float(x) for x in fill_slippages_bps) / len(fill_slippages_bps), 2)
        if fill_slippages_bps
        else None
    )

    g1_days = trading_days >= cfg.min_trading_days
    g2_trades = n_trades >= cfg.min_closed_trades
    g3_ortho = n_ortho >= cfg.min_orthogonal_trades
    g4_profit = (net_return_pct > 0.0) and (pf is not None and pf >= cfg.min_profit_factor)
    g5_slip = (
        mean_slip is not None
        and mean_slip <= cfg.max_mean_slippage_bps
        and len(fill_slippages_bps) >= cfg.min_closed_trades
    )
    g6_hygiene = (abs(worst_dd_pct) <= cfg.max_drawdown_cap_pct) and (
        ops_error_count <= cfg.max_ops_errors
    )

    circuit_breaker = (abs(worst_dd_pct) > cfg.max_drawdown_cap_pct) or (
        ops_error_count > cfg.max_ops_errors
    )
    eligible = bool(g1_days and g2_trades and g3_ortho and g4_profit and g5_slip and g6_hygiene)

    score = (
        0.25 * min(1.0, trading_days / cfg.min_trading_days)
        + 0.25 * min(1.0, n_trades / cfg.min_closed_trades)
        + 0.15 * min(1.0, n_ortho / cfg.min_orthogonal_trades)
        + (0.15 if g4_profit else 0.0)
        + (0.10 if g5_slip else 0.0)
        + (0.10 if g6_hygiene else 0.0)
    )
    readiness_score_pct = round(score * 100.0, 1)

    if circuit_breaker:
        verdict = "HOLD_PAPER_CIRCUIT_BREAKER"
    elif eligible:
        verdict = "READY_FOR_HUMAN_GATE3_REVIEW"
    else:
        verdict = "ACCUMULATING_GATE2_EVIDENCE"

    gates = {
        "G3_1_min_63_trading_days": g1_days,
        "G3_2_min_20_closed_trades": g2_trades,
        "G3_3_min_6_orthogonal_trades": g3_ortho,
        "G3_4_net_profitable_pf_1_20": g4_profit,
        "G3_5_mean_slippage_le_15bps": g5_slip,
        "G3_6_dd_le_8pct_zero_ops_err": g6_hygiene,
    }
    blockers = [k for k, passed in gates.items() if not passed]

    return {
        "as_of_date": as_of_date,
        "broker_mode": "paper_only",
        "verdict": verdict,
        "eligible_for_gate3": eligible,
        "readiness_score_pct": readiness_score_pct,
        "remaining_trading_days": max(0, cfg.min_trading_days - trading_days),
        "remaining_closed_trades": max(0, cfg.min_closed_trades - n_trades),
        "remaining_orthogonal_trades": max(0, cfg.min_orthogonal_trades - n_ortho),
        "metrics": {
            "paper_trading_days": trading_days,
            "target_trading_days": cfg.min_trading_days,
            "closed_equity_trades": n_trades,
            "target_closed_trades": cfg.min_closed_trades,
            "orthogonal_5_6_trades": n_ortho,
            "target_orthogonal_trades": cfg.min_orthogonal_trades,
            "start_nlv_usd": round(start_nlv, 2),
            "current_nlv_usd": round(current_nlv, 2),
            "net_return_pct": round(net_return_pct, 3),
            "profit_factor": pf,
            "mean_slippage_bps": mean_slip,
            "max_paper_dd_pct": round(worst_dd_pct, 3),
            "ops_error_count": ops_error_count,
        },
        "gates": gates,
        "active_blockers": blockers,
        "thresholds": asdict(cfg),
    }


def render_deterministic_fallback_brief(scorecard: Dict[str, object]) -> str:
    m = scorecard["metrics"]
    badge = (
        "🟢 READY FOR HUMAN GATE-3 REVIEW"
        if scorecard["eligible_for_gate3"]
        else (
            "🔴 CIRCUIT BREAKER — STAY IN PAPER"
            if scorecard["verdict"] == "HOLD_PAPER_CIRCUIT_BREAKER"
            else "🟡 GATE 2 PAPER VALIDATION IN PROGRESS"
        )
    )
    pf_txt = f"{m['profit_factor']:.2f}x" if m["profit_factor"] is not None else "N/A (0 closed)"
    slip_txt = (
        f"{m['mean_slippage_bps']:.1f} bps"
        if m["mean_slippage_bps"] is not None
        else "N/A (0 fills)"
    )
    return "\n".join([
        f"{badge} | As of {scorecard['as_of_date']}",
        f"• Readiness Score: {scorecard['readiness_score_pct']}% (Mode: {scorecard['broker_mode']})",
        f"• Window & Sample: {m['paper_trading_days']}/{m['target_trading_days']} days | {m['closed_equity_trades']}/{m['target_closed_trades']} trades | {m['orthogonal_5_6_trades']}/{m['target_orthogonal_trades']} Orthogonal (Slots 5–6)",
        f"• Performance & Drift: NLV ${m['current_nlv_usd']:,.2f} ({m['net_return_pct']:+.2f}%) | PF {pf_txt} | Mean Slippage {slip_txt} | MaxDD {m['max_paper_dd_pct']:.2f}%",
        f"• Remaining Blockers: {', '.join(scorecard['active_blockers']) or 'None — await human sign-off'}",
    ])


def generate_ollama_readiness_brief(
    scorecard: Dict[str, object],
    api_key: Optional[str] = None,
    model: Optional[str] = None,
    api_url: Optional[str] = None,
    timeout_sec: int = 25,
) -> Dict[str, str]:
    resolved_key = api_key if api_key is not None else os.getenv("OLLAMA_API_KEY", "").strip()
    resolved_model = model or os.getenv("OLLAMA_MODEL", "gpt-oss:120b")
    resolved_url = api_url or os.getenv("OLLAMA_API_URL", "https://ollama.com/api/chat")

    fallback_text = render_deterministic_fallback_brief(scorecard)
    if not resolved_key:
        return {"source": "deterministic_fallback", "briefing": fallback_text}

    system_prompt = (
        "You are the read-only Gate-3 Readiness Auditor for the Book B 96-Stock Deterministic "
        "Trading Factory (Graph V1.2). Summarize the exact JSON scorecard in 4 concise bullet lines "
        "covering: (1) verdict & readiness_score_pct, (2) trading days & trade sample progress "
        "(including ORTHOGONAL_5_6), (3) NLV return, profit factor, slippage_bps vs 15 bps budget, "
        "and drawdown vs -8.0% cap, and (4) what remains before human review for real-money trading. "
        "Do not invent numbers and do not recommend bypassing any failed gate."
    )
    payload = {
        "model": resolved_model,
        "stream": False,
        "options": {"temperature": 0.1},
        "messages": [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": json.dumps(scorecard, indent=2)},
        ],
    }
    try:
        resp = requests.post(
            resolved_url,
            headers={
                "Authorization": f"Bearer {resolved_key}",
                "Content-Type": "application/json",
            },
            json=payload,
            timeout=timeout_sec,
        )
        resp.raise_for_status()
        body = resp.json()
        content = str(body.get("message", {}).get("content", "")).strip()
        if not content:
            return {"source": "deterministic_fallback", "briefing": fallback_text}
        return {"source": f"ollama_cloud:{resolved_model}", "briefing": content}
    except Exception as exc:
        return {
            "source": f"deterministic_fallback (ollama_error: {type(exc).__name__})",
            "briefing": fallback_text,
        }


def send_telegram_briefing(text: str) -> bool:
    token = os.getenv("TELEGRAM_BOT_TOKEN", "").strip()
    chat_id = os.getenv("TELEGRAM_CHAT_ID", "").strip()
    if not token or not chat_id:
        return False
    resp = requests.post(
        f"https://api.telegram.org/bot{token}/sendMessage",
        json={"chat_id": chat_id, "text": text},
        timeout=15,
    )
    return resp.status_code == 200


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Deterministic Gate 2 -> Gate 3 real-money readiness evaluator + Ollama Cloud briefing."
    )
    parser.add_argument("--state-json", type=str, help="Path to Gate 2 paper ledger state JSON.")
    parser.add_argument("--demo-day2", action="store_true", help="Run Day-2 (2026-12-24) Alpaca Paper baseline.")
    parser.add_argument("--call-ollama", action="store_true", help="Call Ollama Cloud API if OLLAMA_API_KEY is set.")
    parser.add_argument("--send-telegram", action="store_true", help="Send briefing via Telegram if credentials set.")
    args = parser.parse_args()

    if args.state_json:
        raw = json.loads(Path(args.state_json).read_text(encoding="utf-8"))
    else:
        raw = {
            "as_of_date": "2026-12-24",
            "daily_nlvs": [31931.75, 31942.85, 31945.07],
            "closed_trades": [],
            "fill_slippages_bps": [],
            "ops_error_count": 0,
        }

    scorecard = evaluate_gate3_readiness(
        as_of_date=str(raw["as_of_date"]),
        daily_nlvs=list(raw["daily_nlvs"]),
        closed_trades=list(raw.get("closed_trades", [])),
        fill_slippages_bps=list(raw.get("fill_slippages_bps", [])),
        ops_error_count=int(raw.get("ops_error_count", 0)),
    )

    if args.call_ollama:
        narrative = generate_ollama_readiness_brief(scorecard)
    else:
        narrative = {
            "source": "deterministic_fallback",
            "briefing": render_deterministic_fallback_brief(scorecard),
        }

    telegram_sent = send_telegram_briefing(narrative["briefing"]) if args.send_telegram else False
    output = {
        "scorecard": scorecard,
        "daily_briefing": narrative,
        "telegram_sent": telegram_sent,
    }
    print(json.dumps(output, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()

#!/usr/bin/env python3
"""
Book B Gate 2 — 14:00 HKT Expected-Value / Loss-Minimization Auto-Fallback Decider.

Deterministic, read-only decision engine for staged PENDING_APPROVAL orders that were not
answered by a human during the 12:30–14:00 HKT lunchtime decision window.

Safety contract:
- Never contacts the broker and never places orders. Output is a decision list only.
- broker_mode is always "paper_only".
- Never alters the deterministic qty, limit_px (= ref_close) or stop_px of any candidate.
- Reads /opt/book-b/state/gate2_readiness_state.json read-only and reuses
  gate3_readiness_service.evaluate_gate3_readiness for max_paper_dd_pct.
"""
from __future__ import annotations

import argparse
import json
import math
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

BASE_DIR = Path(__file__).resolve().parent
if str(BASE_DIR) not in sys.path:
    sys.path.insert(0, str(BASE_DIR))

from gate3_readiness_service import evaluate_gate3_readiness  # noqa: E402

DEFAULT_READINESS_STATE = BASE_DIR / "state" / "gate2_readiness_state.json"
BROKER_MODE = "paper_only"
DECISION_ACTOR = "AUTO_2PM_FALLBACK"

# Thresholds (deterministic)
DD_GUARD_ABS_PCT = 6.0
MAX_STOP_PCT = 0.0801
MAX_RISK_FRACTION_OF_NLV = 0.0076
GREEN_MIN_COMP = 0.80
YELLOW_MIN_COMP = 0.88
YELLOW_MAX_STOP_PCT = 0.065
TRIM_TARGET_PCT = 0.09
RR_NORMALIZER = 2.25
ORTHOGONAL_BONUS = 0.15
DEFAULT_MAX_APPROVALS = 2

R_RED_OR_EARNINGS = "AUTO_REJECTED_2PM_RED_OR_EARNINGS"
R_DRAWDOWN_GUARD = "AUTO_REJECTED_2PM_DRAWDOWN_GUARD"
R_RISK_BUDGET_GUARD = "AUTO_REJECTED_2PM_RISK_BUDGET_GUARD"
R_GREEN_OK = "AUTO_APPROVED_2PM_GREEN_POSITIVE_EV"
R_LOW_COMP = "AUTO_REJECTED_2PM_LOW_COMP_SCORE"
R_YELLOW_OK = "AUTO_APPROVED_2PM_YELLOW_HIGH_RR"
R_YELLOW_GUARD = "AUTO_REJECTED_2PM_YELLOW_LOSS_GUARD"
R_CLUSTER_CAP = "AUTO_REJECTED_2PM_DAILY_CLUSTER_CAP"
R_INVALID = "AUTO_REJECTED_2PM_INVALID_CANDIDATE"


class InputError(ValueError):
    pass


# ---------------------------------------------------------------------------
# Parsing helpers
# ---------------------------------------------------------------------------

def _to_float(v: Any) -> Optional[float]:
    if v is None or isinstance(v, bool):
        return None
    if isinstance(v, (int, float)):
        f = float(v)
        return None if math.isnan(f) else f
    s = str(v).strip().replace(",", "").replace("$", "")
    if not s or s.lower() in ("nan", "none", "null", "n/a"):
        return None
    try:
        f = float(s)
    except ValueError:
        return None
    return None if math.isnan(f) else f


def _to_bool(v: Any, default: bool = False) -> bool:
    if v is None:
        return default
    if isinstance(v, bool):
        return v
    if isinstance(v, (int, float)):
        return bool(v)
    s = str(v).strip().lower()
    if s in ("true", "1", "yes", "y", "t"):
        return True
    if s in ("false", "0", "no", "n", "f", ""):
        return False
    return default


def _first_present(d: Dict[str, Any], keys: Tuple[str, ...]) -> Any:
    for k in keys:
        if k in d and d[k] is not None and str(d[k]).strip() != "":
            return d[k]
    return None


def _norm_tier(v: Any) -> str:
    s = str(v or "").strip().upper()
    for t in ("GREEN", "YELLOW", "RED"):
        if t in s:
            return t
    return s


def _whole_qty(q: Optional[float]) -> Any:
    if q is None:
        return None
    return int(q) if float(q).is_integer() else q


def load_readiness_state(path: Path) -> Dict[str, Any]:
    if not path.exists():
        return {}
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def readiness_metrics(state: Dict[str, Any]) -> Dict[str, Any]:
    """Return Gate-3 metrics computed by gate3_readiness_service (read-only)."""
    nlvs = list(state.get("daily_nlvs") or [])
    if not nlvs:
        return {}
    sc = evaluate_gate3_readiness(
        as_of_date=str(state.get("as_of_date", "")),
        daily_nlvs=nlvs,
        closed_trades=list(state.get("closed_trades") or []),
        fill_slippages_bps=list(state.get("fill_slippages_bps") or []),
        ops_error_count=int(state.get("ops_error_count", 0) or 0),
    )
    return dict(sc["metrics"])  # type: ignore[arg-type]


def peak_to_trough_dd_pct(nlvs: List[float]) -> float:
    peak = float(nlvs[0])
    worst = 0.0
    for v in nlvs:
        v = float(v)
        peak = max(peak, v)
        worst = min(worst, (v / peak - 1.0) * 100.0)
    return worst


# ---------------------------------------------------------------------------
# Core decision logic
# ---------------------------------------------------------------------------

def normalize_payload(payload: Any) -> Tuple[List[Dict[str, Any]], Dict[str, Any]]:
    if isinstance(payload, list):
        return [c for c in payload], {}
    if isinstance(payload, dict):
        if "candidates" in payload:
            cands = payload.get("candidates") or []
        elif "pending_orders" in payload:
            cands = payload.get("pending_orders") or []
        elif "ticker" in payload:
            cands = [payload]
        else:
            cands = []
        if isinstance(cands, dict):
            cands = [cands]
        if not isinstance(cands, list):
            raise InputError("'candidates' must be a list")
        return list(cands), payload
    raise InputError("Input JSON must be an object or a list of candidates")


def resolve_context(
    meta: Dict[str, Any],
    candidates: List[Dict[str, Any]],
    state: Dict[str, Any],
    cli_nlv: Optional[float],
    cli_max_approvals: Optional[int],
) -> Dict[str, Any]:
    metrics = readiness_metrics(state) if state else {}
    nlvs = [float(x) for x in (state.get("daily_nlvs") or [])]

    dd = _to_float(meta.get("max_paper_dd_pct"))
    if dd is not None:
        dd_source = "payload.max_paper_dd_pct"
    elif metrics:
        dd = float(metrics["max_paper_dd_pct"])
        dd_source = "gate2_readiness_state.daily_nlvs via gate3_readiness_service"
    elif nlvs:
        dd = peak_to_trough_dd_pct(nlvs)
        dd_source = "gate2_readiness_state.daily_nlvs peak-to-trough"
    else:
        dd = 0.0
        dd_source = "default_0_no_state"

    ops = _to_float(meta.get("ops_error_count"))
    if ops is not None:
        ops_source = "payload.ops_error_count"
    elif "ops_error_count" in state:
        ops = float(state.get("ops_error_count") or 0)
        ops_source = "gate2_readiness_state.ops_error_count"
    else:
        ops = 0.0
        ops_source = "default_0_no_state"

    nlv = _to_float(cli_nlv)
    nlv_source = "cli.--nlv" if nlv is not None else None
    if nlv is None:
        nlv = _to_float(_first_present(meta, ("nlv", "nlv_close")))
        nlv_source = "payload.nlv" if nlv is not None else None
    if nlv is None and nlvs:
        nlv = nlvs[-1]
        nlv_source = "gate2_readiness_state.daily_nlvs[-1]"

    max_appr = cli_max_approvals
    if max_appr is None:
        m = _to_float(meta.get("max_approvals"))
        max_appr = int(m) if m is not None else DEFAULT_MAX_APPROVALS
    max_appr = max(0, int(max_appr))

    top_tail = meta.get("ollama_tail_verdict")
    return {
        "max_paper_dd_pct": round(float(dd), 4),
        "max_paper_dd_pct_source": dd_source,
        "ops_error_count": int(ops),
        "ops_error_count_source": ops_source,
        "nlv": nlv,
        "nlv_source": nlv_source,
        "max_approvals": max_appr,
        "top_level_ollama_tail_verdict": (str(top_tail).strip().upper() if top_tail else None),
        "readiness_as_of_date": state.get("as_of_date"),
        "readiness_paper_trading_days": metrics.get("paper_trading_days"),
    }


def evaluate_candidate(c: Dict[str, Any], idx: int, ctx: Dict[str, Any]) -> Dict[str, Any]:
    ticker = str(c.get("ticker", "")).strip().upper()
    order_id = _first_present(c, ("order_id", "signal_id"))
    action = str(c.get("action") or c.get("side") or "BUY").strip().upper()
    qty_raw = _to_float(c.get("qty"))
    ref_close = _to_float(_first_present(c, ("ref_close", "limit_px", "limit_price")))
    stop_px = _to_float(_first_present(c, ("stop_px", "stop_ref", "stop_price")))
    risk_tier = _norm_tier(_first_present(c, ("risk_tier", "risk_badge", "badge")))
    slot_tier = str(c.get("slot_tier") or "BASE_1_4").strip().upper()
    comp = _to_float(_first_present(c, ("comp_score", "composite_score")))
    if comp is not None and comp > 1.0 + 1e-9 and comp <= 100.0:
        comp = comp / 100.0  # sheet composite_score stored as 0–100
    earnings = _to_bool(c.get("earnings_within_5d"), False)
    tail_raw = c.get("ollama_tail_verdict", None)
    if tail_raw is None or str(tail_raw).strip() == "":
        tail_raw = ctx.get("top_level_ollama_tail_verdict")
    tail = str(tail_raw).strip().upper() if tail_raw not in (None, "") else None

    nlv = ctx.get("nlv")
    nlv_src = ctx.get("nlv_source")
    if nlv is None:
        nlv = _to_float(c.get("nlv"))
        nlv_src = "candidate.nlv" if nlv is not None else None

    if ref_close is not None and ref_close > 0 and stop_px is not None:
        stop_pct = (ref_close - stop_px) / ref_close
    else:
        stop_pct = 1.0
    rr_trim = (TRIM_TARGET_PCT / stop_pct) if stop_pct > 0 else None
    ev_score = None
    if comp is not None and rr_trim is not None:
        ev_score = round(
            0.50 * comp
            + 0.35 * min(1.0, rr_trim / RR_NORMALIZER)
            + (ORTHOGONAL_BONUS if slot_tier == "ORTHOGONAL_5_6" else 0.0),
            4,
        )
    risk_usd = (
        (ref_close - stop_px) * qty_raw
        if (ref_close is not None and stop_px is not None and qty_raw is not None)
        else None
    )

    decision = "REJECT"
    reason = R_INVALID
    detail = ""

    if not ticker:
        reason, detail = R_INVALID, "missing ticker"
    elif action != "BUY":
        reason, detail = R_INVALID, f"unsupported action {action} (auto-fallback decides BUY entries only)"
    # a) RED tier or earnings within 5 sessions
    elif risk_tier == "RED" or earnings:
        reason = R_RED_OR_EARNINGS
        detail = "risk_tier=RED" if risk_tier == "RED" else "earnings_within_5d=true"
        if risk_tier == "RED" and earnings:
            detail = "risk_tier=RED and earnings_within_5d=true"
    # b) portfolio drawdown / ops guard
    elif abs(float(ctx["max_paper_dd_pct"])) >= DD_GUARD_ABS_PCT or int(ctx["ops_error_count"]) > 0:
        reason = R_DRAWDOWN_GUARD
        detail = f"max_paper_dd_pct={ctx['max_paper_dd_pct']}, ops_error_count={ctx['ops_error_count']}"
    # c) per-order risk budget guard
    elif (
        qty_raw is None
        or qty_raw <= 0
        or ref_close is None
        or ref_close <= 0
        or stop_px is None
        or stop_pct <= 0
        or stop_pct > MAX_STOP_PCT
        or nlv is None
        or nlv <= 0
        or (risk_usd is not None and risk_usd > MAX_RISK_FRACTION_OF_NLV * nlv + 1e-9)
    ):
        reason = R_RISK_BUDGET_GUARD
        if qty_raw is None or qty_raw <= 0:
            detail = f"qty={qty_raw}"
        elif ref_close is None or ref_close <= 0:
            detail = f"ref_close={ref_close}"
        elif stop_px is None or stop_pct <= 0:
            detail = f"invalid stop_px={stop_px}"
        elif stop_pct > MAX_STOP_PCT:
            detail = f"stop_pct={stop_pct:.4f} > {MAX_STOP_PCT}"
        elif nlv is None or nlv <= 0:
            detail = "nlv unavailable"
        else:
            detail = f"risk_usd={risk_usd:.2f} > {MAX_RISK_FRACTION_OF_NLV}*nlv={MAX_RISK_FRACTION_OF_NLV * nlv:.2f}"
    elif comp is None:
        reason, detail = R_INVALID, "missing comp_score"
    elif risk_tier == "GREEN":
        if comp >= GREEN_MIN_COMP:
            decision, reason = "APPROVE", R_GREEN_OK
        else:
            reason, detail = R_LOW_COMP, f"comp_score={comp:.4f} < {GREEN_MIN_COMP}"
    elif risk_tier == "YELLOW":
        fails = []
        if comp < YELLOW_MIN_COMP:
            fails.append(f"comp_score={comp:.4f} < {YELLOW_MIN_COMP}")
        if stop_pct > YELLOW_MAX_STOP_PCT + 1e-12:
            fails.append(f"stop_pct={stop_pct:.4f} > {YELLOW_MAX_STOP_PCT}")
        if tail != "LOW_DOWNSIDE_TAIL":
            fails.append(f"ollama_tail_verdict={tail}")
        if not fails:
            decision, reason = "APPROVE", R_YELLOW_OK
        else:
            reason, detail = R_YELLOW_GUARD, "; ".join(fails)
    else:
        reason, detail = R_INVALID, f"unknown risk_tier '{risk_tier}'"

    return {
        "input_index": idx,
        "order_id": order_id,
        "ticker": ticker,
        "action": action,
        "decision": decision,
        "reason_code": reason,
        "reason_detail": detail,
        "decision_actor": DECISION_ACTOR,
        "qty": _whole_qty(qty_raw),
        "limit_px": ref_close,
        "ref_close": ref_close,
        "stop_px": stop_px,
        "risk_tier": risk_tier,
        "slot_tier": slot_tier,
        "comp_score": comp,
        "earnings_within_5d": earnings,
        "ollama_tail_verdict": tail,
        "stop_pct": round(stop_pct, 6),
        "rr_trim": round(rr_trim, 4) if rr_trim is not None else None,
        "risk_usd": round(risk_usd, 2) if risk_usd is not None else None,
        "nlv_used": nlv,
        "nlv_source": nlv_src,
        "ev_score": ev_score,
        "target_us_open_date": c.get("target_us_open_date"),
        "eligible_before_cluster_cap": decision == "APPROVE",
    }


def decide(payload: Any, state: Dict[str, Any], cli_nlv: Optional[float] = None,
           cli_max_approvals: Optional[int] = None) -> Dict[str, Any]:
    candidates, meta = normalize_payload(payload)
    ctx = resolve_context(meta, candidates, state, cli_nlv, cli_max_approvals)
    decisions = [evaluate_candidate(c if isinstance(c, dict) else {}, i, ctx) for i, c in enumerate(candidates)]

    eligible = [d for d in decisions if d["decision"] == "APPROVE"]
    eligible.sort(key=lambda d: (-(d["ev_score"] if d["ev_score"] is not None else -1e9),
                                 -(d["comp_score"] if d["comp_score"] is not None else -1e9),
                                 d["ticker"], d["input_index"]))
    cap = int(ctx["max_approvals"])
    for rank, d in enumerate(eligible, start=1):
        d["ev_rank"] = rank
        if rank > cap:
            d["decision"] = "REJECT"
            d["reason_code"] = R_CLUSTER_CAP
            d["reason_detail"] = f"ev_rank={rank} exceeds daily auto-approval cap {cap}"

    approved = [d for d in eligible if d["decision"] == "APPROVE"]
    rejected = [d for d in decisions if d["decision"] == "REJECT"]
    dry_run = _to_bool(meta.get("dry_run"), False) if meta else False

    guard_context = {
        "max_paper_dd_pct": ctx["max_paper_dd_pct"],
        "max_paper_dd_pct_source": ctx["max_paper_dd_pct_source"],
        "drawdown_guard_threshold_abs_pct": DD_GUARD_ABS_PCT,
        "ops_error_count": ctx["ops_error_count"],
        "ops_error_count_source": ctx["ops_error_count_source"],
        "nlv": ctx["nlv"],
        "nlv_source": ctx["nlv_source"],
        "max_stop_pct": MAX_STOP_PCT,
        "max_risk_fraction_of_nlv": MAX_RISK_FRACTION_OF_NLV,
        "max_approvals_per_day": cap,
        "readiness_as_of_date": ctx["readiness_as_of_date"],
        "readiness_paper_trading_days": ctx["readiness_paper_trading_days"],
    }
    return {
        "broker_mode": BROKER_MODE,
        "decision_actor": DECISION_ACTOR,
        "dry_run": dry_run,
        "target_us_open_date": meta.get("target_us_open_date") if meta else None,
        "guard_context": guard_context,
        "summary": {
            "candidates": len(decisions),
            "approved": len(approved),
            "rejected": len(rejected),
            "approved_tickers": [d["ticker"] for d in approved],
            "rejected_tickers": [d["ticker"] for d in rejected],
        },
        "decisions": decisions,
        "approved": approved,
        "rejected": rejected,
    }


def parse_args(argv: Optional[List[str]] = None) -> argparse.Namespace:
    p = argparse.ArgumentParser(description="Book B Gate 2 14:00 HKT auto-fallback decider (paper_only, no orders).")
    p.add_argument("--candidates-json", type=str, default=None,
                   help="Path to candidates JSON (object or bare list). Omit or '-' to read stdin.")
    p.add_argument("--readiness-state", type=str, default=str(DEFAULT_READINESS_STATE),
                   help="Path to gate2_readiness_state.json (read-only).")
    p.add_argument("--nlv", type=float, default=None, help="Optional NLV override.")
    p.add_argument("--max-approvals", type=int, default=None,
                   help=f"Daily auto-approval cap (default {DEFAULT_MAX_APPROVALS}).")
    p.add_argument("--compact", action="store_true", help="Print compact single-line JSON.")
    return p.parse_args(argv)


def main(argv: Optional[List[str]] = None) -> int:
    args = parse_args(argv)
    try:
        if args.candidates_json and args.candidates_json != "-":
            raw = Path(args.candidates_json).read_text(encoding="utf-8")
        else:
            raw = sys.stdin.read()
        if not raw.strip():
            raise InputError("empty input JSON")
        payload = json.loads(raw)
        state = load_readiness_state(Path(args.readiness_state))
        out = decide(payload, state, cli_nlv=args.nlv, cli_max_approvals=args.max_approvals)
    except (InputError, json.JSONDecodeError, OSError, ValueError) as exc:
        err = {"broker_mode": BROKER_MODE, "decision_actor": DECISION_ACTOR, "error": f"{type(exc).__name__}: {exc}"}
        print(json.dumps(err, ensure_ascii=False))
        return 2
    print(json.dumps(out, indent=None if args.compact else 2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())

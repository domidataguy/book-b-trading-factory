#!/usr/bin/env python3
"""
Book B — Pre-Jan-8-2027 Coursework Evidence Snapshot Exporter.

Writes (atomically, as bookb):
  /opt/book-b/state/jan8_homework_snapshot.json
  /opt/book-b/state/jan8_homework_summary.md

Sections:
  1. Cumulative finalized US sessions 2026-12-23 .. 2027-01-07 (target 10 sessions) + 2027-01-01 holiday-skip proof,
     daily NLV vs QQQ and SGOV cash-sweep baselines, peak-to-trough drawdown.
  2. Weekly W-FRI Top-12 leadership rotation: 2026-12-24 vs 2026-12-31.
  3. Signal / order / open-position mark-to-market table by decision_actor, risk_tier, slot_tier,
     entry-fill slippage_bps vs the 15 bps Gate-1 budget, realized + unrealized PnL.
  4. Gate-3 real-money readiness scorecard (via gate3_readiness_service.evaluate_gate3_readiness).

Safety: read-only everywhere except the two output files. Broker access is GET-only against
Alpaca Paper (paper-api.alpaca.markets) and verifies the account against ALPACA_EXPECTED_ACCOUNT when configured. Never places orders.
Never prints secrets from /opt/book-b/.env.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import sys
import tempfile
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple
from zoneinfo import ZoneInfo

import pandas as pd
import requests

BASE_DIR = Path(__file__).resolve().parent
if str(BASE_DIR) not in sys.path:
    sys.path.insert(0, str(BASE_DIR))

from gate1_ab_backtest import load_and_prepare_market_data  # noqa: E402
from gate3_readiness_service import evaluate_gate3_readiness  # noqa: E402
from gate2_daily_scan import (  # noqa: E402  (calendar helpers only; no writes on import)
    is_nyse_trading_day,
    is_w_fri_period_end_trading_day,
    load_dotenv,
)

STATE_DIR = BASE_DIR / "state"
DATA_DIR = BASE_DIR / "data"
ENV_PATH = BASE_DIR / ".env"
STOCKS_CSV = STATE_DIR / "book_b_96_stocks_daily_10y_listed_only_cleaned.csv"
BENCH_CSV = STATE_DIR / "book_b_regime_benchmarks_daily.csv"
CASH_SWEEP_CSV = DATA_DIR / "book_b_cash_sweep_etfs_daily.csv"
POSITIONS_META = STATE_DIR / "positions_meta.json"

PAPER_HOST = "paper-api.alpaca.markets"
BROKER_MODE = "paper_only"

WINDOW_START = date(2026, 12, 23)
WINDOW_END = date(2027, 1, 7)
HOLIDAY = date(2027, 1, 1)
TARGET_SESSIONS = 10
BASELINE_NLV = 31931.75
SLIPPAGE_BUDGET_BPS = 15.0
SGOV_FALLBACK_ANNUAL = 0.0435

# Gate-1 OOS Graph V1.2 baseline constants (Live Paper vs Gate-1 parity)
G1_CAGR_PCT = 14.91
G1_DAILY_DRIFT_PCT = 0.0552
G1_DAILY_SIGMA_PCT = 0.938
G1_MAX_DD_PCT = -16.45
G1_GATE2_DD_CAP_PCT = -8.0
G1_SLIPPAGE_CAP_BPS = 15.0
G1_AVG_INVESTED_PCT = 38.57
G1_PF = 1.61
G1_WIN_RATE_PCT = 48.75
  # midpoint of the 4.2-4.5% annualized fallback band
HKT = ZoneInfo("Asia/Hong_Kong")
ET = ZoneInfo("America/New_York")


def _warn(msg: str) -> None:
    print(f"[export_homework_snapshot] {msg}", file=sys.stderr)


def atomic_write_text(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(prefix=path.name + ".tmp.", dir=str(path.parent))
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            f.write(text)
            f.flush()
            os.fsync(f.fileno())
        os.chmod(tmp, 0o644)
        os.replace(tmp, path)
    except Exception:
        if os.path.exists(tmp):
            os.unlink(tmp)
        raise


def read_json(path: Path, default: Any) -> Any:
    if not path.exists():
        return default
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def to_float(v: Any) -> Optional[float]:
    if v is None or isinstance(v, bool):
        return None
    if isinstance(v, (int, float)):
        return None if pd.isna(v) else float(v)
    s = str(v).strip().replace(",", "").replace("$", "").replace("%", "")
    if not s or s.lower() in ("nan", "none", "null", "n/a", "inf"):
        return None
    try:
        return float(s)
    except ValueError:
        return None


def parse_date(v: Any) -> Optional[date]:
    if v is None:
        return None
    s = str(v).strip()
    if not s:
        return None
    m = re.match(r"^(\d{4})-(\d{2})-(\d{2})", s)
    if m:
        try:
            return date(int(m.group(1)), int(m.group(2)), int(m.group(3)))
        except ValueError:
            return None
    m = re.match(r"^(\d{4})(\d{2})(\d{2})", s)
    if m:
        try:
            return date(int(m.group(1)), int(m.group(2)), int(m.group(3)))
        except ValueError:
            return None
    for fmt_ in ("%m/%d/%Y", "%Y/%m/%d"):
        try:
            return datetime.strptime(s[:10], fmt_).date()
        except ValueError:
            continue
    return None


def trading_sessions(start: date, end: date) -> List[date]:
    out = []
    d = start
    while d <= end:
        if is_nyse_trading_day(d):
            out.append(d)
        d += timedelta(days=1)
    return out


def rows_to_records(rows: Any, header_hint: Optional[List[str]] = None) -> List[Dict[str, Any]]:
    """Accept list-of-dicts, list-of-lists (optionally with header row), or {"values": [[...]]}."""
    if rows is None:
        return []
    if isinstance(rows, dict):
        if "values" in rows:
            rows = rows["values"]
        else:
            return [rows]
    if not isinstance(rows, list) or not rows:
        return []
    if all(isinstance(r, dict) for r in rows):
        return [dict(r) for r in rows]
    lists = [list(r) if isinstance(r, (list, tuple)) else [r] for r in rows]
    first = [str(x).strip().lower() for x in lists[0]]
    known = {"signal_id", "trading_date", "date", "ticker", "timestamp", "timestamp_hkt", "as_of_date", "event", "action"}
    if any(h in known for h in first):
        header = first
        body = lists[1:]
    elif header_hint:
        header = header_hint
        body = lists
    else:
        header = [f"col_{i}" for i in range(max(len(r) for r in lists))]
        body = lists
    recs = []
    for r in body:
        rec = {header[i] if i < len(header) else f"col_{i}": (r[i] if i < len(r) else "") for i in range(len(r))}
        recs.append(rec)
    return recs


DAILY_ORDERS_HEADER = [
    "signal_id", "created_at_hkt", "valid_for_date", "book", "leg_type", "ticker", "side", "qty",
    "order_type", "limit_price", "stop_ref", "reason_zh_hk", "status", "exec_note", "slot_tier",
    "min_hops", "graph_reason_code", "target_us_open_date", "decision_actor", "risk_tier",
    "reason_code", "ev_score", "telegram_message_id",
]
GROK_LOG_HEADER = [
    "timestamp_hkt", "trigger_source", "action", "signal_id", "summary", "detail_zh_hk",
    "broker_impact", "sheets_touched", "changed", "status",
]


def g(rec: Dict[str, Any], *keys: str) -> Any:
    low = {str(k).strip().lower(): v for k, v in rec.items()}
    for k in keys:
        v = low.get(k.lower())
        if v is not None and str(v).strip() != "":
            return v
    return None


def fetch_broker_readonly() -> Dict[str, Any]:
    env = load_dotenv(ENV_PATH)
    base = env["ALPACA_PAPER_URL"].rstrip("/")
    if PAPER_HOST not in base:
        raise RuntimeError("ALPACA_PAPER_URL is not the Alpaca Paper endpoint; refusing (paper_only lock).")
    headers = {
        "APCA-API-KEY-ID": env["APCA_API_KEY_ID"],
        "APCA-API-SECRET-KEY": env["APCA_API_SECRET_KEY"],
        "Accept": "application/json",
    }
    with requests.Session() as s:
        a = s.get(f"{base}/v2/account", headers=headers, timeout=20)
        if a.status_code != 200:
            raise RuntimeError(f"Alpaca /v2/account failed (HTTP {a.status_code})")
        acct = a.json()
        expected_acct = (env.get("ALPACA_EXPECTED_ACCOUNT") or os.environ.get("ALPACA_EXPECTED_ACCOUNT") or "").strip()
        if expected_acct and not expected_acct.startswith(("YOUR_", "REPLACE_")) and str(acct.get("account_number", "")) != expected_acct:
            raise RuntimeError("Alpaca paper account_number mismatch; refusing.")
        p = s.get(f"{base}/v2/positions", headers=headers, timeout=20)
        if p.status_code != 200:
            raise RuntimeError(f"Alpaca /v2/positions failed (HTTP {p.status_code})")
        positions = p.json()

    sgov = None
    equities = []
    for pos in positions:
        sym = str(pos.get("symbol", "")).upper()
        item = {
            "ticker": sym,
            "qty": to_float(pos.get("qty")),
            "avg_entry_price": to_float(pos.get("avg_entry_price")),
            "current_price": to_float(pos.get("current_price")),
            "market_value": to_float(pos.get("market_value")),
            "unrealized_pl": to_float(pos.get("unrealized_pl")),
            "unrealized_plpc": to_float(pos.get("unrealized_plpc")),
        }
        if sym == "SGOV":
            sgov = item
        else:
            equities.append(item)
    cash = to_float(acct.get("cash")) or 0.0
    sgov_mv = (sgov or {}).get("market_value") or 0.0
    eq_mv = sum((e["market_value"] or 0.0) for e in equities)
    return {
        "source": "alpaca_paper_live_readonly",
        "account_number": str(acct.get("account_number")),
        "account_status": str(acct.get("status", "")),
        "broker_equity_usd": to_float(acct.get("equity")),
        "settled_cash_usd": round(cash, 2),
        "sgov_cash_sweep": sgov,
        "sgov_market_value": round(sgov_mv, 2),
        "liquid_cash_usd": round(cash + sgov_mv, 2),
        "open_equity_positions": equities,
        "equity_market_value": round(eq_mv, 2),
        "nlv_live_usd": round(cash + sgov_mv + eq_mv, 2),
    }


def build_section1(state: Dict[str, Any], sheet: Dict[str, Any], broker: Optional[Dict[str, Any]],
                   today_et: date) -> Dict[str, Any]:
    synced = sorted({d for d in (parse_date(x) for x in (state.get("synced_dates") or [])) if d})
    nlvs = [float(x) for x in (state.get("daily_nlvs") or [])]
    baseline = nlvs[0] if nlvs else BASELINE_NLV

    nlv_by_date: Dict[date, float] = {}
    for i, d in enumerate(synced):
        if i + 1 < len(nlvs):
            nlv_by_date[d] = nlvs[i + 1]

    sheet_nlv: Dict[date, float] = {}
    for r in rows_to_records(sheet.get("account_state")):
        d = parse_date(g(r, "trading_date", "as_of_date", "date", "as_of", "col_0"))
        v = to_float(g(r, "nlv", "nlv_close", "nlv_usd", "col_1"))
        if d and v and WINDOW_START <= d <= WINDOW_END and d not in sheet_nlv:
            sheet_nlv[d] = v

    expected = trading_sessions(WINDOW_START, WINDOW_END)
    latest_synced = max(synced) if synced else None

    if BENCH_CSV.exists():
        bench = pd.read_csv(BENCH_CSV)
    else:
        bench = pd.DataFrame({"Date": pd.Series(dtype="datetime64[ns]"), "ticker": pd.Series(dtype=str), "Close": pd.Series(dtype=float)})
    bench["Date"] = pd.to_datetime(bench["Date"]).dt.date
    qqq = bench[bench["ticker"].astype(str).str.upper() == "QQQ"].set_index("Date")["Close"].astype(float).sort_index()
    pre = qqq[qqq.index < WINDOW_START]
    qqq_base_date = pre.index[-1] if len(pre) else None
    qqq_base = float(pre.iloc[-1]) if len(pre) else None

    if CASH_SWEEP_CSV.exists():
        cs = pd.read_csv(CASH_SWEEP_CSV)
    else:
        cs = pd.DataFrame({"Date": pd.Series(dtype="datetime64[ns]"), "ticker": pd.Series(dtype=str), "Adj_Close": pd.Series(dtype=float), "daily_total_return": pd.Series(dtype=float)})
    cs["Date"] = pd.to_datetime(cs["Date"]).dt.date
    sg = cs[cs["ticker"].astype(str).str.upper() == "SGOV"].sort_values("Date")
    sg_adj = sg.set_index("Date")["Adj_Close"].astype(float)
    sg_last_date = sg_adj.index[-1] if len(sg_adj) else None
    trail = sg["daily_total_return"].astype(float).tail(60)
    trailing_ann = float((1.0 + trail.mean()) ** 252 - 1.0) if len(trail) else None
    fallback_ann = SGOV_FALLBACK_ANNUAL
    sg_pre = sg_adj[sg_adj.index < WINDOW_START]
    sg_base_date = sg_pre.index[-1] if len(sg_pre) else None

    def sgov_index(d: Optional[date]) -> Tuple[Optional[float], str]:
        if d is None or sg_base_date is None:
            return None, "unavailable"
        if d in sg_adj.index:
            return float(sg_adj.loc[d] / sg_adj.loc[sg_base_date]), "csv_adj_close"
        prior = sg_adj[sg_adj.index <= d]
        if not len(prior):
            return None, "unavailable"
        anchor_d = prior.index[-1]
        factor = float(prior.iloc[-1] / sg_adj.loc[sg_base_date])
        days = (d - anchor_d).days
        factor *= (1.0 + fallback_ann) ** (days / 365.25)
        return factor, f"csv_to_{anchor_d.isoformat()}+annualized_{fallback_ann:.4f}_accrual"

    base_sgov_factor, _ = sgov_index(qqq_base_date)

    series: List[Dict[str, Any]] = [{
        "label": "BASELINE",
        "trading_date": qqq_base_date.isoformat() if qqq_base_date else None,
        "session_no": 0,
        "nlv_usd": round(baseline, 2),
        "nlv_source": "gate2_readiness_state.daily_nlvs[0] (2026-12-23 pre-scan baseline)",
        "nlv_return_pct": 0.0,
        "qqq_close": round(qqq_base, 4) if qqq_base else None,
        "qqq_return_pct": 0.0,
        "sgov_baseline_return_pct": 0.0,
        "sgov_source": "baseline",
        "excess_vs_qqq_pct": 0.0,
        "excess_vs_sgov_pct": 0.0,
        "drawdown_from_peak_pct": 0.0,
        "status": "BASELINE",
    }]
    peak = baseline
    worst_dd = 0.0
    completed = 0
    for n, d in enumerate(expected, start=1):
        nlv = nlv_by_date.get(d)
        src = "gate2_readiness_state" if nlv is not None else None
        if nlv is None and d in sheet_nlv:
            nlv, src = sheet_nlv[d], "sheet_account_state"
        qclose = float(qqq.loc[d]) if d in qqq.index else None
        qret = ((qclose / qqq_base) - 1.0) * 100.0 if (qclose and qqq_base) else None
        sf, ssrc = sgov_index(d)
        sret = ((sf / base_sgov_factor) - 1.0) * 100.0 if (sf and base_sgov_factor) else None
        row: Dict[str, Any] = {
            "label": f"DAY_{n}",
            "trading_date": d.isoformat(),
            "session_no": n,
            "nlv_usd": round(nlv, 2) if nlv is not None else None,
            "nlv_source": src,
        }
        nret: Optional[float] = None
        if nlv is not None:
            completed += 1
            peak = max(peak, nlv)
            dd = (nlv / peak - 1.0) * 100.0
            worst_dd = min(worst_dd, dd)
            nret = (nlv / baseline - 1.0) * 100.0
            row.update({"nlv_return_pct": round(nret, 4), "drawdown_from_peak_pct": round(dd, 4), "status": "FINALIZED"})
        else:
            row.update({
                "nlv_return_pct": None,
                "drawdown_from_peak_pct": None,
                "status": "PENDING_FUTURE_SESSION" if (latest_synced is None or d > latest_synced) else "MISSING_SYNC",
            })
        row.update({
            "qqq_close": round(qclose, 4) if qclose else None,
            "qqq_return_pct": round(qret, 4) if qret is not None else None,
            "sgov_baseline_return_pct": round(sret, 4) if sret is not None else None,
            "sgov_source": ssrc,
            "excess_vs_qqq_pct": round(nret - qret, 4) if (nret is not None and qret is not None) else None,
            "excess_vs_sgov_pct": round(nret - sret, 4) if (nret is not None and sret is not None) else None,
        })
        series.append(row)

    g3_dd = None
    if nlvs:
        g3_dd = evaluate_gate3_readiness(
            as_of_date=str(state.get("as_of_date", "")),
            daily_nlvs=nlvs,
            closed_trades=list(state.get("closed_trades") or []),
            fill_slippages_bps=list(state.get("fill_slippages_bps") or []),
            ops_error_count=int(state.get("ops_error_count", 0) or 0),
        )["metrics"]["max_paper_dd_pct"]  # type: ignore[index]

    holiday_in_synced = HOLIDAY in synced
    holiday_in_sheet = HOLIDAY in sheet_nlv
    if holiday_in_synced or holiday_in_sheet:
        holiday_status = "VIOLATION_HOLIDAY_RECORDED"
    elif today_et > HOLIDAY or (latest_synced is not None and latest_synced > HOLIDAY):
        holiday_status = "CONFIRMED_SKIPPED"
    else:
        holiday_status = "SCHEDULED_HOLIDAY_SKIP_GUARD_ACTIVE"

    skip_rows = []
    for r in rows_to_records(sheet.get("grok_activity_log"), GROK_LOG_HEADER):
        blob = json.dumps(r, ensure_ascii=False)
        if "SKIP_HOLIDAY_OR_ALREADY_RAN" in blob:
            skip_rows.append({k: r[k] for k in list(r)[:4]})

    unexpected = [d.isoformat() for d in synced if d not in expected and WINDOW_START <= d <= WINDOW_END]

    return {
        "window": {"start": WINDOW_START.isoformat(), "end": WINDOW_END.isoformat(),
                   "target_sessions": TARGET_SESSIONS,
                   "expected_sessions": [d.isoformat() for d in expected],
                   "expected_session_count": len(expected)},
        "finalized_sessions_recorded": completed,
        "progress": f"{completed}/{TARGET_SESSIONS}",
        "latest_synced_session": latest_synced.isoformat() if latest_synced else None,
        "baseline_nlv_usd": round(baseline, 2),
        "latest_nlv_usd": round(nlvs[-1], 2) if nlvs else None,
        "cumulative_return_pct": round((nlvs[-1] / baseline - 1.0) * 100.0, 4) if nlvs else None,
        "max_drawdown_pct_window": round(worst_dd, 4),
        "max_paper_dd_pct_gate3_evaluator": g3_dd,
        "qqq_baseline": {"date": qqq_base_date.isoformat() if qqq_base_date else None, "close": qqq_base},
        "sgov_baseline": {
            "csv_last_date": sg_last_date.isoformat() if sg_last_date else None,
            "baseline_date": sg_base_date.isoformat() if sg_base_date else None,
            "trailing_60d_annualized_pct": round(trailing_ann * 100.0, 3) if trailing_ann is not None else None,
            "fallback_annualized_pct": round(fallback_ann * 100.0, 3),
            "live_sgov_price": ((broker or {}).get("sgov_cash_sweep") or {}).get("current_price"),
            "live_sgov_qty": ((broker or {}).get("sgov_cash_sweep") or {}).get("qty"),
        },
        "daily_series": series,
        "holiday_skip_2027_01_01": {
            "date": HOLIDAY.isoformat(),
            "is_nyse_trading_day": is_nyse_trading_day(HOLIDAY),
            "present_in_synced_dates": holiday_in_synced,
            "present_in_sheet_account_state": holiday_in_sheet,
            "status": holiday_status,
            "skip_log_rows_found": len(skip_rows),
            "skip_log_rows": skip_rows[:10],
        },
        "synced_dates": [d.isoformat() for d in synced],
        "unexpected_non_session_dates": unexpected,
        "daily_nlvs_raw": nlvs,
        "nlv_alignment_ok": len(nlvs) == len(synced) + 1,
    }


def top12_on(data: Dict[str, Any], dt: pd.Timestamp) -> List[Dict[str, Any]]:
    c, sma50, rs20, rs60 = data["c"], data["sma50"], data["rs20"], data["rs60"]
    comp = 0.55 * rs20.loc[dt].rank(pct=True) + 0.45 * rs60.loc[dt].rank(pct=True)
    row_c, row_s50 = c.loc[dt], sma50.loc[dt]
    elig = comp[(row_c >= 0.97 * row_s50) & row_c.notna() & row_s50.notna()]
    top = elig.nlargest(12)
    return [{"rank": i, "ticker": str(t), "comp_score": round(float(v), 6)} for i, (t, v) in enumerate(top.items(), 1)]


def build_section2(top12_state: Dict[str, Any]) -> Dict[str, Any]:
    if STOCKS_CSV.exists() and BENCH_CSV.exists():
        data = load_and_prepare_market_data(STOCKS_CSV, BENCH_CSV)
        idx = data["c"].index
        last_bar = idx.max().date()
    else:
        data = None
        idx = pd.DatetimeIndex([])
        last_bar = None

    def snap(d: date) -> Dict[str, Any]:
        ts = pd.Timestamp(d)
        base = {"rebalance_date": d.isoformat(), "is_w_fri_period_end": is_w_fri_period_end_trading_day(d)}
        if data is None or ts not in idx:
            return {**base, "status": "PENDING_CLOSE_NOT_SYNCED", "tickers": [], "leaders": []}
        leaders = top12_on(data, ts)
        return {**base, "status": "COMPUTED", "tickers": [x["ticker"] for x in leaders], "leaders": leaders}

    a = snap(date(2026, 12, 24))
    b = snap(date(2026, 12, 31))
    persisted = {
        "rebalance_date": top12_state.get("rebalance_date"),
        "as_of_date": top12_state.get("as_of_date"),
        "tickers": list(top12_state.get("tickers") or []),
    }
    persisted["matches_computed_2026_12_24"] = (
        (set(persisted["tickers"]) == set(a.get("tickers") or []))
        if (persisted["rebalance_date"] == "2026-12-24" and a.get("status") == "COMPUTED") else None
    )

    rotation: Dict[str, Any]
    if a.get("status") == "COMPUTED" and b.get("status") == "COMPUTED":
        sa, sb = a["tickers"], b["tickers"]
        rotation = {
            "status": "COMPUTED",
            "retained": [t for t in sb if t in sa],
            "added": [t for t in sb if t not in sa],
            "dropped": [t for t in sa if t not in sb],
            "rank_changes": [
                {"ticker": t, "rank_2026_12_24": sa.index(t) + 1, "rank_2026_12_31": sb.index(t) + 1}
                for t in sb if t in sa
            ],
        }
    else:
        rotation = {"status": "PENDING_2026_12_31_CLOSE", "retained": [], "added": [], "dropped": [], "rank_changes": []}

    return {
        "state_csv_last_bar": last_bar.isoformat() if last_bar else None,
        "persisted_top12_state": persisted,
        "top12_2026_12_24": a,
        "top12_2026_12_31": b,
        "rotation": rotation,
        "method": "comp_score = 0.55*rank_pct(rs20) + 0.45*rank_pct(rs60), Close >= 0.97*SMA50, nlargest(12); indicators via gate1_ab_backtest.load_and_prepare_market_data",
    }


def badge_from_reason(reason: Any) -> Optional[str]:
    s = str(reason or "")
    if "\U0001F7E2" in s:
        return "GREEN"
    if "\U0001F7E1" in s:
        return "YELLOW"
    if "\U0001F534" in s:
        return "RED"
    for t in ("GREEN", "YELLOW", "RED"):
        if t in s.upper():
            return t
    return None


def slippage_from_note(note: Any) -> Optional[float]:
    m = re.search(r"slippage_bps\s*[=:]\s*(-?\d+(?:\.\d+)?)", str(note or ""), re.I)
    return float(m.group(1)) if m else None


def fill_from_note(note: Any) -> Optional[float]:
    m = re.search(r"FILLED\s*@\s*\$?\s*(\d+(?:\.\d+)?)", str(note or ""), re.I)
    return float(m.group(1)) if m else None


def build_section3(state: Dict[str, Any], sheet: Dict[str, Any], broker: Optional[Dict[str, Any]],
                   positions_meta: Dict[str, Any]) -> Dict[str, Any]:
    orders = rows_to_records(sheet.get("daily_orders"), DAILY_ORDERS_HEADER)
    pool = rows_to_records(sheet.get("candidate_pool"))
    comp_by_ticker: Dict[str, float] = {}
    for r in pool:
        t = str(g(r, "ticker", "col_0") or "").upper()
        if t:
            cv = to_float(g(r, "composite_score", "comp_score", "col_9"))
            if cv is not None:
                comp_by_ticker[t] = cv / 100.0 if cv > 1.0 else cv

    live_eq = {p["ticker"]: p for p in ((broker or {}).get("open_equity_positions") or [])}
    table: List[Dict[str, Any]] = []
    excluded: List[Dict[str, Any]] = []
    for r in orders:
        ticker = str(g(r, "ticker", "col_5") or "").upper()
        sid = str(g(r, "signal_id", "order_id", "col_0") or "")
        if not ticker and not sid:
            continue
        status = str(g(r, "status", "col_12") or "").upper()
        note = g(r, "exec_note", "col_13")
        blob = (sid + " " + status + " " + str(note or "") + " " + str(g(r, "leg_type", "col_4") or "")).upper()
        if ticker == "SGOV" or "-TEST-" in blob or "DRY_RUN" in blob or "LEGACY" in blob:
            excluded.append({"signal_id": sid, "ticker": ticker, "status": status})
            continue
        actor_raw = str(g(r, "decision_actor") or "").upper()
        if actor_raw and actor_raw != "PENDING":
            actor = actor_raw
        elif status == "PENDING_APPROVAL" or actor_raw == "PENDING":
            actor = "PENDING"
        elif "AUTO_2PM" in blob or status.startswith("AUTO_"):
            actor = "AUTO_2PM_FALLBACK"
        elif status in ("APPROVED", "SUBMITTED", "SUBMITTED_PAPER", "FILLED", "REJECTED", "EXPIRED"):
            actor = "HUMAN_OR_LEGACY_UNSPECIFIED"
        else:
            actor = "UNSPECIFIED"
        risk = str(g(r, "risk_tier", "risk_badge") or "").upper() or badge_from_reason(g(r, "reason_zh_hk", "col_11"))
        limit_px = to_float(g(r, "limit_price", "limit_px", "col_9"))
        ref_close = to_float(g(r, "ref_close"))
        fill_px = to_float(g(r, "fill_price", "filled_avg_price", "avg_fill_price")) or fill_from_note(note)
        slip = to_float(g(r, "slippage_bps", "fill_slippage_bps"))
        if slip is None:
            slip = slippage_from_note(note)
        side = str(g(r, "side", "action", "col_6") or "BUY").upper()
        if slip is None and fill_px and ref_close:
            slip = ((fill_px / ref_close) - 1.0) * 1e4 * (1 if side == "BUY" else -1)
        qty = to_float(g(r, "qty", "col_7"))
        lp = live_eq.get(ticker)
        meta = positions_meta.get(ticker, {}) if isinstance(positions_meta, dict) else {}
        sd = parse_date(sid) or parse_date(g(r, "created_at_hkt", "col_1"))
        table.append({
            "signal_id": sid,
            "signal_date": sd.isoformat() if sd else None,
            "valid_for_date": str(g(r, "valid_for_date", "col_2") or ""),
            "target_us_open_date": str(g(r, "target_us_open_date") or ""),
            "ticker": ticker,
            "side": side,
            "qty": qty,
            "limit_price": limit_px,
            "ref_close": ref_close,
            "stop_px": to_float(g(r, "stop_ref", "stop_px", "col_10")),
            "status": status,
            "decision_actor": actor,
            "risk_tier": risk,
            "slot_tier": str(g(r, "slot_tier", "col_14") or meta.get("slot_tier") or ""),
            "comp_score": to_float(g(r, "comp_score")) or comp_by_ticker.get(ticker),
            "reason_code": g(r, "reason_code") or g(r, "graph_reason_code", "col_16"),
            "ev_score": to_float(g(r, "ev_score")),
            "fill_price": fill_px,
            "slippage_bps": round(slip, 2) if slip is not None else None,
            "slippage_within_15bps_budget": (abs(slip) <= SLIPPAGE_BUDGET_BPS) if slip is not None else None,
            "open_position_qty": (lp or {}).get("qty"),
            "mark_price": (lp or {}).get("current_price"),
            "unrealized_pnl_usd": (lp or {}).get("unrealized_pl"),
            "exec_note": str(note or ""),
        })

    def group(key: str, labels: List[str]) -> Dict[str, Any]:
        out: Dict[str, Any] = {}
        for lab in labels:
            rows = [t for t in table if (t.get(key) or "") == lab]
            out[lab] = {"orders": len(rows), "tickers": [t["ticker"] for t in rows]}
        other = [t for t in table if (t.get(key) or "") not in labels]
        if other:
            out["OTHER"] = {"orders": len(other), "tickers": [t["ticker"] for t in other],
                            "values": sorted({str(t.get(key)) for t in other})}
        return out

    closed = [t for t in (state.get("closed_trades") or []) if str(t.get("ticker", "")).upper() != "SGOV"]
    realized = sum(float(t.get("net_pnl", 0.0) or 0.0) for t in closed)
    unreal = sum((p.get("unrealized_pl") or 0.0) for p in live_eq.values())
    slips_state = [float(x) for x in (state.get("fill_slippages_bps") or [])]
    slips_orders = [t["slippage_bps"] for t in table if t["slippage_bps"] is not None]
    slips = slips_state or slips_orders
    mean_slip = round(sum(slips) / len(slips), 2) if slips else None

    open_positions = []
    for t, p in live_eq.items():
        m = positions_meta.get(t, {}) if isinstance(positions_meta, dict) else {}
        open_positions.append({**p, "slot_tier": m.get("slot_tier"), "trimmed": m.get("trimmed"),
                               "active_stop": m.get("active_stop"), "entry_date": m.get("entry_date"),
                               "cost_basis": m.get("cost_basis")})

    return {
        "sheet_json_supplied": bool(sheet),
        "daily_orders_rows_read": len(orders),
        "orders_table": table,
        "excluded_rows": excluded,
        "by_decision_actor": group("decision_actor", ["HUMAN_LUNCH_WINDOW", "AUTO_2PM_FALLBACK", "PENDING"]),
        "by_risk_tier": group("risk_tier", ["GREEN", "YELLOW", "RED"]),
        "by_slot_tier": group("slot_tier", ["BASE_1_4", "ORTHOGONAL_5_6"]),
        "slippage": {
            "gate1_budget_bps": SLIPPAGE_BUDGET_BPS,
            "fill_slippages_bps_readiness_state": slips_state,
            "mean_slippage_bps": mean_slip,
            "fills_recorded": len(slips),
            "within_budget": (mean_slip <= SLIPPAGE_BUDGET_BPS) if mean_slip is not None else None,
        },
        "pnl": {
            "closed_trades": closed,
            "closed_trade_count": len(closed),
            "realized_pnl_usd": round(realized, 2),
            "unrealized_pnl_open_equities_usd": round(unreal, 2) if broker else None,
            "total_realized_plus_unrealized_usd": round(realized + unreal, 2) if broker else None,
        },
        "live_open_equity_positions": open_positions,
        "live_sgov_cash_sweep_excluded_from_equities": (broker or {}).get("sgov_cash_sweep"),
    }


def build_section4(state: Dict[str, Any]) -> Dict[str, Any]:
    sc = evaluate_gate3_readiness(
        as_of_date=str(state.get("as_of_date", "")),
        daily_nlvs=[float(x) for x in (state.get("daily_nlvs") or [BASELINE_NLV])],
        closed_trades=list(state.get("closed_trades") or []),
        fill_slippages_bps=list(state.get("fill_slippages_bps") or []),
        ops_error_count=int(state.get("ops_error_count", 0) or 0),
    )
    m = sc["metrics"]
    sc["progress_label"] = f"{m['paper_trading_days']}/{m['target_trading_days']}"
    sc["homework_window_target"] = f"{TARGET_SESSIONS}/{m['target_trading_days']} by 2027-01-07 close"
    sc["gates_passed"] = sum(1 for v in sc["gates"].values() if v)
    sc["gates_total"] = len(sc["gates"])
    return sc



def compute_parity(
    days: int,
    nlv_current: Optional[float],
    baseline_nlv: Optional[float],
    live_max_dd_pct: Optional[float],
    mean_slippage_bps: Optional[float],
    fills_recorded: int,
    equity_mv: Optional[float],
    nlv_for_invested: Optional[float],
    closed_trades: List[Dict[str, Any]],
    profit_factor: Optional[float] = None,
    sgov_mv: Optional[float] = None,
    nlv_for_sgov: Optional[float] = None,
) -> Dict[str, Any]:
    """Live paper vs Gate-1 backtest comparison (pure, deterministic)."""
    import math
    days = max(0, int(days or 0))
    live_cum = ((nlv_current / baseline_nlv) - 1.0) * 100.0 if (nlv_current is not None and baseline_nlv) else None
    exp = ((1.0 + G1_DAILY_DRIFT_PCT / 100.0) ** days - 1.0) * 100.0 if days > 0 else 0.0
    band = 0.94 * math.sqrt(days) if days > 0 else 0.0
    if days == 0 or live_cum is None:
        tag = "QUIET"
    elif live_cum > exp + band:
        tag = "AHEAD"
    elif live_cum < exp - band:
        tag = "QUIET"
    else:
        tag = "ON PACE"
    trades = [t for t in (closed_trades or []) if isinstance(t, dict) and str(t.get("ticker", "")).upper() != "SGOV"]
    n_closed = len(trades)
    win = (sum(1 for t in trades if (to_float(t.get("net_pnl")) or 0.0) > 0) / n_closed * 100.0) if n_closed else None
    invested = (equity_mv / nlv_for_invested * 100.0) if (equity_mv is not None and nlv_for_invested) else None
    sgov_base = nlv_for_sgov if nlv_for_sgov else nlv_for_invested
    sgov_pct = (sgov_mv / sgov_base * 100.0) if (sgov_mv is not None and sgov_base) else None
    live_net = (nlv_current - baseline_nlv) if (nlv_current is not None and baseline_nlv is not None) else None
    weeks = days / 5.0 if days > 0 else 0.0
    tpw = (n_closed / weeks) if weeks > 0 else None
    return {
        "days": days,
        "nlv_current_usd": round(nlv_current, 2) if nlv_current is not None else None,
        "baseline_nlv_usd": round(baseline_nlv, 2) if baseline_nlv is not None else None,
        "live_net_usd": round(live_net, 2) if live_net is not None else None,
        "live_cum_pct": round(live_cum, 4) if live_cum is not None else None,
        "exp_g1_cum_pct": round(exp, 4),
        "normal_band_pct": round(band, 4),
        "pace_status": tag,
        "live_max_dd_pct": round(live_max_dd_pct, 4) if live_max_dd_pct is not None else 0.0,
        "mean_slippage_bps": round(mean_slippage_bps, 2) if (mean_slippage_bps is not None and fills_recorded) else None,
        "fills_recorded": int(fills_recorded or 0),
        "equity_invested_pct": round(invested, 2) if invested is not None else None,
        "sgov_cash_pct": round(sgov_pct, 2) if sgov_pct is not None else None,
        "closed_trades": n_closed,
        "trades_per_week": round(tpw, 2) if tpw is not None else None,
        "profit_factor": profit_factor if n_closed else None,
        "win_rate_pct": round(win, 2) if win is not None else None,
        "gate1_baseline": {
            "cagr_pct": G1_CAGR_PCT, "daily_drift_pct": G1_DAILY_DRIFT_PCT, "daily_sigma_pct": G1_DAILY_SIGMA_PCT,
            "normal_band_sigma_pct": 0.94,
            "max_dd_pct": G1_MAX_DD_PCT, "gate2_dd_cap_pct": G1_GATE2_DD_CAP_PCT,
            "slippage_cap_bps": G1_SLIPPAGE_CAP_BPS,
            "avg_invested_pct": G1_AVG_INVESTED_PCT, "avg_tbill_cash_pct": 61.4,
            "trades_per_week": 1.1,
            "profit_factor": G1_PF, "win_rate_pct": G1_WIN_RATE_PCT,
        },
    }


def build_live_vs_gate1_parity(state: Dict[str, Any], live: Optional[Dict[str, Any]], s4: Dict[str, Any]) -> Dict[str, Any]:
    nlvs = [float(x) for x in (state.get("daily_nlvs") or []) if to_float(x) is not None]
    m = s4.get("metrics", {}) or {}
    days = int(to_float(m.get("paper_trading_days")) or max(0, len(nlvs) - 1))
    base = nlvs[0] if nlvs else BASELINE_NLV
    ledger_nlv = nlvs[-1] if nlvs else None
    live_nlv = (live or {}).get("nlv_live_usd")
    nlv_par = ledger_nlv if ledger_nlv is not None else live_nlv
    nlv_inv = live_nlv if live_nlv else nlv_par
    slips = [to_float(x) for x in (state.get("fill_slippages_bps") or [])]
    slips = [x for x in slips if x is not None]
    if live is not None:
        eq_mv = to_float(live.get("equity_market_value"))
        if eq_mv is None:
            eq_mv = sum((to_float(e.get("market_value")) or 0.0) for e in (live.get("open_equity_positions") or []))
    else:
        eq_mv = None
    return compute_parity(
        days=days,
        nlv_current=nlv_par,
        baseline_nlv=base,
        live_max_dd_pct=to_float(m.get("max_paper_dd_pct")) or 0.0,
        mean_slippage_bps=(sum(slips) / len(slips)) if slips else to_float(m.get("mean_slippage_bps")),
        fills_recorded=len(slips) if slips else (1 if m.get("mean_slippage_bps") is not None else 0),
        equity_mv=eq_mv,
        nlv_for_invested=nlv_inv,
        closed_trades=list(state.get("closed_trades") or []),
        profit_factor=to_float(m.get("profit_factor")),
        sgov_mv=to_float((live or {}).get("sgov_market_value")) if live is not None else None,
        nlv_for_sgov=nlv_inv,
    )


def fmt(v: Any, nd: int = 2, suffix: str = "") -> str:
    if v is None or v == "":
        return "—"
    if isinstance(v, bool):
        return "✅" if v else "❌"
    if isinstance(v, (int, float)):
        return f"{v:,.{nd}f}{suffix}"
    return str(v)



def _pct(v: Optional[float], nd: int = 2, signed: bool = False) -> str:
    if v is None:
        return "n/a"
    return (f"{v:+.{nd}f}%" if signed else f"{v:.{nd}f}%")


def _money_signed(v: Optional[float]) -> str:
    if v is None:
        return "n/a"
    if v < 0:
        return "-$" + format(abs(v), ",.0f")
    if v > 0:
        return "+$" + format(v, ",.0f")
    return "$0"


def render_parity_md(pz: Dict[str, Any]) -> List[str]:
    L: List[str] = []
    days = int(pz.get("days") or 0)
    net_txt = _money_signed(pz.get("live_net_usd"))
    live_pct = _pct(pz.get("live_cum_pct"), 2, True)
    tag = str(pz.get("pace_status") or "QUIET")
    band = pz.get("normal_band_pct")
    band_txt = "n/a" if band is None else "±" + format(band, ".2f") + "%"
    win = pz.get("win_rate_pct")
    pf = pz.get("profit_factor")
    win_txt = "n/a" if win is None else f"{win:.1f}%"
    pf_txt = "n/a" if pf is None else f"{pf:.2f}x"
    dd = pz.get("live_max_dd_pct") or 0.0
    dd_txt = "0.00%" if abs(dd) < 0.005 else f"{dd:.2f}%"
    n_closed = int(pz.get("closed_trades") or 0)
    tpw = pz.get("trades_per_week")
    tpw_txt = "n/a" if tpw is None else f"{tpw:.1f}/wk"
    sgov = pz.get("sgov_cash_pct")
    sgov_txt = "n/a" if sgov is None else f"{sgov:.1f}%"
    slip = pz.get("mean_slippage_bps")
    slip_txt = "n/a" if slip is None else f"{slip:.1f} bps"
    L.append("## LIVE PAPER vs. GATE-1 BACKTEST (2022–2026 OOS, Graph V1.2, 281 Trades)")
    L.append("")
    L.append(f"- Finalized paper trading sessions: **{days}**. Return pace status: **{tag}**.")
    L.append("")
    L.append("| Row | Live Paper | Gate-1 Backtest | Status |")
    L.append("|---|---|---|---|")
    L.append("| Return Pace | " + f"Live Net {net_txt} ({live_pct}) over {days} sessions | +{G1_CAGR_PCT:.2f}%/yr (+0.06%/d, +0.28%/wk; normal band ±0.94%*sqrt(days), now {band_txt}) | {tag} |")
    L.append("| Win & Payoff | " + f"Live Win {win_txt} and PF {pf_txt} ({n_closed} closed trades) | {G1_WIN_RATE_PCT:.1f}% Win and {G1_PF:.2f}x Profit Factor (" + "$1.61 won per $1 lost) | " + ("No closed trades yet" if not n_closed else "Realized") + " |")
    L.append("| Drawdown Safety | " + f"Live MaxDD {dd_txt} | -{abs(G1_GATE2_DD_CAP_PCT):.1f}% Paper Hard Cap ({G1_MAX_DD_PCT:.2f}% Historical OOS Worst DD) | " + ("Within cap" if dd >= G1_GATE2_DD_CAP_PCT else "Cap breached") + " |")
    L.append("| Pace & Patience | " + f"Live {n_closed} trades ({tpw_txt}); SGOV {sgov_txt} of NLV | ~1.1 trades/wk and 61.4% avg T-Bill cash | " + ("Waiting" if n_closed == 0 else "Active") + " |")
    L.append("| Fill Slippage | " + f"Live Avg {slip_txt} ({pz.get('fills_recorded', 0)} fills) | {G1_SLIPPAGE_CAP_BPS:.1f} bps (0.15%) cost budget | " + ("No fills yet" if slip is None else ("Within budget" if slip <= G1_SLIPPAGE_CAP_BPS else "Over budget")) + " |")
    L.append("")
    return L


def render_md(snap: Dict[str, Any]) -> str:
    s1, s2, s3, s4 = (snap["section_1_sessions_and_baselines"], snap["section_2_top12_rotation"],
                      snap["section_3_signals_orders_positions"], snap["section_4_gate3_scorecard"])
    L: List[str] = []
    L.append("# Book B Gate 2 — Pre-Jan-8-2027 Coursework Evidence Snapshot")
    L.append("")
    L.append(f"- Generated: {snap['generated_at_hkt']} HKT | Readiness state as of: {snap['readiness_as_of_date']} | Broker mode: **{BROKER_MODE}**")
    L.append(f"- Broker snapshot: {snap['broker'].get('source')} | Account: {snap['broker'].get('account_number', '—')} | Live NLV: ${fmt(snap['broker'].get('nlv_live_usd'))}")
    L.append("")
    L.append(f"## 1. Cumulative Finalized US Sessions ({WINDOW_START} → {WINDOW_END})")
    L.append("")
    L.append(f"- Progress: **{s1['progress']} sessions** (latest synced: {s1['latest_synced_session']})")
    L.append(f"- Baseline NLV: ${fmt(s1['baseline_nlv_usd'])} → Latest NLV: ${fmt(s1['latest_nlv_usd'])} ({fmt(s1['cumulative_return_pct'], 3, '%')})")
    L.append(f"- Peak-to-trough max drawdown: {fmt(s1['max_paper_dd_pct_gate3_evaluator'], 3, '%')} (Gate-3 evaluator)")
    hs = s1["holiday_skip_2027_01_01"]
    L.append(f"- 2027-01-01 holiday-skip proof: **{hs['status']}** (NYSE trading day: {hs['is_nyse_trading_day']}; in synced_dates: {hs['present_in_synced_dates']}; SKIP log rows: {hs['skip_log_rows_found']})")
    sb = s1["sgov_baseline"]
    L.append(f"- SGOV baseline: CSV through {sb['csv_last_date']}; later dates use {sb['fallback_annualized_pct']}% annualized accrual (trailing 60-session CSV: {sb['trailing_60d_annualized_pct']}%).")
    L.append("")
    L.append("| Session | Date | NLV ($) | NLV Ret % | QQQ Close | QQQ Ret % | SGOV Base % | vs QQQ | vs SGOV | DD % | Status |")
    L.append("|---|---|---|---|---|---|---|---|---|---|---|")
    for r in s1["daily_series"]:
        L.append("| " + " | ".join([
            r["label"], str(r["trading_date"] or "—"), fmt(r["nlv_usd"]), fmt(r["nlv_return_pct"], 3),
            fmt(r["qqq_close"]), fmt(r["qqq_return_pct"], 3), fmt(r["sgov_baseline_return_pct"], 3),
            fmt(r["excess_vs_qqq_pct"], 3), fmt(r["excess_vs_sgov_pct"], 3),
            fmt(r.get("drawdown_from_peak_pct"), 3), r["status"],
        ]) + " |")
    L.append("")
    L.append("## 2. Weekly W-FRI Top-12 Leadership Rotation (2026-12-24 vs 2026-12-31)")
    L.append("")
    a, b, rot = s2["top12_2026_12_24"], s2["top12_2026_12_31"], s2["rotation"]
    p = s2["persisted_top12_state"]
    L.append(f"- State CSV last bar: {s2['state_csv_last_bar']} | Persisted top12_state rebalance: {p['rebalance_date']} (matches computed 2026-12-24: {p['matches_computed_2026_12_24']})")
    L.append("")
    L.append("| Rank | 2026-12-24 | comp | 2026-12-31 | comp |")
    L.append("|---|---|---|---|---|")
    la = a.get("leaders") or []
    lb = b.get("leaders") or []
    for i in range(12):
        xa = la[i] if i < len(la) else None
        xb = lb[i] if i < len(lb) else None
        L.append(f"| {i+1} | {xa['ticker'] if xa else '—'} | {fmt(xa['comp_score'], 4) if xa else '—'} | "
                 f"{xb['ticker'] if xb else ('pending' if b['status'] != 'COMPUTED' else '—')} | {fmt(xb['comp_score'], 4) if xb else '—'} |")
    L.append("")
    if rot["status"] == "COMPUTED":
        L.append(f"- Retained ({len(rot['retained'])}): {', '.join(rot['retained']) or '—'}")
        L.append(f"- Added ({len(rot['added'])}): {', '.join(rot['added']) or '—'}")
        L.append(f"- Dropped ({len(rot['dropped'])}): {', '.join(rot['dropped']) or '—'}")
    else:
        L.append(f"- Rotation: **{rot['status']}** (2026-12-31 is a Thursday W-FRI period-end because Fri 2027-01-01 is a holiday).")
    L.append("")
    L.append("## 3. Signals, Orders & Open-Position Mark-to-Market")
    L.append("")
    if not s3["sheet_json_supplied"]:
        L.append("- Sheet rows not supplied (`--sheet-json` omitted): order table built from local state + live broker only.")
    L.append(f"- daily_orders rows read: {s3['daily_orders_rows_read']} | excluded (SGOV / TEST / DRY_RUN / LEGACY): {len(s3['excluded_rows'])}")
    for title, key in (("Decision actor", "by_decision_actor"), ("Risk tier", "by_risk_tier"), ("Slot tier", "by_slot_tier")):
        parts = [f"{k}: {v['orders']}" for k, v in s3[key].items()]
        L.append(f"- By {title} — " + " | ".join(parts))
    sl = s3["slippage"]
    L.append(f"- Entry-fill slippage: mean {fmt(sl['mean_slippage_bps'], 2)} bps over {sl['fills_recorded']} fills vs {sl['gate1_budget_bps']} bps Gate-1 budget (within budget: {fmt(sl['within_budget'])})")
    pn = s3["pnl"]
    L.append(f"- PnL: realized ${fmt(pn['realized_pnl_usd'])} ({pn['closed_trade_count']} closed) + unrealized ${fmt(pn['unrealized_pnl_open_equities_usd'])} = ${fmt(pn['total_realized_plus_unrealized_usd'])}")
    L.append("")
    L.append("| Signal | Ticker | Side | Qty | Limit | Stop | Status | Actor | Risk | Slot | Fill | Slip bps | ≤15bps | Unreal PnL |")
    L.append("|---|---|---|---|---|---|---|---|---|---|---|---|---|---|")
    if s3["orders_table"]:
        for t in s3["orders_table"]:
            L.append("| " + " | ".join([
                t["signal_id"], t["ticker"], t["side"], fmt(t["qty"], 0), fmt(t["limit_price"]), fmt(t["stop_px"]),
                t["status"], t["decision_actor"], str(t["risk_tier"] or "—"), t["slot_tier"] or "—",
                fmt(t["fill_price"]), fmt(t["slippage_bps"]), fmt(t["slippage_within_15bps_budget"]),
                fmt(t["unrealized_pnl_usd"]),
            ]) + " |")
    else:
        L.append("| — | — | — | — | — | — | — | — | — | — | — | — | — | — |")
    L.append("")
    L.append("Open positions (live Alpaca Paper; SGOV shown separately as cash sweep):")
    L.append("")
    L.append("| Ticker | Qty | Avg Entry | Mark | Market Value | Unreal PnL | Slot |")
    L.append("|---|---|---|---|---|---|---|")
    sg = s3.get("live_sgov_cash_sweep_excluded_from_equities")
    if sg:
        L.append(f"| SGOV (CASH_SWEEP) | {fmt(sg.get('qty'), 0)} | {fmt(sg.get('avg_entry_price'))} | {fmt(sg.get('current_price'))} | {fmt(sg.get('market_value'))} | {fmt(sg.get('unrealized_pl'))} | CASH_SWEEP |")
    for ppos in s3["live_open_equity_positions"]:
        L.append(f"| {ppos['ticker']} | {fmt(ppos.get('qty'), 0)} | {fmt(ppos.get('avg_entry_price'))} | {fmt(ppos.get('current_price'))} | {fmt(ppos.get('market_value'))} | {fmt(ppos.get('unrealized_pl'))} | {ppos.get('slot_tier') or '—'} |")
    if not sg and not s3["live_open_equity_positions"]:
        L.append("| — | — | — | — | — | — | — |")
    L.append("")
    L.append("## 4. Gate-3 Real-Money Readiness Scorecard")
    L.append("")
    m = s4["metrics"]
    L.append(f"- Progress: **{s4['progress_label']} trading days** (homework target {s4['homework_window_target']})")
    L.append(f"- Readiness score: **{s4['readiness_score_pct']}%** | Verdict: **{s4['verdict']}** | broker_mode: **{s4['broker_mode']}**")
    L.append(f"- Gates passed: {s4['gates_passed']}/{s4['gates_total']}")
    L.append("")
    L.append("| Gate | Passed |")
    L.append("|---|---|")
    for k, v in s4["gates"].items():
        L.append(f"| {k} | {fmt(bool(v))} |")
    L.append("")
    L.append(f"- Closed trades: {m['closed_equity_trades']}/{m['target_closed_trades']} | Orthogonal: {m['orthogonal_5_6_trades']}/{m['target_orthogonal_trades']} | PF: {fmt(m['profit_factor'])} | Mean slippage: {fmt(m['mean_slippage_bps'], 2)} bps | MaxDD: {fmt(m['max_paper_dd_pct'], 3)}% | Ops errors: {m['ops_error_count']}")
    L.append(f"- Active blockers: {', '.join(s4['active_blockers']) or 'None'}")
    L.append("")
    pz = snap.get("live_vs_gate1_parity")
    if isinstance(pz, dict):
        L.extend(render_parity_md(pz))
    return "\n".join(L) + "\n"


def parse_args(argv: Optional[List[str]] = None) -> argparse.Namespace:
    p = argparse.ArgumentParser(description="Export Book B pre-Jan-8-2027 homework evidence snapshot (read-only, paper_only).")
    p.add_argument("--readiness-state", default=str(STATE_DIR / "gate2_readiness_state.json"))
    p.add_argument("--top12-state", default=str(STATE_DIR / "top12_state.json"))
    p.add_argument("--sheet-json", default=None, help="Path or '-' for stdin: {account_state, daily_orders, grok_activity_log, candidate_pool}")
    p.add_argument("--out-json", default=str(STATE_DIR / "jan8_homework_snapshot.json"))
    p.add_argument("--out-md", default=str(STATE_DIR / "jan8_homework_summary.md"))
    p.add_argument("--skip-broker", action="store_true", help="Offline mode: do not call Alpaca Paper.")
    p.add_argument("--print-md", action="store_true", help="Print the markdown summary to stdout instead of the JSON summary.")
    p.add_argument("--json", action="store_true", help="Print the concise JSON summary to stdout (default).")
    p.add_argument("--today", default=None, help="Override today's ET date (YYYY-MM-DD) for holiday-proof status testing.")
    return p.parse_args(argv)


def main(argv: Optional[List[str]] = None) -> int:
    args = parse_args(argv)
    state = read_json(Path(args.readiness_state), {})
    top12_state = read_json(Path(args.top12_state), {})
    positions_meta = read_json(POSITIONS_META, {})

    sheet: Dict[str, Any] = {}
    if args.sheet_json:
        raw = sys.stdin.read() if args.sheet_json == "-" else Path(args.sheet_json).read_text(encoding="utf-8")
        if raw.strip():
            parsed = json.loads(raw)
            if isinstance(parsed, list):
                merged: Dict[str, Any] = {}
                for item in parsed:
                    if isinstance(item, dict):
                        for k, v in item.items():
                            merged.setdefault(k, v)
                parsed = merged
            sheet = parsed if isinstance(parsed, dict) else {}

    broker: Optional[Dict[str, Any]]
    if args.skip_broker:
        broker = {"source": "skipped (--skip-broker)"}
    else:
        try:
            broker = fetch_broker_readonly()
        except Exception as exc:
            _warn(f"broker read failed: {type(exc).__name__}: {exc}")
            broker = {"source": f"unavailable ({type(exc).__name__})", "error": str(exc)[:200]}

    live = broker if broker and broker.get("source") == "alpaca_paper_live_readonly" else None
    today_et = parse_date(args.today) if args.today else datetime.now(ET).date()

    s1 = build_section1(state, sheet, live, today_et)
    s2 = build_section2(top12_state)
    s3 = build_section3(state, sheet, live, positions_meta)
    s4 = build_section4(state)

    now_utc = datetime.now(timezone.utc)
    snap = {
        "report": "BOOK_B_JAN8_HOMEWORK_SNAPSHOT",
        "generated_at_utc": now_utc.isoformat(timespec="seconds"),
        "generated_at_hkt": now_utc.astimezone(HKT).strftime("%Y-%m-%d %H:%M:%S"),
        "broker_mode": BROKER_MODE,
        "readiness_as_of_date": state.get("as_of_date"),
        "inputs": {
            "readiness_state": str(args.readiness_state),
            "top12_state": str(args.top12_state),
            "sheet_json": args.sheet_json or None,
            "sheet_keys": sorted(sheet.keys()) if sheet else [],
        },
        "broker": broker,
        "section_1_sessions_and_baselines": s1,
        "section_2_top12_rotation": s2,
        "section_3_signals_orders_positions": s3,
        "section_4_gate3_scorecard": s4,
        "live_vs_gate1_parity": build_live_vs_gate1_parity(state, live, s4),
    }
    md = render_md(snap)
    out_json, out_md = Path(args.out_json), Path(args.out_md)
    atomic_write_text(out_json, json.dumps(snap, indent=2, ensure_ascii=False, default=str) + "\n")
    atomic_write_text(out_md, md)

    if args.print_md and not args.json:
        sys.stdout.write(md)
        return 0

    summary = {
        "ok": True,
        "broker_mode": BROKER_MODE,
        "out_json": str(out_json),
        "out_md": str(out_md),
        "readiness_as_of_date": state.get("as_of_date"),
        "sessions_progress": s1["progress"],
        "latest_synced_session": s1["latest_synced_session"],
        "baseline_nlv_usd": s1["baseline_nlv_usd"],
        "latest_nlv_usd": s1["latest_nlv_usd"],
        "cumulative_return_pct": s1["cumulative_return_pct"],
        "max_paper_dd_pct": s1["max_paper_dd_pct_gate3_evaluator"],
        "holiday_skip_2027_01_01": s1["holiday_skip_2027_01_01"]["status"],
        "top12_rotation_status": s2["rotation"]["status"],
        "orders_in_table": len(s3["orders_table"]),
        "gate3_progress": s4["progress_label"],
        "gate3_readiness_score_pct": s4["readiness_score_pct"],
        "gate3_verdict": s4["verdict"],
        "gate3_gates_passed": f"{s4['gates_passed']}/{s4['gates_total']}",
        "broker_source": (broker or {}).get("source"),
        "markdown_chars": len(md),
    }
    print(json.dumps(summary, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())

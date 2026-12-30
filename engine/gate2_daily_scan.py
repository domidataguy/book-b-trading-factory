#!/usr/bin/env python3
"""
Book B Gate 2 Daily Post-Close Deterministic Scanner (Zero-Rewrite Adapter)
===========================================================================
Imports BacktestConfig, EconomicGraphGuard, and load_and_prepare_market_data
directly from /opt/book-b/gate1_ab_backtest.py. Keeps /opt/book-b/data/
strictly read-only and maintains incremental state in /opt/book-b/state/.

Usage:
  /opt/book-b/.venv/bin/python /opt/book-b/gate2_daily_scan.py --as-of 2026-12-22 --json
  /opt/book-b/.venv/bin/python /opt/book-b/gate2_daily_scan.py --skip-sync --json
"""

from __future__ import annotations

import argparse
from datetime import date, datetime, time, timedelta
import json
import math
import os
from pathlib import Path
import shutil
import sys
from typing import Any, Dict, List, Optional, Sequence, Tuple
from urllib.parse import urlparse
from zoneinfo import ZoneInfo

import numpy as np
import pandas as pd
import requests

BASE_DIR = Path(__file__).resolve().parent
if str(BASE_DIR) not in sys.path:
    sys.path.insert(0, str(BASE_DIR))

from gate1_ab_backtest import (  # noqa: E402
    BacktestConfig,
    EconomicGraphGuard,
    load_and_prepare_market_data,
)

DATA_DIR = BASE_DIR / "data"
STATE_DIR = BASE_DIR / "state"
ENV_PATH = BASE_DIR / ".env"
GRAPH_PATH = BASE_DIR / "economic_graph.json"

STOCKS_CSV_NAME = "book_b_96_stocks_daily_10y_listed_only_cleaned.csv"
BENCH_CSV_NAME = "book_b_regime_benchmarks_daily.csv"
BENCH_TICKERS = ("SPY", "QQQ", "IWM", "SMH")
PAPER_HOST = "paper-api.alpaca.markets"
ET = ZoneInfo("America/New_York")


def _warn(msg: str) -> None:
    print(f"[gate2_daily_scan] {msg}", file=sys.stderr)


# ---------------------------------------------------------------------------
# 0. .env Loader & Atomic File Helpers
# ---------------------------------------------------------------------------

def load_dotenv(path: Path) -> Dict[str, str]:
    if not path.exists():
        raise FileNotFoundError(f"Required credentials file not found: {path}")
    env: Dict[str, str] = {}
    with open(path, "r", encoding="utf-8") as f:
        for raw_line in f:
            line = raw_line.strip()
            if not line or line.startswith("#"):
                continue
            if line.startswith("export "):
                line = line[len("export "):].strip()
            if "=" not in line:
                continue
            key, val = line.split("=", 1)
            key = key.strip()
            val = val.strip()
            if len(val) >= 2 and ((val[0] == '"' and val[-1] == '"') or (val[0] == "'" and val[-1] == "'")):
                val = val[1:-1]
            env[key] = val
    for required in ("APCA_API_KEY_ID", "APCA_API_SECRET_KEY", "ALPACA_PAPER_URL"):
        if not env.get(required):
            raise ValueError(f"Missing required key '{required}' in {path}")
    env["ALPACA_PAPER_URL"] = env["ALPACA_PAPER_URL"].rstrip("/")
    env["ALPACA_DATA_URL"] = env.get("ALPACA_DATA_URL", "https://data.alpaca.markets").rstrip("/")
    return env


def atomic_write_json(path: Path, payload: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(payload, f, indent=2, sort_keys=False)
        f.write("\n")
    os.replace(tmp, path)


def atomic_write_csv(df: pd.DataFrame, path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    df.to_csv(tmp, index=False)
    os.replace(tmp, path)


# ---------------------------------------------------------------------------
# 1. NYSE Calendar (Holidays, Early Closes & W-FRI Period-End Detection)
# ---------------------------------------------------------------------------

def _easter_sunday(year: int) -> date:
    """Anonymous Gregorian algorithm for Easter Sunday."""
    a = year % 19
    b = year // 100
    c = year % 100
    d = b // 4
    e = b % 4
    f = (b + 8) // 25
    g = (b - f + 1) // 3
    h = (19 * a + b - d - g + 15) % 30
    i = c // 4
    k = c % 4
    l = (32 + 2 * e + 2 * i - h - k) % 7
    m = (a + 11 * h + 22 * l) // 451
    month = (h + l - 7 * m + 114) // 31
    day = ((h + l - 7 * m + 114) % 31) + 1
    return date(year, month, day)


def _observed(d: date) -> date:
    if d.weekday() == 5:  # Saturday -> Friday
        return d - timedelta(days=1)
    if d.weekday() == 6:  # Sunday -> Monday
        return d + timedelta(days=1)
    return d


def _nth_weekday(year: int, month: int, weekday: int, n: int) -> date:
    first = date(year, month, 1)
    offset = (weekday - first.weekday()) % 7
    return first + timedelta(days=offset + 7 * (n - 1))


def _last_weekday(year: int, month: int, weekday: int) -> date:
    next_month = date(year + 1, 1, 1) if month == 12 else date(year, month + 1, 1)
    last = next_month - timedelta(days=1)
    offset = (last.weekday() - weekday) % 7
    return last - timedelta(days=offset)


def nyse_holidays_for_year(year: int) -> set[date]:
    holidays = {
        _observed(date(year, 1, 1)),                # New Year's Day
        _nth_weekday(year, 1, 0, 3),                # MLK Day
        _nth_weekday(year, 2, 0, 3),                # Presidents' Day
        _easter_sunday(year) - timedelta(days=2),   # Good Friday
        _last_weekday(year, 5, 0),                  # Memorial Day
        _observed(date(year, 7, 4)),                # Independence Day
        _nth_weekday(year, 9, 0, 1),                # Labor Day
        _nth_weekday(year, 11, 3, 4),               # Thanksgiving
        _observed(date(year, 12, 25)),              # Christmas Day
    }
    if year >= 2022:
        holidays.add(_observed(date(year, 6, 19)))  # Juneteenth
    # If next year's Jan 1 falls on Saturday, Dec 31 of this year is observed
    if date(year + 1, 1, 1).weekday() == 5:
        holidays.add(date(year, 12, 31))
    return holidays


def is_nyse_trading_day(d: date) -> bool:
    if d.weekday() >= 5:
        return False
    return d not in nyse_holidays_for_year(d.year)


def is_nyse_early_close(d: date) -> bool:
    if not is_nyse_trading_day(d):
        return False
    # Christmas Eve (Dec 24)
    if d.month == 12 and d.day == 24:
        return True
    # Day after Thanksgiving (Black Friday)
    thanksgiving = _nth_weekday(d.year, 11, 3, 4)
    if d == thanksgiving + timedelta(days=1):
        return True
    # Day before Independence Day (July 3 if July 4 is Tue-Fri)
    if d.month == 7 and d.day == 3 and date(d.year, 7, 4).weekday() in (1, 2, 3, 4):
        return True
    return False


def latest_completed_us_close(now_et: Optional[datetime] = None) -> date:
    now = now_et or datetime.now(ET)
    d = now.date()
    if is_nyse_trading_day(d):
        close_t = time(13, 0) if is_nyse_early_close(d) else time(16, 0)
        if now.time() >= close_t:
            return d
    d -= timedelta(days=1)
    while not is_nyse_trading_day(d):
        d -= timedelta(days=1)
    return d


def is_w_fri_period_end_trading_day(d: date) -> bool:
    """True if d is the final NYSE trading day of its Mon-Fri week (e.g. Fri, or Thu before Fri holiday)."""
    if not is_nyse_trading_day(d):
        return False
    days_until_fri = 4 - d.weekday()
    for offset in range(1, days_until_fri + 1):
        if is_nyse_trading_day(d + timedelta(days=offset)):
            return False
    return True


# ---------------------------------------------------------------------------
# 2. Stateful Incremental OHLCV Sync (/opt/book-b/state/)
# ---------------------------------------------------------------------------

def ensure_state_csvs() -> Tuple[Path, Path]:
    STATE_DIR.mkdir(parents=True, exist_ok=True)
    state_stocks = STATE_DIR / STOCKS_CSV_NAME
    state_bench = STATE_DIR / BENCH_CSV_NAME
    if not state_stocks.exists():
        shutil.copy2(DATA_DIR / STOCKS_CSV_NAME, state_stocks)
    if not state_bench.exists():
        shutil.copy2(DATA_DIR / BENCH_CSV_NAME, state_bench)
    return state_stocks, state_bench


def _alpaca_headers(env: Dict[str, str]) -> Dict[str, str]:
    return {
        "APCA-API-KEY-ID": env["APCA_API_KEY_ID"],
        "APCA-API-SECRET-KEY": env["APCA_API_SECRET_KEY"],
        "Accept": "application/json",
    }


def fetch_alpaca_daily_bars(
    symbols: Sequence[str],
    start_date: date,
    end_date: date,
    env: Dict[str, str],
    session: requests.Session,
) -> Tuple[List[Dict[str, Any]], str]:
    """
    Fetch daily split-adjusted bars from Alpaca Data API v2.
    Tries feed=sip first and falls back to feed=iex if sip is restricted (403/422).
    """
    if start_date > end_date:
        return [], "none"

    url = f"{env['ALPACA_DATA_URL']}/v2/stocks/bars"
    headers = _alpaca_headers(env)
    sym_list = sorted(set(symbols))
    chunk_size = 50

    for feed in ("sip", "iex"):
        rows: List[Dict[str, Any]] = []
        fallback_needed = False

        for idx in range(0, len(sym_list), chunk_size):
            batch = sym_list[idx : idx + chunk_size]
            page_token: Optional[str] = None
            while True:
                params: Dict[str, Any] = {
                    "symbols": ",".join(batch),
                    "timeframe": "1Day",
                    "adjustment": "split",
                    "start": f"{start_date.isoformat()}T00:00:00Z",
                    "end": f"{end_date.isoformat()}T23:59:59Z",
                    "limit": 10000,
                    "feed": feed,
                }
                if page_token:
                    params["page_token"] = page_token

                resp = session.get(url, headers=headers, params=params, timeout=30)
                if resp.status_code in (403, 422) and feed == "sip":
                    _warn(f"SIP feed returned HTTP {resp.status_code}; falling back to IEX feed.")
                    fallback_needed = True
                    break
                if resp.status_code != 200:
                    raise RuntimeError(
                        f"Alpaca bars request failed (feed={feed}, HTTP {resp.status_code}): {resp.text[:300]}"
                    )

                payload = resp.json()
                bars_map = payload.get("bars") or {}
                for ticker, bar_list in bars_map.items():
                    for b in bar_list:
                        ts_raw = str(b["t"])
                        bar_dt = ts_raw[:10]
                        if start_date.isoformat() <= bar_dt <= end_date.isoformat():
                            rows.append(
                                {
                                    "Date": bar_dt,
                                    "ticker": ticker,
                                    "Open": float(b["o"]),
                                    "High": float(b["h"]),
                                    "Low": float(b["l"]),
                                    "Close": float(b["c"]),
                                    "Volume": int(b["v"]),
                                }
                            )

                page_token = payload.get("next_page_token")
                if not page_token:
                    break
            if fallback_needed:
                break

        if not fallback_needed:
            return rows, feed

    raise RuntimeError("Failed to fetch Alpaca daily bars with both sip and iex feeds.")


def sync_state_csv(
    csv_path: Path,
    symbols: Sequence[str],
    target_end_date: date,
    include_row_id: bool,
    env: Dict[str, str],
    session: requests.Session,
) -> Dict[str, Any]:
    df = pd.read_csv(csv_path)
    df["Date"] = df["Date"].astype(str).str.slice(0, 10)
    old_max_str = str(df["Date"].max())
    old_max_date = date.fromisoformat(old_max_str)
    old_rows = len(df)

    if target_end_date <= old_max_date:
        return {
            "csv": csv_path.name,
            "old_max_date": old_max_str,
            "new_max_date": old_max_str,
            "rows_before": old_rows,
            "rows_appended": 0,
            "rows_after": old_rows,
            "appended_dates": [],
            "feed_used": "none",
        }

    fetch_start = old_max_date + timedelta(days=1)
    new_rows, feed_used = fetch_alpaca_daily_bars(symbols, fetch_start, target_end_date, env, session)

    if not new_rows:
        return {
            "csv": csv_path.name,
            "old_max_date": old_max_str,
            "new_max_date": old_max_str,
            "rows_before": old_rows,
            "rows_appended": 0,
            "rows_after": old_rows,
            "appended_dates": [],
            "feed_used": feed_used,
        }

    new_df = pd.DataFrame(new_rows)
    if include_row_id:
        new_df["row_id"] = new_df["Date"].str.replace("-", "", regex=False) + "_" + new_df["ticker"]
        cols = ["row_id", "Date", "ticker", "Open", "High", "Low", "Close", "Volume"]
    else:
        cols = ["Date", "ticker", "Open", "High", "Low", "Close", "Volume"]

    new_df = new_df[cols]
    combined = pd.concat([df[cols], new_df], ignore_index=True)
    combined = combined.drop_duplicates(subset=["Date", "ticker"], keep="last")
    combined = combined.sort_values(["Date", "ticker"], kind="mergesort").reset_index(drop=True)

    atomic_write_csv(combined, csv_path)

    rows_after = len(combined)
    appended_dates = sorted(new_df["Date"].unique().tolist())
    return {
        "csv": csv_path.name,
        "old_max_date": old_max_str,
        "new_max_date": str(combined["Date"].max()),
        "rows_before": old_rows,
        "rows_appended": rows_after - old_rows,
        "rows_after": rows_after,
        "appended_dates": appended_dates,
        "feed_used": feed_used,
    }


# ---------------------------------------------------------------------------
# 3. Broker Position Reconciliation & SGOV Cash-Sweep Accounting
# ---------------------------------------------------------------------------

def fetch_broker_state(env: Dict[str, str], session: requests.Session) -> Tuple[Dict[str, Any], List[Dict[str, Any]]]:
    parsed = urlparse(env.get("ALPACA_PAPER_URL") or "")
    if parsed.scheme != "https" or parsed.hostname != PAPER_HOST:
        raise RuntimeError("ALPACA_PAPER_URL is not the Alpaca Paper endpoint; refusing (paper_only lock).")
    headers = _alpaca_headers(env)
    acct_resp = session.get(f"{env['ALPACA_PAPER_URL']}/v2/account", headers=headers, timeout=20)
    if acct_resp.status_code != 200:
        raise RuntimeError(f"Alpaca /v2/account failed (HTTP {acct_resp.status_code}): {acct_resp.text[:300]}")
    account = acct_resp.json()

    acct_num = str(account.get("account_number", ""))
    expected_acct = (env.get("ALPACA_EXPECTED_ACCOUNT") or os.environ.get("ALPACA_EXPECTED_ACCOUNT") or "").strip()
    if expected_acct and not expected_acct.startswith(("YOUR_", "REPLACE_")) and acct_num != expected_acct:
        raise RuntimeError(
            f"Account number mismatch! Expected the configured ALPACA_EXPECTED_ACCOUNT, got '{acct_num}'."
        )

    pos_resp = session.get(f"{env['ALPACA_PAPER_URL']}/v2/positions", headers=headers, timeout=20)
    if pos_resp.status_code != 200:
        raise RuntimeError(f"Alpaca /v2/positions failed (HTTP {pos_resp.status_code}): {pos_resp.text[:300]}")
    positions = pos_resp.json()
    return account, positions


def reconcile_positions(
    account: Dict[str, Any],
    broker_positions: List[Dict[str, Any]],
    data: Dict[str, pd.DataFrame | pd.Series],
    dt: pd.Timestamp,
    cfg: BacktestConfig,
) -> Tuple[Dict[str, Any], Dict[str, Dict[str, Any]]]:
    c: pd.DataFrame = data["c"]  # type: ignore[assignment]
    atr14: pd.DataFrame = data["atr14"]  # type: ignore[assignment]
    dt_str = dt.strftime("%Y-%m-%d")

    meta_path = STATE_DIR / "positions_meta.json"
    if meta_path.exists():
        with open(meta_path, "r", encoding="utf-8") as f:
            stored_meta: Dict[str, Dict[str, Any]] = json.load(f)
    else:
        stored_meta = {}

    sgov_qty_held = 0
    sgov_market_value = 0.0
    sgov_price = 0.0

    equity_positions: Dict[str, Dict[str, Any]] = {}
    equity_invested_close = 0.0
    updated_meta: Dict[str, Dict[str, Any]] = {}

    for p in broker_positions:
        sym = str(p["symbol"]).upper()
        qty_f = float(p["qty"])
        qty_int = int(round(qty_f))
        mv = float(p["market_value"])
        cur_px = float(p["current_price"])
        avg_entry = float(p["avg_entry_price"])

        if sym == "SGOV":
            sgov_qty_held = qty_int
            sgov_market_value = mv
            sgov_price = cur_px
            continue

        # Equity position (never includes SGOV)
        if sym in c.columns and not np.isnan(float(c.loc[dt, sym])):
            close_px = float(c.loc[dt, sym])
        else:
            close_px = cur_px
        pos_val_close = qty_int * close_px
        equity_invested_close += pos_val_close

        if sym in stored_meta:
            m = dict(stored_meta[sym])
            m.setdefault("trimmed", False)
            m.setdefault("cost_basis", avg_entry)
            m.setdefault("slot_tier", "UNKNOWN")
            m.setdefault("min_hops_at_entry", None)
            m.setdefault("entry_date", dt_str)
            m.setdefault("realized_proceeds", 0.0)
            if "active_stop" not in m or m["active_stop"] is None:
                atr_v = float(atr14.loc[dt, sym]) if (sym in atr14.columns and not np.isnan(float(atr14.loc[dt, sym]))) else (0.03 * avg_entry)
                dist = min(max((cfg.atr_stop_mult * atr_v) / avg_entry if avg_entry > 0 else 0.03, cfg.min_stop_pct), cfg.max_stop_pct)
                m["active_stop"] = round(avg_entry * (1.0 - dist), 4)
        else:
            atr_v = float(atr14.loc[dt, sym]) if (sym in atr14.columns and not np.isnan(float(atr14.loc[dt, sym]))) else (0.03 * avg_entry)
            dist = min(max((cfg.atr_stop_mult * atr_v) / avg_entry if avg_entry > 0 else 0.03, cfg.min_stop_pct), cfg.max_stop_pct)
            m = {
                "trimmed": False,
                "active_stop": round(avg_entry * (1.0 - dist), 4),
                "cost_basis": avg_entry,
                "slot_tier": "UNKNOWN",
                "min_hops_at_entry": None,
                "entry_date": dt_str,
                "realized_proceeds": 0.0,
            }

        updated_meta[sym] = m
        equity_positions[sym] = {
            "ticker": sym,
            "qty": qty_int,
            "avg_entry_price": avg_entry,
            "close_price": round(close_px, 4),
            "market_value_close": round(pos_val_close, 2),
            "broker_market_value": round(mv, 2),
            "unrealized_pl": round(float(p.get("unrealized_pl", 0.0)), 2),
            "trimmed": bool(m["trimmed"]),
            "active_stop": float(m["active_stop"]),
            "cost_basis": float(m["cost_basis"]),
            "slot_tier": m["slot_tier"],
            "min_hops_at_entry": m["min_hops_at_entry"],
            "entry_date": m["entry_date"],
            "realized_proceeds": float(m["realized_proceeds"]),
        }

    atomic_write_json(meta_path, updated_meta)

    settled_cash_usd = float(account["cash"])
    liquid_cash = settled_cash_usd + sgov_market_value
    nlv_close = liquid_cash + equity_invested_close
    untrimmed_open_count = sum(1 for pos in equity_positions.values() if not pos["trimmed"])
    gross_exposure = (equity_invested_close / nlv_close) if nlv_close > 0 else 0.0

    portfolio_state = {
        "account_number": str(account["account_number"]),
        "account_status": str(account.get("status", "")),
        "settled_cash_usd": round(settled_cash_usd, 2),
        "buying_power_usd": round(float(account.get("buying_power", 0.0)), 2),
        "non_marginable_buying_power_usd": round(float(account.get("non_marginable_buying_power", 0.0)), 2),
        "sgov_qty_held": sgov_qty_held,
        "sgov_price": round(sgov_price, 4),
        "sgov_market_value": round(sgov_market_value, 2),
        "liquid_cash": round(liquid_cash, 2),
        "equity_invested_close": round(equity_invested_close, 2),
        "nlv_close": round(nlv_close, 2),
        "gross_exposure_pct": round(gross_exposure * 100.0, 2),
        "open_equity_count": len(equity_positions),
        "untrimmed_open_count": untrimmed_open_count,
    }
    return portfolio_state, equity_positions


# ---------------------------------------------------------------------------
# 4. Deterministic Signal & Sizing Parity with simulate_variant()
# ---------------------------------------------------------------------------

def compute_top12_leaders(
    data: Dict[str, pd.DataFrame | pd.Series],
    dt: pd.Timestamp,
    cfg: BacktestConfig,
) -> Tuple[pd.Timestamp, bool, List[Dict[str, Any]]]:
    c: pd.DataFrame = data["c"]  # type: ignore[assignment]
    sma50: pd.DataFrame = data["sma50"]  # type: ignore[assignment]
    rs20: pd.DataFrame = data["rs20"]  # type: ignore[assignment]
    rs60: pd.DataFrame = data["rs60"]  # type: ignore[assignment]

    bt_dates = c.index[(c.index >= pd.Timestamp(cfg.start_date)) & (c.index <= dt)]
    rebal_series = bt_dates.to_series().groupby(bt_dates.to_period("W-FRI")).last()

    completed_rebal_dates: List[pd.Timestamp] = []
    for period, last_ts in rebal_series.items():
        ts = pd.Timestamp(last_ts)
        # Completed if the W-FRI period's Friday <= dt, OR if last_ts is the final trading day of its week
        if period.end_time.normalize() <= dt or is_w_fri_period_end_trading_day(ts.date()):
            completed_rebal_dates.append(ts)

    rebal_dt = completed_rebal_dates[-1] if completed_rebal_dates else dt
    is_rebal_day = (rebal_dt == dt)

    row_c = c.loc[rebal_dt]
    row_s50 = sma50.loc[rebal_dt]
    comp_score = 0.55 * rs20.loc[rebal_dt].rank(pct=True) + 0.45 * rs60.loc[rebal_dt].rank(pct=True)
    elig = comp_score[(row_c >= 0.97 * row_s50) & row_c.notna() & row_s50.notna()]
    top12_series = elig.nlargest(12)

    leaders: List[Dict[str, Any]] = []
    for rank_idx, (ticker, score_val) in enumerate(top12_series.items(), start=1):
        leaders.append(
            {
                "rank": rank_idx,
                "ticker": str(ticker),
                "comp_score": round(float(score_val), 6),
                "rs20_at_rebal": round(float(rs20.loc[rebal_dt, ticker]), 6),
                "rs60_at_rebal": round(float(rs60.loc[rebal_dt, ticker]), 6),
                "close_at_rebal": round(float(c.loc[rebal_dt, ticker]), 4),
                "sma50_at_rebal": round(float(sma50.loc[rebal_dt, ticker]), 4),
                "rs20_as_of": round(float(rs20.loc[dt, ticker]), 6) if not np.isnan(float(rs20.loc[dt, ticker])) else None,
                "close_as_of": round(float(c.loc[dt, ticker]), 4) if not np.isnan(float(c.loc[dt, ticker])) else None,
                "pb_signal_as_of": bool(data["pb_signal"].loc[dt, ticker]),  # type: ignore[index]
            }
        )

    top12_state_payload = {
        "rebalance_date": rebal_dt.strftime("%Y-%m-%d"),
        "as_of_date": dt.strftime("%Y-%m-%d"),
        "is_rebalance_day": is_rebal_day,
        "tickers": [x["ticker"] for x in leaders],
        "leaders": leaders,
    }
    atomic_write_json(STATE_DIR / "top12_state.json", top12_state_payload)
    return rebal_dt, is_rebal_day, leaders


def evaluate_signals(
    data: Dict[str, pd.DataFrame | pd.Series],
    dt: pd.Timestamp,
    cfg: BacktestConfig,
    guard: EconomicGraphGuard,
    portfolio_state: Dict[str, Any],
    open_positions: Dict[str, Dict[str, Any]],
    top12_leaders: List[Dict[str, Any]],
) -> Tuple[Dict[str, Any], List[Dict[str, Any]], List[Dict[str, Any]], Dict[str, Any]]:
    c: pd.DataFrame = data["c"]  # type: ignore[assignment]
    qqq: pd.Series = data["qqq"]  # type: ignore[assignment]
    qqq_sma50: pd.Series = data["qqq_sma50"]  # type: ignore[assignment]
    ema20: pd.DataFrame = data["ema20"]  # type: ignore[assignment]
    sma50: pd.DataFrame = data["sma50"]  # type: ignore[assignment]
    rs20: pd.DataFrame = data["rs20"]  # type: ignore[assignment]
    atr14: pd.DataFrame = data["atr14"]  # type: ignore[assignment]
    pb_signal: pd.DataFrame = data["pb_signal"]  # type: ignore[assignment]

    dt_str = dt.strftime("%Y-%m-%d")
    q_c = float(qqq.loc[dt])
    q_s50 = float(qqq_sma50.loc[dt])
    regime_green = (not np.isnan(q_s50)) and (q_c >= 0.99 * q_s50)
    regime = {
        "as_of_date": dt_str,
        "qqq_close": round(q_c, 4),
        "qqq_sma50": round(q_s50, 4) if not np.isnan(q_s50) else None,
        "qqq_threshold_99pct": round(0.99 * q_s50, 4) if not np.isnan(q_s50) else None,
        "regime_green": regime_green,
    }

    staged_signals: List[Dict[str, Any]] = []
    blocked_candidates: List[Dict[str, Any]] = []

    # 1. EOD Exits & +9% 50% Profit Trims on Open Equity Positions
    for t, pos in sorted(open_positions.items()):
        if t not in c.columns:
            continue
        px_c = float(c.loc[dt, t])
        if np.isnan(px_c):
            continue
        e20 = float(ema20.loc[dt, t])
        s50 = float(sma50.loc[dt, t])
        stop_v = float(pos["active_stop"])
        cost_v = float(pos["cost_basis"])
        qty_held = int(pos["qty"])
        trimmed = bool(pos["trimmed"])

        if not trimmed:
            if px_c < stop_v or (not np.isnan(s50) and px_c < s50):
                reasons = []
                if px_c < stop_v:
                    reasons.append("CLOSE_BELOW_STOP")
                if not np.isnan(s50) and px_c < s50:
                    reasons.append("CLOSE_BELOW_SMA50")
                staged_signals.append(
                    {
                        "action": "EXIT",
                        "ticker": t,
                        "qty": qty_held,
                        "ref_close": round(px_c, 4),
                        "active_stop": round(stop_v, 4),
                        "sma50": round(s50, 4) if not np.isnan(s50) else None,
                        "reason_code": "+".join(reasons),
                        "trimmed": False,
                    }
                )
            elif px_c >= cost_v * (1.0 + cfg.trim_gain_pct) and qty_held >= 2:
                trim_qty = qty_held // 2
                post_trim_stop = round(max(stop_v, cost_v), 4)
                staged_signals.append(
                    {
                        "action": "TRIM",
                        "ticker": t,
                        "qty": trim_qty,
                        "remaining_qty": qty_held - trim_qty,
                        "ref_close": round(px_c, 4),
                        "cost_basis": round(cost_v, 4),
                        "gain_pct": round(((px_c / cost_v) - 1.0) * 100.0, 2) if cost_v > 0 else None,
                        "post_trim_stop": post_trim_stop,
                        "reason_code": "PROFIT_TRIM_9PCT",
                        "trimmed": False,
                    }
                )
        else:
            if px_c < stop_v or (not np.isnan(e20) and px_c < e20):
                reasons = []
                if px_c < stop_v:
                    reasons.append("CLOSE_BELOW_STOP")
                if not np.isnan(e20) and px_c < e20:
                    reasons.append("CLOSE_BELOW_EMA20")
                staged_signals.append(
                    {
                        "action": "EXIT",
                        "ticker": t,
                        "qty": qty_held,
                        "ref_close": round(px_c, 4),
                        "active_stop": round(stop_v, 4),
                        "ema20": round(e20, 4) if not np.isnan(e20) else None,
                        "reason_code": "+".join(reasons),
                        "trimmed": True,
                    }
                )

    # 2. New Pullback Entries (Rule A + Rule B via EconomicGraphGuard)
    top12_tickers = [x["ticker"] for x in top12_leaders]
    nlv_close = float(portfolio_state["nlv_close"])
    sim_liquid_cash = float(portfolio_state["liquid_cash"])
    equity_invested_close = float(portfolio_state["equity_invested_close"])

    if regime_green and top12_tickers:
        cands: List[Tuple[float, str, float, float, float]] = []
        for t in top12_tickers:
            if t not in open_positions and bool(pb_signal.loc[dt, t]):
                px_c = float(c.loc[dt, t])
                atr_v = float(atr14.loc[dt, t])
                rs_v = float(rs20.loc[dt, t])
                if not (np.isnan(px_c) or np.isnan(atr_v) or np.isnan(rs_v)):
                    s_ref = px_c - cfg.atr_stop_mult * atr_v
                    cands.append((rs_v, t, s_ref, px_c, atr_v))
        cands.sort(reverse=True)

        # Conservative pre-settlement state (identical to simulate_variant)
        sim_open: List[str] = list(open_positions.keys())
        sim_untrimmed_tickers: List[str] = [
            t for t, p in open_positions.items() if not bool(p["trimmed"])
        ]
        sim_untrimmed_count = len(sim_untrimmed_tickers)
        sim_gross_exp = (equity_invested_close / nlv_close) if nlv_close > 0 else 0.0

        for rs_v, t, s_ref, px_c, atr_v in cands:
            if sim_untrimmed_count >= guard.max_expanded_slots:
                blocked_candidates.append(
                    {
                        "ticker": t,
                        "rs20": round(rs_v, 6),
                        "ref_close": round(px_c, 4),
                        "reason_code": "MAX_EXPANDED_SLOTS_FULL",
                        "slot_tier": "BLOCKED",
                        "min_hops_to_holdings": "INF",
                        "closest_holding": None,
                        "violated_hub_or_peer": None,
                    }
                )
                continue

            est_dist = min(
                max((px_c - s_ref) / px_c if px_c > s_ref else 0.03, cfg.min_stop_pct),
                cfg.max_stop_pct,
            )
            est_weight = min(cfg.max_single_position_pct, cfg.risk_per_trade_pct / est_dist)
            est_proj_exp = sim_gross_exp + est_weight

            decision = guard.evaluate_candidate(
                candidate=t,
                open_holdings=sim_open,
                untrimmed_open_count=sim_untrimmed_count,
                projected_gross_exposure=est_proj_exp,
                as_of_date=dt_str,
                untrimmed_holdings=sim_untrimmed_tickers,
            )
            dec_dict = decision.to_json_dict()

            if decision.allowed:
                stop_px_unrounded = px_c * (1.0 - est_dist)
                stop_px = round(stop_px_unrounded, 2)
                min_cash_pct = 0.10 if decision.slot_tier == "ORTHOGONAL_5_6" else 0.02
                risk_denom = px_c - stop_px_unrounded
                risk_sh = int((nlv_close * cfg.risk_per_trade_pct) // risk_denom) if risk_denom > 0 else 0
                cap_sh = int((nlv_close * cfg.max_single_position_pct) // px_c) if px_c > 0 else 0
                cash_sh = int(max(0.0, sim_liquid_cash - nlv_close * min_cash_pct) // px_c) if px_c > 0 else 0
                staged_qty = min(risk_sh, cap_sh, cash_sh)

                if staged_qty >= 1:
                    est_notional = staged_qty * px_c
                    staged_signals.append(
                        {
                            "action": "BUY",
                            "ticker": t,
                            "qty": staged_qty,
                            "ref_close": round(px_c, 4),
                            "est_notional": round(est_notional, 2),
                            "stop_px": stop_px,
                            "stop_dist_pct": round(est_dist * 100.0, 2),
                            "est_weight_pct": round(est_weight * 100.0, 2),
                            "rs20": round(rs_v, 6),
                            "atr14": round(atr_v, 4),
                            "slot_tier": decision.slot_tier,
                            "reason_code": decision.reason_code,
                            "min_hops_to_holdings": dec_dict["min_hops_to_holdings"],
                            "closest_holding": decision.closest_holding,
                            "sizing_breakdown": {
                                "risk_sh": risk_sh,
                                "cap_sh": cap_sh,
                                "cash_sh": cash_sh,
                                "min_cash_pct": min_cash_pct,
                            },
                            "neighbor_context_1hop": guard.get_1hop_context(t, dt_str),
                        }
                    )
                    sim_liquid_cash -= est_notional
                    sim_open.append(t)
                    sim_untrimmed_tickers.append(t)
                    sim_untrimmed_count += 1
                    sim_gross_exp = est_proj_exp
                else:
                    blocked_candidates.append(
                        {
                            "ticker": t,
                            "rs20": round(rs_v, 6),
                            "ref_close": round(px_c, 4),
                            "reason_code": "ZERO_STAGED_SHARES",
                            "slot_tier": decision.slot_tier,
                            "min_hops_to_holdings": dec_dict["min_hops_to_holdings"],
                            "closest_holding": decision.closest_holding,
                            "violated_hub_or_peer": None,
                            "sizing_breakdown": {
                                "risk_sh": risk_sh,
                                "cap_sh": cap_sh,
                                "cash_sh": cash_sh,
                            },
                        }
                    )
            else:
                blocked_candidates.append(
                    {
                        "ticker": t,
                        "rs20": round(rs_v, 6),
                        "ref_close": round(px_c, 4),
                        "reason_code": decision.reason_code,
                        "slot_tier": decision.slot_tier,
                        "min_hops_to_holdings": dec_dict["min_hops_to_holdings"],
                        "closest_holding": decision.closest_holding,
                        "violated_hub_or_peer": decision.violated_hub_or_peer,
                    }
                )

    # 3. SGOV Cash-Sweep Funding Calculation
    total_buy_notional = sum(float(s["est_notional"]) for s in staged_signals if s["action"] == "BUY")
    required_cash_buffered = total_buy_notional * 1.01
    settled_cash_usd = float(portfolio_state["settled_cash_usd"])
    sgov_qty_held = int(portfolio_state["sgov_qty_held"])
    sgov_price = float(portfolio_state["sgov_price"])
    shortfall_usd = max(0.0, required_cash_buffered - settled_cash_usd)

    if shortfall_usd > 0 and sgov_qty_held > 0 and sgov_price > 0:
        sgov_funding_sell_qty = min(sgov_qty_held, int(math.ceil(shortfall_usd / sgov_price)))
    else:
        sgov_funding_sell_qty = 0

    sgov_funding = {
        "total_staged_buy_notional": round(total_buy_notional, 2),
        "required_cash_with_1pct_buffer": round(required_cash_buffered, 2),
        "settled_cash_usd": round(settled_cash_usd, 2),
        "cash_shortfall_usd": round(shortfall_usd, 2),
        "sgov_qty_held": sgov_qty_held,
        "sgov_price": round(sgov_price, 4),
        "sgov_funding_sell_qty": sgov_funding_sell_qty,
        "needs_sgov_liquidation": sgov_funding_sell_qty > 0,
    }

    return regime, staged_signals, blocked_candidates, sgov_funding


# ---------------------------------------------------------------------------
# 5. CLI Entrypoint
# ---------------------------------------------------------------------------

def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Book B Gate 2 Deterministic Daily Scanner (Zero-Rewrite Adapter)"
    )
    parser.add_argument(
        "--as-of",
        type=str,
        default=None,
        help="Target trading date YYYY-MM-DD (default: latest completed US market close in ET)",
    )
    parser.add_argument(
        "--skip-sync",
        action="store_true",
        help="Skip Alpaca OHLCV incremental sync and use existing /opt/book-b/state CSVs",
    )
    parser.add_argument(
        "--json",
        action="store_true",
        dest="emit_json",
        help="Emit clean JSON only on stdout",
    )
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    env = load_dotenv(ENV_PATH)
    cfg = BacktestConfig()
    guard = EconomicGraphGuard(GRAPH_PATH)

    latest_close = latest_completed_us_close()
    if args.as_of:
        requested_as_of = date.fromisoformat(args.as_of)
        if requested_as_of > latest_close:
            _warn(
                f"Requested --as-of {requested_as_of.isoformat()} is after latest completed US close "
                f"{latest_close.isoformat()}; clamping to {latest_close.isoformat()} to avoid incomplete intraday bar."
            )
            effective_as_of = latest_close
        else:
            effective_as_of = requested_as_of
    else:
        effective_as_of = latest_close

    state_stocks_csv, state_bench_csv = ensure_state_csvs()
    session = requests.Session()

    # Step 1: Incremental OHLCV Sync
    if args.skip_sync:
        sync_summary: Dict[str, Any] = {"skipped": True, "effective_as_of": effective_as_of.isoformat()}
    else:
        stocks_sync = sync_state_csv(
            csv_path=state_stocks_csv,
            symbols=sorted(guard.tradable_tickers),
            target_end_date=effective_as_of,
            include_row_id=True,
            env=env,
            session=session,
        )
        bench_sync = sync_state_csv(
            csv_path=state_bench_csv,
            symbols=list(BENCH_TICKERS),
            target_end_date=effective_as_of,
            include_row_id=False,
            env=env,
            session=session,
        )
        sync_summary = {
            "skipped": False,
            "effective_as_of": effective_as_of.isoformat(),
            "stocks": stocks_sync,
            "benchmarks": bench_sync,
        }

    # Step 2: Load market data & indicators via Gate 1 core (Zero Rewrite)
    data = load_and_prepare_market_data(state_stocks_csv, state_bench_csv)
    c: pd.DataFrame = data["c"]  # type: ignore[assignment]
    eligible_dates = c.index[c.index <= pd.Timestamp(effective_as_of.isoformat())]
    if len(eligible_dates) == 0:
        raise RuntimeError(f"No market data available on or before {effective_as_of.isoformat()}")
    dt = pd.Timestamp(eligible_dates[-1])

    # Step 3: Broker Position Reconciliation & SGOV Accounting
    account, broker_positions = fetch_broker_state(env, session)
    portfolio_state, open_positions = reconcile_positions(account, broker_positions, data, dt, cfg)

    # Step 4: Weekly Top-12 Leaders & Deterministic Signal Generation
    rebal_dt, is_rebal_day, top12_leaders = compute_top12_leaders(data, dt, cfg)
    regime, staged_signals, blocked_candidates, sgov_funding = evaluate_signals(
        data=data,
        dt=dt,
        cfg=cfg,
        guard=guard,
        portfolio_state=portfolio_state,
        open_positions=open_positions,
        top12_leaders=top12_leaders,
    )

    output = {
        "as_of": dt.strftime("%Y-%m-%d"),
        "requested_as_of": args.as_of or latest_close.isoformat(),
        "top12_rebalance_date": rebal_dt.strftime("%Y-%m-%d"),
        "is_rebalance_day": is_rebal_day,
        "regime": regime,
        "sync_summary": sync_summary,
        "portfolio_state": portfolio_state,
        "open_positions": list(open_positions.values()),
        "top12_leaders": top12_leaders,
        "staged_signals": staged_signals,
        "blocked_candidates": blocked_candidates,
        "sgov_funding": sgov_funding,
    }

    if args.emit_json:
        print(json.dumps(output, indent=2))
    else:
        print(f"Book B Gate 2 Daily Scan — as_of={output['as_of']} (rebal={output['top12_rebalance_date']})")
        print(
            f"Regime: {'GREEN' if regime['regime_green'] else 'RED'} "
            f"(QQQ={regime['qqq_close']}, SMA50={regime['qqq_sma50']})"
        )
        print(
            f"Portfolio: NLV={portfolio_state['nlv_close']}, Cash={portfolio_state['settled_cash_usd']}, "
            f"SGOV={portfolio_state['sgov_market_value']} ({portfolio_state['sgov_qty_held']} sh), "
            f"Equities={portfolio_state['equity_invested_close']} ({portfolio_state['open_equity_count']} open)"
        )
        print(f"Top-12 Leaders: {', '.join(x['ticker'] for x in top12_leaders)}")
        print(f"Staged Signals ({len(staged_signals)}): {[f'{s["action"]}:{s["ticker"]}x{s["qty"]}' for s in staged_signals]}")
        print(f"Blocked Candidates ({len(blocked_candidates)}): {[f'{b["ticker"]}({b["reason_code"]})' for b in blocked_candidates]}")
        print(f"SGOV Funding Sell Qty: {sgov_funding['sgov_funding_sell_qty']}")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())

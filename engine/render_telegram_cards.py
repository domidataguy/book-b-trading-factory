#!/usr/bin/env python3
"""
Book B Telegram visual card renderer (1280x920 PNG + short Telegram HTML caption).

READ-ONLY presentation layer:
- Reads /opt/book-b/state/* and (optionally) live Alpaca PAPER account/positions via GET only.
- Never places, modifies, or cancels orders; refuses any broker URL that is not
  paper-api.alpaca.markets (paper_only lock).
- Never writes to /opt/book-b/state or /opt/book-b/data.
- Gate-3 scorecard is computed by the existing gate3_readiness_service.evaluate_gate3_readiness
  (imported read-only, no rewrite of scoring math).

Modes:
  --mode morning_dashboard   Daily overview dashboard with Live vs Gate-1 parity panel
  --mode status_dashboard    Live status dashboard (/status) with live timestamp and parity panel
  --mode lunch_decision      Per-candidate 12:30-14:00 HKT decision card

Stdout: single JSON object {"png_path", "width", "height", "mode", "html_caption", ...}
"""
from __future__ import annotations

import argparse
import html
import json
import math
import os
import re
import sys
import warnings
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Tuple

sys.dont_write_bytecode = True  # keep /opt/book-b/__pycache__ untouched

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.patches import FancyBboxPatch, Rectangle, Wedge  # noqa: E402

BASE_DIR = Path(__file__).resolve().parent
STATE_DIR = BASE_DIR / "state"
ENV_PATH = BASE_DIR / ".env"
READINESS_STATE = STATE_DIR / "gate2_readiness_state.json"
TOP12_STATE = STATE_DIR / "top12_state.json"
POSITIONS_META = STATE_DIR / "positions_meta.json"
STOCKS_CSV = STATE_DIR / "book_b_96_stocks_daily_10y_listed_only_cleaned.csv"
BENCH_CSV = STATE_DIR / "book_b_regime_benchmarks_daily.csv"
GRAPH_JSON = BASE_DIR / "economic_graph.json"

PAPER_HOST = "paper-api.alpaca.markets"
HKD_PER_USD = 7.80
MAX_SLOTS = 6
DD_CAP_PCT = 8.0
TARGET_GAIN = 0.09
FUNDING_BUFFER = 1.01
RR_NORMALIZER = 2.25
ORTHOGONAL_BONUS = 0.15
D = "$"

# Gate-1 OOS Graph V1.2 baseline constants (Live Paper vs Backtest Parity)
G1_CAGR_PCT = 14.91
G1_DAILY_DRIFT_PCT = 0.0552
G1_DAILY_SIGMA_PCT = 0.938
G1_MAX_DD_PCT = -16.45
G1_SLIPPAGE_CAP_BPS = 15.0
G1_AVG_INVESTED_PCT = 38.57
G1_PF = 1.61
G1_WIN_RATE_PCT = 48.75

FIG_W, FIG_H, DPI = 12.8, 9.2, 100
PX_W, PX_H = 1280, 920

C = {
    "bg": "#0F172A",
    "card": "#1E293B",
    "card2": "#172033",
    "border": "#334155",
    "text": "#F8FAFC",
    "muted": "#94A3B8",
    "green": "#10B981",
    "green2": "#22C55E",
    "amber": "#F59E0B",
    "red": "#EF4444",
    "sky": "#38BDF8",
    "track": "#334155",
    "row": "#243247",
}

FONT_STACK = ["Noto Sans CJK HK", "Noto Sans CJK TC", "Noto Sans CJK JP", "DejaVu Sans"]

SECTOR_EN = {
    "AI Networking": "AI Networking",
    "Custom AI Silicon & Networking": "AI Silicon",
    "Foundry & Semi Equipment": "Semiconductors",
    "Cybersecurity": "Cybersecurity",
    "Enterprise AI & Cloud Software": "Cloud SW",
    "Power & Grid Infrastructure": "Power & Grid",
    "Consumer Internet & E-Commerce": "Internet",
    "Aerospace, Defense & Autonomous": "Aerospace & Defense",
    "Fintech, Payments & Digital Brokerage": "Fintech",
    "Biopharma, MedTech & Diagnostics": "Biotech & MedTech",
    "Consumer Brands & Dining": "Consumer Brands",
}
SECTOR_FALLBACK_EN = {
    "semiconductor": "Semiconductors", "software": "Software", "industrial": "Industrials",
    "health": "Healthcare", "financial": "Financials", "energy": "Energy",
    "consumer": "Consumer", "technology": "Technology", "tech": "Technology",
}


# ---------------------------------------------------------------------------
# Small helpers
# ---------------------------------------------------------------------------

def warn(msg: str) -> None:
    print(f"[render_telegram_cards] {msg}", file=sys.stderr)


def to_float(v: Any) -> Optional[float]:
    if v is None or isinstance(v, bool):
        return None
    if isinstance(v, (int, float)):
        f = float(v)
        return None if math.isnan(f) else f
    s = str(v).strip().replace(",", "").replace("$", "").replace("%", "")
    if not s or s.lower() in ("nan", "none", "null", "n/a", "—"):
        return None
    try:
        f = float(s)
    except ValueError:
        return None
    return None if math.isnan(f) else f


def to_bool(v: Any, default: bool = False) -> bool:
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


def first(d: Dict[str, Any], *keys: str) -> Any:
    for k in keys:
        if isinstance(d, dict) and k in d and d[k] is not None and str(d[k]).strip() != "":
            return d[k]
    return None


def read_json(path: Path, default: Any) -> Any:
    try:
        with open(path, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return default


def norm_tier(v: Any) -> str:
    s0 = str(v or "")
    s = s0.strip().upper()
    for t in ("GREEN", "YELLOW", "RED"):
        if t in s:
            return t
    if "綠" in s0:
        return "GREEN"
    if "黃" in s0:
        return "YELLOW"
    if "紅" in s0:
        return "RED"
    return "GREEN" if not s else s


def _num(v: float, dec: int) -> str:
    return f"{abs(v):,.{dec}f}"


def fmt_usd(v: Optional[float], dec: int = 0, sign: bool = False) -> str:
    if v is None:
        return "—"
    if sign:
        return ("+" if v >= 0 else "-") + D + _num(v, dec)
    return ("-" if v < 0 else "") + D + _num(v, dec)


def fmt_hkd(v: Optional[float], sign: bool = False) -> str:
    if v is None:
        return "—"
    h = v * HKD_PER_USD
    if sign:
        return ("+" if h >= 0 else "-") + "HK" + D + f"{abs(h):,.0f}"
    return ("-" if h < 0 else "") + "HK" + D + f"{abs(h):,.0f}"


def fmt_px(v: Optional[float]) -> str:
    return "—" if v is None else D + f"{v:,.2f}"


def fmt_pct(v: Optional[float], dec: int = 2, sign: bool = False) -> str:
    if v is None:
        return "—"
    return f"{v:+.{dec}f}%" if sign else f"{v:.{dec}f}%"


def load_sector_map() -> Dict[str, str]:
    g = read_json(GRAPH_JSON, {})
    out: Dict[str, str] = {}
    for n in (g.get("nodes") or []) if isinstance(g, dict) else []:
        sb = n.get("sector_bucket")
        if sb and n.get("id"):
            out[str(n["id"]).upper()] = SECTOR_EN.get(sb, sb)
    return out


CJK_RE = re.compile(r"[\u2e80-\u9fff\uf900-\ufaff\uff00-\uffef\u3000-\u303f]")


def is_english(v: Any) -> bool:
    """True if v is non-empty text containing no CJK characters."""
    return v is not None and str(v).strip() != "" and not CJK_RE.search(str(v))


def sector_en(ticker: str, override: Any, smap: Dict[str, str]) -> str:
    if override and is_english(override):
        s = str(override).strip()
        if s in SECTOR_EN:
            return SECTOR_EN[s]
        for k, v in SECTOR_EN.items():
            if k.lower() == s.lower():
                return v
        if len(s) <= 24 and not s.isupper():
            return s
        for k, v in SECTOR_FALLBACK_EN.items():
            if k in s.lower():
                return v
    return smap.get(ticker.upper(), "Other")


# ---------------------------------------------------------------------------
# Data sources (read-only)
# ---------------------------------------------------------------------------

def load_dotenv(path: Path) -> Dict[str, str]:
    env: Dict[str, str] = {}
    try:
        for line in path.read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            k, v = line.split("=", 1)
            env[k.strip()] = v.strip().strip('"').strip("'")
    except Exception:
        pass
    return env


def fetch_broker_readonly() -> Optional[Dict[str, Any]]:
    """GET-only Alpaca Paper account + positions. Returns None on any failure."""
    try:
        import requests
    except Exception:
        return None
    env = load_dotenv(ENV_PATH)
    base = (env.get("ALPACA_PAPER_URL") or "").rstrip("/")
    if not base or PAPER_HOST not in base:
        warn("broker skipped: ALPACA_PAPER_URL missing or not the Alpaca Paper endpoint (paper_only lock)")
        return None
    if not env.get("APCA_API_KEY_ID") or not env.get("APCA_API_SECRET_KEY"):
        warn("broker skipped: paper credentials not configured")
        return None
    headers = {
        "APCA-API-KEY-ID": env["APCA_API_KEY_ID"],
        "APCA-API-SECRET-KEY": env["APCA_API_SECRET_KEY"],
        "Accept": "application/json",
    }
    try:
        with requests.Session() as s:
            a = s.get(f"{base}/v2/account", headers=headers, timeout=15)
            if a.status_code != 200:
                warn(f"broker skipped: account HTTP {a.status_code}")
                return None
            acct = a.json()
            expected_acct = (env.get("ALPACA_EXPECTED_ACCOUNT") or os.environ.get("ALPACA_EXPECTED_ACCOUNT") or "").strip()
            if expected_acct and not expected_acct.startswith(("YOUR_", "REPLACE_")) and str(acct.get("account_number", "")) != expected_acct:
                warn("broker skipped: paper account mismatch")
                return None
            p = s.get(f"{base}/v2/positions", headers=headers, timeout=15)
            if p.status_code != 200:
                warn(f"broker skipped: positions HTTP {p.status_code}")
                return None
            positions = p.json()
    except Exception as exc:
        warn(f"broker skipped: {type(exc).__name__}")
        return None

    sgov = None
    equities: List[Dict[str, Any]] = []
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
    return {
        "source": "alpaca_paper_live_readonly",
        "nlv_usd": to_float(acct.get("equity")),
        "settled_cash_usd": to_float(acct.get("cash")) or 0.0,
        "sgov": sgov,
        "open_equity_positions": equities,
    }


def gate3_scorecard(state: Dict[str, Any]) -> Dict[str, Any]:
    if str(BASE_DIR) not in sys.path:
        sys.path.insert(0, str(BASE_DIR))
    try:
        from gate3_readiness_service import evaluate_gate3_readiness  # type: ignore
    except Exception:
        evaluate_gate3_readiness = None  # type: ignore
    nlvs = [float(x) for x in (state.get("daily_nlvs") or []) if to_float(x) is not None]
    if evaluate_gate3_readiness is not None and nlvs:
        return evaluate_gate3_readiness(
            as_of_date=str(state.get("as_of_date", "")),
            daily_nlvs=nlvs,
            closed_trades=list(state.get("closed_trades") or []),
            fill_slippages_bps=list(state.get("fill_slippages_bps") or []),
            ops_error_count=int(state.get("ops_error_count", 0) or 0),
        )
    return {"readiness_score_pct": 0.0, "metrics": {}, "gates": {}}


def qqq_regime(as_of: Optional[str] = None) -> Dict[str, Any]:
    """Same rule as gate2_daily_scan: GREEN iff QQQ close >= 0.99 * QQQ SMA50."""
    try:
        import pandas as pd
        b = pd.read_csv(BENCH_CSV)
        q = b[b["ticker"] == "QQQ"].copy()
        q["Date"] = q["Date"].astype(str)
        q = q.sort_values("Date")
        if as_of:
            q = q[q["Date"] <= as_of]
        q["sma50"] = q["Close"].rolling(50).mean()
        last = q.iloc[-1]
        c, s = float(last["Close"]), float(last["sma50"])
        return {"date": str(last["Date"]), "qqq_close": c, "qqq_sma50": s,
                "regime_green": (not math.isnan(s)) and c >= 0.99 * s}
    except Exception as exc:
        warn(f"regime unavailable: {type(exc).__name__}")
        return {"date": None, "qqq_close": None, "qqq_sma50": None, "regime_green": None}


def load_price_history(ticker: str) -> List[Dict[str, Any]]:
    import pandas as pd
    df = pd.read_csv(STOCKS_CSV, usecols=["Date", "ticker", "Close"])
    df = df[df["ticker"].astype(str).str.upper() == ticker.upper()].copy()
    df["Date"] = df["Date"].astype(str)
    return df.sort_values("Date").to_dict("records")


def normalize_ohlcv(rows: Any) -> List[Dict[str, Any]]:
    out = []
    if isinstance(rows, dict):
        dates = rows.get("dates") or rows.get("date") or []
        closes = rows.get("close") or rows.get("closes") or []
        rows = [{"date": d, "close": c} for d, c in zip(dates, closes)]
    for r in rows or []:
        if isinstance(r, (list, tuple)) and len(r) >= 2:
            r = {"date": r[0], "close": r[-1]}
        if not isinstance(r, dict):
            continue
        c = to_float(first(r, "close", "Close", "c"))
        if c is None:
            continue
        out.append({"date": str(first(r, "date", "Date") or ""), "close": c})
    return out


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
            "max_dd_pct": G1_MAX_DD_PCT, "slippage_cap_bps": G1_SLIPPAGE_CAP_BPS,
            "avg_invested_pct": G1_AVG_INVESTED_PCT, "avg_tbill_cash_pct": 61.4,
            "trades_per_week": 1.1,
            "profit_factor": G1_PF, "win_rate_pct": G1_WIN_RATE_PCT,
        },
    }


# ---------------------------------------------------------------------------
# Input assembly
# ---------------------------------------------------------------------------

def load_input(arg: Optional[str]) -> Dict[str, Any]:
    if not arg:
        return {}
    raw = sys.stdin.read() if arg == "-" else Path(arg).read_text(encoding="utf-8")
    if not raw.strip():
        return {}
    data = json.loads(raw)
    if isinstance(data, list):
        return {"candidates": data}
    if not isinstance(data, dict):
        raise ValueError("input JSON must be an object or a list")
    return data


def sheet_rows(sheet: Any, tab: str) -> List[Dict[str, Any]]:
    if not isinstance(sheet, dict):
        return []
    rows = None
    for k, v in sheet.items():
        if str(k).lower() == tab:
            rows = v
            break
    if not isinstance(rows, list) or not rows:
        return []
    if isinstance(rows[0], dict):
        return [r for r in rows if isinstance(r, dict)]
    if isinstance(rows[0], list):
        hdr = [str(h).strip() for h in rows[0]]
        return [dict(zip(hdr, r)) for r in rows[1:] if isinstance(r, list)]
    return []


def resolve_account(inp: Dict[str, Any], state: Dict[str, Any], use_broker: bool) -> Dict[str, Any]:
    acct_in = inp.get("account") if isinstance(inp.get("account"), dict) else None
    broker = fetch_broker_readonly() if (acct_in is None and use_broker) else None
    src = acct_in if acct_in is not None else broker
    nlvs = [float(x) for x in (state.get("daily_nlvs") or []) if to_float(x) is not None]
    if src is None:
        return {"source": "state_fallback", "nlv_usd": nlvs[-1] if nlvs else None,
                "settled_cash_usd": None, "sgov": None, "open_equity_positions": []}
    sgov = src.get("sgov") if isinstance(src.get("sgov"), dict) else src.get("sgov_cash_sweep")
    if sgov is None and first(src, "sgov_qty", "sgov_market_value") is not None:
        sgov = {"ticker": "SGOV", "qty": to_float(src.get("sgov_qty")),
                "market_value": to_float(src.get("sgov_market_value")),
                "current_price": to_float(src.get("sgov_price"))}
    eq = src.get("open_equity_positions")
    if eq is None:
        eq = src.get("positions") or src.get("open_positions") or []
    if isinstance(eq, dict):
        eq = [dict(v, ticker=k) if isinstance(v, dict) else {"ticker": k} for k, v in eq.items()]
    eq = [e for e in eq if isinstance(e, dict)
          and str(e.get("ticker", e.get("symbol", ""))).upper() != "SGOV"]
    nlv = to_float(first(src, "nlv_usd", "nlv", "equity", "broker_equity_usd", "nlv_live_usd", "total_nlv"))
    cash = to_float(first(src, "settled_cash_usd", "cash", "settled_cash"))
    if nlv is None:
        sgov_mv = to_float((sgov or {}).get("market_value")) or 0.0
        eq_mv = sum(to_float(e.get("market_value")) or 0.0 for e in eq)
        if cash is not None or sgov_mv or eq_mv:
            nlv = (cash or 0.0) + sgov_mv + eq_mv
        else:
            nlv = nlvs[-1] if nlvs else None
    return {"source": "input_json" if acct_in is not None else "alpaca_paper_live_readonly",
            "nlv_usd": nlv, "settled_cash_usd": cash, "sgov": sgov, "open_equity_positions": eq}


def resolve_queued(inp: Dict[str, Any]) -> Optional[int]:
    q = first(inp, "queued_count", "queued_signals", "pending_count")
    if isinstance(q, list):
        return len(q)
    if q is not None and to_float(q) is not None:
        return int(to_float(q))  # type: ignore[arg-type]
    for key in ("candidates", "pending_orders"):
        if isinstance(inp.get(key), list):
            return len(inp[key])
    rows = sheet_rows(inp.get("sheet"), "daily_orders") or sheet_rows(inp.get("sheets"), "daily_orders")
    if rows:
        return sum(1 for r in rows
                   if str(first(r, "status", "Status") or "").strip().upper() == "PENDING_APPROVAL")
    return 0


# ---------------------------------------------------------------------------
# Matplotlib setup & drawing primitives (pixel coordinates, y down)
# ---------------------------------------------------------------------------

def setup_mpl() -> None:
    matplotlib.rcParams["font.family"] = "sans-serif"
    matplotlib.rcParams["font.sans-serif"] = FONT_STACK
    matplotlib.rcParams["axes.unicode_minus"] = False
    try:
        matplotlib.rcParams["text.parse_math"] = False
    except KeyError:
        pass
    matplotlib.rcParams["text.color"] = C["text"]


class Canvas:
    def __init__(self) -> None:
        setup_mpl()
        self.fig = plt.figure(figsize=(FIG_W, FIG_H), dpi=DPI, facecolor=C["bg"])
        self.ax = self.fig.add_axes([0, 0, 1, 1])
        self.ax.set_xlim(0, PX_W)
        self.ax.set_ylim(PX_H, 0)
        self.ax.axis("off")
        self.ax.set_facecolor(C["bg"])
        self.texts: List[Any] = []
        self._drawn = False

    def card(self, x: float, y: float, w: float, h: float, fc: str = C["card"], ec: str = C["border"],
             r: float = 14, lw: float = 1.2, z: int = 1) -> None:
        self.ax.add_patch(FancyBboxPatch((x + r, y + r), w - 2 * r, h - 2 * r,
                                         boxstyle=f"round,pad={r}", fc=fc, ec=ec, lw=lw, zorder=z))

    def pill(self, x: float, y: float, w: float, h: float, fc: str, ec: Optional[str] = None,
             z: int = 3) -> None:
        r = h / 2
        self.ax.add_patch(FancyBboxPatch((x + r, y + r), max(w - 2 * r, 0.1), 0.1,
                                         boxstyle=f"round,pad={r}", fc=fc, ec=ec or fc, lw=1.0, zorder=z))

    def rect(self, x: float, y: float, w: float, h: float, fc: str, z: int = 2) -> None:
        self.ax.add_patch(Rectangle((x, y), w, h, fc=fc, ec="none", zorder=z))

    def text(self, x: float, y: float, s: str, size: float = 14, color: str = C["text"],
             weight: str = "normal", ha: str = "left", va: str = "center", z: int = 5,
             max_w: Optional[float] = None) -> Any:
        t = self.ax.text(x, y, s, fontsize=size, color=color, fontweight=weight, ha=ha, va=va, zorder=z)
        self.texts.append(t)
        if max_w is not None:
            self.fit(t, max_w)
        return t

    def width(self, t: Any) -> float:
        bb = t.get_window_extent(self.fig.canvas.get_renderer())
        return bb.width

    def fit(self, t: Any, max_w: float, min_size: float = 8.0) -> None:
        while self.width(t) > max_w and t.get_fontsize() > min_size:
            t.set_fontsize(t.get_fontsize() - 0.5)

    def wrap(self, s: str, size: float, max_w: float, weight: str = "normal") -> List[str]:
        probe = self.ax.text(0, 0, "", fontsize=size, fontweight=weight)
        lines: List[str] = []
        cur = ""
        tokens = re.findall(r"[A-Za-z0-9" + re.escape("$%.,:+-/≈()") + r"]+|\s+|.", s)
        merged: List[str] = []
        for tok in tokens:
            if merged and tok in "。，、；：！？）」』.,;:!?)":
                merged[-1] += tok
            else:
                merged.append(tok)
        for tok in merged:
            trial = cur + tok
            probe.set_text(trial)
            if self.width(probe) <= max_w or not cur.strip():
                cur = trial
            else:
                lines.append(cur.rstrip())
                cur = tok.lstrip()
        if cur.strip():
            lines.append(cur.rstrip())
        probe.remove()
        return lines

    def save(self, path: Path) -> Tuple[int, int]:
        path.parent.mkdir(parents=True, exist_ok=True)
        with warnings.catch_warnings(record=True) as caught:
            warnings.simplefilter("always")
            self.fig.canvas.draw()
            self.check_bounds()
            tmp = path.with_name(path.name + ".tmp.png")
            self.fig.savefig(tmp, dpi=DPI, facecolor=C["bg"])
        for w in caught:
            msg = str(w.message)
            if "Glyph" in msg and "missing" in msg:
                warn(f"missing glyph: {msg}")
        plt.close(self.fig)
        from PIL import Image
        with Image.open(tmp) as im:
            size = im.size
            if size != (PX_W, PX_H):
                im.convert("RGB").resize((PX_W, PX_H)).save(tmp)
                size = (PX_W, PX_H)
        os.replace(tmp, path)
        try:
            os.chmod(path, 0o644)
        except Exception:
            pass
        return size

    def check_bounds(self) -> None:
        r = self.fig.canvas.get_renderer()
        for t in self.texts:
            bb = t.get_window_extent(r)
            if bb.x0 < -1 or bb.y0 < -1 or bb.x1 > PX_W + 1 or bb.y1 > PX_H + 1:
                warn(f"text outside canvas: {t.get_text()[:40]!r}")


def draw_header(cv: Canvas, title: str, subtitle: str, pills: List[Tuple[str, str, str]]) -> None:
    cv.rect(0, 0, PX_W, 84, C["card2"])
    cv.rect(0, 82, PX_W, 2, C["border"])
    cv.rect(0, 0, 8, 84, C["sky"])
    cv.text(32, 32, title, 25, C["text"], "bold", max_w=640)
    cv.text(32, 63, subtitle, 13.5, C["muted"])
    x = PX_W - 28
    for label, fg, bg in reversed(pills):
        probe = cv.ax.text(0, 0, label, fontsize=14, fontweight="bold")
        w = cv.width(probe) + 34
        probe.remove()
        x -= w
        cv.pill(x, 25, w, 36, bg, fg)
        cv.text(x + w / 2, 43, label, 14, fg, "bold", ha="center")
        x -= 12


def hero_card(cv: Canvas, x: float, y: float, w: float, h: float, label: str, value: str,
              value_color: str, sub1: str, sub2: str = "", accent: str = C["sky"]) -> None:
    cv.card(x, y, w, h)
    cv.rect(x + 16, y + 18, 4, 22, accent)
    cv.text(x + 28, y + 29, label, 13.5, C["muted"], "bold", max_w=w - 44)
    cv.text(x + 18, y + 78, value, 28, value_color, "bold", max_w=w - 34)
    if sub1:
        cv.text(x + 18, y + 116, sub1, 13, C["text"], max_w=w - 34)
    if sub2:
        cv.text(x + 18, y + 139, sub2, 12, C["muted"], max_w=w - 34)


def draw_table(cv: Canvas, x: float, y: float, w: float, cols: List[Tuple[str, float, str]],
               rows: List[List[Tuple[str, Optional[str]]]], row_h: float = 28, size: float = 12.5,
               header_h: float = 28, bold_last: bool = False) -> float:
    cv.rect(x, y, w, header_h, C["row"])
    for (h, rx, ha) in cols:
        cv.text(x + rx * w, y + header_h / 2, h, size - 1, C["muted"], "bold", ha=ha)
    yy = y + header_h
    for i, row in enumerate(rows):
        if i % 2 == 1:
            cv.rect(x, yy, w, row_h, "#1B2638")
        wt = "bold" if (bold_last and i == len(rows) - 1) else "normal"
        for (h, rx, ha), (txt, col) in zip(cols, row):
            cv.text(x + rx * w, yy + row_h / 2, txt, size, col or C["text"], wt, ha=ha)
        yy += row_h
    return yy


# ---------------------------------------------------------------------------
# Caption helpers
# ---------------------------------------------------------------------------

def esc(s: Any) -> str:
    return html.escape(str(s), quote=False)


_SNAKE = re.compile(r"\b[a-z][a-z0-9]*(?:_[a-z0-9]+)+\b")
_ENUM = re.compile(r"\b[A-Z][A-Z0-9]*(?:_[A-Z0-9]+)+\b")
_TAG = re.compile(r"</?([a-zA-Z]+)[^>]*>")
ALLOWED_TAGS = {"b", "i", "code"}


def sanitize_caption(s: str) -> str:
    """Drop leaked internal identifiers and any CJK characters (defence in depth)."""
    return CJK_RE.sub("", _ENUM.sub("", _SNAKE.sub("", s)))


def caption_issues(caption: str) -> List[str]:
    issues = []
    if len(caption) > 650:
        issues.append(f"length {len(caption)} > 650")
    stack: List[str] = []
    for m in _TAG.finditer(caption):
        tag = m.group(1).lower()
        if tag not in ALLOWED_TAGS:
            issues.append(f"tag <{tag}> not allowed")
        if m.group(0).startswith("</"):
            if not stack or stack[-1] != tag:
                issues.append(f"unbalanced </{tag}>")
            else:
                stack.pop()
        else:
            stack.append(tag)
    if stack:
        issues.append(f"unclosed {stack}")
    stripped = _TAG.sub("", caption)
    if "<" in stripped or ">" in stripped:
        issues.append("unescaped angle bracket")
    plain = html.unescape(stripped)
    if False:
        issues.append("raw angle bracket")
    if _SNAKE.search(plain):
        issues.append("snake_case identifier")
    if _ENUM.search(plain):
        issues.append("ALL_CAPS enum")
    if CJK_RE.search(caption):
        issues.append("CJK characters")
    return issues


def finalize_caption(lines: List[str]) -> str:
    lines = [l for l in lines if l is not None]
    cap = sanitize_caption("\n".join(lines))
    while len(cap) > 650 and len(lines) > 1:
        lines = lines[:-1]
        cap = sanitize_caption("\n".join(lines))
    return cap[:650]


# ---------------------------------------------------------------------------
# Mode 1: morning dashboard
# ---------------------------------------------------------------------------

def build_morning(inp: Dict[str, Any], use_broker: bool) -> Dict[str, Any]:
    state = inp.get("readiness_state") if isinstance(inp.get("readiness_state"), dict) else read_json(READINESS_STATE, {})
    if isinstance(inp.get("top12_state"), dict):
        top12 = inp["top12_state"]
    elif isinstance(inp.get("top12"), dict):
        top12 = inp["top12"]
    elif isinstance(inp.get("top12"), list):
        top12 = {"leaders": inp["top12"]}
    else:
        top12 = read_json(TOP12_STATE, {})
    acct = resolve_account(inp, state, use_broker)
    g3 = inp.get("gate3")
    sc = g3 if isinstance(g3, dict) and isinstance(g3.get("metrics"), dict) else gate3_scorecard(state)
    as_of = str(first(inp, "as_of_date") or state.get("as_of_date") or top12.get("as_of_date") or "")
    regime = inp.get("regime") if isinstance(inp.get("regime"), dict) else None
    if regime is None or first(regime, "regime_green") is None:
        rg = first(inp, "regime_green")
        regime = {"regime_green": to_bool(rg)} if rg is not None else qqq_regime(as_of or None)

    nlvs = [float(x) for x in (state.get("daily_nlvs") or []) if to_float(x) is not None]
    nlv = acct.get("nlv_usd")
    base = to_float(inp.get("baseline_nlv_usd")) or (nlvs[0] if nlvs else None)
    pnl = (nlv - base) if (nlv is not None and base) else None
    pnl_pct = (pnl / base * 100.0) if (pnl is not None and base) else None
    m = sc.get("metrics", {}) or {}
    maxdd = to_float(m.get("max_paper_dd_pct")) or 0.0
    equities = acct.get("open_equity_positions") or []
    days_p = int(to_float(m.get("paper_trading_days")) or max(0, len(nlvs) - 1))
    ledger_nlv = nlvs[-1] if nlvs else None
    nlv_par = ledger_nlv if ledger_nlv is not None else nlv
    slips = [to_float(x) for x in (state.get("fill_slippages_bps") or [])]
    slips = [x for x in slips if x is not None]
    eq_mv = 0.0
    for e in equities:
        mv = to_float(e.get("market_value"))
        if mv is None:
            last = to_float(first(e, "current_price", "last_price", "price"))
            mv = (last or 0.0) * (to_float(e.get("qty")) or 0.0)
        eq_mv += mv or 0.0
    parity = compute_parity(
        days=days_p, nlv_current=nlv_par, baseline_nlv=base,
        live_max_dd_pct=maxdd,
        mean_slippage_bps=(sum(slips) / len(slips)) if slips else to_float(m.get("mean_slippage_bps")),
        fills_recorded=len(slips) if slips else (1 if m.get("mean_slippage_bps") is not None else 0),
        equity_mv=eq_mv, nlv_for_invested=nlv,
        closed_trades=list(state.get("closed_trades") or []),
        profit_factor=to_float(m.get("profit_factor")),
        sgov_mv=to_float((acct.get("sgov") or {}).get("market_value")),
        nlv_for_sgov=nlv,
    )
    return {
        "parity": parity, "state": state,
        "as_of": as_of, "acct": acct, "sc": sc, "regime": regime, "nlv": nlv, "base": base,
        "pnl": pnl, "pnl_pct": pnl_pct, "maxdd": maxdd, "equities": equities,
        "queued": resolve_queued(inp), "leaders": list(top12.get("leaders") or [])[:6],
        "slots_used": len(equities),
        "top12_date": str(top12.get("rebalance_date") or top12.get("as_of_date") or ""),
    }


def render_morning(d: Dict[str, Any], out: Path, status: bool = False) -> Tuple[int, int]:
    cv = Canvas()
    rg = d["regime"].get("regime_green")
    if rg is True:
        rp = ("● QQQ Risk-On", "#D1FAE5", "#065F46")
    elif rg is False:
        rp = ("● QQQ Risk-Off", "#FEE2E2", "#991B1B")
    else:
        rp = ("● QQQ Regime N/A", C["text"], C["border"])
    if status:
        draw_header(cv, "Book B Live Status Dashboard",
                    f"Live as of {d.get('live_ts', '')}  |  Settlement Date {d['as_of'] or '—'}",
                    [("PAPER ONLY", "#BAE6FD", "#0C4A6E"), ("● LIVE STATUS", "#E0E7FF", "#3730A3"), rp])
    else:
        draw_header(cv, "Book B Morning Dashboard", f"Settlement Date {d['as_of'] or '—'}  |  Paper account overview & Gate-3 readiness",
                    [("PAPER ONLY", "#BAE6FD", "#0C4A6E"), rp])

    y0, h0, gap = 100, 160, 16
    w0 = (PX_W - 56 - 3 * gap) / 4
    xs = [28 + i * (w0 + gap) for i in range(4)]
    nlv = d["nlv"]
    live = d["acct"]["source"] != "state_fallback"
    hero_card(cv, xs[0], y0, w0, h0, "Total Account NLV", fmt_usd(nlv), C["text"],
              f"≈ {fmt_hkd(nlv)} (FX 7.80)",
              "Alpaca paper account (live)" if live else "Latest ledger close NLV", C["sky"])
    pnl, pp = d["pnl"], d["pnl_pct"]
    pcol = C["green2"] if (pnl or 0) >= 0 else C["red"]
    hero_card(cv, xs[1], y0, w0, h0, "Cumulative Net P&L",
              fmt_usd(pnl, 0, sign=True) if pnl is not None else "—", pcol,
              f"Return {fmt_pct(pp, 3, sign=True)} (baseline {fmt_usd(d['base'])})",
              f"MaxDD {d['maxdd']:.2f}%  |  Cap -{DD_CAP_PCT:.1f}%", pcol)
    sc = d["sc"]
    score = to_float(sc.get("readiness_score_pct")) or 0.0
    gates = sc.get("gates", {}) or {}
    passed = sum(1 for v in gates.values() if v)
    hero_card(cv, xs[2], y0, w0, h0, "Real-Trade Readiness", f"{score:.1f}%",
              C["amber"] if score < 100 else C["green2"],
              f"{passed} / 6 Gates Passed", "All 6 gates must pass before real-trade review", C["amber"])
    q = d["queued"]
    qn = q if q is not None else 0
    hero_card(cv, xs[3], y0, w0, h0, "12:30 HKT Queued",
              f"{qn} Candidate" + ("" if qn == 1 else "s"), C["sky"],
              f"{d['slots_used']} / {MAX_SLOTS} Stock Slots",
              "Decide manually 12:30-14:00 HKT" if qn else "No signals queued", C["sky"])

    # Left panel: gauge + gates
    lx, ly, lw, lh = 28, 272, 600, 424
    cv.card(lx, ly, lw, lh)
    cv.text(lx + 22, ly + 30, "Gate-3 Real-Money Readiness", 16, C["text"], "bold")
    cv.text(lx + lw - 22, ly + 30, "0% → 100%", 12, C["muted"], ha="right")

    gw, gh = 250, 164
    gax = cv.fig.add_axes([(lx + (lw - gw) / 2) / PX_W, 1 - (ly + 206) / PX_H, gw / PX_W, gh / PX_H])
    gax.set_xlim(-1.25, 1.25)
    gax.set_ylim(-0.40, 1.34)
    gax.set_aspect("equal")
    gax.axis("off")
    gax.patch.set_alpha(0)
    gax.add_patch(Wedge((0, 0), 1.0, 0, 180, width=0.26, fc=C["track"], ec="none"))
    frac = max(0.0, min(1.0, score / 100.0))
    gcol = C["green2"] if score >= 80 else (C["amber"] if score >= 30 else C["sky"])
    if frac > 0:
        gax.add_patch(Wedge((0, 0), 1.0, 180 - 180 * frac, 180, width=0.26, fc=gcol, ec="none"))
    for pct, ang in ((0, 180), (50, 90), (100, 0)):
        a = math.radians(ang)
        rr_ = 1.17 if pct != 50 else 1.20
        gax.text(rr_ * math.cos(a), rr_ * math.sin(a), f"{pct}%",
                 ha="center", va="center", fontsize=10, color=C["muted"])
    gax.text(0, 0.30, f"{score:.1f}%", ha="center", va="center", fontsize=28, fontweight="bold", color=C["text"])
    gax.text(0, -0.27, f"{passed} / 6 Gates Passed", ha="center", va="center", fontsize=12, color=gcol, fontweight="bold")

    m = sc.get("metrics", {}) or {}
    days = int(to_float(m.get("paper_trading_days")) or 0)
    ntr = int(to_float(m.get("closed_equity_trades")) or 0)
    nor = int(to_float(m.get("orthogonal_5_6_trades")) or 0)
    pf = to_float(m.get("profit_factor"))
    slip = to_float(m.get("mean_slippage_bps"))
    netret = to_float(m.get("net_return_pct"))
    ops = int(to_float(m.get("ops_error_count")) or 0)
    dd = to_float(m.get("max_paper_dd_pct")) or 0.0

    def gflag(prefix: str) -> bool:
        for k, v in gates.items():
            if str(k).startswith(prefix):
                return bool(v)
        return False

    g4_prog = (0.5 if (netret is not None and netret > 0) else 0.0) + (0.5 if (pf is not None and pf >= 1.2) else 0.0)
    rows = [
        ("G3-1", "Paper Trading Sessions", f"{days} / 63 days", min(1.0, days / 63), gflag("G3_1")),
        ("G3-2", "Closed Equity Trades", f"{ntr} / 20 trades", min(1.0, ntr / 20), gflag("G3_2")),
        ("G3-3", "Orthogonal Slot 5-6 Trades", f"{nor} / 6 trades", min(1.0, nor / 6), gflag("G3_3")),
        ("G3-4", "Net Profit > " + D + "0 & PF >= 1.20x",
         fmt_pct(netret, 2, True) + " | PF " + (f"{pf:.2f}x" if pf is not None else "n/a"),
         g4_prog, gflag("G3_4")),
        ("G3-5", "Mean Fill Slippage <= 15.0 bps",
         (f"{slip:.1f} bps" if slip is not None else "No fills yet"),
         1.0 if gflag("G3_5") else 0.0, gflag("G3_5")),
        ("G3-6", "Max Drawdown <= 8.0% & 0 Ops Errors", f"DD {dd:.2f}% | {ops} err",
         1.0 if gflag("G3_6") else max(0.0, 1 - abs(dd) / DD_CAP_PCT) * 0.5, gflag("G3_6")),
    ]
    by, rh = ly + 240, 30
    bx, bw = lx + 22, lw - 44
    for i, (code, label, val, prog, ok) in enumerate(rows):
        yy = by + i * rh
        lab_t = cv.text(bx, yy + 9, f"{code}  {label}", 12, C["text"], "bold")
        badge_t = cv.text(bx + bw, yy + 9, "[✓ Passed]" if ok else "[• Building]", 12,
                C["green2"] if ok else C["amber"], "bold", ha="right")
        val_right = bx + bw - cv.width(badge_t) - 14
        val_max = val_right - (bx + cv.width(lab_t) + 12)
        val_w = 0.0
        if val:
            probe_v = cv.ax.text(0, 0, val, fontsize=11.5)
            val_w = cv.width(probe_v)
            probe_v.remove()
        cv.fit(lab_t, max(80.0, val_right - val_w - 12 - bx), min_size=9.5)
        cv.text(val_right, yy + 9, val, 11, C["muted"], ha="right", max_w=val_max)
        bar_y = yy + 21
        cv.pill(bx, bar_y, bw, 9, C["track"])
        if prog > 0:
            cv.pill(bx, bar_y, max(9, bw * min(1.0, prog)), 9, C["green2"] if ok else C["sky"])

    # Right top: allocation / holdings
    rx, rw = 644, PX_W - 28 - 644
    ty, th = 272, 214
    cv.card(rx, ty, rw, th)
    acct = d["acct"]
    eq = d["equities"]
    sgov = acct.get("sgov") or {}
    sgov_mv = to_float(sgov.get("market_value"))
    sgov_qty = to_float(sgov.get("qty"))
    cash = to_float(acct.get("settled_cash_usd"))
    tot = nlv or 0.0

    def pct_of(v: Optional[float]) -> str:
        return f"{(v / tot * 100):.1f}%" if (v is not None and tot) else "—"

    if not eq:
        cv.text(rx + 22, ty + 30, "Account Allocation", 16, C["text"], "bold")
        cv.text(rx + rw - 22, ty + 30, "No open equities", 12, C["muted"], ha="right")
        cols = [("Item", 0.03, "left"), ("Shares", 0.50, "right"), ("Value (USD)", 0.76, "right"), ("Weight", 0.97, "right")]
        rows_t = [
            [("SGOV T-Bill Sweep", C["text"]), (f"{sgov_qty:,.0f}" if sgov_qty is not None else "—", None),
             (fmt_usd(sgov_mv, 2), None), (pct_of(sgov_mv), None)],
            [("Settled Cash", C["text"]), ("—", C["muted"]), (fmt_usd(cash, 2), None), (pct_of(cash), None)],
            [("Open Equities (0)", C["text"]), ("0", None), (fmt_usd(0, 2), None), ("0.0%", None)],
            [("Total NLV", C["sky"]), ("", None), (fmt_usd(nlv, 2), C["sky"]), ("100.0%" if tot else "—", C["sky"])],
        ]
        draw_table(cv, rx + 16, ty + 44, rw - 32, cols, rows_t, row_h=25, size=12, header_h=24, bold_last=True)
        aby = ty + th - 14
        cv.text(rx + 22, aby - 12, "Allocation Mix", 10, C["muted"])
        if tot and (sgov_mv is not None or cash is not None):
            xx = rx + 22
            bw_all = rw - 44
            cv.rect(xx, aby, bw_all, 10, C["track"])
            for v, col in ((sgov_mv or 0, C["sky"]), (cash or 0, C["green2"])):
                wpart = bw_all * max(0.0, v) / tot
                if wpart > 0:
                    cv.rect(xx, aby, wpart, 10, col)
                xx += wpart
            cv.text(rx + rw - 22, aby - 12, "Cash", 10, C["green2"], ha="right")
            cv.text(rx + rw - 62, aby - 12, "SGOV", 10, C["sky"], ha="right")
    else:
        cv.text(rx + 22, ty + 30, f"Open Equity Holdings ({len(eq)})", 16, C["text"], "bold")
        cv.text(rx + rw - 22, ty + 30, "Live mark-to-market P&L", 12, C["muted"], ha="right")
        cols = [("Ticker", 0.03, "left"), ("Shares", 0.25, "right"), ("Avg / Last", 0.50, "right"),
                ("Unrealized P&L", 0.78, "right"), ("Weight", 0.97, "right")]
        rows_t = []
        for e in eq[:5]:
            t = str(e.get("ticker", e.get("symbol", ""))).upper()
            avg = to_float(first(e, "avg_entry_price", "avg_price", "cost_basis"))
            last = to_float(first(e, "current_price", "last_price", "price"))
            upl = to_float(first(e, "unrealized_pl", "unrealized_pnl"))
            uplpc = to_float(first(e, "unrealized_plpc", "unrealized_pnl_pct"))
            if uplpc is not None and abs(uplpc) <= 1.5:
                uplpc *= 100
            mv = to_float(e.get("market_value"))
            if mv is None and last is not None:
                mv = last * (to_float(e.get("qty")) or 0)
            col = C["green2"] if (upl or 0) >= 0 else C["red"]
            upl_txt = "—"
            if upl is not None:
                upl_txt = fmt_usd(upl, 0, True) + (f" {uplpc:+.1f}%" if uplpc is not None else "")
            rows_t.append([
                (t, C["text"]), (f"{to_float(e.get('qty')) or 0:,.0f}", None),
                (f"{avg:,.2f} / {last:,.2f}" if avg is not None and last is not None else "—", None),
                (upl_txt, col), (pct_of(mv), None)])
        if len(eq) > 5:
            rows_t.append([(f"... +{len(eq) - 5} more", C["muted"]), ("", None), ("", None), ("", None), ("", None)])
        liq = (sgov_mv or 0) + (cash or 0)
        rows_t.append([("SGOV + Cash", C["sky"]), ("", None), ("", None),
                       (fmt_usd(liq, 0), C["sky"]), (pct_of(liq), C["sky"])])
        rh_ = 24 if len(rows_t) <= 6 else 20
        draw_table(cv, rx + 16, ty + 48, rw - 32, cols, rows_t, row_h=rh_, size=11.5, header_h=26, bold_last=True)

    # Right bottom: top-6 watchlist
    wy, wh = 498, 198
    cv.card(rx, wy, rw, wh)
    cv.text(rx + 22, wy + 30, "Top-6 Weekly Leaders Watchlist", 16, C["text"], "bold")
    cv.text(rx + rw - 22, wy + 30, f"Rebalance {d['top12_date'] or '—'}", 12, C["muted"], ha="right")
    smap = load_sector_map()
    cols = [("Rank", 0.03, "left"), ("Ticker", 0.13, "left"), ("Sector", 0.26, "left"), ("Close", 0.63, "right"),
            ("Score", 0.73, "right"), ("Status", 0.97, "right")]
    rows_t = []
    for i, L in enumerate(d["leaders"]):
        t = str(L.get("ticker", "")).upper()
        close = to_float(first(L, "close_as_of", "close_at_rebal", "close", "ref_close"))
        comp = to_float(first(L, "comp_score", "composite_score"))
        pb = to_bool(first(L, "pb_signal_as_of", "pb_signal", "pullback_signal"), False)
        sma50 = to_float(first(L, "sma50_at_rebal", "sma50"))
        override_status = first(L, "status_en", "status")
        if override_status and is_english(override_status):
            st, scol = str(override_status), C["text"]
        elif pb:
            st, scol = "✓ Signal Ready", C["green2"]
        elif close is not None and sma50 is not None and close < sma50:
            st, scol = "● Pullback Watch", C["amber"]
        else:
            st, scol = "▲ Leading", C["sky"]
        rows_t.append([(f"#{L.get('rank', i + 1)}", C["muted"]), (t, C["text"]),
                       (sector_en(t, first(L, "sector_en", "sector"), smap), C["muted"]),
                       (fmt_px(close), None),
                       (f"{comp:.3f}" if comp is not None else "—", None), (st, scol)])
    if not rows_t:
        rows_t = [[("—", C["muted"]), ("No data", C["muted"]), ("", None), ("", None), ("", None), ("", None)]]
    draw_table(cv, rx + 16, wy + 46, rw - 32, cols, rows_t, row_h=23, size=11.5, header_h=24)
    draw_parity_panel(cv, d["parity"], 28, 708, PX_W - 56, 192)
    return cv.save(out)


def _signed_pct(v: Optional[float], dec: int = 2) -> str:
    return "n/a" if v is None else f"{v:+.{dec}f}%"


def _money_signed(v: Optional[float]) -> str:
    if v is None:
        return "n/a"
    if v < 0:
        return "-$" + format(abs(v), ",.0f")
    if v > 0:
        return "+$" + format(v, ",.0f")
    return "$0"


def draw_parity_panel(cv: Canvas, pz: Dict[str, Any], x: float, y: float, w: float, h: float) -> None:
    cv.card(x, y, w, h)
    cv.text(x + 22, y + 22, "LIVE PAPER vs. GATE-1 BACKTEST (2022–2026 OOS, Graph V1.2, 281 Trades)", 15, C["text"], "bold")
    days = int(pz.get("days") or 0)
    cv.text(x + w - 22, y + 22, f"{days} finalized paper session" + ("" if days == 1 else "s"), 11.5, C["muted"], ha="right")

    net_txt = _money_signed(pz.get("live_net_usd"))
    live_pct = _signed_pct(pz.get("live_cum_pct"))
    tag = str(pz.get("pace_status") or "QUIET")
    tag_col = {"ON PACE": C["green2"], "AHEAD": C["sky"], "QUIET": C["amber"]}.get(tag, C["muted"])
    band = pz.get("normal_band_pct")
    band_txt = "n/a" if band is None else "±" + format(band, ".2f") + "%"

    win = pz.get("win_rate_pct")
    pf = pz.get("profit_factor")
    win_txt = "n/a" if win is None else f"{win:.1f}%"
    pf_txt = "n/a" if pf is None else f"{pf:.2f}x"

    dd = pz.get("live_max_dd_pct") or 0.0
    dd_txt = "0.00%" if abs(dd) < 0.005 else f"{dd:.2f}%"
    dd_ok = dd >= -DD_CAP_PCT

    n_closed = int(pz.get("closed_trades") or 0)
    tpw = pz.get("trades_per_week")
    tpw_txt = "n/a" if tpw is None else f"{tpw:.1f}/wk"
    sgov = pz.get("sgov_cash_pct")
    sgov_txt = "n/a" if sgov is None else f"{sgov:.1f}%"

    slip = pz.get("mean_slippage_bps")
    slip_txt = "n/a" if slip is None else f"{slip:.1f} bps"

    rows = [
        ("Return Pace",
         f"Live Net {net_txt} ({live_pct})",
         f"+{G1_CAGR_PCT:.2f}%/yr (+0.06%/d, +0.28%/wk; normal band ±0.94%*sqrt(days), now {band_txt})",
         tag, tag_col),
        ("Win & Payoff",
         f"Live Win {win_txt}  |  PF {pf_txt}",
         f"{G1_WIN_RATE_PCT:.1f}% Win  |  {G1_PF:.2f}x Profit Factor (" + "$1.61 won per $1 lost)",
         "No closed trades yet" if not n_closed else "Realized",
         C["muted"] if not n_closed else C["text"]),
        ("Drawdown Safety",
         f"Live MaxDD {dd_txt}",
         f"-{DD_CAP_PCT:.1f}% Paper Hard Cap ({G1_MAX_DD_PCT:.2f}% Historical OOS Worst DD)",
         "Within cap" if dd_ok else "Cap breached",
         C["green2"] if dd_ok else C["red"]),
        ("Pace & Patience",
         f"Live {n_closed} trade" + ("" if n_closed == 1 else "s") + f" ({tpw_txt})  |  SGOV {sgov_txt} of NLV",
         "~1.1 trades/wk  |  61.4% avg T-Bill cash",
         "Waiting" if n_closed == 0 else "Active",
         C["muted"] if n_closed == 0 else C["sky"]),
        ("Fill Slippage",
         f"Live Avg {slip_txt}" + ("" if slip is None else f"  |  {pz.get('fills_recorded', 0)} fills"),
         f"{G1_SLIPPAGE_CAP_BPS:.1f} bps (0.15%) cost budget",
         "No fills yet" if slip is None else ("Within budget" if slip <= G1_SLIPPAGE_CAP_BPS else "Over budget"),
         C["muted"] if slip is None else (C["green2"] if slip <= G1_SLIPPAGE_CAP_BPS else C["red"])),
    ]
    top = y + 40
    row_h = (h - 48) / 5
    for i, (label, live, bench, status, scol) in enumerate(rows):
        ry = top + i * row_h
        if i % 2 == 0:
            cv.card(x + 12, ry, w - 24, row_h - 3, fc=C["card2"], ec=C["card2"], r=8)
        cy = ry + (row_h - 3) / 2
        cv.text(x + 24, cy, label, 12, C["text"], "bold", max_w=188)
        cv.text(x + 220, cy, live, 12, C["sky"], "bold", max_w=340)
        cv.text(x + 572, cy, bench, 11.5, C["muted"], max_w=470)
        cv.text(x + w - 24, cy, status, 12, scol, "bold", ha="right", max_w=150)


def caption_morning(d: Dict[str, Any], status: bool = False) -> str:
    rg = d["regime"].get("regime_green")
    reg = "● QQQ Risk-On" if rg is True else ("● QQQ Risk-Off" if rg is False else "● QQQ Regime N/A")
    gates = d["sc"].get("gates", {}) or {}
    passed = sum(1 for v in gates.values() if v)
    score = to_float(d["sc"].get("readiness_score_pct")) or 0.0
    q = d["queued"]
    pz = d.get("parity") or {}
    lines = [
        (f"<b>Book B Live Status Dashboard</b> | Live {esc(d.get('live_ts', ''))}" if status
         else f"<b>Book B Morning Dashboard</b> | Settlement {esc(d['as_of'] or '—')}"),
        f"<code>PAPER ONLY</code> | {reg}",
        "",
        f"Total Account NLV: <b>{esc(fmt_usd(d['nlv']))}</b> (≈{esc(fmt_hkd(d['nlv']))})",
        f"Cumulative Net P&L: <b>{esc(fmt_usd(d['pnl'], 0, True))}</b> ({esc(fmt_pct(d['pnl_pct'], 3, True))}) | MaxDD {d['maxdd']:.2f}% (cap -8.0%)",
        f"Real-Trade Readiness: <b>{score:.1f}%</b> ({passed} / 6 Gates Passed)",
        f"12:30 HKT Queued: <b>{q if q is not None else 0} Candidate{'' if q == 1 else 's'}</b> | {d['slots_used']} / 6 Stock Slots",
    ]
    if pz:
        net_txt = _money_signed(pz.get("live_net_usd"))
        lines.append(
            f"Return Pace: <b>{esc(net_txt)} ({esc(_signed_pct(pz.get('live_cum_pct')))})</b> — "
            f"<b>{esc(str(pz.get('pace_status') or 'QUIET'))}</b> vs +{G1_CAGR_PCT:.2f}%/yr Backtest")
    if d["leaders"] and not status:
        lines.append("Top 3 weekly leaders: " + ", ".join(esc(str(L.get("ticker", ""))) for L in d["leaders"][:3]))
    return finalize_caption(lines)


# ---------------------------------------------------------------------------
# Mode 2: lunch decision
# ---------------------------------------------------------------------------

def pick_candidate(inp: Dict[str, Any], ticker: Optional[str]) -> Dict[str, Any]:
    cand: Dict[str, Any] = {}
    if isinstance(inp.get("candidate"), dict):
        cand = dict(inp["candidate"])
    elif isinstance(inp.get("candidates"), list) and inp["candidates"]:
        lst = [c for c in inp["candidates"] if isinstance(c, dict)]
        if ticker:
            cand = next((dict(c) for c in lst if str(c.get("ticker", "")).upper() == ticker.upper()), {})
        elif lst:
            cand = dict(lst[0])
    elif "ticker" in inp:
        cand = {k: v for k, v in inp.items() if not isinstance(v, (dict, list))}
    for k in ("pullback_reason_en", "catalyst_check_en", "pullback_reason", "catalyst_check",
              "pullback_reason_zh", "catalyst_check_zh", "target_us_open_date", "coach"):
        if k in inp and k not in cand:
            cand[k] = inp[k]
    if ticker and not cand.get("ticker"):
        cand["ticker"] = ticker
    return cand


def ev_score_of(comp: Optional[float], ref: Optional[float], stop: Optional[float], slot_tier: str) -> Optional[float]:
    """Display mirror of the deterministic Gate 2 EV formula (read-only)."""
    if comp is None or ref is None or stop is None or ref <= 0:
        return None
    if comp > 1.0 + 1e-9 and comp <= 100.0:
        comp = comp / 100.0
    sp = (ref - stop) / ref
    if sp <= 0:
        return None
    rr = TARGET_GAIN / sp
    return round(0.50 * comp + 0.35 * min(1.0, rr / RR_NORMALIZER)
                 + (ORTHOGONAL_BONUS if slot_tier == "ORTHOGONAL_5_6" else 0.0), 4)


def build_lunch(inp: Dict[str, Any], args: argparse.Namespace, use_broker: bool) -> Dict[str, Any]:
    state = inp.get("readiness_state") if isinstance(inp.get("readiness_state"), dict) else read_json(READINESS_STATE, {})
    top12 = inp.get("top12_state") if isinstance(inp.get("top12_state"), dict) else read_json(TOP12_STATE, {})
    acct = resolve_account(inp, state, use_broker)
    g3 = inp.get("gate3")
    sc = g3 if isinstance(g3, dict) and isinstance(g3.get("metrics"), dict) else gate3_scorecard(state)
    cand = pick_candidate(inp, args.ticker)
    for attr in ("qty", "ref_close", "stop_px", "risk_tier", "comp_score", "slot_tier", "target_us_open_date"):
        v = getattr(args, attr, None)
        if v is not None:
            cand[attr] = v
    ticker = str(cand.get("ticker") or "").strip().upper()
    if not ticker:
        raise ValueError("lunch_decision requires a ticker (candidate.ticker or --ticker)")

    leader = next((L for L in (top12.get("leaders") or []) if str(L.get("ticker", "")).upper() == ticker), {})
    ref = to_float(first(cand, "ref_close", "limit_px", "limit_price"))
    if ref is None:
        ref = to_float(first(leader, "close_as_of", "close_at_rebal"))
    stop = to_float(first(cand, "stop_px", "stop_ref", "stop_price"))
    qty = to_float(cand.get("qty"))
    comp = to_float(first(cand, "comp_score", "composite_score"))
    if comp is None:
        comp = to_float(leader.get("comp_score"))
    slot_tier = str(cand.get("slot_tier") or "BASE_1_4").upper()
    tier = norm_tier(first(cand, "risk_tier", "risk_badge", "badge"))
    nlv = to_float(cand.get("nlv")) or acct.get("nlv_usd")

    hist_override = first(inp, "ohlcv", "price_history")
    if hist_override is None:
        hist_override = first(cand, "ohlcv", "price_history")
    hist = normalize_ohlcv(hist_override) if hist_override else []
    if not hist:
        try:
            hist = normalize_ohlcv(load_price_history(ticker))
        except Exception as exc:
            warn(f"price history unavailable: {type(exc).__name__}")
    if ref is None and hist:
        ref = hist[-1]["close"]
    if ref is None:
        raise ValueError(f"no reference close available for {ticker}")
    if stop is None:
        stop = round(ref * 0.94, 2)
        warn("stop price missing; using display placeholder of -6%")

    target = to_float(cand.get("target_px")) or round(ref * (1 + TARGET_GAIN), 2)
    if qty is None and nlv and ref > stop:
        qty = float(int((nlv * 0.0075) // (ref - stop)))
        warn("qty missing; derived from 0.75% risk budget for display only")
    qty = qty or 0.0
    notional = qty * ref
    gain = (target - ref) * qty
    risk = (ref - stop) * qty
    risk_pct = risk / nlv * 100 if nlv else None
    notional_pct = notional / nlv * 100 if nlv else None
    stop_pct = (ref - stop) / ref if ref else None
    rr = TARGET_GAIN / stop_pct if (stop_pct and stop_pct > 0) else None
    ev = to_float(cand.get("ev_score"))
    if ev is None:
        ev = ev_score_of(comp, ref, stop, slot_tier)

    cash = to_float(acct.get("settled_cash_usd"))
    sgov = acct.get("sgov") or {}
    sgov_px = to_float(first(sgov, "current_price", "price"))
    sgov_qty = to_float(sgov.get("qty")) or 0.0
    sgov_mv = to_float(sgov.get("market_value")) or 0.0
    sgov_sell = to_float(cand.get("sgov_funding_sell_qty"))
    need = notional * FUNDING_BUFFER
    if sgov_sell is None:
        if cash is None:
            sgov_sell = None
        elif cash >= need:
            sgov_sell = 0.0
        elif sgov_px:
            sgov_sell = float(math.ceil((need - cash) / sgov_px))
            if sgov_qty:
                sgov_sell = min(sgov_sell, sgov_qty)
    equities = acct.get("open_equity_positions") or []
    slots_before = len(equities)

    meta = read_json(POSITIONS_META, {})
    open_risk = 0.0
    for e in equities:
        t = str(e.get("ticker", e.get("symbol", ""))).upper()
        pm = meta.get(t, {}) if isinstance(meta, dict) else {}
        st = to_float(first(e, "stop_px", "active_stop"))
        if st is None and isinstance(pm, dict):
            st = to_float(first(pm, "stop_px", "active_stop", "stop"))
        last = to_float(first(e, "current_price", "last_price"))
        if st is not None and last is not None:
            open_risk += max(0.0, (last - st) * (to_float(e.get("qty")) or 0.0))
    port_risk_before = open_risk / nlv * 100 if nlv else None
    port_risk_after = (open_risk + risk) / nlv * 100 if nlv else None
    liquid = (cash or 0.0) + sgov_mv
    reserve_before = liquid / nlv * 100 if (nlv and (cash is not None or sgov_mv)) else None
    reserve_after = (liquid - notional) / nlv * 100 if reserve_before is not None else None

    earnings = to_bool(cand.get("earnings_within_5d"), False)
    overlap = to_bool(first(cand, "overlap_1hop", "one_hop_overlap"), False)
    if not overlap and cand.get("closest_holding") and str(cand.get("min_hops_to_holdings", "")).strip() in ("1", "1.0"):
        overlap = True

    coach = cand.get("coach") if isinstance(cand.get("coach"), dict) else {}
    def english_coach(*keys: str) -> Optional[str]:
        for src in (cand, coach, inp):
            if isinstance(src, dict):
                for k in keys:
                    v = src.get(k)
                    if is_english(v):
                        return str(v).strip()
        return None

    action_raw = english_coach("coach_action_en", "coach_action")
    action_key = re.sub(r"[^A-Z]", "", str(action_raw or "").upper())
    coach_action = {"RECOMMENDAPPROVE": ("● Recommend Approve", C["green2"], "#064E3B"),
                    "REVIEWCAREFULLY": ("◆ Review Carefully", C["amber"], "#78350F"),
                    "RECOMMENDSKIP": ("▼ Recommend Skip", C["red"], "#7F1D1D")}.get(action_key)
    pb_en = english_coach("pullback_reason_en", "pullback_reason", "pullback_reason_zh")
    cat_en = english_coach("catalyst_check_en", "catalyst_check", "catalyst_check_zh")
    closes = [h["close"] for h in hist]
    if not pb_en:
        if len(closes) >= 20:
            hi20 = max(closes[-20:])
            pull = (hi20 - ref) / hi20 * 100 if hi20 else 0.0
            pb_en = (f"{ticker} is a weekly leader, now about {pull:.1f}% below its 20-day high and consolidating "
                     "near its short-term average; holding the limit price after the open would be a trend pullback entry.")
        else:
            pb_en = f"{ticker} is a weekly leader pulling back and awaiting confirmation; the rules enter with a limit order near the reference close."
    if not cat_en:
        bits = ["Earnings due within the next 5 sessions, so volatility risk is higher" if earnings
                else "No earnings due within the next 5 sessions",
                "1-hop overlap with current holdings, watch concentration risk" if overlap
                else "No 1-hop overlap with current holdings"]
        if stop_pct is not None:
            s_ = f"Planned stop is {stop_pct * 100:.1f}% away"
            if risk_pct is not None:
                s_ += f" and worst-case loss is about {risk_pct:.2f}% of NLV"
            bits.append(s_)
        cat_en = "; ".join(bits) + "."

    nlvs = [float(x) for x in (state.get("daily_nlvs") or []) if to_float(x) is not None]
    base = to_float(inp.get("baseline_nlv_usd")) or (nlvs[0] if nlvs else None)
    m = sc.get("metrics", {}) or {}
    maxdd = to_float(m.get("max_paper_dd_pct")) or 0.0
    equities = acct.get("open_equity_positions") or []
    days_p = int(to_float(m.get("paper_trading_days")) or max(0, len(nlvs) - 1))
    ledger_nlv = nlvs[-1] if nlvs else None
    nlv_par = ledger_nlv if ledger_nlv is not None else nlv
    slips = [to_float(x) for x in (state.get("fill_slippages_bps") or [])]
    slips = [x for x in slips if x is not None]
    eq_mv = 0.0
    for e in equities:
        mv = to_float(e.get("market_value"))
        if mv is None:
            last = to_float(first(e, "current_price", "last_price", "price"))
            mv = (last or 0.0) * (to_float(e.get("qty")) or 0.0)
        eq_mv += mv or 0.0
    parity = compute_parity(
        days=days_p, nlv_current=nlv_par, baseline_nlv=base,
        live_max_dd_pct=maxdd,
        mean_slippage_bps=(sum(slips) / len(slips)) if slips else to_float(m.get("mean_slippage_bps")),
        fills_recorded=len(slips) if slips else (1 if m.get("mean_slippage_bps") is not None else 0),
        equity_mv=eq_mv, nlv_for_invested=nlv,
        closed_trades=list(state.get("closed_trades") or []),
        profit_factor=to_float(m.get("profit_factor")),
        sgov_mv=to_float((acct.get("sgov") or {}).get("market_value")),
        nlv_for_sgov=nlv,
    )

    return {
        "parity": parity,
        "ticker": ticker, "cand": cand, "acct": acct, "sc": sc, "ref": ref, "stop": stop, "target": target,
        "qty": qty, "comp": comp, "tier": tier, "slot_tier": slot_tier, "nlv": nlv, "notional": notional,
        "gain": gain, "risk": risk, "risk_pct": risk_pct, "notional_pct": notional_pct, "stop_pct": stop_pct,
        "rr": rr, "ev": ev, "cash": cash, "sgov_sell": sgov_sell,
        "slots_before": slots_before, "reserve_before": reserve_before, "reserve_after": reserve_after,
        "port_risk_before": port_risk_before, "port_risk_after": port_risk_after,
        "earnings": earnings, "overlap": overlap, "pb_en": str(pb_en), "cat_en": str(cat_en), "coach_action": coach_action,
        "hist": hist, "target_date": str(first(cand, "target_us_open_date") or ""),
        "sector": sector_en(ticker, first(cand, "sector_en", "sector"), load_sector_map()),
    }


def solve_label_positions(values: Sequence[float], min_gap: float, lo: float, hi: float) -> List[float]:
    """1-D de-collision: preserve order, enforce min_gap, stay within [lo, hi]."""
    n = len(values)
    if n == 0:
        return []
    idx = sorted(range(n), key=lambda i: values[i])
    pos = [min(max(values[i], lo), hi) for i in idx]
    for k in range(1, n):
        if pos[k] - pos[k - 1] < min_gap:
            pos[k] = pos[k - 1] + min_gap
    if pos[-1] > hi:
        pos[-1] = hi
        for k in range(n - 2, -1, -1):
            if pos[k + 1] - pos[k] < min_gap:
                pos[k] = pos[k + 1] - min_gap
    if pos[0] < lo:  # not enough room: compress spacing evenly is impossible; clamp
        pos[0] = lo
        for k in range(1, n):
            pos[k] = max(pos[k], pos[k - 1] + min_gap)
    out = [0.0] * n
    for k, i in enumerate(idx):
        out[i] = pos[k]
    return out


def render_lunch(d: Dict[str, Any], out: Path) -> Tuple[int, int]:
    import numpy as np
    cv = Canvas()
    tp = {"GREEN": ("● Green — Low Risk", "#D1FAE5", "#065F46"),
          "YELLOW": ("◆ Yellow — Caution", "#FEF3C7", "#92400E"),
          "RED": ("▼ Red — High Risk", "#FEE2E2", "#991B1B")}.get(d["tier"], ("◆ Risk Tier Unknown", C["text"], C["border"]))
    sub = "12:30–14:00 HKT Lunch Decision" + (f"  |  US Open {d['target_date']}" if d["target_date"] else "")
    draw_header(cv, f"{d['ticker']} • {d['sector']}", sub, [("PAPER ONLY", "#BAE6FD", "#0C4A6E"), tp])

    y0, h0, gap = 100, 160, 16
    w0 = (PX_W - 56 - 3 * gap) / 4
    xs = [28 + i * (w0 + gap) for i in range(4)]
    hero_card(cv, xs[0], y0, w0, h0, "Target +9.0% Gain", fmt_usd(d["gain"], 0, True), C["green2"],
              f"≈ {fmt_hkd(d['gain'], True)}",
              f"50% trim + breakeven stop @ {fmt_px(d['target'])}", C["green2"])
    hero_card(cv, xs[1], y0, w0, h0, "Worst-Case Stop Risk", fmt_usd(-d["risk"], 0, True), C["red"],
              f"≈ {fmt_hkd(-d['risk'], True)}",
              f"Stop @ {fmt_px(d['stop'])}" + (f" • {d['risk_pct']:.2f}% of NLV" if d["risk_pct"] is not None else ""),
              C["red"])
    sell = d["sgov_sell"]
    if sell is None:
        fund = "Cash data unavailable (SGOV funding unknown)"
    elif sell <= 0:
        fund = "✓ Covered by settled cash (no SGOV sell)"
    else:
        fund = f"◆ Sell {sell:,.0f} SGOV sh to fund"
    hero_card(cv, xs[2], y0, w0, h0, "Order Size", fmt_usd(d["notional"]), C["text"],
              f"{d['qty']:,.0f} sh @ {fmt_px(d['ref'])}" + (f" • {d['notional_pct']:.1f}% NLV" if d["notional_pct"] is not None else ""),
              fund, C["sky"])
    score = to_float(d["sc"].get("readiness_score_pct")) or 0.0
    hero_card(cv, xs[3], y0, w0, h0, "Gate-3 Readiness & EV", f"{score:.1f}%", C["amber"],
              f"Deterministic EV: {d['ev']:.2f} / 1.00" if d["ev"] is not None else "Deterministic EV: —",
              f"Composite score {d['comp']:.3f}" if d["comp"] is not None else "", C["amber"])

    # Left: 60-day chart
    lx, ly, lw, lh = 28, 276, 640, 318
    cv.card(lx, ly, lw, lh)
    cv.text(lx + 22, ly + 28, f"{d['ticker']} 60-Day Price Action", 16, C["text"], "bold")
    hist = d["hist"]
    closes_all = [h["close"] for h in hist]
    ax_x, ax_y, ax_w, ax_h = lx + 62, ly + 62, lw - 62 - 200, lh - 62 - 56
    cax = cv.fig.add_axes([ax_x / PX_W, 1 - (ax_y + ax_h) / PX_H, ax_w / PX_W, ax_h / PX_H])
    cax.set_facecolor(C["card"])
    for sp in cax.spines.values():
        sp.set_color(C["border"])
    cax.tick_params(colors=C["muted"], labelsize=9.5)
    cax.grid(True, color=C["border"], alpha=0.55, lw=0.6)
    pill_boxes: List[Dict[str, float]] = []
    if len(closes_all) >= 2:
        ema: List[float] = []
        a = 2 / 21
        e = closes_all[0]
        for c in closes_all:
            e = a * c + (1 - a) * e
            ema.append(e)
        sma = [float(np.mean(closes_all[i - 49: i + 1])) if i >= 49 else float("nan") for i in range(len(closes_all))]
        n = min(60, len(closes_all))
        cl, em, sm = closes_all[-n:], ema[-n:], sma[-n:]
        dates = [h["date"] for h in hist][-n:]
        x = np.arange(n)
        ref, stop, tgt = d["ref"], d["stop"], d["target"]
        cax.plot(x, cl, color=C["text"], lw=2.0, label="Close", zorder=4)
        cax.plot(x, em, color=C["sky"], lw=1.5, label="EMA20", zorder=3)
        if not all(math.isnan(v) for v in sm):
            cax.plot(x, sm, color=C["amber"], lw=1.5, label="SMA50", zorder=3)
        vals = cl + em + [v for v in sm if not math.isnan(v)] + [ref, stop, tgt]
        ymin, ymax = min(vals), max(vals)
        pad = (ymax - ymin) * 0.08 or 1.0
        cax.set_ylim(ymin - pad, ymax + pad)
        cax.set_xlim(-0.5, n - 0.5)
        cax.axhspan(ref, tgt, color=C["green2"], alpha=0.13, zorder=1)
        cax.axhspan(stop, ref, color=C["red"], alpha=0.13, zorder=1)
        for v, col in ((tgt, C["green2"]), (ref, C["sky"]), (stop, C["red"])):
            cax.axhline(v, color=col, lw=1.0, ls="--", alpha=0.9, zorder=2)
        step = max(1, n // 6)
        ticks = list(range(0, n, step))
        cax.set_xticks(ticks)
        cax.set_xticklabels([dates[i][5:] if len(dates[i]) >= 10 else dates[i] for i in ticks])
        lx_ = lx + lw - 22
        for lab_, col_ in reversed([("Close", C["text"]), ("EMA20", C["sky"]), ("SMA50", C["amber"])]):
            t_ = cv.text(lx_, ly + 28, lab_, 11, C["muted"], ha="right")
            w_ = cv.width(t_)
            cv.ax.plot([lx_ - w_ - 30, lx_ - w_ - 8], [ly + 28, ly + 28], color=col_, lw=2.4, zorder=5)
            lx_ -= w_ + 44
        cv.fig.canvas.draw()
        labels = [("▲ Target", tgt, C["green2"]), ("● Limit", ref, C["sky"]), ("▼ Stop", stop, C["red"])]
        ys_px = [PX_H - cax.transData.transform((0, v))[1] for _, v, _ in labels]
        placed = solve_label_positions(ys_px, 32.0, ax_y + 13, ax_y + ax_h - 13)
        pill_x = ax_x + ax_w + 14
        pill_w = (lx + lw - 14) - pill_x
        for (lab, v, col), y_true, y_p in zip(labels, ys_px, placed):
            cv.pill(pill_x, y_p - 13, pill_w, 26, C["card2"], col, z=6)
            cv.text(pill_x + pill_w / 2, y_p, f"{lab} {fmt_px(v)}", 11, col, "bold", ha="center", z=7,
                    max_w=pill_w - 12)
            if abs(y_p - y_true) > 2:
                cv.ax.plot([ax_x + ax_w + 1, pill_x], [y_true, y_p], color=col, lw=0.8, alpha=0.8, zorder=5)
            pill_boxes.append({"top": y_p - 13, "bottom": y_p + 13, "value": v})
    else:
        cax.text(0.5, 0.5, "No price data", ha="center", va="center", color=C["muted"], transform=cax.transAxes)
        cax.set_xticks([])
        cax.set_yticks([])
    d["_pill_boxes"] = pill_boxes

    # Right: before vs after
    rx, rw = 684, PX_W - 28 - 644
    cv.card(rx, ly, rw, lh)
    cv.text(rx + 22, ly + 28, "Before vs. After Impact", 16, C["text"], "bold")
    nlv = d["nlv"]
    sb = d["slots_before"]
    chk = ("◆ Earnings in 5d" if d["earnings"] else "✓ No Earnings") + " / " + ("◆ Overlap" if d["overlap"] else "✓ No Overlap")
    rr_txt = f"{d['rr']:.2f} : 1" if d["rr"] else "—"
    ev_txt = f"{d['ev']:.4f}" if d["ev"] is not None else "—"
    rows = [
        ("Total NLV", fmt_usd(nlv), fmt_usd(nlv), C["text"]),
        ("Open Stock Slots", f"{sb} / 6", f"{min(sb + 1, MAX_SLOTS)} / 6", C["text"]),
        ("SGOV + Cash Reserve", fmt_pct(d["reserve_before"], 1), fmt_pct(d["reserve_after"], 1), C["text"]),
        ("Max Portfolio Risk", fmt_pct(d["port_risk_before"], 2), fmt_pct(d["port_risk_after"], 2), C["text"]),
        ("Reward / EV", "—", f"{rr_txt} | EV {ev_txt}", C["text"]),
        ("5-Day Earnings & 1-Hop Check", "—", chk, C["amber"] if "◆" in chk else C["green2"]),
        ("Gate-3 Readiness", f"{score:.1f}%", f"{score:.1f}%", C["text"]),
    ]
    cols = [("Metric", 0.03, "left"), ("Before", 0.62, "right"), ("After", 0.97, "right")]
    rows_t = [[(nm, C["text"]), (b, C["muted"]), (a, col)] for nm, b, a, col in rows]
    draw_table(cv, rx + 16, ly + 46, rw - 32, cols, rows_t, row_h=32, size=11.5, header_h=24)

    # Live paper vs Gate-1 backtest scorecard (same 5 plain-English rows as the dashboards)
    if "parity" not in d or not isinstance(d.get("parity"), dict):
        d["parity"] = {}
    draw_parity_panel(cv, d["parity"], 28, 604, PX_W - 56, 156)

    # Bottom strip: coach
    by, bh = 768, 128
    cv.card(28, by, PX_W - 56, bh, fc="#16243A", ec="#1E3A5F")
    cv.rect(42, by + 18, 4, bh - 36, C["sky"])
    cv.text(58, by + 24, "AI Risk Coach", 13, C["sky"], "bold")
    if d.get("coach_action"):
        lab_, fg_, bg_ = d["coach_action"]
        probe = cv.ax.text(0, 0, lab_, fontsize=12.5, fontweight="bold")
        pw_ = cv.width(probe) + 30
        probe.remove()
        cv.pill(PX_W - 28 - 18 - pw_, by + 9, pw_, 30, bg_, fg_)
        cv.text(PX_W - 28 - 18 - pw_ / 2, by + 24, lab_, 12.5, fg_, "bold", ha="center")
    max_w = PX_W - 56 - 70
    yy = by + 54
    for prefix, body in (("◆ Pullback: ", d["pb_en"]), ("◆ Catalyst & Risk: ", d["cat_en"])):
        lines = cv.wrap(prefix + body, 13, max_w)
        if len(lines) > 2:
            lines = lines[:2]
            lines[-1] = lines[-1][:-1] + "…"
        for ln in lines:
            cv.text(58, yy, ln, 13, C["text"], max_w=max_w)
            yy += 20
        yy += 3
    return cv.save(out)


def caption_lunch(d: Dict[str, Any]) -> str:
    tier_txt = {"GREEN": "● Green — Low Risk", "YELLOW": "◆ Yellow — Caution", "RED": "▼ Red — High Risk"}.get(d["tier"], "◆ Risk Tier Unknown")
    sell = d["sgov_sell"]
    fund = "Cash data unavailable" if sell is None else ("Covered by settled cash (no SGOV sell)" if sell <= 0 else f"Sell {sell:,.0f} SGOV sh to fund")
    score = to_float(d["sc"].get("readiness_score_pct")) or 0.0
    lines = [
        f"<b>Lunch Decision | {esc(d['ticker'])} • {esc(d['sector'])}</b>",
        f"<code>PAPER ONLY</code> | {tier_txt}" + (f" | US Open {esc(d['target_date'])}" if d["target_date"] else ""),
        "",
        f"Order: <b>{d['qty']:,.0f} sh</b>, limit <b>{esc(fmt_px(d['ref']))}</b>, size {esc(fmt_usd(d['notional']))}"
        + (f" ({d['notional_pct']:.1f}% of NLV)" if d["notional_pct"] is not None else ""),
        f"Target +9%: {esc(fmt_px(d['target']))}, gain <b>{esc(fmt_usd(d['gain'], 0, True))}</b> (≈{esc(fmt_hkd(d['gain'], True))})",
        f"Stop: {esc(fmt_px(d['stop']))}, worst-case risk <b>{esc(fmt_usd(-d['risk'], 0, True))}</b>"
        + (f" ({d['risk_pct']:.2f}% of NLV)" if d["risk_pct"] is not None else ""),
        f"Funding: {esc(fund)}",
        (f"Gate-3 Readiness {score:.1f}% | Deterministic EV <b>{d['ev']:.2f} / 1.00</b>" if d["ev"] is not None else f"Gate-3 Readiness {score:.1f}%"),
        "",
        "<i>Tap a button below before 14:00 HKT; after that the system decides automatically using expected value and risk rules.</i>",
    ]
    return finalize_caption(lines)


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------

def parse_args(argv: Optional[List[str]] = None) -> argparse.Namespace:
    p = argparse.ArgumentParser(description="Render Book B 1280x920 Telegram PNG cards (read-only, paper_only).")
    p.add_argument("--mode", required=True, choices=["morning_dashboard", "status_dashboard", "lunch_decision"])
    p.add_argument("--out-png", default=None,
                   help="Output PNG (default /tmp/bookb_morning.png, /tmp/bookb_status.png, or /tmp/bookb_decision_<TICKER>.png)")
    p.add_argument("--input-json", default=None, help="Optional JSON file path, or '-' for stdin")
    p.add_argument("--skip-broker", action="store_true", help="Do not call Alpaca Paper; use input JSON or state fallback")
    p.add_argument("--ticker")
    p.add_argument("--qty", type=float)
    p.add_argument("--ref-close", dest="ref_close", type=float)
    p.add_argument("--stop-px", dest="stop_px", type=float)
    p.add_argument("--risk-tier", dest="risk_tier")
    p.add_argument("--comp-score", dest="comp_score", type=float)
    p.add_argument("--slot-tier", dest="slot_tier")
    p.add_argument("--target-us-open-date", dest="target_us_open_date")
    return p.parse_args(argv)


def main(argv: Optional[List[str]] = None) -> int:
    args = parse_args(argv)
    try:
        inp = load_input(args.input_json)
        use_broker = not args.skip_broker and not to_bool(inp.get("skip_broker"), False)
        if args.mode in ("morning_dashboard", "status_dashboard"):
            status = args.mode == "status_dashboard"
            d = build_morning(inp, use_broker)
            if status:
                from datetime import datetime
                from zoneinfo import ZoneInfo
                d["live_ts"] = datetime.now(ZoneInfo("Asia/Hong_Kong")).strftime("%Y-%m-%d %H:%M HKT")
            default_out = "/tmp/bookb_status.png" if status else "/tmp/bookb_morning.png"
            out = Path(args.out_png or default_out).resolve()
            w, h = render_morning(d, out, status=status)
            cap = caption_morning(d, status=status)
        else:
            d = build_lunch(inp, args, use_broker)
            out = Path(args.out_png or f"/tmp/bookb_decision_{d['ticker']}.png").resolve()
            w, h = render_lunch(d, out)
            cap = caption_lunch(d)
        issues = caption_issues(cap)
        if issues:
            warn("caption issues: " + "; ".join(issues))
        print(json.dumps({"png_path": str(out), "width": w, "height": h, "mode": args.mode,
                          "html_caption": cap, "caption_length": len(cap),
                          "account_source": d["acct"]["source"],
                          **({"parity": d["parity"]} if "parity" in d else {})}, ensure_ascii=False))
        return 0
    except Exception as exc:
        print(json.dumps({"error": f"{type(exc).__name__}: {exc}", "mode": args.mode}, ensure_ascii=False))
        return 2


if __name__ == "__main__":
    sys.exit(main())

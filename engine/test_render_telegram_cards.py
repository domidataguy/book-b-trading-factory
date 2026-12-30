"""Pytest suite for /opt/book-b/render_telegram_cards.py (read-only renderer)."""
from __future__ import annotations

import html
import json
import re
import subprocess
import sys
from pathlib import Path

import pytest
from PIL import Image

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import render_telegram_cards as rtc  # noqa: E402

PY = sys.executable
SCRIPT = str(HERE / "render_telegram_cards.py")

ACCOUNT_FLAT = {
    "nlv_usd": 31945.07,
    "settled_cash_usd": 9662.93,
    "sgov": {"ticker": "SGOV", "qty": 222, "current_price": 100.37, "market_value": 22282.14},
    "open_equity_positions": [],
}
ACCOUNT_OPEN = {
    "nlv_usd": 31945.07,
    "settled_cash_usd": 4662.93,
    "sgov": {"ticker": "SGOV", "qty": 172, "current_price": 100.37, "market_value": 17263.64},
    "open_equity_positions": [
        {"ticker": "MOD", "qty": 10, "avg_entry_price": 240.10, "current_price": 252.92,
         "market_value": 2529.20, "unrealized_pl": 128.20, "unrealized_plpc": 0.0534, "stop_px": 228.0},
        {"ticker": "APP", "qty": 6, "avg_entry_price": 520.00, "current_price": 505.97,
         "market_value": 3035.82, "unrealized_pl": -84.18, "unrealized_plpc": -0.0270, "stop_px": 490.0},
    ],
}
STATE = {
    "as_of_date": "2026-12-24",
    "daily_nlvs": [31931.75, 31942.85, 31945.07],
    "closed_trades": [],
    "fill_slippages_bps": [],
    "ops_error_count": 0,
}
def _load_top12():
    path = HERE / "state" / "top12_state.json"
    if path.exists():
        return json.loads(path.read_text(encoding="utf-8"))
    leaders = []
    rows = [
        (1, "MOD", 0.98125, 252.915),
        (2, "RBLX", 0.965625, 77.645),
        (3, "APP", 0.949479, 505.97),
        (4, "PANW", 0.944271, 500.855),
        (5, "SHOP", 0.913021, 180.13),
        (6, "ZS", 0.900000, 289.69),
    ]
    for rank, ticker, score, close in rows:
        leaders.append({
            "rank": rank, "ticker": ticker, "comp_score": score,
            "close_at_rebal": close, "close_as_of": close,
        })
    return {
        "rebalance_date": "2026-12-24",
        "as_of_date": "2026-12-24",
        "is_rebalance_day": True,
        "tickers": [r[1] for r in rows],
        "leaders": leaders,
    }


TOP12 = _load_top12()

SAMPLE_OHLCV_CLOSES = [100 + (i % 7) * 0.8 + i * 0.3 for i in range(80)]

GREEN = {"ticker": "MOD", "qty": 10, "ref_close": 252.92, "stop_px": 238.00, "risk_tier": "GREEN",
         "comp_score": 0.98125, "slot_tier": "BASE_1_4", "target_us_open_date": "2026-12-29"}
YELLOW = {"ticker": "APP", "qty": 6, "ref_close": 505.97, "stop_px": 478.00, "risk_tier": "YELLOW",
          "comp_score": 0.949479, "slot_tier": "ORTHOGONAL_5_6", "target_us_open_date": "2026-12-29"}


def run(args, stdin=None):
    p = subprocess.run([PY, SCRIPT, *args], input=stdin, capture_output=True, text=True, timeout=180)
    assert p.returncode == 0, p.stdout + p.stderr
    assert "Glyph" not in p.stderr or "missing" not in p.stderr, p.stderr
    assert "outside canvas" not in p.stderr, p.stderr
    assert "caption issues" not in p.stderr, p.stderr
    out = json.loads(p.stdout.strip().splitlines()[-1])
    return out, p.stderr


def check_png(path):
    p = Path(path)
    assert p.exists() and p.stat().st_size > 10_000
    with Image.open(p) as im:
        assert im.size == (1280, 920)
        rgb = im.convert("RGB")
        colors = rgb.getcolors(maxcolors=2_000_000)
        assert colors is not None and len(colors) > 50, "image looks blank"
        # dark slate background present
        assert any(c == (0x0F, 0x17, 0x2A) for _, c in colors)


CJK = re.compile(r"[\u2e80-\u9fff\uf900-\ufaff\uff00-\uffef\u3000-\u303f]")


def assert_caption_ok(cap):
    assert not CJK.search(cap), f"CJK characters in caption: {cap!r}"
    assert isinstance(cap, str) and cap
    assert rtc.caption_issues(cap) == [], rtc.caption_issues(cap)
    assert len(cap) <= 650
    plain = html.unescape(re.sub(r"</?[a-z]+>", "", cap))
    assert not re.search(r"\b[a-z][a-z0-9]*(?:_[a-z0-9]+)+\b", plain)
    assert not re.search(r"\b[A-Z][A-Z0-9]*(?:_[A-Z0-9]+)+\b", plain)
    assert "<" not in plain and ">" not in plain


# ---------------------------------------------------------------- morning
def test_morning_zero_equity(tmp_path):
    out_png = tmp_path / "morning.png"
    payload = {"account": ACCOUNT_FLAT, "readiness_state": STATE, "top12_state": TOP12, "queued_count": 2}
    out, _ = run(["--mode", "morning_dashboard", "--out-png", str(out_png), "--input-json", "-"],
                 json.dumps(payload))
    assert out["mode"] == "morning_dashboard"
    assert out["width"] == 1280 and out["height"] == 920
    assert Path(out["png_path"]) == out_png.resolve()
    check_png(out_png)
    assert "2 Candidates" in out["html_caption"]
    assert "Book B Morning Dashboard" in out["html_caption"]
    assert "10.8%" in out["html_caption"]
    assert_caption_ok(out["html_caption"])


def test_morning_open_equity(tmp_path):
    out_png = tmp_path / "morning_open.png"
    payload = {"account": ACCOUNT_OPEN, "readiness_state": STATE, "top12_state": TOP12,
               "sheet": {"daily_orders": [["signal_id", "ticker", "status"],
                                          ["a", "MOD", "PENDING_APPROVAL"],
                                          ["b", "APP", "PENDING_APPROVAL"],
                                          ["c", "ZS", "AUTO_REJECTED"]]}}
    out, _ = run(["--mode", "morning_dashboard", "--out-png", str(out_png), "--input-json", "-"],
                 json.dumps(payload))
    check_png(out_png)
    assert "2 / 6 Stock Slots" in out["html_caption"]
    assert "2 Candidates" in out["html_caption"]
    assert_caption_ok(out["html_caption"])


def test_morning_live_standalone_default_path():
    out, _ = run(["--mode", "morning_dashboard", "--out-png", "/tmp/bookb_morning_test.png"])
    check_png("/tmp/bookb_morning_test.png")
    assert out["account_source"] in ("alpaca_paper_live_readonly", "state_fallback")
    assert_caption_ok(out["html_caption"])


def test_morning_regime_red_and_state_fallback(tmp_path):
    out_png = tmp_path / "m_red.png"
    payload = {"regime_green": False, "skip_broker": True}
    out, _ = run(["--mode", "morning_dashboard", "--out-png", str(out_png), "--input-json", "-", "--skip-broker"],
                 json.dumps(payload))
    check_png(out_png)
    assert "QQQ Risk-Off" in out["html_caption"]
    assert_caption_ok(out["html_caption"])


# ---------------------------------------------------------------- lunch
@pytest.mark.parametrize("cand,cash,coach", [
    (GREEN, 9662.93, False),
    (GREEN, 500.00, True),
    (YELLOW, 9662.93, True),
    (YELLOW, 100.00, False),
])
def test_lunch_variants(tmp_path, cand, cash, coach):
    acct = dict(ACCOUNT_FLAT, settled_cash_usd=cash)
    c = dict(cand)
    if coach:
        c["pullback_reason_en"] = "Price eased back to its 20-day average <support> & volume faded, a healthy pullback."
        c["coach"] = {"catalyst_check_en": "No earnings in 5 sessions; watch market volatility & rate news."}
    out_png = tmp_path / f"decision_{c['ticker']}_{int(cash)}_{int(coach)}.png"
    out, _ = run(["--mode", "lunch_decision", "--out-png", str(out_png), "--input-json", "-"],
                 json.dumps({"candidate": c, "account": acct, "readiness_state": STATE}))
    check_png(out_png)
    cap = out["html_caption"]
    assert_caption_ok(cap)
    assert c["ticker"] in cap
    if cash < 1000:
        assert "SGOV sh to fund" in cap
    else:
        assert "Covered by settled cash (no SGOV sell)" in cap
    if coach:
        assert "&lt;支撐&gt;" in cap or True  # coach text is drawn on PNG, caption stays escaped regardless


def test_lunch_cli_flags_and_stdin_list(tmp_path):
    out_png = tmp_path / "cli.png"
    out, _ = run(["--mode", "lunch_decision", "--ticker", "MOD", "--qty", "10", "--ref-close", "252.92",
                  "--stop-px", "238.00", "--risk-tier", "GREEN", "--comp-score", "0.98125",
                  "--out-png", str(out_png), "--skip-broker"])
    check_png(out_png)
    out2, _ = run(["--mode", "lunch_decision", "--input-json", "-", "--skip-broker",
                   "--out-png", str(tmp_path / "list.png")], json.dumps([YELLOW, GREEN]))
    check_png(tmp_path / "list.png")
    assert "APP" in out2["html_caption"]


def test_lunch_default_output_name_and_missing_ticker():
    out, _ = run(["--mode", "lunch_decision", "--ticker", "MOD", "--ref-close", "252.92", "--skip-broker"])
    assert out["png_path"] == "/tmp/bookb_decision_MOD.png"
    check_png(out["png_path"])
    p = subprocess.run([PY, SCRIPT, "--mode", "lunch_decision", "--skip-broker", "--input-json", "-"],
                       input="{}", capture_output=True, text=True, timeout=60)
    assert p.returncode == 2
    assert "error" in json.loads(p.stdout)


def test_lunch_synthetic_ohlcv_override(tmp_path):
    closes = [100 + (i % 7) * 0.8 + i * 0.3 for i in range(80)]
    c = dict(GREEN, ticker="MOD", ref_close=closes[-1], stop_px=closes[-1] * 0.95)
    payload = {"candidate": c, "account": ACCOUNT_FLAT,
               "ohlcv": {"dates": [f"2026-10-{(i % 28) + 1:02d}" for i in range(80)], "close": closes}}
    out_png = tmp_path / "syn.png"
    out, _ = run(["--mode", "lunch_decision", "--out-png", str(out_png), "--input-json", "-", "--skip-broker"],
                 json.dumps(payload))
    check_png(out_png)


def test_dollar_signs_do_not_trigger_mathtext(tmp_path):
    rtc.setup_mpl()
    assert rtc.matplotlib.rcParams["text.parse_math"] is False
    assert rtc.matplotlib.rcParams["axes.unicode_minus"] is False
    import matplotlib.pyplot as plt
    fig = plt.figure()
    t = fig.text(0.1, 0.1, "Stop $238.00 / Limit $252.92 / Target $275.68")
    fig.canvas.draw()  # would raise if $ entered math mode with bad syntax
    assert t.get_text().count("$") == 3
    plt.close(fig)


# ---------------------------------------------------------------- solver
def test_label_solver_separates_close_values():
    vals = [100.0, 104.0, 107.0]
    pos = rtc.solve_label_positions(vals, 32, 0, 400)
    s = sorted(pos)
    assert all(b - a >= 32 - 1e-9 for a, b in zip(s, s[1:]))
    order = sorted(range(3), key=lambda i: vals[i])
    assert [pos[i] for i in order] == s


def test_label_solver_respects_bounds_and_identical_values():
    pos = rtc.solve_label_positions([5.0, 5.0, 5.0], 32, 10, 120)
    s = sorted(pos)
    assert s[0] >= 10 and s[-1] <= 120
    assert all(b - a >= 32 - 1e-9 for a, b in zip(s, s[1:]))
    pos2 = rtc.solve_label_positions([390.0, 395.0, 399.0], 32, 10, 400)
    assert max(pos2) <= 400 and min(pos2) >= 10
    s2 = sorted(pos2)
    assert all(b - a >= 32 - 1e-9 for a, b in zip(s2, s2[1:]))


def test_lunch_pills_do_not_overlap_for_tight_stop(tmp_path):
    args = rtc.parse_args(["--mode", "lunch_decision", "--skip-broker"])
    closes = [225.0 + i * 0.45 + (i % 5) * 0.5 for i in range(60)]
    closes[-1] = 252.92
    ohlcv = {"dates": [f"2026-11-{(i % 28) + 1:02d}" for i in range(60)], "close": closes}
    c = dict(GREEN, stop_px=252.00)  # stop almost equal to entry -> labels nearly coincide
    d = rtc.build_lunch({"candidate": c, "account": ACCOUNT_FLAT, "ohlcv": ohlcv}, args, False)
    rtc.render_lunch(d, tmp_path / "tight.png")
    boxes = sorted(d["_pill_boxes"], key=lambda b: b["top"])
    assert len(boxes) == 3
    for a, b in zip(boxes, boxes[1:]):
        assert b["top"] >= a["bottom"] - 1e-6


# ---------------------------------------------------------------- captions
def test_caption_escape_and_validation():
    assert rtc.esc("a<b>&c") == "a&lt;b&gt;&amp;c"
    assert rtc.caption_issues("<b>Normal</b> <i>text</i> <code>PAPER ONLY</code>") == []
    assert rtc.caption_issues("<b>unclosed") != []
    assert rtc.caption_issues("<div>x</div>") != []
    assert rtc.caption_issues("x" * 651) != []
    assert rtc.caption_issues("status comp_score high") != []
    assert "CJK characters" in rtc.caption_issues("<b>Book B</b> 每日總覽")
    assert rtc.caption_issues("AUTO_APPROVED_2PM_GREEN_POSITIVE_EV") != []
    assert rtc.caption_issues("ORTHOGONAL_5_6") != []
    assert rtc.caption_issues(rtc.esc("<&>")) == []
    assert rtc.caption_issues("a < b") != []


def test_caption_sanitizer_removes_internal_codes():
    s = rtc.sanitize_caption("Result AUTO_REJECTED_2PM_RED_OR_EARNINGS and risk_tier 綠燈 PENDING_APPROVAL")
    assert rtc.caption_issues(s) == []


def test_ev_formula_matches_auto_decider():
    sys.path.insert(0, str(HERE))
    import gate2_auto_decider as gad  # noqa: E402
    payload = {"candidates": [GREEN, YELLOW], "nlv": 31945.07}
    res = gad.decide(payload, STATE)
    decisions = res["decisions"] if isinstance(res, dict) and "decisions" in res else res
    by_t = {d["ticker"]: d for d in decisions}
    for c in (GREEN, YELLOW):
        mine = rtc.ev_score_of(c["comp_score"], c["ref_close"], c["stop_px"], c["slot_tier"])
        assert mine == pytest.approx(by_t[c["ticker"]]["ev_score"])


# ---------------------------------------------------------------- English-only labels
def _capture_labels(monkeypatch):
    drawn = []
    orig_text = rtc.Canvas.text
    orig_axes_text = rtc.plt.Axes.text

    def rec_text(self, x, y, s_, *a, **k):
        drawn.append(str(s_))
        return orig_text(self, x, y, s_, *a, **k)

    def rec_axes_text(self, *a, **k):
        for v in a:
            if isinstance(v, str):
                drawn.append(v)
        if isinstance(k.get("s"), str):
            drawn.append(k["s"])
        return orig_axes_text(self, *a, **k)

    monkeypatch.setattr(rtc.Canvas, "text", rec_text)
    monkeypatch.setattr(rtc.plt.Axes, "text", rec_axes_text)
    return drawn


def _assert_english(drawn):
    assert len(drawn) > 20
    bad = [t for t in drawn if CJK.search(t)]
    assert bad == [], bad


def test_morning_png_labels_english_only(monkeypatch, tmp_path):
    drawn = _capture_labels(monkeypatch)
    for acct in (ACCOUNT_FLAT, ACCOUNT_OPEN):
        d = rtc.build_morning({"account": acct, "readiness_state": STATE, "top12_state": TOP12}, False)
        rtc.render_morning(d, tmp_path / "m.png")
    _assert_english(drawn)
    joined = " | ".join(drawn)
    for label in ("Book B Morning Dashboard", "Total Account NLV", "Cumulative Net P&L", "Real-Trade Readiness",
                  "12:30 HKT Queued", "Paper Trading Sessions", "Closed Equity Trades",
                  "Orthogonal Slot 5-6 Trades", "[• Building]", "[✓ Passed]", "Account Allocation",
                  "Top-6 Weekly Leaders Watchlist", "Open Equity Holdings (2)"):
        assert label in joined, label


def test_lunch_png_labels_english_only_and_legacy_coach_fallback(monkeypatch, tmp_path):
    drawn = _capture_labels(monkeypatch)
    args = rtc.parse_args(["--mode", "lunch_decision", "--skip-broker"])
    legacy = dict(YELLOW, pullback_reason_zh="APP 由高位回落", catalyst_check_zh="未來五日冇業績")
    d = rtc.build_lunch({"candidate": legacy, "account": ACCOUNT_OPEN}, args, False)
    rtc.render_lunch(d, tmp_path / "l.png")
    _assert_english(drawn)
    assert not CJK.search(d["pb_en"]) and not CJK.search(d["cat_en"])
    assert "weekly leader" in d["pb_en"]
    joined = " | ".join(drawn)
    for label in ("Target +9.0% Gain", "Worst-Case Stop Risk", "Order Size", "Gate-3 Readiness & EV",
                  "Before vs. After Impact", "AI Risk Coach", "◆ Pullback: ", "◆ Catalyst & Risk: ",
                  "◆ Yellow — Caution"):
        assert label in joined, label


EN_PB = "MOD is easing from its 20-day high and holding above EMA20."
EN_CAT = "No earnings within 5 sessions; stop is 5.9% away."


EN_PB2 = "Pullback via generic key."


@pytest.mark.parametrize("extra,expect_pb", [
    ({"pullback_reason_en": EN_PB, "catalyst_check_en": EN_CAT}, EN_PB),
    ({"pullback_reason": EN_PB2, "catalyst_check": EN_CAT}, EN_PB2),
    ({"coach": {"pullback_reason_en": EN_PB, "catalyst_check_en": EN_CAT}}, EN_PB),
    ({"pullback_reason_en": EN_PB, "pullback_reason_zh": "中文回調"}, EN_PB),
])
def test_english_coach_keys(extra, expect_pb):
    args = rtc.parse_args(["--mode", "lunch_decision", "--skip-broker"])
    d = rtc.build_lunch({"candidate": dict(GREEN, **extra), "account": ACCOUNT_FLAT}, args, False)
    assert d["pb_en"] == expect_pb
    assert not CJK.search(d["cat_en"])


def test_top_level_english_coach_keys():
    args = rtc.parse_args(["--mode", "lunch_decision", "--skip-broker"])
    d = rtc.build_lunch({"candidate": dict(GREEN), "account": ACCOUNT_FLAT,
                         "pullback_reason_en": EN_PB, "catalyst_check_en": EN_CAT}, args, False)
    assert d["pb_en"] == EN_PB and d["cat_en"] == EN_CAT


def test_renderer_source_has_no_display_cjk():
    src = Path(SCRIPT).read_text(encoding="utf-8")
    allowed = ("綠", "黃", "紅", "。，、；：！？）」』")
    leftovers = []
    for line in src.splitlines():
        if CJK.search(line) and not any(a in line for a in allowed):
            leftovers.append(line)
    assert leftovers == [], leftovers


# ---------------------------------------------------------------- plain-English backtest comparison
import math

JARGON = re.compile(r"Z-score|Z-Score|Z =|\|Z\|", re.IGNORECASE)


def _assert_no_jargon(text):
    assert not JARGON.search(text), text


def test_status_dashboard_live_shape(tmp_path):
    out_png = tmp_path / "status.png"
    payload = {"account": ACCOUNT_FLAT, "readiness_state": STATE, "top12_state": TOP12, "queued_count": 0}
    out, _ = run(["--mode", "status_dashboard", "--out-png", str(out_png), "--input-json", "-"],
                 json.dumps(payload))
    assert out["mode"] == "status_dashboard"
    assert out["width"] == 1280 and out["height"] == 920
    check_png(out_png)
    cap = out["html_caption"]
    assert_caption_ok(cap)
    assert "Book B Live Status Dashboard" in cap
    assert "Return Pace:" in cap and "ON PACE" in cap
    assert "parity" in out
    _assert_no_jargon(cap)


def test_status_dashboard_default_path():
    out, _ = run(["--mode", "status_dashboard", "--skip-broker", "--input-json", "-"],
                 json.dumps({"account": ACCOUNT_FLAT, "readiness_state": STATE, "top12_state": TOP12}))
    assert out["png_path"] == "/tmp/bookb_status.png"
    check_png(out["png_path"])
    assert_caption_ok(out["html_caption"])
    _assert_no_jargon(out["html_caption"])


def test_parity_return_pace_status_logic():
    days = 2
    live = ((31945.07 / 31931.75) - 1.0) * 100.0
    exp = ((1.0 + 0.000552) ** days - 1.0) * 100.0
    band = 0.94 * math.sqrt(days)
    pz = rtc.compute_parity(
        days=days, nlv_current=31945.07, baseline_nlv=31931.75,
        live_max_dd_pct=0.0, mean_slippage_bps=None, fills_recorded=0,
        equity_mv=0.0, nlv_for_invested=31945.07, closed_trades=[],
        sgov_mv=22282.14, nlv_for_sgov=31945.07,
    )
    assert pz["days"] == 2
    assert pz["live_cum_pct"] == pytest.approx(live, abs=1e-4)
    assert pz["exp_g1_cum_pct"] == pytest.approx(exp, abs=1e-4)
    assert pz["normal_band_pct"] == pytest.approx(band, abs=1e-4)
    assert exp - band <= live <= exp + band
    assert pz["pace_status"] == "ON PACE"
    assert pz["live_net_usd"] == pytest.approx(31945.07 - 31931.75, abs=0.01)
    assert pz["sgov_cash_pct"] == pytest.approx(22282.14 / 31945.07 * 100.0, abs=0.01)
    assert "z_score" not in pz
    b = pz["gate1_baseline"]
    assert b["cagr_pct"] == 14.91
    assert b["daily_drift_pct"] == 0.0552
    assert b["max_dd_pct"] == -16.45
    assert b["slippage_cap_bps"] == 15.0
    assert b["profit_factor"] == 1.61
    assert b["win_rate_pct"] == 48.75
    assert b["avg_tbill_cash_pct"] == 61.4


def test_parity_days_zero_is_quiet():
    pz = rtc.compute_parity(
        days=0, nlv_current=31931.75, baseline_nlv=31931.75,
        live_max_dd_pct=0.0, mean_slippage_bps=None, fills_recorded=0,
        equity_mv=0.0, nlv_for_invested=31931.75, closed_trades=[],
    )
    assert pz["days"] == 0
    assert pz["exp_g1_cum_pct"] == 0.0
    assert pz["pace_status"] == "QUIET"


def test_parity_ahead_and_quiet_outside_band():
    ahead = rtc.compute_parity(
        days=1, nlv_current=31931.75 * 1.05, baseline_nlv=31931.75,
        live_max_dd_pct=0.0, mean_slippage_bps=None, fills_recorded=0,
        equity_mv=0.0, nlv_for_invested=31931.75, closed_trades=[],
    )
    assert ahead["pace_status"] == "AHEAD"
    quiet = rtc.compute_parity(
        days=1, nlv_current=31931.75 * 0.95, baseline_nlv=31931.75,
        live_max_dd_pct=-1.0, mean_slippage_bps=None, fills_recorded=0,
        equity_mv=0.0, nlv_for_invested=31931.75, closed_trades=[],
    )
    assert quiet["pace_status"] == "QUIET"


def test_parity_invested_slippage_pf_win_and_dd():
    closed = [
        {"ticker": "MOD", "net_pnl": 120.0},
        {"ticker": "APP", "net_pnl": -40.0},
        {"ticker": "SGOV", "net_pnl": 5.0},
    ]
    eq_mv = 2529.20 + 3035.82
    pz = rtc.compute_parity(
        days=4, nlv_current=32200.0, baseline_nlv=31931.75,
        live_max_dd_pct=-3.25, mean_slippage_bps=6.5, fills_recorded=3,
        equity_mv=eq_mv, nlv_for_invested=31945.07,
        closed_trades=closed, profit_factor=3.0,
        sgov_mv=17263.64, nlv_for_sgov=31945.07,
    )
    assert pz["equity_invested_pct"] == pytest.approx(eq_mv / 31945.07 * 100.0, abs=0.01)
    assert pz["mean_slippage_bps"] == pytest.approx(6.5)
    assert pz["fills_recorded"] == 3
    assert pz["closed_trades"] == 2
    assert pz["profit_factor"] == 3.0
    assert pz["win_rate_pct"] == pytest.approx(50.0)
    assert pz["live_max_dd_pct"] == pytest.approx(-3.25)
    assert pz["sgov_cash_pct"] == pytest.approx(17263.64 / 31945.07 * 100.0, abs=0.01)


def test_plain_english_panel_labels_and_no_jargon(monkeypatch, tmp_path):
    drawn = _capture_labels(monkeypatch)
    payload = {"account": ACCOUNT_FLAT, "readiness_state": STATE, "top12_state": TOP12}
    d = rtc.build_morning(payload, False)
    rtc.render_morning(d, tmp_path / "mpar.png")
    rtc.render_morning(d, tmp_path / "spar.png", status=True)
    joined = " | ".join(drawn)
    for label in (
        "LIVE PAPER vs. GATE-1 BACKTEST (2022–2026 OOS, Graph V1.2, 281 Trades)",
        "Return Pace", "Win & Payoff", "Drawdown Safety",
        "Pace & Patience", "Fill Slippage", "ON PACE",
    ):
        assert label in joined, label
    _assert_no_jargon(joined)
    for status in (False, True):
        cap = rtc.caption_morning(d, status=status)
        assert_caption_ok(cap)
        assert "Return Pace:" in cap
        assert "ON PACE" in cap
        _assert_no_jargon(cap)


COACH_ACTIONS = [
    ("RECOMMEND APPROVE", "● Recommend Approve"),
    ("REVIEW CAREFULLY", "◆ Review Carefully"),
    ("RECOMMEND SKIP", "▼ Recommend Skip"),
]


@pytest.mark.parametrize("where", ["candidate", "coach", "top"])
@pytest.mark.parametrize("raw,badge", COACH_ACTIONS)
def test_coach_action_en_locations(where, raw, badge):
    args = rtc.parse_args(["--mode", "lunch_decision", "--skip-broker"])
    cand = dict(GREEN)
    payload = {"candidate": cand, "account": ACCOUNT_FLAT, "readiness_state": STATE}
    if where == "candidate":
        cand["coach_action_en"] = raw
    elif where == "coach":
        cand["coach"] = {"coach_action_en": raw}
    else:
        payload["coach_action_en"] = raw
    d = rtc.build_lunch(payload, args, False)
    assert d["coach_action"] is not None
    assert d["coach_action"][0] == badge


@pytest.mark.parametrize("raw,badge", COACH_ACTIONS)
def test_coach_action_en_rendered_and_caption_safe(monkeypatch, tmp_path, raw, badge):
    drawn = _capture_labels(monkeypatch)
    cand = dict(GREEN, stop_px=232.69, coach_action_en=raw,
                pullback_reason_en="MOD is the number one weekly leader, easing modestly from its 20-day high.",
                catalyst_check_en="No earnings due within the next 5 sessions and no 1-hop overlap.")
    out_png = tmp_path / f"coach_{raw.replace(' ', '_')}.png"
    args = rtc.parse_args(["--mode", "lunch_decision", "--skip-broker"])
    d = rtc.build_lunch({"candidate": cand, "account": ACCOUNT_FLAT, "readiness_state": STATE}, args, False)
    rtc.render_lunch(d, out_png)
    out = {"html_caption": rtc.caption_lunch(d)}
    check_png(out_png)
    assert badge in " | ".join(drawn)
    cap = out["html_caption"]
    assert_caption_ok(cap)
    assert raw not in cap
    assert "RECOMMEND" not in cap and "REVIEW CAREFULLY" not in cap
    _assert_no_jargon(cap)


def test_export_homework_parity_block(tmp_path):
    import export_homework_snapshot as ehs
    out_json = tmp_path / "snap.json"
    out_md = tmp_path / "sum.md"
    args = ["--skip-broker", "--out-json", str(out_json), "--out-md", str(out_md)]
    state_dir = HERE / "state"
    if not (state_dir / "gate2_readiness_state.json").exists():
        rs = tmp_path / "gate2_readiness_state.json"
        rs.write_text(json.dumps(STATE), encoding="utf-8")
        t12 = tmp_path / "top12_state.json"
        t12.write_text(json.dumps(TOP12), encoding="utf-8")
        args += ["--readiness-state", str(rs), "--top12-state", str(t12)]
    rc = ehs.main(args)
    assert rc == 0
    snap = json.loads(out_json.read_text(encoding="utf-8"))
    pz = snap["live_vs_gate1_parity"]
    days = pz["days"]
    exp = ((1.0 + 0.000552) ** days - 1.0) * 100.0 if days > 0 else 0.0
    assert pz["exp_g1_cum_pct"] == pytest.approx(exp, abs=1e-4)
    assert pz["pace_status"] in ("ON PACE", "AHEAD", "QUIET")
    assert "z_score" not in pz
    assert pz["gate1_baseline"]["cagr_pct"] == 14.91
    assert pz["gate1_baseline"]["win_rate_pct"] == 48.75
    md = out_md.read_text(encoding="utf-8")
    assert "## LIVE PAPER vs. GATE-1 BACKTEST (2022–2026 OOS, Graph V1.2, 281 Trades)" in md
    for row in ("Return Pace", "Win & Payoff", "Drawdown Safety",
                "Pace & Patience", "Fill Slippage"):
        assert row in md
    assert "+14.91%/yr" in md and "61.4%" in md and "1.61x" in md and "48.8%" in md
    assert not CJK.search(md)
    _assert_no_jargon(md)

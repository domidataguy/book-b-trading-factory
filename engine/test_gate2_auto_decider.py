"""Pytest suite for /opt/book-b/gate2_auto_decider.py (14:00 HKT auto-fallback)."""
from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

import pytest

BASE_DIR = Path(__file__).resolve().parent
if str(BASE_DIR) not in sys.path:
    sys.path.insert(0, str(BASE_DIR))

import gate2_auto_decider as gad  # noqa: E402

SCRIPT = BASE_DIR / "gate2_auto_decider.py"
PY = sys.executable
NLV = 31945.07
STATE = {
    "as_of_date": "2026-12-24",
    "synced_dates": ["2026-12-23", "2026-12-24"],
    "daily_nlvs": [31931.75, 31942.85, 31945.07],
    "closed_trades": [],
    "fill_slippages_bps": [],
    "ops_error_count": 0,
}


def cand(**kw):
    base = {
        "order_id": "20261224-B-01",
        "ticker": "SHOP",
        "action": "BUY",
        "qty": 17,
        "ref_close": 176.01,
        "stop_px": 161.93,
        "risk_tier": "GREEN",
        "slot_tier": "BASE_1_4",
        "comp_score": 0.913021,
        "earnings_within_5d": False,
        "ollama_tail_verdict": None,
    }
    base.update(kw)
    return base


def run(payload, state=None, **kw):
    return gad.decide(payload, STATE if state is None else state, **kw)


def one(c, **payload_kw):
    payload = {"candidates": [c], "nlv": NLV}
    payload.update(payload_kw)
    out = run(payload)
    return out["decisions"][0]


# ---------------------------------------------------------------- vetoes
def test_red_risk_tier_veto():
    d = one(cand(risk_tier="RED"))
    assert d["decision"] == "REJECT"
    assert d["reason_code"] == "AUTO_REJECTED_2PM_RED_OR_EARNINGS"


def test_red_badge_emoji_string_veto():
    d = one(cand(risk_tier="🔴 RED"))
    assert d["reason_code"] == "AUTO_REJECTED_2PM_RED_OR_EARNINGS"


def test_earnings_within_5d_veto():
    d = one(cand(earnings_within_5d=True))
    assert d["decision"] == "REJECT"
    assert d["reason_code"] == "AUTO_REJECTED_2PM_RED_OR_EARNINGS"


def test_earnings_within_5d_string_true_veto():
    d = one(cand(earnings_within_5d="TRUE"))
    assert d["reason_code"] == "AUTO_REJECTED_2PM_RED_OR_EARNINGS"


def test_drawdown_guard_veto_from_payload():
    d = one(cand(), max_paper_dd_pct=-6.0)
    assert d["reason_code"] == "AUTO_REJECTED_2PM_DRAWDOWN_GUARD"


def test_drawdown_guard_veto_positive_sign_abs():
    d = one(cand(), max_paper_dd_pct=6.5)
    assert d["reason_code"] == "AUTO_REJECTED_2PM_DRAWDOWN_GUARD"


def test_drawdown_below_threshold_not_vetoed():
    d = one(cand(), max_paper_dd_pct=-5.99)
    assert d["decision"] == "APPROVE"


def test_drawdown_computed_from_state_via_gate3():
    st = dict(STATE, daily_nlvs=[31931.75, 33000.0, 30000.0])  # ~ -9.09%
    out = gad.decide({"candidates": [cand()]}, st)
    assert out["guard_context"]["max_paper_dd_pct"] == pytest.approx(-9.0909, abs=1e-3)
    assert out["decisions"][0]["reason_code"] == "AUTO_REJECTED_2PM_DRAWDOWN_GUARD"


def test_ops_error_count_veto_payload():
    d = one(cand(), ops_error_count=1)
    assert d["reason_code"] == "AUTO_REJECTED_2PM_DRAWDOWN_GUARD"


def test_ops_error_count_veto_from_state_bare_list():
    st = dict(STATE, ops_error_count=2)
    out = gad.decide([cand()], st)
    assert out["guard_context"]["ops_error_count"] == 2
    assert out["decisions"][0]["reason_code"] == "AUTO_REJECTED_2PM_DRAWDOWN_GUARD"


def test_veto_order_red_before_drawdown():
    d = one(cand(risk_tier="RED"), max_paper_dd_pct=-7.0, ops_error_count=3)
    assert d["reason_code"] == "AUTO_REJECTED_2PM_RED_OR_EARNINGS"


def test_veto_order_drawdown_before_risk_budget():
    d = one(cand(qty=0), ops_error_count=1)
    assert d["reason_code"] == "AUTO_REJECTED_2PM_DRAWDOWN_GUARD"


@pytest.mark.parametrize("qty", [0, -3])
def test_qty_non_positive_veto(qty):
    d = one(cand(qty=qty))
    assert d["reason_code"] == "AUTO_REJECTED_2PM_RISK_BUDGET_GUARD"


def test_ref_close_non_positive_veto():
    d = one(cand(ref_close=0))
    assert d["reason_code"] == "AUTO_REJECTED_2PM_RISK_BUDGET_GUARD"


def test_stop_pct_above_limit_veto():
    # stop 9% below ref
    d = one(cand(ref_close=100.0, stop_px=91.0, qty=1))
    assert d["stop_pct"] == pytest.approx(0.09)
    assert d["reason_code"] == "AUTO_REJECTED_2PM_RISK_BUDGET_GUARD"


def test_stop_at_or_above_ref_veto():
    d = one(cand(ref_close=100.0, stop_px=100.0, qty=1))
    assert d["reason_code"] == "AUTO_REJECTED_2PM_RISK_BUDGET_GUARD"


def test_risk_dollars_exceed_budget_veto():
    # stop 5% -> within stop limit, but 40 * 5 = 200 > 0.0076*31945.07 = 242.78? no -> use bigger qty
    d = one(cand(ref_close=100.0, stop_px=95.0, qty=60))
    assert 60 * 5.0 > 0.0076 * NLV
    assert d["reason_code"] == "AUTO_REJECTED_2PM_RISK_BUDGET_GUARD"


def test_risk_dollars_within_budget_ok():
    d = one(cand(ref_close=100.0, stop_px=95.0, qty=40))
    assert 40 * 5.0 <= 0.0076 * NLV
    assert d["decision"] == "APPROVE"


# ---------------------------------------------------------------- EV rules
def test_green_approve():
    d = one(cand())
    assert d["decision"] == "APPROVE"
    assert d["reason_code"] == "AUTO_APPROVED_2PM_GREEN_POSITIVE_EV"


def test_green_low_comp_reject():
    d = one(cand(comp_score=0.79))
    assert d["decision"] == "REJECT"
    assert d["reason_code"] == "AUTO_REJECTED_2PM_LOW_COMP_SCORE"


def test_green_comp_boundary_080_approve():
    d = one(cand(comp_score=0.80))
    assert d["decision"] == "APPROVE"


def yellow(**kw):
    base = dict(risk_tier="YELLOW", comp_score=0.90, ref_close=100.0, stop_px=94.0, qty=10,
                ollama_tail_verdict="LOW_DOWNSIDE_TAIL")
    base.update(kw)
    return cand(**base)


def test_yellow_approve_all_conditions():
    d = one(yellow())
    assert d["decision"] == "APPROVE"
    assert d["reason_code"] == "AUTO_APPROVED_2PM_YELLOW_HIGH_RR"


def test_yellow_stop_boundary_0065_approve():
    d = one(yellow(stop_px=93.5))
    assert d["stop_pct"] == pytest.approx(0.065)
    assert d["decision"] == "APPROVE"


@pytest.mark.parametrize("kw", [
    {"ollama_tail_verdict": "ELEVATED_DOWNSIDE_TAIL"},
    {"ollama_tail_verdict": None},
    {"stop_px": 93.0},          # 7% stop > 6.5%
    {"comp_score": 0.87},
])
def test_yellow_reject_when_any_condition_missing(kw):
    d = one(yellow(**kw))
    assert d["decision"] == "REJECT"
    assert d["reason_code"] == "AUTO_REJECTED_2PM_YELLOW_LOSS_GUARD"


def test_top_level_ollama_tail_verdict_applies():
    c = yellow()
    c.pop("ollama_tail_verdict")
    d = one(c, ollama_tail_verdict="LOW_DOWNSIDE_TAIL")
    assert d["decision"] == "APPROVE"


def test_ev_score_formula_base():
    d = one(cand(comp_score=0.90, ref_close=100.0, stop_px=95.0, qty=10))
    stop_pct = 0.05
    rr = 0.09 / stop_pct
    expected = round(0.50 * 0.90 + 0.35 * min(1.0, rr / 2.25), 4)
    assert d["rr_trim"] == pytest.approx(rr, abs=1e-3)
    assert d["ev_score"] == pytest.approx(expected, abs=1e-9)


def test_ev_score_orthogonal_bonus():
    d0 = one(cand(comp_score=0.90, ref_close=100.0, stop_px=92.0, qty=10, slot_tier="BASE_1_4"))
    d1 = one(cand(comp_score=0.90, ref_close=100.0, stop_px=92.0, qty=10, slot_tier="ORTHOGONAL_5_6"))
    rr = 0.09 / 0.08
    assert d0["ev_score"] == pytest.approx(round(0.5 * 0.9 + 0.35 * min(1.0, rr / 2.25), 4), abs=1e-9)
    assert d1["ev_score"] == pytest.approx(round(0.5 * 0.9 + 0.35 * min(1.0, rr / 2.25) + 0.15, 4), abs=1e-9)


def test_shop_reference_numbers():
    d = one(cand())
    stop_pct = (176.01 - 161.93) / 176.01
    rr = 0.09 / stop_pct
    assert d["ev_score"] == pytest.approx(round(0.5 * 0.913021 + 0.35 * min(1.0, rr / 2.25), 4), abs=1e-9)


# ---------------------------------------------------------------- sorting, cap, preservation
def test_sort_desc_ev_and_cluster_cap():
    cs = [
        cand(order_id="A", ticker="AAA", comp_score=0.82),
        cand(order_id="B", ticker="BBB", comp_score=0.95),
        cand(order_id="C", ticker="CCC", comp_score=0.90),
        cand(order_id="R", ticker="REDX", risk_tier="RED"),
    ]
    out = run({"candidates": cs, "nlv": NLV})
    assert [d["ticker"] for d in out["approved"]] == ["BBB", "CCC"]
    by = {d["ticker"]: d for d in out["decisions"]}
    assert by["AAA"]["decision"] == "REJECT"
    assert by["AAA"]["reason_code"] == "AUTO_REJECTED_2PM_DAILY_CLUSTER_CAP"
    assert by["REDX"]["reason_code"] == "AUTO_REJECTED_2PM_RED_OR_EARNINGS"
    assert [d["ticker"] for d in out["decisions"]] == ["AAA", "BBB", "CCC", "REDX"]  # input order preserved
    assert out["summary"] == {"candidates": 4, "approved": 2, "rejected": 2,
                              "approved_tickers": ["BBB", "CCC"], "rejected_tickers": ["AAA", "REDX"]}


def test_tie_break_comp_then_ticker():
    # identical stop_pct and comp -> ticker ascending; identical ev via same comp
    cs = [
        cand(ticker="ZZZ", comp_score=0.90, ref_close=100.0, stop_px=95.0, qty=5),
        cand(ticker="MMM", comp_score=0.90, ref_close=100.0, stop_px=95.0, qty=5),
        cand(ticker="AAA", comp_score=0.90, ref_close=100.0, stop_px=95.0, qty=5),
    ]
    out = run({"candidates": cs, "nlv": NLV})
    assert [d["ticker"] for d in out["approved"]] == ["AAA", "MMM"]


def test_max_approvals_override():
    cs = [cand(ticker=t, comp_score=s) for t, s in (("AAA", 0.82), ("BBB", 0.95), ("CCC", 0.90))]
    out = run({"candidates": cs, "nlv": NLV}, cli_max_approvals=1)
    assert [d["ticker"] for d in out["approved"]] == ["BBB"]


def test_preserves_qty_limit_stop():
    cs = [cand(qty=17, ref_close=176.01, stop_px=161.93), cand(ticker="REDX", risk_tier="RED", qty=3, ref_close=50.0, stop_px=47.0)]
    out = run({"candidates": cs, "nlv": NLV})
    d0, d1 = out["decisions"]
    assert (d0["qty"], d0["limit_px"], d0["stop_px"]) == (17, 176.01, 161.93)
    assert (d1["qty"], d1["limit_px"], d1["stop_px"]) == (3, 50.0, 47.0)


def test_limit_px_alias_and_sheet_field_names():
    c = {"signal_id": "20261224-B-02", "ticker": "MOD", "side": "BUY", "qty": "2", "limit_px": "250.00",
         "stop_ref": "235.00", "risk_badge": "GREEN", "slot_tier": "BASE_1_4", "composite_score": "95.5"}
    d = one(c)
    assert d["order_id"] == "20261224-B-02"
    assert d["limit_px"] == 250.0 and d["stop_px"] == 235.0 and d["qty"] == 2
    assert d["comp_score"] == pytest.approx(0.955)
    assert d["decision"] == "APPROVE"


def test_output_contract_header():
    out = run({"candidates": [cand()], "nlv": NLV, "target_us_open_date": "2026-12-28", "dry_run": True})
    assert out["broker_mode"] == "paper_only"
    assert out["decision_actor"] == "AUTO_2PM_FALLBACK"
    assert out["dry_run"] is True
    assert out["target_us_open_date"] == "2026-12-28"
    for k in ("guard_context", "summary", "decisions", "approved", "rejected"):
        assert k in out
    assert out["decisions"][0]["decision_actor"] == "AUTO_2PM_FALLBACK"


def test_bare_list_uses_state_nlv():
    out = gad.decide([cand()], STATE)
    assert out["guard_context"]["nlv"] == 31945.07
    assert out["guard_context"]["max_paper_dd_pct"] == 0.0
    assert out["decisions"][0]["decision"] == "APPROVE"


def test_empty_candidates():
    out = run({"candidates": [], "nlv": NLV})
    assert out["summary"]["candidates"] == 0
    assert out["approved"] == [] and out["rejected"] == []


# ---------------------------------------------------------------- CLI
def _cli(args, stdin=None):
    return subprocess.run([PY, str(SCRIPT), *args], input=stdin, capture_output=True, text=True, timeout=60)


def test_cli_stdin_object(tmp_path):
    st = tmp_path / "state.json"
    st.write_text(json.dumps(STATE))
    payload = {"candidates": [cand(), cand(ticker="REDX", risk_tier="RED")], "nlv": NLV, "dry_run": True}
    p = _cli(["--readiness-state", str(st)], stdin=json.dumps(payload))
    assert p.returncode == 0, p.stderr
    out = json.loads(p.stdout)
    assert out["summary"]["approved_tickers"] == ["SHOP"]
    assert out["rejected"][0]["reason_code"] == "AUTO_REJECTED_2PM_RED_OR_EARNINGS"


def test_cli_candidates_json_file_bare_list(tmp_path):
    st = tmp_path / "state.json"
    st.write_text(json.dumps(STATE))
    f = tmp_path / "cands.json"
    f.write_text(json.dumps([yellow(), yellow(ticker="YYY", ollama_tail_verdict="ELEVATED_DOWNSIDE_TAIL")]))
    p = _cli(["--candidates-json", str(f), "--readiness-state", str(st)])
    assert p.returncode == 0, p.stderr
    out = json.loads(p.stdout)
    by = {d["ticker"]: d for d in out["decisions"]}
    assert by["SHOP"]["reason_code"] == "AUTO_APPROVED_2PM_YELLOW_HIGH_RR"
    assert by["YYY"]["reason_code"] == "AUTO_REJECTED_2PM_YELLOW_LOSS_GUARD"


def test_cli_dash_reads_stdin(tmp_path):
    st = tmp_path / "state.json"
    st.write_text(json.dumps(STATE))
    p = _cli(["--candidates-json", "-", "--readiness-state", str(st), "--compact"], stdin=json.dumps([cand()]))
    assert p.returncode == 0
    assert "\n" not in p.stdout.strip()
    assert json.loads(p.stdout)["summary"]["approved"] == 1


def test_cli_invalid_json_errors():
    p = _cli([], stdin="{not json")
    assert p.returncode == 2
    assert "error" in json.loads(p.stdout)


def test_cli_does_not_modify_state(tmp_path):
    st = tmp_path / "state.json"
    st.write_text(json.dumps(STATE))
    before = st.read_bytes()
    _cli(["--readiness-state", str(st)], stdin=json.dumps([cand()]))
    assert st.read_bytes() == before

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from gate3_readiness_service import (
    evaluate_gate3_readiness,
    generate_ollama_readiness_brief,
)


class TestGate3ReadinessService(unittest.TestCase):
    def test_day2_live_baseline_accumulating_evidence(self) -> None:
        sc = evaluate_gate3_readiness(
            as_of_date="2026-12-24",
            daily_nlvs=[31931.75, 31942.85, 31945.07],
            closed_trades=[],
            fill_slippages_bps=[],
            ops_error_count=0,
        )
        self.assertFalse(sc["eligible_for_gate3"])
        self.assertEqual(sc["verdict"], "ACCUMULATING_GATE2_EVIDENCE")
        self.assertEqual(sc["remaining_trading_days"], 61)
        self.assertEqual(sc["remaining_closed_trades"], 20)
        self.assertEqual(sc["remaining_orthogonal_trades"], 6)
        self.assertEqual(sc["readiness_score_pct"], 10.8)

    def test_full_quarter_graduation_unlocks_human_gate3_review(self) -> None:
        nlvs = [31931.75] + [32000.0 + i * 45.0 for i in range(64)]
        trades = [
            {
                "slot_tier": "ORTHOGONAL_5_6" if i < 7 else "BASE_1_4",
                "net_pnl": 380.0 if i % 3 != 0 else -160.0,
            }
            for i in range(21)
        ]
        slips = [9.5 for _ in range(21)]
        sc = evaluate_gate3_readiness(
            as_of_date="2027-03-29",
            daily_nlvs=nlvs,
            closed_trades=trades,
            fill_slippages_bps=slips,
            ops_error_count=0,
        )
        self.assertTrue(sc["eligible_for_gate3"])
        self.assertEqual(sc["verdict"], "READY_FOR_HUMAN_GATE3_REVIEW")
        self.assertEqual(sc["readiness_score_pct"], 100.0)
        self.assertEqual(sc["active_blockers"], [])

    def test_drawdown_breach_trips_circuit_breaker_even_after_63_days(self) -> None:
        nlvs = [31931.75] + [33000.0 for _ in range(62)] + [29900.0]
        trades = [
            {"slot_tier": "ORTHOGONAL_5_6" if i < 6 else "BASE_1_4", "net_pnl": 250.0}
            for i in range(20)
        ]
        slips = [8.0 for _ in range(20)]
        sc = evaluate_gate3_readiness(
            as_of_date="2027-03-29",
            daily_nlvs=nlvs,
            closed_trades=trades,
            fill_slippages_bps=slips,
            ops_error_count=0,
        )
        self.assertFalse(sc["eligible_for_gate3"])
        self.assertEqual(sc["verdict"], "HOLD_PAPER_CIRCUIT_BREAKER")
        self.assertIn("G3_6_dd_le_8pct_zero_ops_err", sc["active_blockers"])

    def test_offline_briefing_renders_deterministic_fallback_without_key(self) -> None:
        sc = evaluate_gate3_readiness(
            as_of_date="2026-12-24",
            daily_nlvs=[31931.75, 31942.85, 31945.07],
            closed_trades=[],
            fill_slippages_bps=[],
        )
        res = generate_ollama_readiness_brief(sc, api_key="")
        self.assertEqual(res["source"], "deterministic_fallback")
        self.assertIn("10.8%", res["briefing"])
        self.assertIn("2/63 days", res["briefing"])


if __name__ == "__main__":
    unittest.main()

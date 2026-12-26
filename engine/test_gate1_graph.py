#!/usr/bin/env python3
"""
Unit & Anti-Time-Travel Guardrail Tests for EconomicGraphGuard (Graph V1.2)
Compatible with both `pytest` and standard `python -m unittest test_gate1_graph.py`.
"""

import unittest
from gate1_ab_backtest import EconomicGraphGuard


class TestGate1EconomicGraph(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.guard = EconomicGraphGuard("economic_graph.json")

    def test_exact_96_universe_loaded(self) -> None:
        self.assertEqual(len(self.guard.tradable_tickers), 96)
        for ticker in ["NVDA", "VRT", "VST", "LLY", "GE", "PANW", "ZS", "MA", "XYZ", "CAVA"]:
            self.assertIn(ticker, self.guard.tradable_tickers)

    def test_rule_a_blocks_third_ai_datacenter_position_post_2023(self) -> None:
        # Post-May 2023, NVDA, VRT, and VST all share MACRO:HYPERSCALER_AI_CAPEX
        dec = self.guard.evaluate_candidate(
            candidate="VST",
            open_holdings=["NVDA", "VRT"],
            untrimmed_open_count=2,
            projected_gross_exposure=0.45,
            as_of_date="2025-06-15",
        )
        self.assertFalse(dec.allowed)
        self.assertEqual(dec.reason_code, "RULE_A_SHARED_HUB_CAP")
        self.assertEqual(dec.violated_hub_or_peer, "MACRO:HYPERSCALER_AI_CAPEX")

    def test_point_in_time_anti_time_travel_pre_2023(self) -> None:
        # In 2021 (before generative-AI power/cooling inflection), VST is independent of NVDA/ANET
        dec_2021 = self.guard.evaluate_candidate(
            candidate="VST",
            open_holdings=["NVDA", "ANET"],
            untrimmed_open_count=2,
            projected_gross_exposure=0.45,
            as_of_date="2021-06-15",
        )
        self.assertTrue(dec_2021.allowed)
        self.assertEqual(dec_2021.slot_tier, "BASE_1_4")

    def test_rule_b_unlocks_slot_5_for_orthogonal_biopharma_and_blocks_correlated_tech(self) -> None:
        holdings = ["NVDA", "VRT", "PANW", "ZS"]  # 4 untrimmed slots full (2 AI Capex + 2 Cyber)

        # Correlated semiconductor supplier TSM (1 hop from NVDA) must be blocked for Slot 5
        dec_tsm = self.guard.evaluate_candidate(
            candidate="TSM",
            open_holdings=holdings,
            untrimmed_open_count=4,
            projected_gross_exposure=0.75,
            as_of_date="2026-12-01",
        )
        self.assertFalse(dec_tsm.allowed)

        # Correlated cyber peer CRWD (cap 2 on Cyber + 1 hop from PANW) must be blocked
        dec_crwd = self.guard.evaluate_candidate(
            candidate="CRWD",
            open_holdings=holdings,
            untrimmed_open_count=4,
            projected_gross_exposure=0.75,
            as_of_date="2026-12-01",
        )
        self.assertFalse(dec_crwd.allowed)
        self.assertEqual(dec_crwd.reason_code, "RULE_A_SHARED_HUB_CAP")

        # Orthogonal biopharma leader LLY (>2 hops from all 4 holdings) must unlock Slot 5
        dec_lly = self.guard.evaluate_candidate(
            candidate="LLY",
            open_holdings=holdings,
            untrimmed_open_count=4,
            projected_gross_exposure=0.75,
            as_of_date="2026-12-01",
        )
        self.assertTrue(dec_lly.allowed)
        self.assertEqual(dec_lly.slot_tier, "ORTHOGONAL_5_6")

        # Orthogonal aerospace leader GE (>2 hops from all 5 holdings) must unlock Slot 6
        dec_ge = self.guard.evaluate_candidate(
            candidate="GE",
            open_holdings=holdings + ["LLY"],
            untrimmed_open_count=5,
            projected_gross_exposure=0.88,
            as_of_date="2026-12-01",
        )
        self.assertTrue(dec_ge.allowed)
        self.assertEqual(dec_ge.slot_tier, "ORTHOGONAL_5_6")

        # 7th slot must always be blocked even if orthogonal
        dec_ma = self.guard.evaluate_candidate(
            candidate="MA",
            open_holdings=holdings + ["LLY", "GE"],
            untrimmed_open_count=6,
            projected_gross_exposure=0.88,
            as_of_date="2026-12-01",
        )
        self.assertFalse(dec_ma.allowed)
        self.assertEqual(dec_ma.reason_code, "MAX_EXPANDED_SLOTS_FULL")


if __name__ == "__main__":
    unittest.main(verbosity=2)

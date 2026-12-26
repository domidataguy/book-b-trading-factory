#!/usr/bin/env python3
"""
Gate 1 Walk-Forward A/B Backtest & Zero-Rewrite Graph Orthogonality Engine (V1 vs. Graph V1.2)
==============================================================================================
Shared deterministic core for:
  1. Gate 1 (10-Year CSV Walk-Forward A/B Backtest across the 96-stock Book B universe)
  2. Gate 2/3 (Daily post-close n8n JSON CLI slot & supply-chain check via --cli-check)

Usage Examples:
  # Run 10-Year Gate 1 A/B Backtest (V1 4-Slot vs. Naive 6-Slot vs. Graph V1.2 Orthogonal 6-Slot)
  python gate1_ab_backtest.py \
      --stocks-csv book_b_96_stocks_daily_10y_listed_only_cleaned.csv \
      --bench-csv book_b_regime_benchmarks_daily.csv \
      --graph economic_graph.json \
      --out-dir ./gate1_results

  # Run Daily n8n Runtime Slot & 1-Hop Context Check (Zero-Rewrite Adapter)
  python gate1_ab_backtest.py \
      --graph economic_graph.json \
      --cli-check \
      --as-of 2026-12-22 \
      --candidate LLY \
      --holdings NVDA,VRT,PANW,ZS \
      --untrimmed-count 4 \
      --projected-exposure 0.72

  # Run Built-in Synthetic Smoke Test (verifies engine without external CSVs)
  python gate1_ab_backtest.py --graph economic_graph.json --synthetic-self-test
"""

from __future__ import annotations

import argparse
from dataclasses import asdict, dataclass
import json
import math
from pathlib import Path
from typing import Dict, Iterable, List, Optional, Sequence, Set, Tuple

import networkx as nx
import numpy as np
import pandas as pd


# ---------------------------------------------------------------------------
# 1. Shared Deterministic Graph Orthogonality Engine (Backtest + n8n Runtime)
# ---------------------------------------------------------------------------

@dataclass(frozen=True)
class SlotDecision:
    candidate: str
    as_of_date: str
    allowed: bool
    slot_tier: str  # "BASE_1_4", "ORTHOGONAL_5_6", or "BLOCKED"
    reason_code: str
    min_hops_to_holdings: float
    closest_holding: Optional[str]
    violated_hub_or_peer: Optional[str]
    active_holdings_checked: Tuple[str, ...]

    def to_json_dict(self) -> Dict[str, object]:
        payload = asdict(self)
        if math.isinf(self.min_hops_to_holdings):
            payload["min_hops_to_holdings"] = "INF"
        return payload


class EconomicGraphGuard:
    """Point-in-time NetworkX economic topology guard enforcing Graph V1.2 Rules A & B."""

    def __init__(
        self,
        graph_path: str | Path,
        base_slots: int = 4,
        max_expanded_slots: int = 6,
        max_per_chain: int = 2,
        strictly_greater_than_hops: int = 2,
        max_expanded_gross_exposure: float = 0.90,
        count_trimmed_in_chain_cap: bool = True,
    ) -> None:
        with open(graph_path, "r", encoding="utf-8") as f:
            raw = json.load(f)

        self.schema_version: str = raw.get("schema_version", "1.2.0")
        self.nodes: Dict[str, Dict[str, object]] = {n["id"]: n for n in raw["nodes"]}
        self.edges: List[Dict[str, object]] = raw["edges"]

        self.tradable_tickers: Set[str] = {
            nid for nid, meta in self.nodes.items() if bool(meta.get("tradable", False))
        }
        if len(self.tradable_tickers) != 96:
            raise ValueError(
                f"Expected exactly 96 tradable equities in graph, found {len(self.tradable_tickers)}"
            )

        for edge in self.edges:
            if edge["source"] not in self.nodes or edge["target"] not in self.nodes:
                raise ValueError(f"Edge references unknown node: {edge}")

        self.base_slots = base_slots
        self.max_expanded_slots = max_expanded_slots
        self.max_per_chain = max_per_chain
        self.strictly_greater_than_hops = strictly_greater_than_hops
        self.max_expanded_gross_exposure = max_expanded_gross_exposure
        self.count_trimmed_in_chain_cap = count_trimmed_in_chain_cap

        # Cache point-in-time graphs keyed by active edge signature
        self._edge_change_dates: List[str] = sorted(
            {
                 d
                for e in self.edges
                for d in (e.get("valid_from") or "1900-01-01", e.get("valid_to") or "9999-12-31")
            }
        )
        self._graph_cache: Dict[int, nx.Graph] = {}

    def _bucket_index_for_date(self, as_of_date: str) -> int:
        idx = 0
        for i, dt_str in enumerate(self._edge_change_dates):
            if as_of_date >= dt_str:
                idx = i
            else:
                break
        return idx

    def get_graph_asof(self, as_of_date: str) -> nx.Graph:
        """Return undirected point-in-time economic graph active on `as_of_date` (YYYY-MM-DD)."""
        bucket_idx = self._bucket_index_for_date(as_of_date)
        cached = self._graph_cache.get(bucket_idx)
        if cached is not None:
            return cached

        g = nx.Graph()
        for nid, meta in self.nodes.items():
            g.add_node(nid, **meta)
        for edge in self.edges:
            vf = str(edge.get("valid_from") or "1900-01-01")
            vt = str(edge.get("valid_to") or "9999-12-31")
            if vf <= as_of_date <= vt:
                g.add_edge(edge["source"], edge["target"], **edge)

        self._graph_cache[bucket_idx] = g
        return g

    def _adjacent_hubs(self, g: nx.Graph, ticker: str) -> Set[str]:
        """Return 1-hop MACRO_DRIVER and ANCHOR_BELLWETHER hubs linked to `ticker`."""
        if ticker not in g:
            return set()
        hubs: Set[str] = set()
        for nbr in g.neighbors(ticker):
            ntype = self.nodes[nbr].get("node_type")
            if ntype in ("MACRO_DRIVER", "ANCHOR_BELLWETHER"):
                hubs.add(nbr)
        return hubs

    def shortest_distance(self, g: nx.Graph, ticker_a: str, ticker_b: str) -> float:
        if ticker_a not in g or ticker_b not in g:
            return math.inf
        try:
            return float(nx.shortest_path_length(g, source=ticker_a, target=ticker_b))
        except nx.NetworkXNoPath:
            return math.inf

    def evaluate_candidate(
        self,
        candidate: str,
        open_holdings: Sequence[str],
        untrimmed_open_count: int,
        projected_gross_exposure: float,
        as_of_date: str,
        untrimmed_holdings: Optional[Sequence[str]] = None,
    ) -> SlotDecision:
        """
        Deterministically evaluate whether `candidate` can enter the portfolio on `as_of_date`.

        Rule A (Same-Chain Concentration Cap):
          Max `self.max_per_chain` (default 2) concurrent holdings sharing any 1-hop
          MACRO_DRIVER / ANCHOR_BELLWETHER hub or direct 1-hop commercial/peer edge.

        Rule B (Graph Orthogonality Dynamic Slot Unlock):
          - If `untrimmed_open_count < base_slots` (Slots 1-4): requires Rule A only.
          - If `base_slots <= untrimmed_open_count < max_expanded_slots` (Slots 5-6):
            requires Rule A AND shortest path distance > `strictly_greater_than_hops` (2)
            to EVERY currently open holding, AND `projected_gross_exposure <= max_expanded_gross_exposure`.
        """
        holdings_tuple = tuple(sorted(set(open_holdings)))
        if candidate in holdings_tuple:
            return SlotDecision(
                candidate=candidate,
                as_of_date=as_of_date,
                allowed=False,
                slot_tier="BLOCKED",
                reason_code="ALREADY_HELD",
                min_hops_to_holdings=0.0,
                closest_holding=candidate,
                violated_hub_or_peer=candidate,
                active_holdings_checked=holdings_tuple,
            )

        if untrimmed_open_count >= self.max_expanded_slots:
            return SlotDecision(
                candidate=candidate,
                as_of_date=as_of_date,
                allowed=False,
                slot_tier="BLOCKED",
                reason_code="MAX_EXPANDED_SLOTS_FULL",
                min_hops_to_holdings=math.inf,
                closest_holding=None,
                violated_hub_or_peer=None,
                active_holdings_checked=holdings_tuple,
            )

        g = self.get_graph_asof(as_of_date)

        # Compute minimum shortest-path distance to all active open holdings
        min_hops = math.inf
        closest_h: Optional[str] = None
        for h in holdings_tuple:
            d = self.shortest_distance(g, candidate, h)
            if d < min_hops:
                min_hops = d
                closest_h = h

        # Determine which holdings count toward Rule A concentration cap
        chain_reference_holdings: Sequence[str] = (
            holdings_tuple
            if (self.count_trimmed_in_chain_cap or untrimmed_holdings is None)
            else tuple(sorted(set(untrimmed_holdings)))
        )

        # Rule A1: Shared 1-hop Macro Driver or Bellwether Anchor cap (max 2)
        cand_hubs = self._adjacent_hubs(g, candidate)
        for hub in sorted(cand_hubs):
            existing_on_hub = [
                h for h in chain_reference_holdings if hub in self._adjacent_hubs(g, h)
            ]
            if len(existing_on_hub) >= self.max_per_chain:
                return SlotDecision(
                    candidate=candidate,
                    as_of_date=as_of_date,
                    allowed=False,
                    slot_tier="BLOCKED",
                    reason_code="RULE_A_SHARED_HUB_CAP",
                    min_hops_to_holdings=min_hops,
                    closest_holding=closest_h,
                    violated_hub_or_peer=hub,
                    active_holdings_checked=holdings_tuple,
                )

        # Rule A2: Direct 1-hop commercial/peer edge cap (candidate + direct neighbors <= max_per_chain)
        direct_held_neighbors = [
            h for h in chain_reference_holdings if candidate in g and g.has_edge(candidate, h)
        ]
        if len(direct_held_neighbors) >= self.max_per_chain:
            return SlotDecision(
                candidate=candidate,
                as_of_date=as_of_date,
                allowed=False,
                slot_tier="BLOCKED",
                reason_code="RULE_A_DIRECT_EDGE_CAP",
                min_hops_to_holdings=min_hops,
                closest_holding=closest_h,
                violated_hub_or_peer=direct_held_neighbors[0],
                active_holdings_checked=holdings_tuple,
            )

        # Base Slots 1-4
        if untrimmed_open_count < self.base_slots:
            return SlotDecision(
                candidate=candidate,
                as_of_date=as_of_date,
                allowed=True,
                slot_tier="BASE_1_4",
                reason_code="ALLOWED_BASE_SLOT",
                min_hops_to_holdings=min_hops,
                closest_holding=closest_h,
                violated_hub_or_peer=None,
                active_holdings_checked=holdings_tuple,
            )

        # Rule B: Orthogonal Slots 5-6 Unlock
        if projected_gross_exposure > self.max_expanded_gross_exposure + 1e-9:
            return SlotDecision(
                candidate=candidate,
                as_of_date=as_of_date,
                allowed=False,
                slot_tier="BLOCKED",
                reason_code="RULE_B_GROSS_EXPOSURE_CAP",
                min_hops_to_holdings=min_hops,
                closest_holding=closest_h,
                violated_hub_or_peer=None,
                active_holdings_checked=holdings_tuple,
            )

        if min_hops <= float(self.strictly_greater_than_hops):
            return SlotDecision(
                candidate=candidate,
                as_of_date=as_of_date,
                allowed=False,
                slot_tier="BLOCKED",
                reason_code="RULE_B_INSUFFICIENT_ORTHOGONALITY",
                min_hops_to_holdings=min_hops,
                closest_holding=closest_h,
                violated_hub_or_peer=closest_h,
                active_holdings_checked=holdings_tuple,
            )

        return SlotDecision(
            candidate=candidate,
            as_of_date=as_of_date,
            allowed=True,
            slot_tier="ORTHOGONAL_5_6",
            reason_code="ALLOWED_ORTHOGONAL_SLOT_5_6",
            min_hops_to_holdings=min_hops,
            closest_holding=closest_h,
            violated_hub_or_peer=None,
            active_holdings_checked=holdings_tuple,
        )

    def get_1hop_context(self, ticker: str, as_of_date: str) -> Dict[str, object]:
        """Extract 1-hop supply-chain/peer neighbors for Gate 2 Tavily + Telegram risk cards."""
        g = self.get_graph_asof(as_of_date)
        if ticker not in g:
            return {"ticker": ticker, "found": False, "commercial_neighbors": [], "macro_drivers": []}

        commercial: List[Dict[str, str]] = []
        drivers: List[str] = []
        for nbr in sorted(g.neighbors(ticker)):
            edge_data = g.get_edge_data(ticker, nbr) or {}
            rel = str(edge_data.get("relation", ""))
            ntype = str(self.nodes[nbr].get("node_type", ""))
            if ntype == "MACRO_DRIVER":
                drivers.append(nbr)
            else:
                commercial.append(
                    {
                        "neighbor": nbr,
                        "node_type": ntype,
                        "relation": rel,
                        "note": str(edge_data.get("note", "")),
                    }
                )
        return {
            "ticker": ticker,
            "found": True,
            "sector_bucket": self.nodes[ticker].get("sector_bucket"),
            "macro_drivers": drivers,
            "commercial_neighbors": commercial,
        }


# ---------------------------------------------------------------------------
# 2. Walk-Forward Backtest Simulation Engine (V1 vs. V1.1 Naive vs. Graph V1.2)
# ---------------------------------------------------------------------------

@dataclass
class BacktestConfig:
    initial_capital: float = 50_000.0
    one_way_cost_bps: float = 15.0
    cash_sweep_yield_annual: float = 0.03
    cash_sweep_buffer_pct: float = 0.30
    risk_per_trade_pct: float = 0.0075
    max_single_position_pct: float = 0.15
    min_stop_pct: float = 0.02
    max_stop_pct: float = 0.08
    atr_stop_mult: float = 2.2
    trim_gain_pct: float = 0.09
    start_date: str = "2017-01-01"
    oos_start_date: str = "2022-01-01"
    gate1_max_oos_dd_cap_pct: float = 16.5  # Maximum tolerable OOS drawdown (%) for Gate 1 PASS


def load_and_prepare_market_data(
    stocks_csv: str | Path, bench_csv: str | Path
) -> Dict[str, pd.DataFrame | pd.Series]:
    """Load cleaned 96-stock and benchmark CSVs and compute anti-lookahead daily indicators."""
    stocks = pd.read_csv(stocks_csv)
    bench = pd.read_csv(bench_csv)

    stocks["Date"] = pd.to_datetime(stocks["Date"])
    bench["Date"] = pd.to_datetime(bench["Date"])

    # Book B Gate-1.5 micro-volume hygiene
    stocks.loc[stocks["Volume"] < 1000, "Volume"] = np.nan

    c = stocks.pivot(index="Date", columns="ticker", values="Close").sort_index()
    o = stocks.pivot(index="Date", columns="ticker", values="Open").reindex(c.index)
    h = stocks.pivot(index="Date", columns="ticker", values="High").reindex(c.index)
    l = stocks.pivot(index="Date", columns="ticker", values="Low").reindex(c.index)

    qqq = (
        bench[bench["ticker"] == "QQQ"]
        .set_index("Date")["Close"]
        .sort_index()
        .reindex(c.index)
        .ffill()
    )
    qqq_sma50 = qqq.rolling(50, min_periods=50).mean()

    ema20 = c.ewm(span=20, adjust=False, min_periods=20).mean()
    sma50 = c.rolling(50, min_periods=50).mean()
    rs20 = c.pct_change(20, fill_method=None).sub(qqq.pct_change(20, fill_method=None), axis=0)
    rs60 = c.pct_change(60, fill_method=None).sub(qqq.pct_change(60, fill_method=None), axis=0)

    prev_c = c.shift(1)
    tr = np.maximum(h - l, np.maximum((h - prev_c).abs(), (l - prev_c).abs()))
    atr14 = tr.rolling(14, min_periods=14).mean()

    low3 = l.rolling(3, min_periods=1).min()
    pb_signal = (
        (sma50 > sma50.shift(5))
        & (ema20 > sma50 * 0.98)
        & (low3 <= ema20 * 1.02)
        & (low3 >= ema20 * 0.97)
        & (c > ema20)
        & (c > h.shift(1))
    )

    return {
        "c": c,
        "o": o,
        "h": h,
        "l": l,
        "qqq": qqq,
        "qqq_sma50": qqq_sma50,
        "ema20": ema20,
        "sma50": sma50,
        "rs20": rs20,
        "rs60": rs60,
        "atr14": atr14,
        "pb_signal": pb_signal,
    }


def simulate_variant(
    data: Dict[str, pd.DataFrame | pd.Series],
    cfg: BacktestConfig,
    variant_mode: str,
    graph_guard: Optional[EconomicGraphGuard] = None,
) -> Tuple[pd.DataFrame, pd.DataFrame, Dict[str, int]]:
    """
    Run deterministic T-close signal -> T+1-open execution simulation.
    variant_mode in {"V1_BASELINE_4SLOT", "V1_1_NAIVE_6SLOT", "V1_2_GRAPH_6SLOT"}.
    """
    if variant_mode == "V1_2_GRAPH_6SLOT" and graph_guard is None:
        raise ValueError("graph_guard is required for V1_2_GRAPH_6SLOT")

    c: pd.DataFrame = data["c"]  # type: ignore[assignment]
    o: pd.DataFrame = data["o"]  # type: ignore[assignment]
    qqq: pd.Series = data["qqq"]  # type: ignore[assignment]
    qqq_sma50: pd.Series = data["qqq_sma50"]  # type: ignore[assignment]
    ema20: pd.DataFrame = data["ema20"]  # type: ignore[assignment]
    sma50: pd.DataFrame = data["sma50"]  # type: ignore[assignment]
    rs20: pd.DataFrame = data["rs20"]  # type: ignore[assignment]
    rs60: pd.DataFrame = data["rs60"]  # type: ignore[assignment]
    atr14: pd.DataFrame = data["atr14"]  # type: ignore[assignment]
    pb_signal: pd.DataFrame = data["pb_signal"]  # type: ignore[assignment]

    bt_dates = c.index[c.index >= pd.Timestamp(cfg.start_date)]
    rebal_series = bt_dates.to_series().groupby(bt_dates.to_period("W-FRI")).last()
    rebal_fridays = set(pd.to_datetime(rebal_series.values))

    cost = cfg.one_way_cost_bps / 10_000.0
    cash = float(cfg.initial_capital)
    positions: Dict[str, Dict[str, object]] = {}
    pending_buys: List[Tuple[str, float, str, float]] = []  # (ticker, stop_ref, slot_tier, min_hops)
    pending_sells: List[Tuple[str, str]] = []  # (ticker, "TRIM" | "EXIT")
    top12: List[str] = []

    daily_records: List[Dict[str, object]] = []
    closed_trades: List[Dict[str, object]] = []
    diagnostics = {
        "rule_a_blocks": 0,
        "rule_b_orthogonality_blocks": 0,
        "slot_5_6_orthogonal_unlocks": 0,
        "tie_break_days": 0,
    }

    for dt in bt_dates:
        dt_str = dt.strftime("%Y-%m-%d")

        # 1. Execute T+1 Market-Open Sells / 50% Profit Trims staged at prior close
        for t, action in pending_sells:
            if t not in positions:
                continue
            pos = positions[t]
            open_Val = float(o.loc[dt, t])
            if np.isnan(open_Val) or open_Val <= 0:
                open_Val = float(c.loc[dt, t])
            px = open_Val * (1.0 - cost)
            qty_held = int(pos["qty"])  # type: ignore[arg-type]

            if action == "TRIM" and not bool(pos["trimmed"]) and qty_held >= 2:
                sell_qty = qty_held // 2
                proceeds = sell_qty * px
                cash += proceeds
                pos["qty"] = qty_held - sell_qty
                pos["trimmed"] = True
                pos["realized_proceeds"] = float(pos["realized_proceeds"]) + proceeds  # type: ignore[arg-type]
                pos["stop"] = max(float(pos["stop"]), float(pos["cost"]))  # type: ignore[arg-type]
            else:
                proceeds = qty_held * px
                cash += proceeds
                total_proceeds = float(pos["realized_proceeds"]) + proceeds  # type: ignore[arg-type]
                initial_outlay = float(pos["initial_outlay"])  # type: ignore[arg-type]
                net_pnl = total_proceeds - initial_outlay
                ret_pct = (net_pnl / initial_outlay) * 100.0 if initial_outlay > 0 else 0.0
                closed_trades.append(
                    {
                        "ticker": t,
                        "entry_date": pos["entry_date"],
                        "exit_date": dt_str,
                        "slot_tier": pos["slot_tier"],
                        "min_hops_at_entry": pos["min_hops_at_entry"],
                        "initial_outlay": round(initial_outlay, 2),
                        "net_pnl": round(net_pnl, 2),
                        "return_pct": round(ret_pct, 3),
                        "was_trimmed": bool(pos["trimmed"]),
                    }
                )
                del positions[t]
        pending_sells.clear()

        # 2. Execute T+1 Market-Open Buys staged at prior close
        def _mark_price_open(sym: str) -> float:
            ov = float(o.loc[dt, sym])
            return ov if (not np.isnan(ov) and ov > 0) else float(c.loc[dt, sym])

        nlv_open = cash + sum(int(p["qty"]) * _mark_price_open(t) for t, p in positions.items())  # type: ignore[arg-type]

        for t, s_ref, slot_tier, min_hops in pending_buys:
            if t in positions:
                continue
            raw_open = float(o.loc[dt, t])
            if np.isnan(raw_open) or raw_open <= 0:
                continue
            px = raw_open * (1.0 + cost)
            raw_dist = (px - s_ref) / px if px > s_ref else 0.03
            dist_pct = min(max(raw_dist, cfg.min_stop_pct), cfg.max_stop_pct)
            stop_px = px * (1.0 - dist_pct)

            # Enforce 10% cash reserve when operating in expanded 5-6 slots, 2% cash reserve in base 1-4 slots
            min_cash_pct = (
                0.10
                if (slot_tier == "ORTHOGONAL_5_6" or (variant_mode == "V1_1_NAIVE_6SLOT" and len(positions) >= 4))
                else 0.02
            )
            risk_sh = int((nlv_open * cfg.risk_per_trade_pct) // (px - stop_px))
            cap_sh = int((nlv_open * cfg.max_single_position_pct) // px)
            cash_sh = int(max(0.0, cash - nlv_open * min_cash_pct) // px)
            qty = min(risk_sh, cap_sh, cash_sh)

            if qty >= 1:
                outlay = qty * px
                cash -= outlay
                positions[t] = {
                    "qty": qty,
                    "cost": px,
                    "stop": stop_px,
                    "trimmed": False,
                    "entry_date": dt_str,
                    "slot_tier": slot_tier,
                    "min_hops_at_entry": min_hops,
                    "initial_outlay": outlay,
                    "realized_proceeds": 0.0,
                }
                if slot_tier == "ORTHOGONAL_5_6":
                    diagnostics["slot_5_6_orthogonal_unlocks"] += 1
        pending_buys.clear()

        # 3. Daily SGOV Cash-Sweep Yield on idle cash above 30% NLV buffer
        sweep_principal = max(0.0, cash - nlv_open * cfg.cash_sweep_buffer_pct)
        cash += sweep_principal * (cfg.cash_sweep_yield_annual / 252.0)

        # 4. Evaluate End-of-Day Exits & +9% Profit Trims at Day T Close
        exiting_tonight: Set[str] = set()
        trimming_tonight: Set[str] = set()
        for t, pos in positions.items():
            px_c = float(c.loc[dt, t])
            if np.isnan(px_c):
                continue
            e20 = float(ema20.loc[dt, t])
            s50 = float(sma50.loc[dt, t])
            stop_v = float(pos["stop"])  # type: ignore[arg-type]
            cost_v = float(pos["cost"])  # type: ignore[arg-type]

            if not bool(pos["trimmed"]):
                if px_c < stop_v or px_c < s50:
                    pending_sells.append((t, "EXIT"))
                    exiting_tonight.add(t)
                elif px_c >= cost_v * (1.0 + cfg.trim_gain_pct):
                    pending_sells.append((t, "TRIM"))
                    trimming_tonight.add(t)
            else:
                if px_c < stop_v or px_c < e20:
                    pending_sells.append((t, "EXIT"))
                    exiting_tonight.add(t)

        # 5. Weekly Friday Rebalance of Top-12 Relative-Strength Leaders
        q_c = float(qqq.loc[dt])
        q_s50 = float(qqq_sma50.loc[dt])
        regime_green = (not np.isnan(q_s50)) and (q_c >= q_s50 * 0.99)

        if dt in rebal_fridays or not top12:
            row_c = c.loc[dt]
            row_s50 = sma50.loc[dt]
            comp_score = 0.55 * rs20.loc[dt].rank(pct=True) + 0.45 * rs60.loc[dt].rank(pct=True)
            elig = comp_score[(row_c >= 0.97 * row_s50) & row_c.notna() & row_s50.notna()]
            top12 = elig.nlargest(12).index.tolist()

        # 6. Evaluate New Pullback Entry Candidates at Day T Close
        invested_close = sum(
            int(p["qty"]) * float(c.loc[dt, t])
            for t, p in positions.items()
            if not np.isnan(float(c.loc[dt, t]))
        )
        nlv_close = cash + invested_close
        untrimmed_now = sum(1 for p in positions.values() if not bool(p["trimmed"]))

        if regime_green and top12:
            cands: List[Tuple[float, str, float]] = []
            for t in top12:
                if t not in positions and bool(pb_signal.loc[dt, t]):
                    px_c = float(c.loc[dt, t])
                    atr_v = float(atr14.loc[dt, t])
                    rs_v = float(rs20.loc[dt, t])
                    if not (np.isnan(px_c) or np.isnan(atr_v) or np.isnan(rs_v)):
                        cands.append((rs_v, t, px_c - cfg.atr_stop_mult * atr_v))
            cands.sort(reverse=True)

            if variant_mode == "V1_BASELINE_4SLOT":
                slots = max(0, 4 - untrimmed_now)
                if len(cands) > slots and slots > 0:
                    diagnostics["tie_break_days"] += 1
                for _, t, s_ref in cands[:slots]:
                    pending_buys.append((t, s_ref, "BASE_1_4", math.inf))

            elif variant_mode == "V1_1_NAIVE_6SLOT":
                slots = max(0, 6 - untrimmed_now)
                if len(cands) > slots and slots > 0:
                    diagnostics["tie_break_days"] += 1
                for idx_c, (_, t, s_ref) in enumerate(cands[:slots]):
                    tier = "BASE_1_4" if (untrimmed_now + idx_c) < 4 else "NAIVE_5_6"
                    pending_buys.append((t, s_ref, tier, math.inf))

            elif variant_mode == "V1_2_GRAPH_6SLOT":
                assert graph_guard is not None
                if len(cands) > max(0, 4 - untrimmed_now):
                    diagnostics["tie_break_days"] += 1

                # Conservative pre-settlement accounting (identical to V1: do not pre-spend unexecuted T+1 exits)
                sim_open: List[str] = list(positions.keys())
                sim_untrimmed_tickers: List[str] = [
                    t for t, p in positions.items() if not bool(p["trimmed"])
                ]
                sim_untrimmed_count = untrimmed_now
                sim_gross_exp = (invested_close / nlv_close) if nlv_close > 0 else 0.0

                for _, t, s_ref in cands:
                    if sim_untrimmed_count >= graph_guard.max_expanded_slots:
                        break
                    px_c_cand = float(c.loc[dt, t])
                    est_dist = min(
                        max((px_c_cand - s_ref) / px_c_cand if px_c_cand > s_ref else 0.03, cfg.min_stop_pct),
                        cfg.max_stop_pct,
                    )
                    est_weight = min(cfg.max_single_position_pct, cfg.risk_per_trade_pct / est_dist)
                    est_proj_exp = sim_gross_exp + est_weight

                    decision = graph_guard.evaluate_candidate(
                        candidate=t,
                        open_holdings=sim_open,
                        untrimmed_open_count=sim_untrimmed_count,
                        projected_gross_exposure=est_proj_exp,
                        as_of_date=dt_str,
                        untrimmed_holdings=sim_untrimmed_tickers,
                    )
                    if decision.allowed:
                        pending_buys.append(
                            (t, s_ref, decision.slot_tier, decision.min_hops_to_holdings)
                        )
                        sim_open.append(t)
                        sim_untrimmed_tickers.append(t)
                        sim_untrimmed_count += 1
                        sim_gross_exp = est_proj_exp
                    else:
                        if decision.reason_code.startswith("RULE_A"):
                            diagnostics["rule_a_blocks"] += 1
                        elif decision.reason_code.startswith("RULE_B"):
                            diagnostics["rule_b_orthogonality_blocks"] += 1

        daily_records.append(
            {
                "Date": dt,
                "nlv": nlv_close,
                "cash": cash,
                "invested_pct": (invested_close / nlv_close * 100.0) if nlv_close > 0 else 0.0,
                "open_positions": len(positions),
                "untrimmed_positions": untrimmed_now,
                "regime_green": regime_green,
            }
        )

    eq_df = pd.DataFrame(daily_records).set_index("Date")
    trades_df = pd.DataFrame(closed_trades)
    return eq_df, trades_df, diagnostics


# ---------------------------------------------------------------------------
# 3. Performance Metrics & Gate 1 Promotion Evaluator
# ---------------------------------------------------------------------------

def compute_window_metrics(
    eq_df: pd.DataFrame,
    trades_df: pd.DataFrame,
    window_start: Optional[str] = None,
    window_end: Optional[str] = None,
) -> Dict[str, float]:
    sub = eq_df.copy()
    if window_start:
        sub = sub[sub.index >= pd.Timestamp(window_start)]
    if window_end:
        sub = sub[sub.index <= pd.Timestamp(window_end)]
    if len(sub) < 2:
        return {}

    start_val = float(sub["nlv"].iloc[0])
    end_val = float(sub["nlv"].iloc[-1])
    n_years = len(sub) / 252.0
    cagr = ((end_val / start_val) ** (1.0 / n_years) - 1.0) * 100.0 if (start_val > 0 and n_years > 0) else 0.0

    rets = sub["nlv"].pct_change().dropna()
    vol_ann = float(rets.std() * math.sqrt(252.0))
    rf_daily = 0.03 / 252.0
    excess = rets - rf_daily
    sharpe = float((excess.mean() * 252.0) / vol_ann) if vol_ann > 1e-12 else 0.0

    downside = rets[rets < 0]
    down_vol = float(downside.std() * math.sqrt(252.0)) if len(downside) > 1 else 0.0
    sortino = float((excess.mean() * 252.0) / down_vol) if down_vol > 1e-12 else 0.0

    running_max = sub["nlv"].cummax()
    dd_series = (sub["nlv"] / running_max - 1.0) * 100.0
    max_dd = float(dd_series.min())
    calmar = (cagr / abs(max_dd)) if abs(max_dd) > 1e-9 else 0.0

    # Filter closed trades exiting within window
    t_sub = trades_df.copy()
    if not t_sub.empty:
        exit_dt = pd.to_datetime(t_sub["exit_date"])
        mask = pd.Series(True, index=t_sub.index)
        if window_start:
            mask &= exit_dt >= pd.Timestamp(window_start)
        if window_end:
            mask &= exit_dt <= pd.Timestamp(window_end)
        t_sub = t_sub[mask]

    n_trades = int(len(t_sub))
    if n_trades > 0:
        wins = t_sub[t_sub["net_pnl"] > 0]
        losses = t_sub[t_sub["net_pnl"] <= 0]
        win_rate = float(len(wins) / n_trades * 100.0)
        gross_win = float(wins["net_pnl"].sum())
        gross_loss = abs(float(losses["net_pnl"].sum()))
        profit_factor = (gross_win / gross_loss) if gross_loss > 1e-9 else math.inf
    else:
        win_rate = 0.0
        profit_factor = 0.0

    return {
        "start_nlv": round(start_val, 2),
        "end_nlv": round(end_val, 2),
        "net_profit_usd": round(end_val - start_val, 2),
        "cagr_pct": round(cagr, 2),
        "max_dd_pct": round(max_dd, 2),
        "calmar": round(calmar, 2),
        "sharpe": round(sharpe, 2),
        "sortino": round(sortino, 2),
        "closed_trades": n_trades,
        "win_rate_pct": round(win_rate, 2),
        "profit_factor": round(profit_factor, 2) if not math.isinf(profit_factor) else 99.99,
        "avg_invested_pct": round(float(sub["invested_pct"].mean()), 2),
        "peak_positions": int(sub["open_positions"].max()),
    }


def run_ab_study(
    data: Dict[str, pd.DataFrame | pd.Series],
    graph_guard: EconomicGraphGuard,
    cfg: BacktestConfig,
    out_dir: Optional[Path] = None,
) -> pd.DataFrame:
    variants = [
        ("V1_Baseline_4Slot", "V1_BASELINE_4SLOT"),
        ("V1_1_Naive_6Slot_NoGraph", "V1_1_NAIVE_6SLOT"),
        ("V1_2_Graph_Orthogonal_6Slot", "V1_2_GRAPH_6SLOT"),
    ]

    summary_rows: List[Dict[str, object]] = []
    curves: Dict[str, pd.Series] = {}
    v12_trades = pd.DataFrame()

    in_sample_end = (pd.Timestamp(cfg.oos_start_date) - pd.Timedelta(days=1)).strftime("%Y-%m-%d")

    for label, mode in variants:
        eq_df, trades_df, diag = simulate_variant(
            data=data,
            cfg=cfg,
            variant_mode=mode,
            graph_guard=graph_guard if mode == "V1_2_GRAPH_6SLOT" else None,
        )
        curves[f"{label}_nlv"] = eq_df["nlv"]
        curves[f"{label}_invested_pct"] = eq_df["invested_pct"]
        if mode == "V1_2_GRAPH_6SLOT":
            v12_trades = trades_df

        for win_name, w_start, w_end in [
            ("FULL_10Y", cfg.start_date, None),
            ("IN_SAMPLE", cfg.start_date, in_sample_end),
            ("OUT_OF_SAMPLE", cfg.oos_start_date, None),
        ]:
            m = compute_window_metrics(eq_df, trades_df, w_start, w_end)
            if not m:
                continue
            row: Dict[str, object] = {"variant": label, "window": win_name, **m}
            if win_name == "FULL_10Y":
                row.update(diag)
            summary_rows.append(row)

    summary_df = pd.DataFrame(summary_rows)

    # Gate 1 Promotion Check on Out-of-Sample Window
    oos_df = summary_df[summary_df["window"] == "OUT_OF_SAMPLE"].set_index("variant")
    if "V1_Baseline_4Slot" in oos_df.index and "V1_2_Graph_Orthogonal_6Slot" in oos_df.index:
        v1_oos = oos_df.loc["V1_Baseline_4Slot"]
        v12_oos = oos_df.loc["V1_2_Graph_Orthogonal_6Slot"]
        beats_cagr = float(v12_oos["cagr_pct"]) > float(v1_oos["cagr_pct"])
        within_dd = abs(float(v12_oos["max_dd_pct"])) <= cfg.gate1_max_oos_dd_cap_pct
        verdict = "PASS -> PROMOTE TO GATE 2 (ALPACA PAPER)" if (beats_cagr and within_dd) else "HOLD -> REVIEW GRAPH CAPS"

        print("\n" + "=" * 88)
        print("GATE 1 WALK-FORWARD A/B ABLATION SUMMARY")
        print("=" * 88)
        cols = [
            "variant", "window", "cagr_pct", "max_dd_pct", "calmar", "sharpe",
            "closed_trades", "win_rate_pct", "avg_invested_pct", "end_nlv",
        ]
        print(summary_df[cols].to_string(index=False))
        print("-" * 88)
        print(
            f"OOS Delta (Graph V1.2 vs V1 Baseline): "
            f"CAGR {float(v12_oos['cagr_pct']) - float(v1_oos['cagr_pct']):+.2f}% | "
            f"MaxDD {float(v12_oos['max_dd_pct']) - float(v1_oos['max_dd_pct']):+.2f}% | "
            f"Avg Invested {float(v12_oos['avg_invested_pct']) - float(v1_oos['avg_invested_pct']):+.2f}%"
        )
        print(f"GATE 1 VERDICT (OOS MaxDD Cap <= {cfg.gate1_max_oos_dd_cap_pct:.1f}%): {verdict}")
        print("=" * 88 + "\n")

    if out_dir is not None:
        out_dir.mkdir(parents=True, exist_ok=True)
        summary_df.to_csv(out_dir / "gate1_ab_summary.csv", index=False)
        pd.DataFrame(curves).to_csv(out_dir / "gate1_daily_equity_curves.csv")
        if not v12_trades.empty:
            v12_trades.to_csv(out_dir / "gate1_v12_trade_log.csv", index=False)
        print(f"Saved CSV artifacts to: {out_dir.resolve()}")

    return summary_df


# ---------------------------------------------------------------------------
# 4. Synthetic Self-Test & CLI Entrypoint
# ---------------------------------------------------------------------------

def _build_synthetic_market_data(tickers: Sequence[str]) -> Dict[str, pd.DataFrame | pd.Series]:
    """Generate deterministic multi-sector synthetic OHLCV trends to smoke-test the engine."""
    rng = np.random.default_rng(42)
    dates = pd.bdate_range("2020-01-02", "2024-12-31")
    n_days = len(dates)

    qqq_rets = rng.normal(0.0006, 0.009, size=n_days)
    qqq_close = pd.Series(300.0 * np.cumprod(1.0 + qqq_rets), index=dates)

    close_dict: Dict[str, np.ndarray] = {}
    open_dict: Dict[str, np.ndarray] = {}
    high_dict: Dict[str, np.ndarray] = {}
    low_dict: Dict[str, np.ndarray] = {}

    for idx, t in enumerate(tickers):
        drift = 0.0009 if idx % 5 == 0 else 0.0004
        idio = rng.normal(drift, 0.016, size=n_days)
        # Create periodic gentle 3-day pullbacks so EMA20 pullback setups fire deterministically
        for d in range(80 + (idx % 17), n_days - 5, 25):
            idio[d : d + 2] = -0.018
            idio[d + 2] = 0.024
        px_c = 100.0 * np.cumprod(1.0 + 0.4 * qqq_rets + idio)
        px_o = px_c * (1.0 + rng.normal(0.0, 0.003, size=n_days))
        px_h = np.maximum(px_o, px_c) * (1.0 + np.abs(rng.normal(0.006, 0.004, size=n_days)))
        px_l = np.minimum(px_o, px_c) * (1.0 - np.abs(rng.normal(0.006, 0.004, size=n_days)))
        close_dict[t] = px_c
        open_dict[t] = px_o
        high_dict[t] = px_h
        low_dict[t] = px_l

    c = pd.DataFrame(close_dict, index=dates)
    o = pd.DataFrame(open_dict, index=dates)
    h = pd.DataFrame(high_dict, index=dates)
    l = pd.DataFrame(low_dict, index=dates)
    qqq_sma50 = qqq_close.rolling(50, min_periods=50).mean()
    ema20 = c.ewm(span=20, adjust=False, min_periods=20).mean()
    sma50 = c.rolling(50, min_periods=50).mean()
    rs20 = c.pct_change(20).sub(qqq_close.pct_change(20), axis=0)
    rs60 = c.pct_change(60).sub(qqq_close.pct_change(60), axis=0)
    prev_c = c.shift(1)
    tr = np.maximum(h - l, np.maximum((h - prev_c).abs(), (l - prev_c).abs()))
    atr14 = tr.rolling(14, min_periods=14).mean()
    low3 = l.rolling(3, min_periods=1).min()
    pb_signal = (
        (sma50 > sma50.shift(5))
        & (ema20 > sma50 * 0.98)
        & (low3 <= ema20 * 1.02)
        & (low3 >= ema20 * 0.97)
        & (c > ema20)
        & (c > h.shift(1))
    )
    return {
        "c": c, "o": o, "h": h, "l": l,
        "qqq": qqq_close, "qqq_sma50": qqq_sma50,
        "ema20": ema20, "sma50": sma50,
        "rs20": rs20, "rs60": rs60,
        "atr14": atr14, "pb_signal": pb_signal,
    }


def parse_args(argv: Optional[Sequence[str]] = None) -> argparse.Namespace:
    p = argparse.ArgumentParser(
        description="Gate 1 10-Year A/B Backtester & Zero-Rewrite Graph V1.2 CLI Guard"
    )
    p.add_argument("--graph", type=str, default="economic_graph.json", help="Path to economic_graph.json")
    p.add_argument("--stocks-csv", type=str, default="book_b_96_stocks_daily_10y_listed_only_cleaned.csv")
    p.add_argument("--bench-csv", type=str, default="book_b_regime_benchmarks_daily.csv")
    p.add_argument("--start-date", type=str, default="2017-01-01")
    p.add_argument("--oos-start", type=str, default="2022-01-01")
    p.add_argument("--initial-capital", type=float, default=50_000.0)
    p.add_argument("--cost-bps", type=float, default=15.0)
    p.add_argument("--max-oos-dd-cap", type=float, default=16.5)
    p.add_argument("--out-dir", type=str, default="")

    # Daily n8n Runtime CLI Adapter flags
    p.add_argument("--cli-check", action="store_true", help="Run single-candidate JSON decision for n8n")
    p.add_argument("--as-of", type=str, default="2026-12-22")
    p.add_argument("--candidate", type=str, default="")
    p.add_argument("--holdings", type=str, default="", help="Comma-separated active holdings")
    p.add_argument("--untrimmed-count", type=int, default=0)
    p.add_argument("--projected-exposure", type=float, default=0.0)

    # Built-in Synthetic Smoke Test
    p.add_argument("--synthetic-self-test", action="store_true")
    return p.parse_args(argv)


def main(argv: Optional[Sequence[str]] = None) -> int:
    args = parse_args(argv)
    guard = EconomicGraphGuard(args.graph)

    if args.cli_check:
        if not args.candidate:
            raise SystemExit("--candidate is required when using --cli-check")
        holdings_list = [x.strip().upper() for x in args.holdings.split(",") if x.strip()]
        cand = args.candidate.strip().upper()
        decision = guard.evaluate_candidate(
            candidate=cand,
            open_holdings=holdings_list,
            untrimmed_open_count=args.untrimmed_count,
            projected_gross_exposure=args.projected_exposure,
            as_of_date=args.as_of,
        )
        output = {
            "decision": decision.to_json_dict(),
            "neighbor_context_for_tavily": guard.get_1hop_context(cand, args.as_of),
        }
        print(json.dumps(output, indent=2))
        return 0

    cfg = BacktestConfig(
        initial_capital=args.initial_capital,
        one_way_cost_bps=args.cost_bps,
        start_date=args.start_date,
        oos_start_date=args.oos_start,
        gate1_max_oos_dd_cap_pct=args.max_oos_dd_cap,
    )

    if args.synthetic_self_test:
        print("Running synthetic smoke test across all 96 graph equities...")
        synth_cfg = BacktestConfig(start_date="2020-06-01", oos_start_date="2023-01-01")
        synth_data = _build_synthetic_market_data(sorted(guard.tradable_tickers))
        run_ab_study(synth_data, guard, synth_cfg, out_dir=None)
        return 0

    stocks_path = Path(args.stocks_csv)
    bench_path = Path(args.bench_csv)
    if not stocks_path.exists() or not bench_path.exists():
        raise FileNotFoundError(
            f"CSV files not found ({stocks_path}, {bench_path}). "
            f"Point --stocks-csv and --bench-csv to your 10Y Book B CSV files, "
            f"or run with --synthetic-self-test."
        )

    market_data = load_and_prepare_market_data(stocks_path, bench_path)
    out_path = Path(args.out_dir) if args.out_dir else None
    run_ab_study(market_data, guard, cfg, out_dir=out_path)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

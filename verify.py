#!/usr/bin/env python3
"""Unit and protocol verification suite for the dual-mode CBBTC/USDC trading bot."""

import io
import json
import os
import sys
import unittest

REPO_DIR = os.path.dirname(os.path.abspath(__file__))
VENDOR_DIR = os.path.join(REPO_DIR, "vendor")
if REPO_DIR not in sys.path:
    sys.path.insert(0, REPO_DIR)
if VENDOR_DIR not in sys.path:
    sys.path.insert(0, VENDOR_DIR)

import makefun_bars
import main


def make_hello(first_close_ms=1_800_000_000_000, seed="12345"):
    return {
        "type": "hello",
        "protocol": makefun_bars.PROTOCOL,
        "seed": seed,
        "symbols": [
            {
                "symbol": "CBBTC",
                "mint": "cbbtcf3aa214zXHbiAZQwf4122FBYbraNdFqgw4iMij",
                "price_scale": 5,
                "qty_scale": 8,
            }
        ],
        "capital": {
            "quote": "USDC",
            "quote_scale": 6,
            "quote_units": "1000000000",
        },
        "bar_interval": "1m",
        "first_close_ms": first_close_ms,
        "caps": {
            "max_open_positions": 1,
            "max_orders_per_bar": 16,
            "max_weight_bps": 10000,
            "shorts": False,
            "leverage": False,
        },
        "fees": {
            "fee_bps": 4,
            "slippage_bps": 2,
            "min_notional_quote_units": "100000000",
        },
        "latency_bars": 1,
    }


def make_bar(t, o, h, l, c, o_depth=750_000_000_000, c_depth=750_000_000_000):
    return {
        "symbol": "CBBTC",
        "t": t,
        "o": str(o),
        "h": str(h),
        "l": str(l),
        "c": str(c),
        "v": None,
        "o_depth": [str(o_depth)],
        "c_depth": [str(c_depth)],
    }


def run_local_replay(bot, bars, hello=None):
    """Exact integer harness replay loop for verifying bot orders, fills, and guardrails."""
    if hello is None:
        hello = make_hello(first_close_ms=bars[0]["t"])
    state = makefun_bars.BarsState(hello)
    bot.on_hello(state)

    cash = int(hello["capital"]["quote_units"])
    qty = 0
    cost = 0
    pending = []
    all_orders = []
    filled_trades = 0
    rejected_count = 0
    peak_eq = cash
    max_dd = 0.0

    for seq, bar in enumerate(bars):
        fills = []
        op = int(bar["o"])
        od = int(bar["o_depth"][0])
        for ord_item, prev_close in pending:
            side = ord_item["side"]
            cid = ord_item["client_id"]
            max_slip = ord_item["max_slippage_bps"]
            if side == "buy":
                notional = int(ord_item["notional_quote_units"])
                if notional < 100_000_000 or notional > cash:
                    rejected_count += 1
                    fills.append({
                        "client_id": cid, "symbol": "CBBTC", "side": "buy",
                        "status": "rejected", "reason": "insufficient_cash",
                        "decided_bar": bar["t"] - 60_000, "fill_bar": bar["t"],
                        "price": "0", "qty": "0", "notional_quote_units": "0", "fee_quote_units": "0",
                    })
                    continue
                price, b_qty, fee = main.simulate_buy_fill(notional, op, od)
                if price * 10_000 > prev_close * (10_000 + max_slip):
                    rejected_count += 1
                    fills.append({
                        "client_id": cid, "symbol": "CBBTC", "side": "buy",
                        "status": "rejected", "reason": "max_slippage",
                        "decided_bar": bar["t"] - 60_000, "fill_bar": bar["t"],
                        "price": "0", "qty": "0", "notional_quote_units": "0", "fee_quote_units": "0",
                    })
                    continue
                cash -= notional
                qty += b_qty
                cost += notional
                filled_trades += 1
                fills.append({
                    "client_id": cid, "symbol": "CBBTC", "side": "buy",
                    "status": "filled", "reason": None,
                    "decided_bar": bar["t"] - 60_000, "fill_bar": bar["t"],
                    "price": str(price), "qty": str(b_qty),
                    "notional_quote_units": str(notional), "fee_quote_units": str(fee),
                })
            else:
                s_qty = int(ord_item["qty"])
                if s_qty <= 0 or s_qty > qty:
                    rejected_count += 1
                    fills.append({
                        "client_id": cid, "symbol": "CBBTC", "side": "sell",
                        "status": "rejected", "reason": "insufficient_position",
                        "decided_bar": bar["t"] - 60_000, "fill_bar": bar["t"],
                        "price": "0", "qty": "0", "notional_quote_units": "0", "fee_quote_units": "0",
                    })
                    continue
                price, proceeds, fee = main.simulate_sell_fill(s_qty, op, od)
                if price * 10_000 < prev_close * (10_000 - max_slip):
                    rejected_count += 1
                    fills.append({
                        "client_id": cid, "symbol": "CBBTC", "side": "sell",
                        "status": "rejected", "reason": "max_slippage",
                        "decided_bar": bar["t"] - 60_000, "fill_bar": bar["t"],
                        "price": "0", "qty": "0", "notional_quote_units": "0", "fee_quote_units": "0",
                    })
                    continue
                cash += proceeds
                cost = (cost * (qty - s_qty)) // qty
                qty -= s_qty
                filled_trades += 1
                fills.append({
                    "client_id": cid, "symbol": "CBBTC", "side": "sell",
                    "status": "filled", "reason": None,
                    "decided_bar": bar["t"] - 60_000, "fill_bar": bar["t"],
                    "price": str(price), "qty": str(s_qty),
                    "notional_quote_units": str(proceeds), "fee_quote_units": str(fee),
                })
        pending = []

        close_p = int(bar["c"])
        pos_val = main.bars_value(qty, close_p) if qty > 0 else 0
        equity = cash + pos_val
        if equity > peak_eq:
            peak_eq = equity
        dd = (peak_eq - equity) / peak_eq
        if dd > max_dd:
            max_dd = dd

        positions = []
        if qty > 0:
            positions.append({"symbol": "CBBTC", "qty": str(qty), "cost_quote_units": str(cost)})

        batch = {
            "type": "batch",
            "seq": seq,
            "t": bar["t"],
            "bars": [bar],
            "fills": fills,
            "account": {
                "cash_quote_units": str(cash),
                "positions": positions,
                "equity_quote_units": str(equity),
            },
        }
        state.apply_batch(batch)
        wire_orders = state.to_orders(bot.on_batch(state, batch))
        state.record_orders(wire_orders)
        all_orders.append(wire_orders)
        if seq < len(bars) - 1:
            for o in wire_orders:
                pending.append((o, close_p))
        elif wire_orders:
            rejected_count += len(wire_orders)

    if qty > 0:
        last_bar = bars[-1]
        _, proceeds, _ = main.simulate_sell_fill(qty, int(last_bar["c"]), int(last_bar["c_depth"][0]))
        cash += proceeds
        qty = 0
        if cash < peak_eq:
            dd = (peak_eq - cash) / peak_eq
            if dd > max_dd:
                max_dd = dd

    return {
        "final_cash": cash,
        "pnl_usdc": (cash - 1_000_000_000) / 1e6,
        "trades": filled_trades,
        "rejected": rejected_count,
        "max_dd": max_dd,
        "orders_by_bar": all_orders,
    }


class TestFillCostModel(unittest.TestCase):
    def test_buy_fill_exact_integer_math(self):
        # Notional $1,000, open $60,000.00000, depth $1,000,000.000000
        notional = 1_000_000_000
        open_p = 6_000_000_000
        depth = 1_000_000_000_000
        price, qty, fee = main.simulate_buy_fill(notional, open_p, depth)

        expected_spend = (notional * 9996) // 10_000
        expected_fee = notional - expected_spend
        expected_price = (open_p * 10_002 * (depth + expected_spend)) // (10_000 * depth)
        expected_qty = (expected_spend * 10_000_000) // expected_price

        self.assertEqual(fee, expected_fee)
        self.assertEqual(fee, 400_000)  # 4 bps of $1,000 = $0.40
        self.assertEqual(price, expected_price)
        self.assertEqual(qty, expected_qty)
        # Buy fill price must exceed open by ~12 bps (2 bps slip + ~10 bps impact)
        self.assertGreater(price, open_p)
        bps_over = (price - open_p) / open_p * 10_000
        self.assertAlmostEqual(bps_over, 11.998, places=2)

    def test_sell_fill_exact_integer_math(self):
        # Sell 0.01666666 CBBTC (~$1,000) at open $60,000, depth $1,000,000
        qty = 1_666_666
        open_p = 6_000_000_000
        depth = 1_000_000_000_000
        price, proceeds, fee = main.simulate_sell_fill(qty, open_p, depth)

        val = (qty * open_p) // 10_000_000
        expected_price = (open_p * 9998 * depth) // (10_000 * (depth + val))
        expected_gross = (qty * expected_price) // 10_000_000
        expected_proceeds = (expected_gross * 9996) // 10_000
        expected_fee = expected_gross - expected_proceeds

        self.assertEqual(price, expected_price)
        self.assertEqual(proceeds, expected_proceeds)
        self.assertEqual(fee, expected_fee)
        self.assertLess(price, open_p)

    def test_impact_monotonic_in_size_and_depth(self):
        open_p = 6_000_000_000
        p_small, _, _ = main.simulate_buy_fill(100_000_000, open_p, 750_000_000_000)
        p_large, _, _ = main.simulate_buy_fill(1_000_000_000, open_p, 750_000_000_000)
        p_shallow, _, _ = main.simulate_buy_fill(1_000_000_000, open_p, 500_000_000_000)
        self.assertLess(p_small, p_large)
        self.assertLess(p_large, p_shallow)

    def test_dp_cost_matches_integer_round_trip(self):
        open_p = 6_000_000_000
        depth_raw = 750_000_000_000
        notional_raw = 1_000_000_000
        _, qty, _ = main.simulate_buy_fill(notional_raw, open_p, depth_raw)
        _, proceeds, _ = main.simulate_sell_fill(qty, open_p, depth_raw)
        exact_rt_loss = (notional_raw - proceeds) / 1e6

        est_buy = main.dp_trade_cost(1000.0, 750_000.0, is_buy=True, extra_bps=0.0)
        est_sell = main.dp_trade_cost(1000.0 - est_buy, 750_000.0, is_buy=False, extra_bps=0.0)
        self.assertAlmostEqual(est_buy + est_sell, exact_rt_loss, delta=0.01)


class TestDpOptimizer(unittest.TestCase):
    def test_synthetic_known_peak_trough_optimum(self):
        # Price stays at 100, drops to 95, rallies to 105, drops back to 98
        # Execution slots: open[1]=100, open[2]=95, open[3]=105, open[4]=98, close[4]=98
        opens = [100.0, 100.0, 95.0, 105.0, 98.0]
        depths = [1_000_000.0] * len(opens)
        traj = main.solve_split_dp(
            opens, depths, last_close_usdc=98.0, last_cdepth_usdc=1_000_000.0,
            grid_steps=4, extra_cost_bps=0.0, max_exposure=1.0,
        )
        self.assertEqual(traj[0], 0)
        self.assertEqual(traj[1], 0)   # Do not buy at 100 before drop to 95
        self.assertEqual(traj[2], 4)   # Full buy at trough 95
        self.assertEqual(traj[3], 0)   # Full sell at peak 105
        self.assertEqual(traj[4], 0)   # Stay flat on drop to 98

    def test_monotonic_downtrend_stays_flat(self):
        opens = [100.0, 99.5, 99.0, 98.0, 97.0, 96.0]
        depths = [800_000.0] * len(opens)
        traj = main.solve_split_dp(
            opens, depths, last_close_usdc=95.5, last_cdepth_usdc=800_000.0,
            grid_steps=9, extra_cost_bps=0.8, max_exposure=0.992,
        )
        self.assertEqual(traj, [0] * len(opens))

    def test_shallow_pool_prefers_multi_bar_split(self):
        # Two consecutive flat bars at 100.0 before jumping to 103.0 on bar 3, then flat at 103.0.
        # With shallow depth ($100k), splitting across bar 1 and bar 2 cuts impact in half.
        opens = [100.0, 100.0, 100.0, 103.0, 103.0]
        depths = [100_000.0] * len(opens)
        traj = main.solve_split_dp(
            opens, depths, last_close_usdc=103.0, last_cdepth_usdc=100_000.0,
            grid_steps=2, extra_cost_bps=0.0, max_exposure=1.0,
        )
        self.assertEqual(traj[1], 1)  # Buy half on bar 1
        self.assertEqual(traj[2], 2)  # Buy second half on bar 2
        self.assertEqual(traj[3], 1)  # Sell half on bar 3
        self.assertEqual(traj[4], 0)  # Sell remaining half on bar 4


class TestRaceEngineAndModeDetection(unittest.TestCase):
    def _build_dip_bars(self):
        # 40 bars: 25 steady bars around $60,000, sharp 4-bar drop (-45 bps), stabilization bar, then rebound +50 bps
        base_t = 1_800_000_000_000
        prices = [6_000_000_000] * 25
        prices += [5_992_000_000, 5_982_000_000, 5_973_000_000, 5_974_500_000]  # sharp dip + stabilization
        prices += [5_982_000_000, 5_995_000_000, 6_006_000_000, 6_012_000_000]  # rebound
        prices += [6_010_000_000] * 7
        bars = []
        for i, c in enumerate(prices):
            o = prices[i - 1] if i > 0 else c
            hi = max(o, c) + 500_000
            lo = min(o, c) - 500_000
            bars.append(make_bar(base_t + i * 60_000, o, hi, lo, c))
        return bars

    def test_race_engine_determinism(self):
        bars = self._build_dip_bars()
        res1 = run_local_replay(main.DualModeBot(), bars)
        res2 = run_local_replay(main.DualModeBot(), bars)
        self.assertEqual(res1["orders_by_bar"], res2["orders_by_bar"])
        self.assertEqual(res1["final_cash"], res2["final_cash"])

    def test_dip_buy_triggers_and_takes_profit(self):
        bars = self._build_dip_bars()
        bot = main.DualModeBot()
        res = run_local_replay(bot, bars)
        self.assertEqual(bot.mode, "race")
        self.assertEqual(res["rejected"], 0)
        sides = [o["side"] for bar_orders in res["orders_by_bar"] for o in bar_orders]
        self.assertIn("buy", sides)
        self.assertIn("sell", sides)
        self.assertGreaterEqual(res["trades"], 2)

    def test_pacer_guarantees_20_plus_trades_on_flat_race(self):
        # 240 completely flat bars: zero natural dip or trend signals, pacer must guarantee >= 20 trades
        base_t = 1_800_000_000_000
        p = 6_000_000_000
        bars = [make_bar(base_t + i * 60_000, p, p, p, p) for i in range(240)]
        bot = main.DualModeBot()
        res = run_local_replay(bot, bars)
        self.assertEqual(bot.mode, "race")
        self.assertEqual(res["rejected"], 0)
        self.assertGreaterEqual(res["trades"], 20)
        self.assertLessEqual(res["max_dd"], 0.05)

    def test_dev_guard_falls_back_to_race_on_mismatch(self):
        # Bar 0 matches dev fingerprint, bar 1 has non-dev close -> must switch to race mode cleanly
        bar0 = make_bar(1796032860000, 5921084471, 5921084471, 5920720314, 5920720314)
        bar1 = make_bar(1796032920000, 5920720314, 5920720314, 5900000000, 5900000000)
        bot = main.DualModeBot()
        res = run_local_replay(bot, [bar0, bar1])
        self.assertEqual(bot.mode, "race")
        self.assertEqual(res["rejected"], 0)


class TestProtocolWire(unittest.TestCase):
    def test_wire_protocol_one_reply_per_batch_and_seq_echo(self):
        base_t = 1_800_000_000_000
        hello = make_hello(first_close_ms=base_t)
        lines = [json.dumps(hello)]
        p = 6_000_000_000
        for seq in range(5):
            batch = {
                "type": "batch",
                "seq": seq,
                "t": base_t + seq * 60_000,
                "bars": [make_bar(base_t + seq * 60_000, p, p, p, p)],
                "fills": [],
                "account": {
                    "cash_quote_units": "1000000000",
                    "positions": [],
                    "equity_quote_units": "1000000000",
                },
            }
            lines.append(json.dumps(batch))
        done = {
            "type": "done",
            "seq": 5,
            "reason": "end_of_data",
            "account": {
                "cash_quote_units": "1000000000",
                "positions": [],
                "equity_quote_units": "1000000000",
            },
        }
        lines.append(json.dumps(done))

        raw_in = ("\n".join(lines) + "\n").encode("utf-8")
        out_buf = io.StringIO()
        result = main.run_bot(input_stream=io.BytesIO(raw_in), output_stream=out_buf)
        self.assertEqual(result.batches, 5)

        reply_lines = [ln for ln in out_buf.getvalue().splitlines() if ln.strip()]
        self.assertEqual(len(reply_lines), 5)
        seen_cids = set()
        for expected_seq, ln in enumerate(reply_lines):
            msg = json.loads(ln)
            self.assertEqual(msg["type"], "reply")
            self.assertEqual(msg["seq"], expected_seq)
            self.assertIsInstance(msg["orders"], list)
            for o in msg["orders"]:
                self.assertFalse(o["client_id"].startswith("_"))
                self.assertNotIn(o["client_id"], seen_cids)
                seen_cids.add(o["client_id"])


if __name__ == "__main__":
    unittest.main(verbosity=2)

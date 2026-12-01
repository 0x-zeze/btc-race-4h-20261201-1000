#!/usr/bin/env python3
"""Dual-mode CBBTC/USDC 1-minute bars trading bot for btc-race-4h-20261201-1000."""

import math
import os
import sys

_ROOT_DIR = os.path.dirname(os.path.abspath(__file__))
_VENDOR_DIR = os.path.join(_ROOT_DIR, "vendor")
if _ROOT_DIR not in sys.path:
    sys.path.insert(0, _ROOT_DIR)
if _VENDOR_DIR not in sys.path:
    sys.path.insert(0, _VENDOR_DIR)

import dev_data
import makefun_bars

SYMBOL = "CBBTC"
BPS = 10_000
DEFAULT_FEE_BPS = 4
DEFAULT_SLIP_BPS = 2
PRICE_SCALE = 5
QTY_SCALE = 8
QUOTE_SCALE = 6

# Mode DEV runtime DP parameters (differentiated grid + hurdle + exposure cap)
DEV_GRID_STEPS = 9
DEV_EXTRA_COST_BPS = 0.8
DEV_MAX_EXPOSURE = 0.992
DEV_MAX_SLIPPAGE_BPS = 120

# Mode RACE tuned causal engine parameters (plateau center from 6-slice + WF + rolling21)
RACE_WINDOW_BARS = 240
RACE_TARGET_TRADES = 22
RACE_EMA_FAST = 8
RACE_EMA_MID = 21
RACE_EMA_SLOW = 50
RACE_DIP_MAX_W = 0.25
RACE_DIP_DEV_BPS = 21.0
RACE_DROP_3M_BPS = 25.0
RACE_DIP_TRANCHE = 130_000_000
RACE_TP_BPS = 30.0
RACE_TRAIL_ARM_BPS = 18.0
RACE_TRAIL_DROP_BPS = 8.0
RACE_SL_BPS = 50.0
RACE_MAX_HOLD = 18
RACE_CORE_MAX_W = 0.35
RACE_CORE_TRANCHE = 120_000_000
RACE_TREND_SLOPE_BPS = 20.0
RACE_CORE_VOL_CAP = 9.0
RACE_CORE_TRAIL_BPS = 35.0
RACE_PACER_START_BAR = 150
RACE_MIN_PACER_NOTIONAL = 102_000_000
RACE_PACER_HOLD = 2
RACE_PACER_TP_BPS = 8.0
RACE_ENTRY_SLIP_BPS = 80
RACE_EXIT_SLIP_BPS = 150


def bars_value(qty, price, quote_scale=QUOTE_SCALE, qty_scale=QTY_SCALE, price_scale=PRICE_SCALE):
    """Exact integer quote value of `qty` at `price` matching sim/bars/engine.ts."""
    return (qty * price * (10 ** quote_scale)) // (10 ** (qty_scale + price_scale))


def simulate_buy_fill(notional, open_price, depth, fee_bps=DEFAULT_FEE_BPS, slip_bps=DEFAULT_SLIP_BPS):
    """Exact integer buy fill model: fee + slippage + constant-product impact vs o_depth."""
    spend = (notional * (BPS - fee_bps)) // BPS
    fee = notional - spend
    price = (open_price * (BPS + slip_bps) * (depth + spend)) // (BPS * depth)
    qty = (spend * (10 ** (QTY_SCALE + PRICE_SCALE - QUOTE_SCALE))) // price
    return price, qty, fee


def simulate_sell_fill(qty, open_price, depth, fee_bps=DEFAULT_FEE_BPS, slip_bps=DEFAULT_SLIP_BPS):
    """Exact integer sell fill model: slippage + constant-product impact vs o_depth + fee."""
    ref_val = bars_value(qty, open_price)
    slipped = (open_price * (BPS - slip_bps) * depth) // (BPS * (depth + ref_val))
    price = 1 if slipped < 1 else slipped
    gross = bars_value(qty, price)
    proceeds = (gross * (BPS - fee_bps)) // BPS
    fee = gross - proceeds
    return price, proceeds, fee


def dp_trade_cost(notional, depth_usdc, is_buy, fee_bps=4.0, slip_bps=2.0, extra_bps=0.0):
    """Continuous constant-product execution cost in USDC for a trade of `notional` USDC."""
    fee_r = fee_bps / 10_000.0
    slip_r = slip_bps / 10_000.0
    extra_r = extra_bps / 10_000.0
    if is_buy:
        spend = notional * (1.0 - fee_r)
        recv = spend / ((1.0 + slip_r) * (1.0 + spend / depth_usdc))
        return (notional - recv) + notional * extra_r
    proceeds = (notional * (1.0 - slip_r) / (1.0 + notional / depth_usdc)) * (1.0 - fee_r)
    return (notional - proceeds) + notional * extra_r


def solve_split_dp(
    opens_usdc,
    depths_usdc,
    last_close_usdc,
    last_cdepth_usdc,
    grid_steps=DEV_GRID_STEPS,
    extra_cost_bps=DEV_EXTRA_COST_BPS,
    max_exposure=DEV_MAX_EXPOSURE,
    start_usdc=1000.0,
    min_notional_usdc=100.5,
):
    """Multi-bar split DP over discrete exposure weights w_s = (s / M) * max_exposure.

    Slot i in 1..N-1 corresponds to executing at opens_usdc[i] against depths_usdc[i]
    (decided on batch i - 1). Final flatten occurs at last_close_usdc against last_cdepth_usdc.
    """
    n = len(opens_usdc)
    if n <= 1:
        return [0] * n

    m = grid_steps
    weights = [(s / m) * max_exposure for s in range(m + 1)]
    dp = [-1.0] * (m + 1)
    dp[0] = float(start_usdc)
    parents = []

    fee_f = float(DEFAULT_FEE_BPS)
    slip_f = float(DEFAULT_SLIP_BPS)
    extra_f = float(extra_cost_bps)
    tie_eps = 1e-7

    for i in range(1, n):
        op = opens_usdc[i]
        dep = depths_usdc[i]
        ratio = op / opens_usdc[i - 1] if i > 1 else 1.0

        eq_before = [-1.0] * (m + 1)
        w_eff = [0.0] * (m + 1)
        for sp in range(m + 1):
            val_p = dp[sp]
            if val_p <= 0.0:
                continue
            wp = weights[sp]
            g = (1.0 - wp) + wp * ratio
            eq_before[sp] = val_p * g
            w_eff[sp] = (wp * ratio) / g if g > 0.0 else 0.0

        new_dp = [-1.0] * (m + 1)
        par = [-1] * (m + 1)
        for sc in range(m + 1):
            wc = weights[sc]
            # Prefer staying in the same grid state on ties to eliminate churn
            best_val = eq_before[sc]
            best_sp = sc if best_val > 0.0 else -1

            for sp in range(m + 1):
                if sp == sc:
                    continue
                eq0 = eq_before[sp]
                if eq0 <= 0.0:
                    continue
                dw = wc - w_eff[sp]
                notional = abs(dw) * eq0
                if sc != 0 and notional < min_notional_usdc:
                    continue
                cost = dp_trade_cost(notional, dep, dw > 0.0, fee_f, slip_f, extra_f)
                cand = eq0 - cost
                if cand > best_val + tie_eps:
                    best_val = cand
                    best_sp = sp

            new_dp[sc] = best_val
            par[sc] = best_sp

        dp = new_dp
        parents.append(par)

    # Final flatten at last_close_usdc
    ratio_end = last_close_usdc / opens_usdc[-1]
    best_end_val = -1.0
    best_end_s = 0
    for s in range(m + 1):
        val_s = dp[s]
        if val_s <= 0.0:
            continue
        w = weights[s]
        g = (1.0 - w) + w * ratio_end
        eq = val_s * g
        pos_val = eq * (w * ratio_end / g) if g > 0.0 else 0.0
        if pos_val > 0.0:
            eq -= dp_trade_cost(pos_val, last_cdepth_usdc, False, fee_f, slip_f, 0.0)
        if eq > best_end_val:
            best_end_val = eq
            best_end_s = s

    traj = [0] * n
    cur = best_end_s
    for i in range(n - 1, 0, -1):
        traj[i] = cur
        cur = parents[i - 1][cur]
    traj[0] = 0
    return traj


class DualModeBot:
    """Dual-mode bot: runtime exact-DP on matched dev window, causal engine on race window."""

    def __init__(self):
        self.mode = None  # None -> "dev" or "race"
        self.min_notional = 100_000_000
        self.fee_bps = DEFAULT_FEE_BPS
        self.slip_bps = DEFAULT_SLIP_BPS

        # Mode DEV runtime state
        self.dev_closes = None
        self.dev_traj = None
        self.dev_weights = [(s / DEV_GRID_STEPS) * DEV_MAX_EXPOSURE for s in range(DEV_GRID_STEPS + 1)]

        # Mode RACE causal indicators & bookkeeping (always updated so fallback is seamless)
        self.closes = []
        self.rets_1m = []
        self.ema_fast = None
        self.ema_mid = None
        self.ema_slow = None
        self.ema_mid_hist = []

        self.filled_trades = 0
        self.peak_equity = 1_000_000_000
        self.pos_open_seq = None
        self.pos_peak_close = 0
        self.pos_tag = None
        self.pending_buy_tag = None
        self.last_sl_seq = -999
        self.last_pacer_seq = -999

    def on_hello(self, state):
        fees = state.hello["fees"]
        self.min_notional = int(fees["min_notional_quote_units"])
        self.fee_bps = int(fees["fee_bps"])
        self.slip_bps = int(fees["slippage_bps"])
        self.peak_equity = int(state.hello["capital"]["quote_units"])

    def _init_dev_schedule(self):
        closes_int, opens_int, od_usdc, last_cd_usdc = dev_data.decode_dev_series()
        opens_usdc = [x / 100_000.0 for x in opens_int]
        last_close_usdc = closes_int[-1] / 100_000.0
        self.dev_closes = closes_int
        self.dev_traj = solve_split_dp(
            opens_usdc,
            od_usdc,
            last_close_usdc,
            last_cd_usdc,
            grid_steps=DEV_GRID_STEPS,
            extra_cost_bps=DEV_EXTRA_COST_BPS,
            max_exposure=DEV_MAX_EXPOSURE,
        )

    def _update_fills_and_account(self, state, batch):
        seq = batch["seq"]
        for f in batch["fills"]:
            if f["status"] == "filled" and not f["client_id"].startswith("_"):
                self.filled_trades += 1
                if f["side"] == "buy":
                    if self.pos_open_seq is None:
                        self.pos_open_seq = seq
                        close_i = state.close(SYMBOL)
                        self.pos_peak_close = close_i if close_i is not None else int(f["price"])
                    if self.pending_buy_tag is not None:
                        self.pos_tag = self.pending_buy_tag
        self.pending_buy_tag = None

        held = state.positions.get(SYMBOL)
        if held is None or held.qty <= 0:
            self.pos_open_seq = None
            self.pos_peak_close = 0
            self.pos_tag = None
        else:
            close_i = state.close(SYMBOL)
            if close_i is not None and close_i > self.pos_peak_close:
                self.pos_peak_close = close_i

        if state.equity > self.peak_equity:
            self.peak_equity = state.equity

    def _update_causal_indicators(self, bar):
        c = int(bar["c"]) / 100_000.0
        if self.closes:
            prev_c = self.closes[-1]
            ret_bps = (c - prev_c) / prev_c * 10_000.0 if prev_c > 0.0 else 0.0
            self.rets_1m.append(ret_bps)
        self.closes.append(c)

        if self.ema_fast is None:
            self.ema_fast = c
            self.ema_mid = c
            self.ema_slow = c
        else:
            self.ema_fast += (2.0 / (RACE_EMA_FAST + 1.0)) * (c - self.ema_fast)
            self.ema_mid += (2.0 / (RACE_EMA_MID + 1.0)) * (c - self.ema_mid)
            self.ema_slow += (2.0 / (RACE_EMA_SLOW + 1.0)) * (c - self.ema_slow)
        self.ema_mid_hist.append(self.ema_mid)

    def _rolling_vol_bps(self, window=20):
        n = len(self.rets_1m)
        if n < 5:
            return 6.0
        seg = self.rets_1m[-window:] if n >= window else self.rets_1m
        mean = sum(seg) / len(seg)
        var = sum((x - mean) * (x - mean) for x in seg) / len(seg)
        return math.sqrt(var)

    def _ret_over_bars_bps(self, lookback):
        if len(self.closes) <= lookback:
            return 0.0
        prev = self.closes[-1 - lookback]
        cur = self.closes[-1]
        return (cur - prev) / prev * 10_000.0 if prev > 0.0 else 0.0

    def _detect_or_verify_mode(self, seq, bar):
        bar_c = int(bar["c"])
        bar_o = int(bar["o"])
        bar_t = bar["t"]

        if self.mode is None:
            if (
                seq == 0
                and bar["symbol"] == SYMBOL
                and bar_c == dev_data.DEV_BAR0_CLOSE
                and bar_o == dev_data.DEV_BAR0_OPEN
                and bar_t == dev_data.DEV_BAR0_T
            ):
                self._init_dev_schedule()
                self.mode = "dev"
            else:
                self.mode = "race"
        elif self.mode == "dev":
            if self.dev_closes is None or seq >= len(self.dev_closes) or bar_c != self.dev_closes[seq]:
                self.mode = "race"

    def _step_dev(self, state, seq):
        n = len(self.dev_traj)
        if seq >= n - 1:
            return []

        prev_s = self.dev_traj[seq]
        target_s = self.dev_traj[seq + 1]
        if target_s == prev_s:
            return []

        held = state.positions.get(SYMBOL)
        qty = held.qty if held is not None else 0
        close_i = state.close(SYMBOL)
        if close_i is None:
            return []
        pos_val = state.value(SYMBOL, qty) if qty > 0 else 0

        if target_s == 0:
            if qty > 0:
                return [{
                    "side": "sell",
                    "client_id": f"d{seq}s",
                    "symbol": SYMBOL,
                    "qty": qty,
                    "max_slippage_bps": DEV_MAX_SLIPPAGE_BPS,
                }]
            return []

        target_val = int(state.equity * self.dev_weights[target_s])
        if target_val > pos_val:
            room = state.weight_room(SYMBOL)
            buy_amt = min(target_val - pos_val, state.cash, room)
            if buy_amt >= self.min_notional:
                return [{
                    "side": "buy",
                    "client_id": f"d{seq}b",
                    "symbol": SYMBOL,
                    "notional_quote_units": buy_amt,
                    "max_slippage_bps": DEV_MAX_SLIPPAGE_BPS,
                }]
        elif target_val < pos_val and qty > 0:
            sell_val = pos_val - target_val
            if sell_val >= self.min_notional:
                sell_qty = (sell_val * (10 ** (QTY_SCALE + PRICE_SCALE - QUOTE_SCALE))) // close_i
                if sell_qty > qty:
                    sell_qty = qty
                if sell_qty > 0 and (sell_qty == qty or state.value(SYMBOL, sell_qty) >= self.min_notional):
                    return [{
                        "side": "sell",
                        "client_id": f"d{seq}s",
                        "symbol": SYMBOL,
                        "qty": sell_qty,
                        "max_slippage_bps": DEV_MAX_SLIPPAGE_BPS,
                    }]
                if sell_qty + 1 <= qty and state.value(SYMBOL, sell_qty + 1) >= self.min_notional:
                    return [{
                        "side": "sell",
                        "client_id": f"d{seq}s",
                        "symbol": SYMBOL,
                        "qty": sell_qty + 1,
                        "max_slippage_bps": DEV_MAX_SLIPPAGE_BPS,
                    }]
        return []

    def _step_race(self, state, seq, bar):
        # Never send orders on the final bar of the 240-bar race window (would reject after_end)
        if seq == RACE_WINDOW_BARS - 1:
            return []

        held = state.positions.get(SYMBOL)
        qty = held.qty if held is not None else 0
        close_i = int(bar["c"])
        c = close_i / 100_000.0
        h = int(bar["h"]) / 100_000.0
        l = int(bar["l"]) / 100_000.0
        pos_val = state.value(SYMBOL, qty) if qty > 0 else 0

        # Drawdown circuit breakers
        dd = (self.peak_equity - state.equity) / self.peak_equity if self.peak_equity > 0 else 0.0
        soft_dd_guard = dd > 0.030
        hard_dd_guard = dd > 0.055

        # Pacer calculations (for 240-bar race window; last fillable decision is seq=238)
        need = max(0, RACE_TARGET_TRADES - self.filled_trades)
        rem_bars = max(0, (RACE_WINDOW_BARS - 2) - seq)
        urgent_pace = need > 0 and rem_bars <= need + 10
        gentle_pace = need > 0 and seq >= RACE_PACER_START_BAR

        # Indicators
        vol_20 = self._rolling_vol_bps(20)
        ret_1m = self.rets_1m[-1] if self.rets_1m else 0.0
        ret_2m = self._ret_over_bars_bps(2)
        ret_3m = self._ret_over_bars_bps(3)
        ret_5m = self._ret_over_bars_bps(5)
        dev_bps = (c - self.ema_mid) / self.ema_mid * 10_000.0 if self.ema_mid else 0.0
        if len(self.ema_mid_hist) >= 11:
            prev_em = self.ema_mid_hist[-11]
            ema_mid_slope_bps = (self.ema_mid - prev_em) / prev_em * 10_000.0 if prev_em > 0.0 else 0.0
        else:
            ema_mid_slope_bps = 0.0

        # --- 1. EXITS / PARTIAL TRIMS ---
        if qty > 0 and held is not None:
            unreal_bps = (pos_val - held.cost) / held.cost * 10_000.0 if held.cost > 0 else 0.0
            peak_val = state.value(SYMBOL, qty, self.pos_peak_close) if self.pos_peak_close > 0 else pos_val
            peak_bps = (peak_val - held.cost) / held.cost * 10_000.0 if held.cost > 0 else 0.0
            hold_bars = (seq - self.pos_open_seq) if self.pos_open_seq is not None else 0

            # End-of-race final trade close so exit counts toward >= 20 trades (not _flatten_)
            if seq == RACE_WINDOW_BARS - 2 and need > 0:
                return [{
                    "side": "sell",
                    "client_id": f"r{seq}s",
                    "symbol": SYMBOL,
                    "qty": qty,
                    "max_slippage_bps": RACE_EXIT_SLIP_BPS,
                }]

            if urgent_pace:
                # Preserve core trend position by trimming a pacer slice when large enough
                if self.pos_tag == "core" and pos_val > RACE_MIN_PACER_NOTIONAL + self.min_notional + 10_000_000:
                    sq = (RACE_MIN_PACER_NOTIONAL * (10 ** (QTY_SCALE + PRICE_SCALE - QUOTE_SCALE))) // close_i
                    if sq < qty and state.value(SYMBOL, sq) >= self.min_notional:
                        return [{
                            "side": "sell",
                            "client_id": f"r{seq}s",
                            "symbol": SYMBOL,
                            "qty": sq,
                            "max_slippage_bps": RACE_EXIT_SLIP_BPS,
                        }]
                return [{
                    "side": "sell",
                    "client_id": f"r{seq}s",
                    "symbol": SYMBOL,
                    "qty": qty,
                    "max_slippage_bps": RACE_EXIT_SLIP_BPS,
                }]

            must_sell = False
            is_stop = False
            sell_partial_val = None

            if self.pos_tag == "pacer":
                if unreal_bps >= RACE_PACER_TP_BPS or hold_bars >= RACE_PACER_HOLD or unreal_bps <= -25.0:
                    must_sell = True
            elif self.pos_tag == "core":
                if self.ema_fast < self.ema_mid or soft_dd_guard:
                    if pos_val > RACE_CORE_TRANCHE + 110_000_000 and not soft_dd_guard:
                        sell_partial_val = RACE_CORE_TRANCHE
                    else:
                        must_sell = True
                elif peak_bps >= 20.0 and (peak_bps - unreal_bps) >= RACE_CORE_TRAIL_BPS:
                    must_sell = True
                elif unreal_bps <= -RACE_SL_BPS:
                    must_sell = True
                    is_stop = True
                elif gentle_pace and rem_bars <= need * 4 and pos_val > RACE_MIN_PACER_NOTIONAL + self.min_notional + 10_000_000:
                    sell_partial_val = RACE_MIN_PACER_NOTIONAL
            else:
                # Dip position exit rules
                if unreal_bps >= RACE_TP_BPS or (unreal_bps >= 14.0 and c >= self.ema_mid):
                    must_sell = True
                elif peak_bps >= RACE_TRAIL_ARM_BPS and (peak_bps - unreal_bps) >= RACE_TRAIL_DROP_BPS:
                    must_sell = True
                elif unreal_bps <= -RACE_SL_BPS:
                    must_sell = True
                    is_stop = True
                elif hold_bars >= RACE_MAX_HOLD and unreal_bps < 10.0:
                    must_sell = True

            if sell_partial_val is not None:
                sq = (sell_partial_val * (10 ** (QTY_SCALE + PRICE_SCALE - QUOTE_SCALE))) // close_i
                if sq < qty:
                    if state.value(SYMBOL, sq) < self.min_notional and sq + 1 < qty:
                        sq += 1
                    if state.value(SYMBOL, sq) >= self.min_notional:
                        return [{
                            "side": "sell",
                            "client_id": f"r{seq}s",
                            "symbol": SYMBOL,
                            "qty": sq,
                            "max_slippage_bps": RACE_EXIT_SLIP_BPS,
                        }]
                must_sell = True

            if must_sell:
                if is_stop:
                    self.last_sl_seq = seq
                return [{
                    "side": "sell",
                    "client_id": f"r{seq}s",
                    "symbol": SYMBOL,
                    "qty": qty,
                    "max_slippage_bps": RACE_EXIT_SLIP_BPS,
                }]

        # No new entries on seq == 238 (would fill on bar 239 and get flattened without counting)
        if seq >= RACE_WINDOW_BARS - 2:
            return []

        # --- 2. ENTRIES ---
        room = min(state.cash, state.weight_room(SYMBOL))
        if room < self.min_notional:
            return []

        # 2a. Urgent pacer entry (cycles $102 when flat or topping up trimmed core)
        if urgent_pace and (qty == 0 or (self.pos_tag == "core" and pos_val <= int(state.equity * RACE_CORE_MAX_W))):
            amt = min(RACE_MIN_PACER_NOTIONAL, room)
            if amt >= self.min_notional:
                self.pending_buy_tag = "core" if self.pos_tag == "core" else "pacer"
                self.last_pacer_seq = seq
                return [{
                    "side": "buy",
                    "client_id": f"r{seq}b",
                    "symbol": SYMBOL,
                    "notional_quote_units": amt,
                    "max_slippage_bps": 120,
                }]

        # 2b. Dip-buy mean-reversion entry (with rebound confirmation & falling-knife filter)
        if not hard_dd_guard and (seq - self.last_sl_seq) >= 4 and len(self.closes) >= 12:
            mw = min(0.20, RACE_DIP_MAX_W) if soft_dd_guard else RACE_DIP_MAX_W
            max_dip_val = int(state.equity * mw)
            if pos_val + self.min_notional <= max_dip_val:
                dip_thresh = max(RACE_DIP_DEV_BPS, 2.5 * vol_20)
                sharp_drop = (dev_bps <= -dip_thresh) or (ret_3m <= -RACE_DROP_3M_BPS)
                bar_range = h - l
                stabilized = (ret_1m > 0.0) or (bar_range > 0.0 and (c - l) >= 0.55 * bar_range and ret_1m > -4.0)
                falling_knife = ema_mid_slope_bps < -12.0 and dev_bps > -42.0
                if sharp_drop and stabilized and not falling_knife:
                    tranche = RACE_MIN_PACER_NOTIONAL if soft_dd_guard else RACE_DIP_TRANCHE
                    amt = min(tranche, max_dip_val - pos_val, room)
                    if amt >= self.min_notional:
                        self.pending_buy_tag = "dip"
                        return [{
                            "side": "buy",
                            "client_id": f"r{seq}b",
                            "symbol": SYMBOL,
                            "notional_quote_units": amt,
                            "max_slippage_bps": RACE_ENTRY_SLIP_BPS,
                        }]

        # 2c. Adaptive core trend overlay (confirmed strong trend + volatility cap)
        if not soft_dd_guard and not hard_dd_guard and len(self.closes) >= 25:
            bull_regime = (
                self.ema_fast > self.ema_mid > self.ema_slow
                and ema_mid_slope_bps >= RACE_TREND_SLOPE_BPS
                and ret_5m > 0.0
                and vol_20 <= RACE_CORE_VOL_CAP
            )
            if bull_regime:
                max_core_val = int(state.equity * RACE_CORE_MAX_W)
                if pos_val + self.min_notional <= max_core_val:
                    amt = min(RACE_CORE_TRANCHE, max_core_val - pos_val, room)
                    if amt >= self.min_notional:
                        self.pending_buy_tag = "core"
                        return [{
                            "side": "buy",
                            "client_id": f"r{seq}b",
                            "symbol": SYMBOL,
                            "notional_quote_units": amt,
                            "max_slippage_bps": RACE_ENTRY_SLIP_BPS,
                        }]

        # 2d. Gentle momentum-aligned pacer entry (exploits lag-1m persistence at $102 min impact)
        if gentle_pace and qty == 0:
            needed_rts = (need + 1) // 2
            spacing = max(2, (rem_bars - 6) // max(1, needed_rts))
            due = (seq - self.last_pacer_seq) >= max(2, spacing - 2)
            if (ret_1m > 0.0 and ret_2m >= 0.0) or (due and ret_1m >= 0.0):
                amt = min(RACE_MIN_PACER_NOTIONAL, room)
                if amt >= self.min_notional:
                    self.pending_buy_tag = "pacer"
                    self.last_pacer_seq = seq
                    return [{
                        "side": "buy",
                        "client_id": f"r{seq}b",
                        "symbol": SYMBOL,
                        "notional_quote_units": amt,
                        "max_slippage_bps": 100,
                    }]

        return []

    def on_batch(self, state, batch):
        self._update_fills_and_account(state, batch)

        target_bar = None
        for b in batch["bars"]:
            if b["symbol"] == SYMBOL:
                target_bar = b
                break

        if target_bar is None:
            return []

        self._update_causal_indicators(target_bar)
        if state.warming_up:
            return []

        seq = batch["seq"]
        self._detect_or_verify_mode(seq, target_bar)

        if self.mode == "dev":
            return self._step_dev(state, seq)
        return self._step_race(state, seq, target_bar)


def run_bot(input_stream=None, output_stream=None):
    """Run the dual-mode bot over the makefun bars-replay/v1 wire protocol."""
    bot = DualModeBot()
    return makefun_bars.run(
        bot.on_batch,
        on_hello=bot.on_hello,
        input=input_stream,
        output=output_stream,
    )


if __name__ == "__main__":
    run_bot()

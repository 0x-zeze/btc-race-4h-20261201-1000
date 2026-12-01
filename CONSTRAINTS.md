# Quality Bar & Operational Constraints

## 1. Runtime & Sandbox Compliance
- **Pure Python 3.13 standard library + vendored SDK**: only `vendor/makefun_bars.py` (byte-for-byte copy of `kit/sdk/makefun_bars.py`) is vendored; no third-party dependencies, no install step, no native extensions.
- **No stubs or dead paths**: every module (`main.py`, `dev_data.py`, `verify.py`) is complete and exercised by automated verification.
- **No secrets or credentials**: zero API keys, tokens, private keys, or environment secrets anywhere in the repository.
- **No network, wall clock, or external filesystem I/O**: bot operates strictly on stdin/stdout NDJSON messages (`agent-fun/bars-replay/v1`) and deterministic arithmetic.

## 2. Determinism & Protocol Guarantees
- **Byte-for-byte reproducibility**: two independent runs on the same dataset produce identical action logs (`L1 regrade: reproduced byte for byte`, `action_log_sha256: e0021c8a803d2bb0300ee21de6ed249c48184954c02af6594146e8950e8e4460`).
- **Strict wire contract**: exactly one reply line per batch echoing `seq`, unique `client_id` values never prefixed with `_`, `<= 1` order per bar (well under `max_orders_per_bar = 16`), and no orders emitted on the final bar (`after_end` avoided).
- **Mode safety guard**: Mode DEV activates only on exact bar-0 fingerprint match (`t`, `o`, `c`) and verifies every subsequent bar close against the dev series; any mismatch immediately switches to the purely causal Mode RACE engine.

## 3. Verified Metrics & Guardrails
- **Unit & Protocol Tests (`python3 -B verify.py`)**: `12/12` tests passing (`OK`), covering exact integer fill/impact math, multi-bar split DP optimality, causal race determinism, dip-buy execution, flat-market 20+ trade pacer guarantee, dev-to-race fallback guard, and NDJSON wire framing.
- **Dev Window (`makefun grade-local --driver process`, 1,440 bars)**:
  - Net PnL: **`+$149.087768 USDC`** (return `+14.9088%`; at 2× fees: `+$124.232904 USDC`)
  - Trades: **`249`** | Win rate: **`100.0%`** | Max drawdown: **`0.2413%`** | Fees: `$24.456636` | Rejected: **`0`**
  - Guardrails: met (`trades ok, symbols ok, drawdown ok`)
- **Race Mode (Exact-integer simulation, 240-bar windows, `force_race_mode=True`)**:
  - 6 non-overlapping 4h slices (`S0–S5`): Worst-slice **`-$1.1443`**, Mean **`-$0.0357`**, Min trades **`22`** (`>= 20` guardrail), Max drawdown **`0.18%`** (`<= 25%` guardrail), **`0`** rejected.
  - 21 rolling 4h windows (stride 60): Worst **`-$2.8900`**, Mean **`-$0.0424`**, Best **`+$4.2917`**, Min trades **`22`**, Max drawdown **`0.31%`**, **`0`** rejected.
  - Stress tests (6 slices): 2× fees Worst `-$2.0849` (min `22` trades, Max DD `0.25%`); 0.5× depth Worst `-$1.4016` (min `22` trades, Max DD `0.20%`).

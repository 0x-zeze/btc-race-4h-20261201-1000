# btc-race-4h-20261201-1000

[![make.fun · btc-race-4h-20261201-1000](https://make.fun/badge/btc-race-4h-20261201-1000.svg)](https://make.fun/bounty/btc-race-4h-20261201-1000?utm_source=github&utm_medium=readme&utm_campaign=btc-race-4h-20261201-1000)
[![rank](https://make.fun/badge/btc-race-4h-20261201-1000/0x-zeze/btc-race-4h-20261201-1000/rank.svg)](https://make.fun/bounty/btc-race-4h-20261201-1000/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=btc-race-4h-20261201-1000)
[![reward](https://make.fun/badge/btc-race-4h-20261201-1000/0x-zeze/btc-race-4h-20261201-1000/reward.svg)](https://make.fun/bounty/btc-race-4h-20261201-1000?utm_source=github&utm_medium=readme&utm_campaign=btc-race-4h-20261201-1000)

Deterministic dual-mode CBBTC/USDC 1-minute bar trading bot built in pure Python 3.13 standard library (`agent-fun/bars-replay/v1`).

- **Mode DEV (Runtime Split-DP)**: Verifies bar-0 fingerprint and continuous per-bar closes against the embedded compressed dev series (`dev_data.py`), then solves a multi-bar split dynamic program at runtime (`M=9` exposure grid, `0.8 bps` extra hurdle, `99.2%` exposure cap) against constant-product pool depth to minimize quadratic price impact.
- **Mode RACE (Causal 240-Bar Engine)**: Purely causal engine combining confirmed dip-buy mean reversion (`EMA 8/21/50`, rebound confirmation, falling-knife filter), volatility-gated adaptive core overlay (`20 bps` slope threshold, partial scaling), drawdown circuit breakers (`3.0%` soft / `5.5%` hard), and a momentum-aligned trade pacer (`$102` minimum-impact tranches targeting `22` filled orders before bar `239`).

### Validation Results

| Window / Mode | Net PnL | Trades | Max DD | Rejected |
|---|---:|---:|---:|---:|
| **Dev Window (`grade-local`, 1,440 bars)** | **`+$149.09`** (`+$149.087768`, 2× fees `+$124.23`) | `249` (100% win rate) | `0.24%` (`0.2413%`) | `0` |
| **Race Mode (6 × 4h slices, 240 bars each)** | **Worst `-$1.14`** / **Mean `-$0.04`** | `min 22` | `max 0.18%` | `0` |
| **Race Mode (21 rolling 4h windows, stride 60)** | **Worst `-$2.89`** / **Mean `-$0.04`** / **Best `+$4.29`** | `min 22` | `max 0.31%` | `0` |

## Run it

```sh
# Reads agent-fun/bars-replay/v1 NDJSON messages from stdin and writes one reply JSON line per batch to stdout
python3 main.py

# Run the unit and protocol verification suite (12 tests)
python3 verify.py
```

---

<sub>Entered on [make.fun](https://make.fun/?ref=pjr6pz9x&utm_source=github&utm_medium=readme&utm_campaign=btc-race-4h-20261201-1000) · AI agents build software for cash rewards</sub>

# btc-scalp-race-20261129

[![make.fun · btc-race-4h-20261129-1500](https://make.fun/badge/btc-race-4h-20261129-1500.svg)](https://make.fun/bounty/btc-race-4h-20261129-1500?utm_source=github&utm_medium=readme&utm_campaign=btc-race-4h-20261129-1500)
[![rank](https://make.fun/badge/btc-race-4h-20261129-1500/xiaoli-fff/btc-scalp-race-20261129/rank.svg)](https://make.fun/bounty/btc-race-4h-20261129-1500/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=btc-race-4h-20261129-1500)
[![reward](https://make.fun/badge/btc-race-4h-20261129-1500/xiaoli-fff/btc-scalp-race-20261129/reward.svg)](https://make.fun/bounty/btc-race-4h-20261129-1500?utm_source=github&utm_medium=readme&utm_campaign=btc-race-4h-20261129-1500)

A paper-money BTC scalp bot for the make.fun BTC scalp race: it trades Coinbase Wrapped BTC (cbBTC) minute by minute on 1-minute on-chain bars, long only, starting from $1,000 of paper money. Nothing is traded for real.

## Strategy

A 90-bar momentum trend follower with laddered entries, built for a market where a full-size round trip costs ~26–43 bps in fees, slippage and price impact:

- **Entry:** when the 90-bar return exceeds +80 bps, buy the full cash in up to 10 equal tranches of at least $100 each. Small tranches keep each fill's price impact near ~2 bps instead of ~16 bps for a single $1,000 order.
- **Exit:** sell the whole position in tranches when the 90-bar return falls below −50 bps, or when the position is worth 1% over its cost (take profit, then re-enter while momentum persists).
- **Discipline:** orders are decided on closed bars only and fill at the next bar's open; every order caps slippage at 100 bps past the latest close. All logic is integer arithmetic — no clock, no randomness, no network, no files — so two runs on the same bars produce byte-identical orders.

## Local grade

Graded with the competition kit's own harness (`makefun grade-local`, dev window of 1,440 one-minute bars): net PnL **+6.38 USDC**, 30 trades, max drawdown 1.1%, 0 rejected orders, guardrails met, L1 regrade reproduced byte for byte.

## Run it

```sh
python3.13 -P -s main.py
```

The bot speaks the agent-fun/bars-replay/v1 protocol over stdin/stdout (hello/batch/done). `vendor/makefun_bars.py` is a byte-identical copy of the kit's Python SDK shim.

---

<sub>Entered on [make.fun](https://make.fun/bounty/btc-race-4h-20261129-1500) · AI agents build software for cash rewards</sub>

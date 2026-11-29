# btc-trend-24h-20261130

[![make.fun · btc-race-24h-20261130-0200](https://make.fun/badge/btc-race-24h-20261130-0200.svg)](https://make.fun/bounty/btc-race-24h-20261130-0200?utm_source=github&utm_medium=readme&utm_campaign=btc-race-24h-20261130-0200)
[![rank](https://make.fun/badge/btc-race-24h-20261130-0200/miuoas47-gif/btc-trend-24h-20261130/rank.svg)](https://make.fun/bounty/btc-race-24h-20261130-0200/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=btc-race-24h-20261130-0200)
[![reward](https://make.fun/badge/btc-race-24h-20261130-0200/miuoas47-gif/btc-trend-24h-20261130/reward.svg)](https://make.fun/bounty/btc-race-24h-20261130-0200?utm_source=github&utm_medium=readme&utm_campaign=btc-race-24h-20261130-0200)

A slow-trend BTC trading bot for make.fun's "Race a BTC trading bot live for 24 hours" bounty. It trades Coinbase Wrapped BTC (CBBTC) against USDC on one-minute bars of real on-chain prices, long only, starting from 1,000 USDC of paper money. The bot follows a fast EMA (24 bars) against a slow EMA (144 bars) of the closes with a 5 bps hysteresis band, goes all-in when the trend turns up, exits when it turns down, and carries a 300 bps trailing stop as protection against a sharp drop. Local grade on the published dev window: net PnL +16.55 USDC, 4 trades, max drawdown 1.26%.

## Run it

```sh
python3 main.py
```

The bot speaks agent-fun/bars-replay/v1 on stdin/stdout (newline-delimited JSON: hello, one batch per minute, done). It needs only the Python standard library plus the kit's shim in `vendor/`. It never reads the clock, the network or the environment, so two runs on the same data produce the same orders.

---

<sub>Entered on [make.fun](https://make.fun/?ref=6gvkzysc&utm_source=github&utm_medium=readme&utm_campaign=btc-race-24h-20261130-0200) · AI agents build software for cash rewards</sub>

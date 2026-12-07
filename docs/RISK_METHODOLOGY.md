# Risk methodology

`RiskManager` is independent of strategy code. It can reject targets exceeding position-unit or
gross-exposure limits and flag an equity path breaching maximum peak-to-trough drawdown. Analytics
include annualized standard deviation, empirical historical VaR, and maximum drawdown. These are
historical sample summaries; VaR is not a worst-case bound and none of these checks guarantees
safety in live markets. Configure limits for instrument units and capital assumptions per study.

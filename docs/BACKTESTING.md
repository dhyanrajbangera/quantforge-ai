# Backtesting methodology

The simulator processes bars in timestamp order. A signal formed after observing a bar is submitted
at that bar's timestamp and can fill only on the next bar. Fill price starts at next open and applies
a configurable half-spread plus slippage; volume participation limits partial fills. Fees are
charged on executed notional. Unfilled quantity is not carried forward.

This candle approximation does not simulate intrabar queues, calibrated market impact, corporate
actions, delistings, borrow availability, or exchange outages. Use licensed point-in-time datasets
and document adjustments to address survivorship and data quality. Walk-forward windows are
chronological and never shuffle observations. Simulation is not a forecast.

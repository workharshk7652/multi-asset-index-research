# Evaluation protocol | 24 December 2026

This is a retrospective study. The full history and aggregate results were already inspected in Modules 1-6. This protocol fixes the comparisons before computing split results. The last period cannot serve as a blind test.

Use the default research.toml at ca70f67. Carry the ledger across development (2007-2016), validation (2017-2020) and test (2021-2025). Do not select settings from these results. Slice daily returns by ending date and reset drawdown peaks at split boundaries. For walk-forward results, show each calendar year's realized return after rolling monthly decisions. Keep earlier observations for warm-up.

## Questions and measures

- Does capped targeting reduce mean absolute distance of trailing 63-session volatility from 10% versus equal weight?
- Does parity reduce dispersion of realized ETF volatility shares versus equal weights? Compare the range of shares of total ETF contributions within each period.
- Do mixed puts and collars lower one-day 95% expected shortfall relative to the matched mixed baseline? Compare growth and signed premium outlay per opening NAV. No universal investor utility threshold is assumed.
- Does changing the covariance estimator change parity allocations? Measure mean half-L1 distance from baseline weights on matched trade dates.

Use paired circular blocks of 21 sessions, 2,000 resamples, seed 42, for test-period differences in expected shortfall and annualized arithmetic mean returns. Use 95% percentile intervals and Bartlett HAC standard errors with 20 lags for mean differences. These are exploratory marginal intervals conditional on realized strategy paths.

## Secondary diagnostics

One change at a time over the full history. Compare 63-session estimation, zero shrinkage, quarterly parity, an 8% target, 90/110 collar strikes, quarterly collar rolls with matching ETF resets, doubled trading fees and 70% of VIX. Compare each collar against a matched unhedged basket. Use prior-observation VIX at least 30% for high volatility. Otherwise classify positive and negative SPY calendar months as bull and bear, respectively. These retrospective labels describe returns and never select trades.

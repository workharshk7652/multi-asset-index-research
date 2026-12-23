# What did downside protection cost?

**US multi-asset portfolios | January 2007 through December 2025 | USD**

The monthly collar reduced average losses in the worst 5% of sessions in each of three periods. In 2021-2025 that loss fell from **1.57% to 1.06%**. The evidence for higher returns was inconclusive. Buying puts alone reduced tail losses less and lowered compound growth in all three periods.

These findings describe hypothetical option contracts. A single volatility proxy determines both premiums in the collar. The cash flows could differ substantially at actual bid and ask prices.

## Data and comparison

The study uses 4,780 daily returns for SPY, IEF and GLD from Yahoo Finance, with 2006 observations for estimation. FRED DGS3MO supplies a short rate and VIXCLS supplies a volatility proxy. The runner compares 15 portfolios. The primary comparison isolates the hedge by using the same starting basket of 60% SPY, 30% IEF, 8% GLD and 2% cash for each strategy.

The ledger starts with $100,000. It marks fractional ETF units at closing prices, credits distributions once and accrues cash at the prior rate. Adjusted returns enter estimates only. No splits were reported. Monthly targets use 126 sessions through the day before execution, with 20% covariance shrinkage toward the diagonal. Allocation rules include long-only minimum variance, a Markowitz return floor, equal forecast risk contributions and unlevered volatility targeting.

At each scheduled month-end close the put protects SPY below 95% of that close until the next roll. The collar also sells a 105% call, giving up gains above its strike. Both cover the SPY sleeve. Funding comes from cash and, if needed, smaller ETF positions. ETF trades cost 10 basis points after setup and new options cost 1% of gross premiums in fees. Daily marks use Black-Scholes-Merton with a 2% dividend yield and earlier available rate and VIX observations. Contracts are European and cash-settled. The separate pricing study checks the analytical model against QuantLib and examines CRR trees, Monte Carlo and discrete hedging.

## Chronological results

The [protocol](protocol.md) was fixed before computing the split tables. Earlier project work had already examined full-history results. The final years are a retrospective test with no claim of blind validation. Monthly estimation rolls forward without resetting positions at period boundaries. Drawdown peaks restart at the preceding close for each period.

| Period | Sessions | Strategy | CAGR | Maximum drawdown | Daily 95% ES |
|---|---:|---|---:|---:|---:|
| 2007-2016 | 2,518 | Baseline | 6.68% | -32.72% | 1.76% |
| | | Put | 3.89% | -28.16% | 1.20% |
| | | Collar | 7.75% | -14.10% | 0.93% |
| 2017-2020 | 1,007 | Baseline | 12.54% | -19.68% | 1.80% |
| | | Put | 11.25% | -9.68% | 1.25% |
| | | Collar | 12.59% | -7.74% | 0.95% |
| 2021-2025 | 1,255 | Baseline | 9.53% | -20.36% | 1.57% |
| | | Put | 7.25% | -18.99% | 1.27% |
| | | Collar | 9.81% | -15.45% | 1.06% |

Expected shortfall (ES) averages each portfolio's own worst 5% of daily returns as a positive loss, weighting the boundary observation fractionally. In the final period, puts required an average monthly premium outlay of 0.325% of opening wealth. The collar received a net 0.061% before fees. That credit does not include later settlements or the economic cost of surrendering upside.

![Calendar return differences and paired tail-loss intervals](figures/robustness.png)

The collar beat the baseline in 8 of 19 calendar years, the put in 3. In 2022 the baseline lost 15.21%, the put lost 14.38% and the collar lost 11.20%. A strike that resets each month cannot impose a floor on yearly wealth.

## How uncertain are the differences?

Each entry below subtracts the mixed baseline. Units are percentage points. Negative ES gaps mean smaller losses. The mean is 252 times the average daily return. CAGR measures compounded growth, so the two measures can rank strategies differently.

| 2021-2025 difference | Estimate | 95% block interval | HAC standard error |
|---|---:|---:|---:|
| Put annualized mean | -2.30 | [-4.29, -0.15] | 1.07 |
| Collar annualized mean | -0.08 | [-2.80, 2.64] | 1.43 |
| Put daily ES | -0.30 | [-0.46, -0.16] | |
| Collar daily ES | -0.51 | [-0.73, -0.33] | |

The paired bootstrap draws 2,000 samples of 1,255 sessions using circular 21-session blocks and seed 42. Matching dates across portfolios preserves common shocks. Percentile intervals capture sampling variation conditional on the realized strategies. The mean-return check uses a Bartlett heteroskedasticity and autocorrelation consistent estimator with 20 lags. Neither approach captures pricing-model error or refits the strategies. Intervals are marginal, without multiple-testing adjustment.

## Which choices mattered?

- **Risk parity.** The spread between largest and smallest realized ETF risk shares was 3.5, 34.2 and 2.5 percentage points across the periods. Equal weighting produced 53.3, 58.5 and 29.0 points. Shares normalize each ETF return contribution's covariance with portfolio returns by the sum across ETFs. The validation period shows that equal forecast risk can still produce unequal realized risk.
- **Estimation.** Removing shrinkage changed parity weights by 1.13% on average, measured as half the absolute weight differences summed across assets. Shortening the window to 63 sessions moved 3.85%. Quarterly parity reduced full-period CAGR from 6.92% to 6.76%.
- **Risk targeting.** The mean absolute gap between trailing 63-session volatility and 10% fell from 2.97 to 2.84 points in development, rose from 4.52 to 4.76 in validation and barely changed in testing (2.35 to 2.34). The exposure cap rules out borrowing in quiet markets. An 8% target reduced full-period realized volatility from 8.28% to 7.67%.
- **Roll frequency.** Quarterly contracts and quarterly ETF resets reduced collar ES to 0.69% versus 1.70% for the matched baseline. Collar CAGR fell to 7.59% versus 8.76%. Longer coverage and slower rebalancing change together.
- **Strike and price assumptions.** Widening strikes to 90/110 raised full-period collar ES from 0.97% to 1.35%. Doubling fees reduced collar CAGR from 9.29% to 9.16%. Scaling both legs to 70% of VIX gave 9.10% CAGR and 1.08% ES. This symmetric stress leaves the relative pricing of puts and calls largely untested.

## Regimes and limits

The following means are daily basis points. High VIX takes precedence when the prior available observation is at least 30%. Other sessions inherit the sign of their full SPY calendar month. This retrospective grouping cannot be used as a trading signal.

| Group | Sessions | Baseline | Put | Collar |
|---|---:|---:|---:|---:|
| Positive month | 2,972 | 9.45 | 8.07 | 8.87 |
| Negative month | 1,361 | -10.71 | -9.55 | -7.65 |
| High VIX | 447 | 7.76 | 2.76 | 3.02 |

The collar cushioned negative months but captured less of the gains during high-volatility sessions. High volatility includes rebounds. A lower average loss and a lower average gain can coexist.

The strongest finding is lower modeled tail loss. The choice between strategies also depends on the value placed on upside participation. A flat VIX proxy ignores skew and maturity, especially for quarterly contracts. Actual SPY options can exercise early. The histories are revised, the trading calendar comes from observed closes, and closing fills, financing and fees are simplified. Verification against observed option quotes would be necessary before drawing conclusions about executable returns.

See the [reproduction commands](../README.md#reproduce-the-final-study) and [fixed configuration](../configs/research.toml).

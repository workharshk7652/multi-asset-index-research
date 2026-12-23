# Multi-Asset Derivatives & Index Research Engine

How do diversification, allocation rules and option hedges change downside risk and long-run growth? This project starts with US equity (SPY), Treasury (IEF) and gold (GLD) ETFs in USD. Option experiments use theoretical European prices.

**[Read the final research report](reports/research.md)** | [Evaluation protocol](reports/protocol.md)

Across 15 portfolios and 4,780 sessions, the monthly mixed collar reduced modeled tail losses in all three chronological periods. In 2021-2025, its annualized mean-return difference had a 95% block interval of -2.80 to +2.64 percentage points. The data leave the return advantage uncertain.

## Local setup (PowerShell)

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -e ".[test]"
.\.venv\Scripts\python.exe -m pytest
```

## Historical asset study

Run `.\.venv\Scripts\python.exe experiments/assets.py` from the root. The first run needs internet access. Yahoo Finance via yfinance and FRED CSV snapshots are cached under data/raw. Move the cached files aside to refresh them. Provider revisions can change results.

Yahoo requests use inclusive start and exclusive end dates with auto_adjust=False. The loader keeps Close, Adj Close and actions separate. Only adjusted closes feed the study, so distributions are never added twice. No splits were reported for these ETFs in this sample. Verify share units before using Close for option strikes. Missing prices or unmatched ETF dates stop the experiment. A date absent from all three series would require an independent calendar check.

FRED DGS3MO and VIXCLS are converted from percent to decimal. Each session uses the latest nonmissing observation strictly before its date, at most seven calendar days old. These are revised histories without vintage or release-time verification. Neither series enters ETF performance.

The 2006 warm-up supplies the starting close and trailing windows. From January 3, 2007 through December 31, 2025 the aligned sample contains 4,780 daily simple returns. Growth compounds geometrically over 252 sessions per year. Volatility uses sample standard deviation times the square root of 252. Covariance is annualized by 252.

| ETF | Annualized growth | Annualized volatility | Final value of $100 |
| --- | ---: | ---: | ---: |
| SPY | 10.68% | 19.76% | $684.86 |
| IEF | 3.38% | 6.98% | $188.00 |
| GLD | 10.16% | 17.51% | $626.97 |

SPY and IEF daily returns had a correlation of -0.307 across the sample. This full-period estimate can conceal changes over time. Results exclude investor taxes and trading costs.

![Reinvested ETF wealth](reports/figures/wealth.png)
![Annualized trailing volatility](reports/figures/volatility.png)
![Daily correlations](reports/figures/correlation.png)

## Portfolio comparison

Run `.\.venv\Scripts\python.exe experiments/portfolios.py` from the root. Each portfolio starts fully invested with $100,000 at the December 29, 2006 close. SPY is held throughout. The other portfolios target equal weights or 60% SPY, 30% IEF and 10% GLD. Weights drift until the first trading close of each new month beginning February 2007. That day's return accrues before the scheduled trade. Fractional holdings and execution at closing prices are assumed.

Each rebalance deducts 10 basis points on every dollar bought or sold. Target positions use the remaining wealth after fees. Initial setup and final liquidation are excluded. Drawdowns include the starting capital as a possible peak.

| Allocation | Total return | Annualized growth | Annualized volatility | Maximum drawdown |
| --- | ---: | ---: | ---: | ---: |
| SPY | 584.86% | 10.68% | 19.76% | -55.19% |
| Equal weight | 387.64% | 8.71% | 9.01% | -21.15% |
| 60/30/10 | 410.07% | 8.97% | 11.43% | -32.07% |

Across 2007-2025, equal weighting had the smallest peak-to-trough loss and the lowest compound growth. These are descriptive full-sample comparisons. No allocation was optimized.

![Portfolio values](reports/figures/portfolio_nav.png)
![Portfolio drawdowns](reports/figures/portfolio_drawdown.png)

## Option pricing and replication

Install the independent validation dependency and run the experiment from the root.

```powershell
.\.venv\Scripts\python.exe -m pip install -e ".[test,validation]"
.\.venv\Scripts\python.exe experiments/pricing.py
```

The pricing package implements European Black-Scholes-Merton, European and American CRR trees, and European Monte Carlo under risk-neutral geometric Brownian motion. Rates and dividend yields compound continuously. Vega and rho measure a unit decimal change (divide by 100 for one percentage point). Theta measures one year of elapsed time. Tests compare analytical Greeks with centered differences.

Across 720 European calls and puts the largest absolute difference from QuantLib 1.44.1's discounted Black formula was $5.51e-14. The grid varies strike, time, rates, volatility and dividend yield at a $100 spot. Bracketed Newton and bisection recovered theoretical volatilities within 3.73e-10 in decimal units. These checks measure numerical agreement on model prices, without market quotes.

The figure uses a one-year $100 strike at $100 spot, 20% volatility, 5% interest and zero dividends. Convergence and hedge comparisons use the call.

- CRR absolute pricing error declined from $0.1972 at 10 steps to $0.0020 at 1,000 steps.
- Across 100 seeds at 50,000 terminal paths each, antithetic pairs reduced sample variance by 58.5% and the discounted stock control by 80.3% versus plain sampling. The control coefficient is fixed at half the payoff sign. Approximate 95% normal intervals use the standard error of independent draws or pair averages. Results depend on the contract and compare path counts, not runtime.
- A replicating portfolio starts with the model premium, finances stock trades through cash earning or borrowing at 5%, and liquidates at expiry. Across 5,000 shared simulated paths with 252 steps, terminal replication error standard deviation fell from $1.914 for 21-session hedges to $0.440 for daily hedges. The comparison assumes zero fees and matching model dynamics. Optional fees apply to gross trades including entry and liquidation.

![Option pricing, convergence and hedge errors](reports/figures/pricing.png)

## Rolling allocation study

Run `.\.venv\Scripts\python.exe experiments/allocations.py` after installing the package with SciPy. The study uses the same 4,780 returns, opening capital and ETF trading fees as the portfolio comparison. Each of 228 allocations uses 126 daily observations ending one session before execution. The initial allocation is set at the December 29, 2006 close. Subsequent orders execute at the first close of each new month starting February 2007.

Annual covariance C is 252 times sample covariance with off-diagonal entries multiplied by 0.8. The median matrix condition number fell from 14.23 to 11.44 with shrinkage. The median Frobenius norm of monthly changes fell from 0.00545 to 0.00520. Neither measure establishes better forecasts.

- Portfolio variance is the variance of the weighted sum of returns, w' C w. Minimum variance minimizes this quadratic over nonnegative weights summing to one. Markowitz adds a return floor halfway from the minimum-variance portfolio's estimated mean to the largest asset mean. Annual means use 252 times the daily arithmetic mean.
- Marginal risk is Cw divided by portfolio volatility. Multiplying each component by its weight gives contributions that sum to volatility. Risk parity equalizes these forecast contributions.
- Target scales equal weights by the smaller of one and 10% divided by estimated annual volatility. Cash earns simple ACT/365 interest using the latest DGS3MO observation strictly before the prior close date. Cash transfers incur no fees. The model treats cash as riskless for forecasts.

| Strategy | Annualized growth | Annualized volatility | Max drawdown |
| --- | ---: | ---: | ---: |
| Equal weight | 8.71% | 9.01% | -21.15% |
| Minimum variance | 5.18% | 5.71% | -19.83% |
| Markowitz | 7.37% | 8.82% | -23.00% |
| Risk parity | 6.94% | 6.51% | -17.81% |
| 10% target | 7.86% | 8.28% | -19.68% |

Markowitz target weights changed most, averaging 15.00% monthly versus 2.23% for parity (half the sum of absolute target changes, excluding drift). The average absolute gap between trailing 63-session volatility and 10% barely moved, from 3.14 percentage points for equal weights to 3.12 for targeting. The exposure cap prevents increasing risk in quiet periods. These full-sample results are exploratory.

![Monthly target weights](reports/figures/weights.png)
![Estimated frontier, risk contributions and realized volatility](reports/figures/allocation_risk.png)

## Model-priced monthly SPY options

Run `.\.venv\Scripts\python.exe experiments/overlays.py` to reproduce the figures, daily ledgers and summary CSVs under data/processed/overlays. This simulation uses hypothetical European cash-settled contracts. It has no historical option quotes, volatility surface, early assignment or actual bid-ask spreads.

Starting with $100,000 on December 29, 2006, hold either 98% SPY or 60% SPY, 30% IEF and 8% GLD before option flows and trading costs. The remaining 2% funds premiums. Each observed month-end close settles old contracts and resets ETF weights and strikes through December 2025. The final close settles without renewal. The calendar assumes complete month-end observations and pre-scheduled closing execution. Each put covers all SPY units at 95% of spot and each short call at 105%. A collar holds both.

- Use Yahoo Close and credit dividends and capital gains to cash on the recorded event date. Reject reported splits. Fractional units remain fixed between rolls.
- Mark contracts daily with Black-Scholes-Merton, ACT/365, 2% dividend yield, prior available DGS3MO and a flat prior VIXCLS proxy across strikes. Cash compounds at the prior close's rate.
- Charge 10 bps per dollar of ETF trades after setup and 1% of gross option premiums at entry. Scale down the ETF basket when cash is insufficient. Retain credits as cash. Net settlements against simultaneous trades, selling SPY if necessary at final settlement. No final ETF liquidation.
- Participation divides mean monthly strategy return by mean matched benchmark return in months when the benchmark gained or lost. Cash flows are signed from the portfolio perspective. Net option cash flow excludes fees, financing and open marks.

| Portfolio | Annual growth | Max drawdown | Up participation | Down participation |
| --- | ---: | ---: | ---: | ---: |
| Equity baseline | 10.51% | -54.40% | 100% | 100% |
| Covered call | 15.78% | -39.03% | 105.6% | 80.8% |
| Protective put | 6.76% | -48.97% | 81.9% | 93.4% |
| Collar | 11.83% | -30.50% | 87.6% | 74.3% |
| Multi-asset baseline | 8.65% | -32.72% | 100% | 100% |
| Covered call | 11.74% | -24.21% | 105.3% | 79.8% |
| Protective put | 6.30% | -28.16% | 83.3% | 93.0% |
| Collar | 9.31% | -15.45% | 88.6% | 72.8% |

Equity puts cost $192,558 in gross premiums and paid $95,781 over 228 cycles. Monthly strike resets allow losses to accumulate across months. The equity call result depends heavily on modeled premium income. Scaling the volatility input to 85% and 70% of VIX lowered annual growth to 12.83% and 10.38% respectively, reversing the apparent advantage at the lower setting. These illustrative stresses do not calibrate observed SPY option prices. Collars share this sensitivity through the short call.

![Historical simulation with model-generated options](reports/figures/overlays.png)

## Unified research runner

Run the full comparison from the project root after installing the package.

```powershell
.\.venv\Scripts\python.exe experiments/research.py configs/research.toml
```

The TOML file sets inclusive calendar months, capital, selected strategies, benchmark, risk confidence, fees, estimation window, shrinkage, risk target and option assumptions. Use complete months within the cached 2006-2025 history with enough earlier sessions for estimation. The default compares 15 portfolios across 4,780 sessions. Each run writes a settings snapshot and eight CSV tables under data/processed/<config-stem>. Use a distinct configuration filename to preserve separate runs.

All portfolios trade on the final observed session of each month with fractional shares. The initial trade occurs at the preceding month-end. Rolling weights use adjusted returns through the prior session. At each close the ledger accrues cash interest, credits distributions on existing units, marks positions, settles expiries, then executes scheduled trades and records NAV. No new positions open on the final date. The fixed portfolio targets 60/30/10, SPY targets 100% equity and the other portfolios use the rules above. This shared convention differs from the first-session schedules and dividend reinvestment of earlier standalone studies.

- **ledger** records closing units, signed option quantities, premiums, settlements, fees, cash, marks and aggregate option-only Greeks. Vega and rho use a unit decimal change, theta a year. Zero-volatility Greeks on active legs are undefined.
- **nav** starts at pre-trade capital. Opening fees enter the first return. **drawdowns** are relative to running peaks. **daily_pnl** and **attribution** report daily and total USD changes. Each ETF includes distributions. Option profit equals signed premium cash flow plus settlement plus the change in marked value. Costs are negative.
- **metrics** reports cumulative return, geometric growth at 252 sessions, calendar CAGR using elapsed days/365.25, sample volatility and maximum drawdown. Sharpe and Sortino use daily excess returns over the same prior-rate ACT/365 cash accrual as the ledger. Both scale by the square root of 252. Sortino uses root mean squared negative excess across all sessions. Calmar divides CAGR by absolute maximum drawdown. Undefined ratios are blank.
- VaR and expected shortfall are one-session fractional losses at 95% by default. Historical VaR is the smallest loss included in the worst 5% of observations. Expected shortfall averages that tail with fractional boundary weight. Normal VaR uses the normal quantile times sample volatility minus daily mean, both in daily units.
- Beta and benchmark correlation use raw daily returns. **correlations** contains all pairwise correlations. **volatility_contributions** allocates annualized volatility by each return component's sample covariance with total return divided by daily portfolio volatility, scaled by the square root of 252. Contributions may be negative.

In the default run, the mixed baseline averaged a 1.72% loss in its worst 5% of sessions versus 0.97% for the mixed collar. Each portfolio defines its own tail dates. This descriptive result depends on the synthetic premium assumptions discussed above.

## Reproduce the final study

After local setup, run the following commands from the repository root with the checked-in configuration unchanged.

```powershell
.\.venv\Scripts\python.exe experiments/research.py
.\.venv\Scripts\python.exe experiments/robustness.py
.\.venv\Scripts\python.exe experiments/sensitivity.py
```

The second command uses the first command's daily histories. It writes chronological metrics, annual walk-forward returns, paired intervals and regime tables under `data/processed/robustness/` and regenerates the [comparison figure](reports/figures/robustness.png). The third command reruns selected strategies and writes sensitivity.csv in the same local folder. The [report](reports/research.md) records the original run. Later provider revisions may affect reproduced numbers.

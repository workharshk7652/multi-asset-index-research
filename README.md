# Multi-Asset Derivatives & Index Research Engine

How do diversification, allocation rules and option hedges change downside risk and long-run growth? This project starts with US equity (SPY), Treasury (IEF) and gold (GLD) ETFs in USD. Planned option experiments use theoretical European prices.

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

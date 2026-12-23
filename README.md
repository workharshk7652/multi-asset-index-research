# Multi-Asset Derivatives & Index Research Engine

How do diversification, allocation rules and option hedges change downside risk and long-run growth? This project starts with US equity (SPY), Treasury (IEF) and gold (GLD) ETFs in USD. Planned option experiments use theoretical European prices.

## Local setup (PowerShell)

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -e ".[test]"
.\.venv\Scripts\python.exe -m pytest
```

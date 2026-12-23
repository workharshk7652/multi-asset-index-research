"""Run a TOML comparison from the repository root."""

import argparse
from pathlib import Path
import tomllib

from quant_engine.alignment import indicators
from quant_engine.market_data import history
from quant_engine.research import compare


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("config", type=Path, nargs="?", default=Path("configs/research.toml"))
    args = parser.parse_args()
    source = args.config.read_bytes()
    config = tomllib.loads(source.decode("utf-8-sig"))
    frames = {s: history(s) for s in ("SPY", "IEF", "GLD")}
    tables = compare(config, frames, indicators(frames["SPY"].index))
    folder = Path("data/processed") / args.config.stem
    folder.mkdir(exist_ok=True, parents=True)
    (folder / "settings.toml").write_bytes(source)
    for name, table in tables.items():
        table.to_csv(folder / f"{name}.csv",
                     index_label=["strategy", "date"] if table.index.nlevels == 2 else None)
    print(tables["metrics"][["cagr", "volatility", "sharpe", "max drawdown",
                             "historical_var", "expected_shortfall"]].round(5).to_string())
    print(len(tables["nav"])-1, "sessions saved to", folder)


if __name__ == "__main__":
    main()

from pathlib import Path
import numpy as np
import pandas as pd

# directory 
ROOT = Path(__file__).resolve().parent.parent
INPUT_FILE = ROOT / "data" / "processed" / "btcusdt_5m.csv"
OUTPUT_FILE = ROOT / "data" / "processed" / "btcusdt_daily_volatility.csv"

BAR = pd.Timedelta(minutes=5)

BARS_PER_DAY = int(pd.Timedelta(days=1) / BAR)

DAYS_PER_YEAR = 365

# read our market data
def load_candles(path):

    if not path.exists():
        raise FileNotFoundError(f"{path} not found. Check data/processed directory.")

    # read processed BTC market data and sort by date
    df = pd.read_csv(path, usecols = ["date", "open", "high", "low", "close"])
    
    df["date"] = pd.to_datetime(df["date"], format="ISO8601", utc=True)
    
    df = df.sort_values("date").reset_index(drop=True)

    # error handle for duplcated timestamps
    if df["date"].duplicated().any():
        raise ValueError("Duplicate timestamps found. Rubuild the table and return validate_5m.py.")

    return df

# add attribute for UTC day and its 5m log return.
def add_day_and_return(df):
    df = df.copy()

    # add day column
    df["day"] = df["date"].dt.floor("D")

    # condition for adjacency
    adjacent = (df["date"] - df["date"].shift(1)) == BAR
    # only retain previous close if adjacent
    previous_close = df["close"].shift(1).where(adjacent)
    df["log_return"] = np.log(df["close"] / previous_close)

    return df

def find_complete_days(df):
    # sort by column day
    by_day = df.groupby("day")
    
    n_candles = by_day["close"].size()

    # only counts non-empty returns
    n_returns = by_day["log_return"].count()

    # if all 5m candles and 5m returns exists attenuate
    complete = (n_candles == BARS_PER_DAY) & (n_returns == BARS_PER_DAY)
    return complete[complete].index

def realized_variance(df):
    return (df["log_return"] ** 2).groupby(df["day"]).sum()

def parkinson_variance(df):

    per_candle = np.log(df["high"] / df["low"]) ** 2 / (4 * np.log(2))
    return per_candle.groupby(df["day"]).sum()

def estimate_daily(df):

    days = find_complete_days(df)

    #attenuate both variance measures (var, vol) to a csv
    results = pd.DataFrame({
        "realized_variance" : realized_variance(df).loc[days],
        "parkinson_variance" : parkinson_variance(df).loc[days],
    })

    results["realized_volatility"] = np.sqrt(results["realized_variance"])
    results["parkinson_volatility"] = np.sqrt(results["parkinson_variance"])

    results = results.reset_index().rename(columns={"day" : "date"})

    results.insert(1, "available_at", results["date"] + pd.Timedelta(days=1))

    return results[[
        "date", "available_at", "realized_variance", "realized_volatility",
        "parkinson_variance", "parkinson_volatility"
    ]]

# saving it to output directory as a csv
def save_results(results, path):
    path.parent.mkdir(parents=True, exist_ok=True)
    results.to_csv(path, index=False)
    print(f"\nSaved: {path}")

# 
def print_report(candles, results):
    rv = results["realized_volatility"]
    pk = results["parkinson_volatility"]

    first_day = candles["date"].min().floor("D")
    last_day = candles["date"].max().floor("D")
    calendar_days = (last_day - first_day).days + 1

    # print report to terminal
    print("\n" + "=" * 50)
    print("            VOLATILITY ESTIMATION SUMMARY")
    print("=" * 50)

    # basic data integrity outputs
    print(f"\nCandles:         {len(candles):,}")
    print(f"Calendar days in range:         {calendar_days:,}")
    print(f"Complete days used:         {len(results):,}")
    print(f"Days excluded:         {calendar_days - len(results):,}")

    # print daily mean and median
    print(f"Realized volatility, daily: mean {rv.mean():.2%} | median {rv.median():.2%}")

    # print estimated annual realized variance
    annual = np.sqrt(results["realized_variance"].mean() * DAYS_PER_YEAR)
    print(f"Annualized (from mean variance): {annual:.1%}")

    # print top 10 days with highest volatility
    print("\nTen highest-volatility days (realized):")
    top = results.nlargest(10, "realized_volatility")
    print(top[["date", "realized_volatility"]].to_string(index=False, formatters={"realized_volatility": "{:.2%}".format}))

    # ratio output results of realized and parkinson variance measures
    ok = (rv > 0) & (pk > 0)

    log_ratio = np.log(pk[ok] / rv[ok])
    print(f"  mean variance ratio (Parkinson / realized): "
        f"{results['parkinson_variance'].mean() / results['realized_variance'].mean():.3f}")
    print(f"  correlation of log volatilities:            {np.corrcoef(np.log(pk[ok]), np.log(rv[ok]))[0, 1]:.3f}")
    print(f"  mean / std of ln(Parkinson / realized):     {log_ratio.mean():.3f} / {log_ratio.std():.3f}")
    print("=" * 50)


def main():
    candles = add_day_and_return(load_candles(INPUT_FILE))
    results = estimate_daily(candles)

    save_results(results, OUTPUT_FILE)
    print_report(candles, results)

if __name__ == "__main__":
    main()
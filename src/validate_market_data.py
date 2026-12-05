from pathlib import Path
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / "data" / "raw" / "market"
OUT = ROOT / "data" / "processed"

SYMBOL = "BTCUSDT"
EXTREME_RETURN_THRESHOLD = 0.05

INTERVALS = {
    "5m": pd.Timedelta(minutes=5)
} 

COLS = [
    "open_time", "open", "high", "low", "close", "volume",
    "close_time", "quote_volume", "n_trades",
    "taker_buy_base", "taker_buy_quote", "ignore"
]

# read function implemented again
def read_one(path):

    df = pd.read_csv(path, header=None, names=COLS)

    # Remove rows without a valid opening timestamp
    df = df[pd.to_numeric(df["open_time"], errors="coerce").notna()].copy()

    # Convert columns to numeric values
    for c in COLS:
        df[c] = pd.to_numeric(df[c])

    # Determine timestamp unit (milliseconds or microseconds)
    unit = "us" if len(str(int(df["open_time"].iloc[0]))) >= 16 else "ms"

    # Convert opening timestamp to UTC datetime
    df["date"] = pd.to_datetime(df["open_time"], unit=unit, utc=True)

    return df

# completeness check
def completeness_check(df, bar):
    # date only column, count each grouping them by day
    df["day"] = df["date"].dt.floor("D")
    daily_counts = df.groupby("day").size()

    # incomplete days is the number of days there wasn't 288 5-min timestamps
    incomplete_days = daily_counts[daily_counts != 288]

    # create a list of every 5-min timestamp in a day
    expected = pd.date_range(
        df["date"].min(),
        df["date"].max(),
        freq=bar
    )

    # convert timestamps in the dataset into its index, 
    # compare at each index to the full list
    missing_timestamps = expected.difference(
        pd.DatetimeIndex(df["date"])
    )

    # output both the number of incomplete days, and number of missing timestamps
    #calcuation of number of missing_timestamps have been done previously
    return len(missing_timestamps), len(incomplete_days)


# price consistency check
def price_consistency_check(df):
    # grab each 5 min candle for the check
    price_cols = ["open", "high", "low", "close"]

    invalid_prices = (
        # check missing values
        df[price_cols].isna().any(axis=1)
        # check that each values are finite
        | ~np.isfinite(df[price_cols]).all(axis=1)
        # check that each values are non-negative
        | (df[price_cols] <= 0).any(axis=1)
        # check if daily high was lower than open and close for data quality
        | (df["high"] < df[["open", "close"]].max(axis=1))
        # check if daily low was higher than open and clsoe for data qualtiy
        | (df["low"] > df[["open", "close"]].min(axis=1))
        # final check if high is less than low
        | (df["high"] < df["low"])
    )

    # return number of invalid 5-min candles
    return invalid_prices.sum()

# quantity validation
def quantity_check(df):
    # grab traded volume attributes for the check
    quantity_cols = [
        "volume",
        "quote_volume",
        "n_trades",
        "taker_buy_base",
        "taker_buy_quote",
    ]

    invalid_quantities = (
        # check missing values
        df[quantity_cols].isna().any(axis=1)
        # check if each quantity is finite
        | ~np.isfinite(df[quantity_cols]).all(axis=1)
        # check if each quantity is non-negative
        | (df[quantity_cols] < 0).any(axis=1)
        # check that quanties(BTC/USDT) bought is lower than total traded
        | (df["taker_buy_base"] > df["volume"])
        | (df["taker_buy_quote"] > df["quote_volume"])
    )

    # return the number of rows
    return invalid_quantities.sum()

# extreme 
def extreme_moves_check(df, bar):
    # sort to be by date and copy the database
    df = df.sort_values("date").copy()


    previous_close = df["close"].shift(1)
    previous_date = df["date"].shift(1)

    # check that returns are adjacent
    adjacent = (df["date"] - previous_date) == bar

    # valid return conditions: adjacent, positive current and previous closing prices
    valid_return = (
        adjacent
        & previous_close.gt(0)
        & df["close"].gt(0)
    )

    # table of log of returns
    log_returns = pd.Series(np.nan, index=df.index)

    # populate list with only valid returns
    log_returns.loc[valid_return] = np.log(
        df.loc[valid_return, "close"]
        / previous_close.loc[valid_return]
    )

    # check if magnitude of returns per day is stable 
    extreme_moves = (
        log_returns.abs() > EXTREME_RETURN_THRESHOLD
    )

    # return number of times with large price actions
    return extreme_moves.sum()

def validate_data(df, bar):

    # do each check do validate the data
    missing, incomplete = completeness_check(df, bar)
    price_issues = price_consistency_check(df)
    quantity_issues = quantity_check(df)
    extreme_moves = extreme_moves_check(df, bar)

    # each row will have this check
    results= [
        ("Missing timestamps", missing),
        ("Incomplete UTC days", incomplete),
        ("Price consistency", price_issues),
        ("Quantity validation", quantity_issues),
        ("Extreme returns >5%", extreme_moves)
    ]

    # terminal report dataframe
    report = pd.DataFrame(
        results,
        columns=["Validation Check", "Issues"]
    )

    report["Status"] = report["Issues"].apply(
        lambda x: "REVIEW" if x > 0 else "PASS"
    )

    print("\n" + "=" * 60)
    print("                 DATA QUALITY REPORT")
    print("=" * 60)

    print(f"\nDataset: {SYMBOL} 5-minute")
    print(f"Total candles: {len(df):,}")
    print(f"Date range: {df['date'].min()} to {df['date'].max()}")

    print("\n" + report.to_string(index=False))

    print("\n" + "=" * 60)
    print("             END OF DATA QUALITY REPORT")
    print("=" * 60)

def process(interval, bar):
    
    files = sorted( 
        (RAW / f"binance_{SYMBOL.lower()}_{interval}").glob("*.zip")
    )

    if not files:
        print(interval, "no files, skipping")
        return

    df = pd.concat(
        [read_one(f) for f in files],
        ignore_index=True
    )

    df = df.sort_values("date")

    df = df.drop_duplicates("date", keep="last")

    df["available_at"] = df["date"] + bar

    df = df[
        [
            "date",
            "available_at",
            "open",
            "high",
            "low",
            "close",
            "volume",
            "quote_volume",
            "n_trades",
            "taker_buy_base",
            "taker_buy_quote"
        ]
    ]

    expected = pd.date_range(
        df["date"].min(),
        df["date"].max(),
        freq=bar
    )

    missing = expected.difference(pd.DatetimeIndex(df["date"]))

    OUT.mkdir(parents=True, exist_ok=True)

    output_path = OUT / f"{SYMBOL.lower()}_{interval}.csv"

    df.to_csv(output_path, index=False)

    print(f"\nSaved: {output_path}")
    print(f"Missing Timestamps: {len(missing):,}")

    validate_data(df,bar)

def main():
    for interval, bar in INTERVALS.items():
        process(interval, bar)

if __name__ == "__main__":
    main()
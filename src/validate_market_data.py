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

    dates = pd.DatetimeIndex(df["date"].sort_values())

    # identify first and last UTC calendar days
    first_day = dates.min().floor("D")
    last_day = dates.max().floor("D")

    # generate every calendar day in the dataset range
    all_days = pd.date_range(
        first_day,
        last_day,
        freq = "D"
    )

    days = df["date"].dt.floor("D")

    daily_counts = days.value_counts().reindex(
        all_days,
        fill_value = 0
    )

    # condition for days with boundary days
    boundary_days = {first_day, last_day}

    # count for complete days
    complete_days = daily_counts[daily_counts== 288]

    # count for completely missing days
    entirely_missing_days = daily_counts[daily_counts == 0]

    # count for days with exceeding counts of 5m bar    
    excess_days = daily_counts[daily_counts > 288]

    # count for days that are incomplete
    partial_days = daily_counts[
        (daily_counts > 0 ) & (daily_counts < 288)
    ]

    # exclude boundary days from partial days with boundary
    internal_partial_days = partial_days[
        ~partial_days.index.isin(boundary_days)
    ]

    # count partial days with no boundaries
    boundary_partial_days = partial_days[
        partial_days.index.isin(boundary_days)
    ]

    expected = pd.date_range(
        dates.min(),
        dates.max(),
        freq=bar
    )

    # mark the missing timestamps
    missing_timestamps = expected.difference(dates)

    return {
        "Missing timestamps": len(missing_timestamps),
        "Complete days": len(complete_days),
        "Partially missing days": len(internal_partial_days),
        "Entirely missing days": len(entirely_missing_days),
        "Boundary partial days": len(boundary_partial_days),
        "Excess-observation days": len(excess_days)
    }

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
    completeness_results = completeness_check(df, bar)
    price_issues = price_consistency_check(df)
    quantity_issues = quantity_check(df)
    extreme_moves = extreme_moves_check(df, bar)


    # each row will have these checks
    results = [
        (name, count)
        for name, count in completeness_results.items()
    ]

    results.extend([
        ("Price consistency", price_issues),
        ("Quantity validation", quantity_issues),
        ("Extreme returns >5%", extreme_moves)
    ])

    # terminal report dataframe
    report = pd.DataFrame(
        results,
        columns=["Validation Check", "Issues"]
    )

    # for each output value, it flags condition status
    report["Status"] = report["Issues"].apply(
        lambda x: "REVIEW" if x > 0 else "PASS"
    )

    # data report table
    print("\n" + "=" * 50)
    print("                 DATA QUALITY REPORT")
    print("=" * 50)

    print(f"\nDataset: {SYMBOL} 5-minute")
    print(f"Total candles: {len(df):,}")
    print(f"Date range: {df['date'].min()} to {df['date'].max()}")

    print("\n" + report.to_string(index=False))

    print("\n" + "=" * 50)
    print("             END OF DATA QUALITY REPORT")
    print("=" * 50)

def process(interval, bar):

    # upload processed 5m BTC market data
    files = sorted( 
        (RAW / f"binance_{SYMBOL.lower()}_{interval}").glob("*.zip")
    )

    if not files:
        print(interval, "no files, skipping")
        return

    # build the dataframe
    df = pd.concat(
        [read_one(f) for f in files],
        ignore_index=True
    )

    df = df.sort_values("date")

    duplicate_count = df.duplicated("date").sum()

    # drop duplicates as good check
    df = df.drop_duplicates("date", keep="last")

    # available at the next frame after the day starts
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

    # create a new directory and create a csv inside
    OUT.mkdir(parents=True, exist_ok=True)
    output_path = OUT / f"{SYMBOL.lower()}_{interval}.csv"
    df.to_csv(output_path, index=False)

    print(f"\nSaved: {output_path}")
    print(f"Duplicate timestamps removed: {duplicate_count:,}")

    # run our conditional checks for data
    validate_data(df,bar)

def main():
    for interval, bar in INTERVALS.items():
        process(interval, bar)

if __name__ == "__main__":
    main()
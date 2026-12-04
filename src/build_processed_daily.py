from pathlib import Path
import pandas as pd

RAW = Path("data/raw/market/binance_btcusdt_1d")
OUT = Path("data/processed")
COLS = ["open_time", "open", "high", "low", "close", "volume", "close_time", "quote_volume",
        "n_trades", "taker_buy_base", "taker_buy_quote", "ignore"]

# creating structured data from raw data for each file
def read_one(path):
    df = pd.read_csv(path, header=None, names=COLS)
    df = df[pd.to_numeric(df["open_time"], errors="coerce").notna()].copy()

    for c in COLS:
        df[c] = pd.to_numeric(df[c])

    # fix units of 13 digit = miliseconds, 16 digit = microseconds
    unit = "us" if len(str(df["open_time"].iloc[0])) >= 16 else "ms"
    # convert each one to a corresponding date
    df["date"] = pd.to_datetime(df["open_time"], unit=unit, utc=True)
    
    return df

def main():
    # read all files and combine into one dataframe
    files = sorted(RAW.glob("*.zip"))
    df = pd.concat([read_one(f) for f in files], ignore_index=True)

    # sort by date, and do not use duplicate days
    df = df.sort_values("date")
    df = df.drop_duplicates("date", keep="last")

    # remove redundant column, and add 'available_at'
    df["available_at"] = df["date"] + pd.Timedelta(days=1)
    df = df.drop(columns=["open_time", "close_time", "ignore"])
    df = df[["date", "available_at", "open", "high", "low", "close", 
             "volume", "quote_volume", "n_trades", "taker_buy_base", "taker_buy_quote"]]

    # check for missing days
    expected = pd.date_range(df["date"].min(), df["date"].max(),freq = "D")
    missing = expected.difference(pd.DatetimeIndex(df["date"]))

    OUT.mkdir(parents=True, exist_ok=True)
    df.to_csv(OUT / "btcusdt_1d.csv", index=False)


    print("files read:", len(files))
    print("rows:", len(df))
    print("first date:", df["date"].min())
    print("last date:", df["date"].max())
    print("missing days:", len(missing))
    print(df.head(3).to_string())


if __name__ == "__main__":
    main()
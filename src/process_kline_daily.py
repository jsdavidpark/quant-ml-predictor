from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / "data" / "raw" / "market"
OUT = ROOT / "data" / "processed"
SYMBOL = "BTCUSDT"

INTERVALS = {   
    "5m": (pd.Timedelta(minutes=5), "5m"),
}

COLS = ["open_time", "open", "high", "low", "close", "volume", "close_time", "quote_volume",
        "n_trades", "taker_buy_base", "taker_buy_quote", "ignore"]

# creating structured data from raw data for each file
def read_one(path):
    df = pd.read_csv(path, header=None, names=COLS)
    df = df[pd.to_numeric(df["open_time"], errors="coerce").notna()].copy()

    for c in COLS:
        df[c] = pd.to_numeric(df[c])

    # fix units of 13 digit = miliseconds, 16 digit = microseconds
    unit = "us" if len(str(int(df["open_time"].iloc[0]))) >= 16 else "ms"
    # convert each one to a corresponding date
    df["date"] = pd.to_datetime(df["open_time"], unit=unit, utc=True)
    
    return df

def process(interval, bar, freq):
    # read all zip files for this timestamp and combine into one dataframe
    files = sorted((RAW / f"binance_{SYMBOL.lower()}_{interval}").glob("*.zip"))
    
    if not files:
        print(interval, "no files, skipping")
        return
    df = pd.concat([read_one(f) for f in files], ignore_index=True)

    # sort by date
    df = df.sort_values("date")
    df = df.drop_duplicates("date", keep="last")

    # remove redundant columns and add 'avaiable_at' for each bar of different time data
    df["available_at"] = df["date"] + bar
    df = df[["date", "available_at", "open", "high", "low", "close", 
                "volume", "quote_volume", "n_trades", "taker_buy_base", "taker_buy_quote"]]

    # check for missing timestamps, and save to csv
    expected = pd.date_range(df["date"].min(), df["date"].max(), freq=bar)
    missing = expected.difference(pd.DatetimeIndex(df["date"]))

    OUT.mkdir(parents=True, exist_ok=True)
    df.to_csv(OUT / f"{SYMBOL.lower()}_{interval}.csv", index=False)

    print(f"[{interval}] files: {len(files)} | rows: {len(df)} | "
          f"first: {df['date'].min()} | last: {df['date'].max()} | missing: {len(missing)}")

def main():
    for interval, (bar, freq) in INTERVALS.items():
        process(interval, bar, freq)

if __name__ == "__main__":
    main()
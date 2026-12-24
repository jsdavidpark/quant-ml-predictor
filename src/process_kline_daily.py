from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw" / "market" / "binance_btcusdt_5m"
OUT = ROOT / "data" / "processed" / "btcusdt_5m.csv"

CANDLE_LENGTH = pd.Timedelta(minutes=5)

RAW_ATTRIBUTES = [
    "open_time","open", "high", "low", "close", "volume",
    "close_time", "quote_volume", "n_trades",
    "taker_buy_base", "taker_buy_quote", "ignore",
]

CLEAN_ATTRIBUTES = [
    "date", "available_at", "open", "high", "low", "close",
    "volume", "quote_volume", "n_trades", "taker_buy_base", "taker_buy_quote",
]

def read_file(path):
    candles = pd.read_csv(path, header=None, names=RAW_ATTRIBUTES)

    first_time = str(candles["open_time"].iloc[0])

    if len(first_time) == 16:
        unit = "us"
    else:
        unit = "ms"

    candles["date"] = pd.to_datetime(candles["open_time"], unit=unit, utc=True)

    return candles

def read_all_files():
    paths = sorted(RAW.glob("*.zip"))

    if not paths:
        raise FileNotFoundError(f"No zip files in {RAW}")

    tables = []

    # append the raw/data/market/btcusdt_5m folders together
    for path in paths:
        table = read_file(path)
        tables.append(table)

    print("Files read:", len(tables))

    # turn tables [] into one big table
    return pd.concat(tables, ignore_index=True)

def clean(candles):

    candles = candles.sort_values("date")
    
    # remove duplicate rows 
    candles = candles.drop_duplicates("date", keep="last")
    
    # a candle is only known at the next timeslot
    candles["available_at"] = candles["date"] + CANDLE_LENGTH

    return candles[CLEAN_ATTRIBUTES]

def count_missing(candles):
    # count all missing five-minute rows from history
    first = candles["date"].min()
    last = candles["date"].max()

    expected = pd.date_range(first, last, freq=CANDLE_LENGTH)

    missing = expected.difference(pd.DatetimeIndex(candles["date"]))

    return len(missing)

def count_off_grid(candles):
    # data corrupted and offsetted Feb 9-10 2018
    nearest_mark = candles["date"].dt.floor("5min")
    off_grid = candles["date"] != nearest_mark

    return off_grid.sum()

def main():
    raw_candles = read_all_files()
    candles = clean(raw_candles)

    OUT.parent.mkdir(parents=True, exist_ok=True)
    candles.to_csv(OUT, index=False)

    print("------------- DATA RESULTS -------------")
    print("Rows:", len(candles))
    print("First candle:", candles["date"].min())
    print("Last candle:", candles["date"].max())
    print("Missing candles:", count_missing(candles))
    print("Off-grid candles:", count_off_grid(candles))
    print("Saved:", OUT)

if __name__ == "__main__":
    main()

    

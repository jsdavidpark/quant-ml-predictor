import time
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

import requests

# __file__/quant_ml_predictor
ROOT = Path(__file__).resolve().parents[2]
RAW_PATH = ROOT / "data" / "raw" / "market"


BASE = "https://data.binance.vision/data/spot"
SYMBOL = "BTCUSDT"
START = (2017, 8)

def fetch(url, path):
    # stop if files already download
    if path.exists():
        return True


    response = requests.get(url, timeout=60)

    # 404 means the file does not exist on Binance
    if response.status_code == 404:
        return False

    # stop on any other error
    response.raise_for_status()

    # write to a temporary .part directory, only rename once file complete
    temporary_path = path.with_name(path.name + "part")
    # crash here leaves a broken .part file
    temporary_path.write_bytes(response.content)
    # replace do normal path name if no crash
    temporary_path.replace(path)

    print("Downloaded", path.name)

    time.sleep(0.2)

    return True

def download_month(interval, year, month, folder):
    # download the single file that covers a whole month

    name = f"{SYMBOL}-{interval}-{year}-{month:02d}.zip"
    url = f"{BASE}/monthly/klines/{SYMBOL}/{interval}/{name}"

    return fetch(url, folder / name)

def download_days(interval, year, month, folder):

    today = datetime.now(timezone.utc).date()
    day = date(year, month, 1)

    while day.month == month and day < today:
        name = f"{SYMBOL}-{interval}-{day}.zip"
        url = f"{BASE}/daily/klines/{SYMBOL}/{interval}/{name}"

        if not fetch(url, folder / name):
            print("Not published yet:", name)

        day += timedelta(days=1)

def download_history(interval):

    folder = RAW_PATH / f"binance_{SYMBOL.lower()}_{interval}"
    folder.mkdir(parents=True, exist_ok=True)

    today = date.today()
    year, month = START

    while (year, month) <= (today.year, today.month):
        month_found = download_month(interval, year, month, folder)

        if not month_found:
            download_days(interval, year, month, folder)

        month += 1

        if month == 13:
            year += 1
            month = 1

    file_count = len(list(folder.glob("*.zip")))
    print("Done.", file_count, "files in", folder)

def main():
    download_history("5m")

if __name__ == "__main__":
    main()
    
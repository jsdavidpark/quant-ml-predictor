import time 
from datetime import date, timedelta
from pathlib import Path
import requests

BASE = "https://data.binance.vision/data/spot"
SYMBOL = "BTCUSDT"
INTERVAL = "1d"
START = (2017, 8)
OUT = Path("data/raw/market") / f"binance_{SYMBOL.lower()}_{INTERVAL}"

def fetch(url, path):
    # For each file, returns 'have', 'saved', or 'missing'
    if path.exists():
        return "have"
    r = requests.get(url, timeout=60)

    if r.status_code == 404:
        return "missing"
    r.raise_for_status()
    path.write_bytes(r.content)
    time.sleep(0.2)
    return "saved"

# periodic monthly change 
def month_range(start, end):
    y, m = start
    while (y,m) <= end:
        yield y, m 
        m += 1
        if m == 13:
            y, m = y+1, 1

def main():
    # save all monthly files as zip, o.w save daily files as zip
    OUT.mkdir(parents=True, exist_ok=True)
    today = date.today()

    for y, m in month_range(START, (today.year, today.month)):
        
        name = f"{SYMBOL}-{INTERVAL}-{y}-{m:02d}.zip"
        url = f"{BASE}/monthly/klines/{SYMBOL}/{INTERVAL}/{name}" 
        status = fetch(url, OUT / name)
        
        if status != "missing":
            print(status, name)
            continue

        # monthly doesn't exist, try daily
        d = date(y, m, 1)
        while d.month == m and d < today:
            dname = f"{SYMBOL}-{INTERVAL}-{d.isoformat()}.zip"
            durl = f"{BASE}/daily/klines/{SYMBOL}/{INTERVAL}/{dname}"
            
            print(fetch(durl, OUT / dname), dname)
            d += timedelta(days=1)


if __name__ == "__main__":
    main()
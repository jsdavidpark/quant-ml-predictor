# stop the pipeline if the data looks wrong.
# this runs before forecast such that if any of these checks fail 
# the script ends with an error, refresh.sh stops

import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

import duckdb

ROOT = Path(__file__).resolve().parents[2]
DATABASE = ROOT / "data" / "btc.duckdb"
INVALID_CANDLES = ROOT / "sql" / "checks" / "invalid_candles.sql"

CANDLES_PER_DAY = 288

OLDEST_ALLOWED = timedelta(hours=48)

def find_problems(connection):
    # run every check and return a list of problems
    problems = []

    # 1. impossible count values
    counts = connection.execute(INVALID_CANDLES.read_text()).df().iloc[0]

    for name, count in counts.drop("candles").items():
        if count > 0:
            problems.append(f"{name}: {count}")

    # 2. is the data recent
    last_candle = connection.execute("SELECT MAX(date) FROM candles").fetchone()[0]

    # the candle times are in UTC, remove label here too
    now = datetime.now(timezone.utc).replace(tzinfo=None)

    if now - last_candle > OLDEST_ALLOWED:
        problems.append(f"data is too old, the last candle is from {last_candle}")

    # 3. Is the newest day complete
    query = "SELECT COUNT(*) FROM candles WHERE CAST(date AS DATE) = ?"
    last_day_count = connection.execute(query, [last_candle.date()]).fetchone()[0]

    if last_day_count != CANDLES_PER_DAY:
        problems.append(f"{last_candle.date()} has {last_day_count} candles, not {CANDLES_PER_DAY}")

    return problems

def main():
    connection  = duckdb.connect(DATABASE, read_only=True)
    problems = find_problems(connection)
    connection.close()

    if problems:
        print("Data checks failed:")

        for problem in problems:
            print("-", problem)

        # any number except 0 exits with fail
        sys.exit(1)
    
    print("All data checks passed")

if __name__ == "__main__":
    main()
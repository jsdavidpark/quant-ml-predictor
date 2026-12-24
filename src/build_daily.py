from pathlib import Path

import duckdb

ROOT = Path(__file__).resolve().parents[1]
DATABASE = ROOT / "data" / "btc.duckdb"
SQL_FILE = ROOT / "sql" / "daily_volatility.sql"

def main():
    # connect to database
    connection = duckdb.connect(DATABASE)

    # find daily_volatility using the database
    connection.execute(SQL_FILE.read_text())

    # how many valid daily returns available
    daily_count = connection.execute("SELECT COUNT(*) FROM daily_volatility").fetchone()[0]
    print("Days in daily_volatiliy:", daily_count)

    connection.close()

if __name__ == "__main__":
    main()
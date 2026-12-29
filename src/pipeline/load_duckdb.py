from pathlib import Path
import duckdb

ROOT = Path(__file__).resolve().parents[1]
CSV_FILE = ROOT / "data" / "processed" / "btcusdt_5m.csv"
DATABASE = ROOT / "data" / "btc.duckdb"

def main():
    connection = duckdb.connect(DATABASE)

    connection.execute("SET TimeZone = 'UTC'")
    
    connection.execute(f"""
        CREATE OR REPLACE TABLE candles AS
        SELECT 
            * REPLACE (
                date::TIMESTAMP AS date,
                available_at::TIMESTAMP AS available_at
            )
        FROM read_csv('{CSV_FILE}')
    """)

    row_count = connection.execute("SELECT COUNT(*) FROM candles").fetchone()[0]
    print("Rows in candles:", row_count)

    connection.close()

if __name__ == "__main__":
    main()

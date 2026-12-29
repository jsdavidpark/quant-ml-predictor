from pathlib import Path

import duckdb

ROOT = Path(__file__).resolve().parents[2]
DATABASE = ROOT / "data" / "btc.duckdb"
SQL_FOLDER = ROOT / "sql" / "tables"

TABLES = ["daily_volatility", "features", "additional_volatility_features"]
def main():
    # connect to database
    connection = duckdb.connect(DATABASE)

    for table in TABLES:
        # find each table in our database
        sql_file = SQL_FOLDER / f"{table}.sql"
        connection.execute(sql_file.read_text())

        # how many valid daily returns available
        row_count = connection.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0]
        
        print(table, "rows:", row_count)

    connection.close()

if __name__ == "__main__":
    main()
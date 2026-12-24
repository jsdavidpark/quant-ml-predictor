import sys
from pathlib import Path

import duckdb

ROOT = Path(__file__).resolve().parents[1]
DATABASE = ROOT / "data" / "btc.duckdb"

# run any sql file 
def main():
    # the file name typed after run_sql.py in the terminal
    sql_file = Path(sys.argv[1])
    query = sql_file.read_text()

    # open the database run query above
    connection = duckdb.connect(DATABASE, read_only=True)
    connection.sql(query).show(max_rows=50)

    connection.close()

if __name__ == "__main__":
    main()


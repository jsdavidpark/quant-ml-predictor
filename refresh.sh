#!/usr/bin/env bash
# bring everything up to date: download, clean, build the tables, and forecast
# run it with: bash refresh.sh

# stop at the first error, failed download never leads to a wrong forecast
set -euo pipefail

# go to the folder this script is in
cd "$(dirname "$0")"

# fetch raw data from binance
echo "1/6 Downloading new files"
uv run python src/pipeline/binance_klines.py

# process the data into a clean table
echo "2/6 Cleaning"
uv run python src/pipeline/process_kline_daily.py

# load the table into SQL database
echo "3/6 Loading into DuckDB"
uv run python src/pipeline/load_duckdb.py

# check data integrity upon the load onto SQL database
echo "4/6 Checking the data"
uv run python src/pipeline/check_data.py

# build tables with neessary attributes for volatility forecast
echo "5/6 Building tables"
uv run python src/pipeline/build_tables.py

# build the final prediction table extracted from model
echo "5/5 Forecasting"
uv run python src/model/predict.py

echo "DONE"
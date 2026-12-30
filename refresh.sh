#!/usr/bin/env bash
# bring everything up to date: download, clean, build the tables, and forecast
# run it with: bash refresh.sh

# stop at the first error, failed download never leads to a wrong forecast
set -euo pipefail

# go to the folder this script is in
cd "$(dirname "$0")"

# fetch raw data from binance
echo "1/5 Downloading new files"
uv run python src/pipeline/binance_klines.py

# process the data into a clean table
echo "2/5 Cleaning"
uv run python src/pipeline/process_kline_daily.py

# load the table into SQL database
echo "3/5 Loading into DuckDB"
uv run python src/pipeline/load_duckdb.py

# build tables with neessary attributes for volatility forecast
echo "4/5 Building tables"
uv run python src/pipeline/build_tables.py

# build the final prediction table extracted from model
echo "5/5 Forecasting"
uv run python src/model/predict.py

echo "DONE"
# Bitcoin Volatility Forecast

Predicts how much Bitcoin will move each day, and publishes a new forecast every night without anyone touching it.

**Live dashboard:** 
https://btc-volatility-daily.streamlit.app/

On 722 days the model had never seen (January 2025 to December 2026), its error was **27% lower** than the best simple guess, the average of the last 7 days.

It predicts the size of the moves, not the direction. It is not a trading signal.

## How it works

```mermaid
flowchart LR
    A[Binance daily files] --> B[Clean with pandas]
    B --> C[(DuckDB)]
    C --> D{Data checks}
    D -- pass --> E[SQL features]
    D -- fail --> X[Stop, keep last forecast]
    E --> F[Linear regression]
    F --> G[results/*.csv]
    G --> H[Streamlit dashboard]
```

GitHub Actions runs all of this every night on a clean machine. It rebuilds the database from about 980,000 five-minute candles, checks the data, and saves the new forecast to `results/`. The dashboard only reads those files.

## Results

The target is daily realized volatility: the square root of the sum of squared 5-minute log returns. Errors are RMSE on the log scale, so lower is better.

**Choosing the model** (trained on 2017-2023, compared on 2024)

| Model | Error on 2024 |
|---|---|
| 7-day average (simple guess) | 0.393 |
| Random forest, at least 50 days per leaf | 0.346 |
| Random forest, no limits | 0.306 |
| **Linear regression** | **0.293** |
| ReLU neural network | 0.288 |

I chose linear regression. The neural network was only 0.005 better, and the linear model can be explained one weight at a time.

**Final test** (trained on 2017-2024, scored once on 2025-2026)

| | Error |
|---|---|
| 7-day average | 0.404 |
| **Linear regression** | **0.294** |

To check that this was not luck, I resampled the test period 2,000 times in blocks of 10 days. The middle 95% of the gains was 0.097 to 0.125, all above zero.

## What the model uses

Nine features, all known before the day starts:

- volatility of yesterday, the last 7 days and the last 30 days
- volatility in the last 6 hours of yesterday
- yesterday's gain or loss
- whether the day is a Saturday, Sunday or Monday

The day of the week helped the most. Bitcoin trades all week, but weekends are calmer.

## Data checks

The nightly job stops before forecasting if:

- a candle is duplicated, has missing values, or has impossible prices or amounts
- the newest candle is more than 48 hours old
- the newest day does not have all 288 candles

## Design decisions

- **DuckDB instead of a database server:** one file, no setup, and fast enough for a million rows.
- **Rebuild everything each night:** running the job twice gives the same result, so a failed run can simply be started again.
- **One SQL file for training and forecasting:** the features cannot drift apart.
- **The dashboard never calculates forecasts:** it reads two small CSV files, so it stays fast.

## Limitations

- The model learns about a sudden shock only after it happens, so it misses the first day of a spike.
- It covers one coin on one exchange.
- The weights are fixed on data up to 2024. They would need retraining if the market changes.

## Run it yourself

You need [uv](https://docs.astral.sh/uv/). The first run takes a few minutes, because it downloads all the data since 2017.

```bash
git clone https://github.com/jsdavidpark/quant-ml-predictor.git
cd quant-ml-predictor
bash refresh.sh
uv run streamlit run src/dashboard/app.py
```

## Project structure

```
src/pipeline/   download, clean, load, check and build tables
src/model/      baseline, training, comparison, final test and forecast
src/dashboard/  the Streamlit app
sql/tables/     SQL that builds the tables
sql/checks/     SQL that checks the data
results/        the latest forecasts and model weights
refresh.sh      runs the whole pipeline
```

## Built with

Python, SQL, DuckDB, pandas, scikit-learn, Streamlit, Altair, bash and GitHub Actions

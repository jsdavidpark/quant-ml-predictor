# save a volatility forecast including the tested period 2025-2026
# dashboard only reads off the prediction table

import duckdb
import numpy as np
from sklearn.linear_model import LinearRegression

from baseline import DATABASE, TEST_START, load_features
from train_model import FEATURES

def main():
    features = load_features(include_next_day=True)

    # train on the same days as final_test.py, forecasts come from the exact model tested
    past = features[features["day"] < TEST_START]
    recent = features[features["day"] >= TEST_START]

    model = LinearRegression()
    model.fit(past[FEATURES], past["target"])

    # calculate the error on past days (middle 80% of those errors)
    past_errors = past["target"] - model.predict(past[FEATURES])
    low_error, high_error = np.percentile(past_errors, [10, 90])

    # the model works on log scale, np.exp inverses log
    guesses = model.predict(recent[FEATURES])

    # forecasts are done only for testing period 2025-2026
    forecasts = recent[["day"]].copy()
    forecasts["predicted_volatility"] = np.exp(guesses)
    forecasts["likely_low"] = np.exp(guesses + low_error)
    forecasts["likely_high"] = np.exp(guesses + high_error)
    forecasts["7_day_average"] = np.exp(recent["average_7_days"])

    # empty for the next day, as it has not happened yet
    forecasts["actual_volatility"] = np.exp(recent["target"])

    query = """
        CREATE OR REPLACE TABLE predictions AS 
        SELECT * REPLACE (CAST(day AS DATE) AS day)
        FROM forecasts
    """

    connection = duckdb.connect(DATABASE)
    connection.execute(query)
    connection.close()

    # the last row is today (binance updates today's price actions next day)
    next_day = forecasts.iloc[-1]

    print("Saved predictions:", len(forecasts))
    print("Forecast for:", next_day["day"].date())
    print("Predicted volatility:", f"{next_day["predicted_volatility"]:.2%}")
    print("Likely range:", f"{next_day["likely_low"]:.2%} to {next_day["likely_high"]:.2%}")

if __name__ == "__main__":
    main()

# save a volatility forecast including the tested period 2025-2026
# dashboard only reads off the prediction table

import duckdb
import numpy as np
import pandas as pd
from sklearn.linear_model import LinearRegression

from baseline import DATABASE, ROOT, TEST_START, load_features
from train_model import FEATURES

# csv file that goes to GitHub for automation
RESULTS = ROOT / "results"

def describe_weights(model, past):
    # one row per feature, its weight, and how much it moves the forecast
    weights = pd.DataFrame({"feature": FEATURES, "weight": model.coef_})

    # we compare features by measuring its significance to forecast
    steps = [] # dt

    for feature in FEATURES:
        if feature.startswith("is_"):
            steps.append(1)
        else:
            steps.append(past[feature].std())

    weights["effect"] = np.exp(weights["weight"] * steps) - 1

    intercept = pd.DataFrame({"feature": ["intercept"], "weight": [model.intercept_]})

    return pd.concat([intercept, weights], ignore_index=True)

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
    forecasts["average_7_days"] = np.exp(recent["average_7_days"])

    # empty for the next day, because it has not happened yet
    forecasts["actual_volatility"] = np.exp(recent["target"])

    query = """
        CREATE OR REPLACE TABLE predictions AS 
        SELECT * REPLACE (CAST(day AS DATE) AS day)
        FROM forecasts
    """

    model_weights = describe_weights(model, past)

    connection = duckdb.connect(DATABASE)
    connection.execute(query)
    connection.execute("CREATE OR REPLACE TABLE weights AS SELECT * FROM model_weights")
    connection.close()

    # save the same two tables as CSV files for the dashboard to read
    RESULTS.mkdir(exist_ok=True)
    forecasts.to_csv(RESULTS / "predictions.csv", index=False, float_format="%.6f")
    model_weights.to_csv(RESULTS / "weights.csv", index=False, float_format="%.6f")

    # the last row is today (binance updates today's price actions next day)
    next_day = forecasts.iloc[-1]

    print("Saved predictions:", len(forecasts))
    print("Saved weights:", len(model_weights))
    print("Forecast for:", next_day["day"].date())
    print("Predicted volatility:", f"{next_day["predicted_volatility"]:.2%}")
    print("Likely range:", f"{next_day["likely_low"]:.2%} to {next_day["likely_high"]:.2%}")

if __name__ == "__main__":
    main()

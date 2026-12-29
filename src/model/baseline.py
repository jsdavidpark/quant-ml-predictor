from pathlib import Path

import duckdb
import numpy as np

ROOT = Path(__file__).resolve().parents[2]
DATABASE = ROOT / "data" / "btc.duckdb"

# train on days before 2024, compare models on 2024, test on 2025 onward
VALIDATION_START = "2024-01-01"
TEST_START = "2025-01-01"

# grab features table
def load_features(include_next_day=False):
    # read both feature tables, features.sql and additional_volatility_features.sql
    
    query = """
        SELECT *
        FROM features
        JOIN additional_volatility_features USING (day)
        ORDER BY day
    """

    connection = duckdb.connect(DATABASE, read_only=True)
    features = connection.execute(query).df()
    connection.close()

    # next day forecast is null, so forecast but do not train on it.
    if not include_next_day:
        features = features[features["target"].notna()]

    return features

# split for training period, validation period, and testing period
def split_by_time(features):

    # split days into 3 periods
    is_train = features["day"] < VALIDATION_START
    is_test = features["day"] >= TEST_START
    is_validation = ~is_train & ~is_test

    return features[is_train], features[is_validation], features[is_test]

# RMSE calcuation
def typical_error(answers, guesses):
    errors = answers - guesses
    squared_errors = errors ** 2

    return np.sqrt(squared_errors.mean())

# baseline: average volatility from 2017-2023
# baseline: error of today will be like yesterday
# baseline: error of today will be like the past week
def main():
    features = load_features()
    train, validation, test = split_by_time(features)

    print("Train days:", len(train))
    print("Validation days:", len(validation))
    print("Testing days:", len(test))


    answers = validation["target"]
    # average target (best estimate of expected target)
    usual_level = train["target"].mean()

    print()
    print("Error on 2024:")
    # calculate the error between target and average volatility (2017-2024)
    print("Always the average:", round(typical_error(answers, usual_level), 3))
    # error between target and yesterday's volatility
    print("Same as yesterday:", round(typical_error(answers, validation["yesterday_vol"]), 3))
    # error between target and 7 day average volatility
    print("7-day average:", round(typical_error(answers, validation["average_7_days"]), 3))


if __name__ == "__main__":
    main()
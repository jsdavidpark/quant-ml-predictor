from sklearn.linear_model import LinearRegression

from baseline import load_features, split_by_time, typical_error

FEATURES = [
    "yesterday_vol", 
    "average_7_days", 
    "average_30_days",
    "yesterday_gain",
    "yesterday_loss",
    "yesterday_late_vol",
    "is_saturday",
    "is_sunday",
    "is_monday",
]

def main():
    features = load_features()
    train, validation,test = split_by_time(features)

    model = LinearRegression()
    model.fit(train[FEATURES], train["target"])

    print("What the model learned")
    print("start:", round(model.intercept_, 3))

    for feat, weight in zip(FEATURES, model.coef_):
        print(feat, "weight:", round(weight, 3))

    guesses = model.predict(validation[FEATURES])

    # lowest RMSE of target and 7 day average volatility
    baseline_error = typical_error(validation["target"], validation["average_7_days"])
    # RMSE of model guesses
    model_error = typical_error(validation["target"], guesses)

    improvement = 1 - model_error / baseline_error

    print()
    print("Error on 2024:")
    print("7-day average:", round(baseline_error, 3))
    print("Linear regression:", round(model_error, 3))
    print("Improvement:", f"{improvement:.1%}")

if __name__ == "__main__":
    main()

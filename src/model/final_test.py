import numpy as np
import pandas as pd
from sklearn.linear_model import LinearRegression

from baseline import load_features, split_by_time, typical_error
from bootstrapping import VERSIONS, pick_random_days
from train_model import FEATURES

def main():
    features = load_features()
    # split the periods into 3 partitions
    train, validation, test = split_by_time(features)

    all_past_days = pd.concat([train, validation])

    model = LinearRegression()
    model.fit(all_past_days[FEATURES], all_past_days["target"])

    
    answers = test["target"].to_numpy() 
    # 7-day average volatility is the lowest error, hence the baseline
    baseline = test["average_7_days"].to_numpy()

    # model's volatility predictions
    model_guess = model.predict(test[FEATURES])

    # errors
    baseline_error = typical_error(answers, baseline)
    model_error = typical_error(answers, model_guess)
    improvement =  1 - ( model_error  / baseline_error )

    # check that results are not luck by boostrapping
    random = np.random.default_rng(seed=42)
    gains = []

    for _ in range(VERSIONS):
        rows = pick_random_days(len(answers), random)

        # above 0 means the model beat 7-day average
        gain = typical_error(answers[rows], baseline[rows]) - typical_error(answers[rows], model_guess[rows])
        gains.append(gain)

    # remove the 5% of extremity
    low, high = np.percentile(gains, [2.5, 97.5])

    # show results  
    first_day = test["day"].min().date()
    last_day = test["day"].max().date()

    print("Test days:", len(test), "from", first_day, "to", last_day)
    print("7-day average error:", round(baseline_error, 3))
    print("Model error:", round(model_error, 3))
    print("Improvement:", f"{improvement:.1%}")
    print("95% of gains are between", round(low, 3), "and", round(high, 3))

if __name__ == "__main__":
    main()
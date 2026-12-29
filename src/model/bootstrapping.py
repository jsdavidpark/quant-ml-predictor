import numpy as np 
from sklearn.linear_model import LinearRegression

from model.baseline import load_features, split_by_time, typical_error
from model.train_model import FEATURES

CHUNK_LENGTH = 10
VERSIONS = 2000

def pick_random_days(day_count, random):
    # build one year with randomized volatility, choosing random 10 day chunks.
    
    chunks_needed = (day_count // CHUNK_LENGTH) + 1 # (366 / 10) + 1 = 37
    last_start = day_count - CHUNK_LENGTH

    rows = []

    for _ in range(chunks_needed):
        # randomize where the 10 day chunk begins
        start = random.integers(0, last_start + 1)
        chunk = range(start, start + CHUNK_LENGTH)
        rows.extend(chunk)

    # chunks add up to a few 
    return rows[:day_count]

def main():

    # Train once on 2017-2023 and thus the weights are static
    features = load_features()
    train, validation, test = split_by_time(features)

    model = LinearRegression()
    model.fit(train[FEATURES], train["target"])

    # collect actual volatilty and guesses from average and training
    answers = validation["target"].to_numpy()
    baseline = validation["average_7_days"].to_numpy()
    model_guess = model.predict(validation[FEATURES])

    random = np.random.default_rng(seed=42)
    gains = []

    # check for 2000 different random year variations
    for _ in range(VERSIONS):
        rows = pick_random_days(len(answers), random)

        # calculate error on the same days
        baseline_error = typical_error(answers[rows], baseline[rows])
        model_error = typical_error(answers[rows], model_guess[rows])

        # positive gain means model performed better than 7-day average volatility
        gains.append(baseline_error - model_error)


    gains = np.array(gains) 
    # drop the lowest 2.5% and the highest 2.5% of results
    low, high = np.percentile(gains, [2.5, 97.5])

    print("--------------RESULTS---------------")
    print("Pretend versions of 2024: ", VERSIONS)
    
    # calculating the model's win rate within the 95 percentile
    print("Model wins in:", f"{(gains > 0 ).mean():.1%}")

    # calculating the average percentile where model was better
    print("Avergae gain:", round(gains.mean(), 3))
    
    print("95 % of gains are between,", round(low, 3), "and", round(high, 3))

if __name__ == "__main__":
    main()
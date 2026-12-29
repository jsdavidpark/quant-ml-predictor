# compare four models on the same features with same training, validation days.
from sklearn.ensemble import RandomForestRegressor
from sklearn.linear_model import LinearRegression
from sklearn.neural_network import MLPRegressor
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

from baseline import load_features, split_by_time, typical_error
from train_model import FEATURES

# we train with 5 different seeds and average. 
SEEDS = [0, 1, 2, 3, 4]

def build_models(seed):
    
    linear = LinearRegression()

    # 200 decision trees, averaged with no limits.
    # expect overfitting
    deep_forest = RandomForestRegressor(n_estimators=200, random_state=seed)

    # same forest, fianl group in a tree must hold at least 50 raining rows. 
    # reduces the chance of overfitting the model
    careful_forest = RandomForestRegressor(
        n_estimators=200, 
        min_samples_leaf=50, 
        random_state=seed,
    )

    # small neural network with 2 layers of 32 neurons.
    # training is better when all features are on the same scale
    relu_network = make_pipeline(
        StandardScaler(),
        MLPRegressor(
            hidden_layer_sizes=(32, 32),
            activation="relu",
            max_iter=500,
            random_state=seed,
        ),
    )

    return {
        "Linear regression": linear,
        "Random forests, no limits": deep_forest,
        "Random forests, careful": careful_forest,
        "ReLU network": relu_network,
    }

def main():
    features = load_features()

    train, validation, test = split_by_time(features)

    # for each model name, a list with one error per seed.
    train_errors = {}
    validation_errors = {}

    for seed in SEEDS:
        for name, model in build_models(seed).items():

            # train each model using 2017-2023 period features.
            model.fit(train[FEATURES], train["target"])

            # find the training error of each model
            train_guesses = model.predict(train[FEATURES])
            train_error = typical_error(train["target"], train_guesses)

            # find the validation error on 2024 data
            validation_guesses = model.predict(validation[FEATURES])
            validation_error = typical_error(validation["target"], validation_guesses)

            # starts an empty dictionary(key, value) append each errors produced by each model
            train_errors.setdefault(name, []).append(train_error)
            validation_errors.setdefault(name, []).append(validation_error)

    print("Average error over", len(SEEDS), "runs")
    print(f"{'Model':<26}{'2017-2023':>10}{'2024':>8}")

    for name in validation_errors:
        average_train = sum(train_errors[name]) / len(SEEDS)
        average_validation = sum(validation_errors[name]) / len(SEEDS)

        print(f"{name:<26}{average_train:>10.3f}{average_validation:>8.3f}")

if __name__ == "__main__":
    main()
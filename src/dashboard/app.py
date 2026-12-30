# The dashboard displaying data of predictions table
from pathlib import Path

import altair as alt
import duckdb
import numpy as np
import pandas as pd
import streamlit as st

ROOT = Path(__file__).resolve().parents[2]
RESULTS = ROOT / "results"


ACTUAL_COLOR = "#257de0"
FORECAST_COLOR = "#f47230"

FEATURE_NAMES = {
    "yesterday_vol": (r"\ln \sigma_{\text{yesterday}}", "Yesterday's volatility"),
    "average_7_days": (r"\overline{\ln \sigma}_{7}", "7-day average"),
    "average_30_days": (r"\overline{\ln \sigma}_{30}", "30-day average"),
    "yesterday_gain": (r"\text{gain}", "Yesterday's gain"),
    "yesterday_loss": (r"\text{loss}", "Yesterday's loss"),
    "yesterday_late_vol": (r"\ln \sigma_{\text{late}}", "Volatility late yesterday"),
    "is_saturday": (r"\text{Sat}", "Saturday"),
    "is_sunday": (r"\text{Sun}", "Sunday"),
    "is_monday": (r"\text{Mon}", "Monday"),
}

# streamlit runs this whole file again on every click. 
# the cache keeps data for 10 minutes before another read
@st.cache_data(ttl=600)
def load_predictions():
    # read one row per day: the forecast, its likely range and history
    return pd.read_csv(RESULTS/ "predictions.csv", parse_dates=["day"])

@st.cache_data(ttl=600)
def load_weights():
    # read what the model learned: one row for the intercept and each feature
    return pd.read_csv(RESULTS / "weights.csv")

def typical_error(actual, forecast):
    # the same error as in the model scripts: RMSE on the log scale
    errors = np.log(actual) - np.log(forecast)

    return np.sqrt((errors ** 2).mean())

def show_next_forecast(finished_days, next_day):
    # section 1: the forecast for next day

    forecast = next_day["predicted_volatility"]
    last_day = finished_days.iloc[-1]
    last_30_days = finished_days.tail(30)["actual_volatility"]

    calmer_days = (last_30_days < forecast).sum()

    if calmer_days <= 10:
        condition = "Calm"
    elif calmer_days <= 20:
        condition = "Normal"
    else:
        condition = "Wild"

    st.subheader(f"Forecast for {next_day['day']: %A, %B %d, %Y} (UTC)")

    left, middle, right = st.columns(3)

    left.metric("Predicted volatility", f"{forecast:.2%}", border=True)
    middle.metric("Likely range", f"{next_day['likely_low']:.1%} to {next_day["likely_high"]:.1%}", border=True)
    right.metric("Compared with the last 30 days", condition, border=True)

    st.caption(
        f"Yesterday: {last_day['actual_volatility']:.2%}. The range is right about 8 times out of 10."
    )   

def show_forecast_vs_actual(predictions):
    # section 2: forecast vs. actual volatility movement
    st.subheader("Forecast vs. Reality")

    choices = {
        "Last 30 days": 30,
        "Last 90 days": 90,
        "Last year": 365,
        "Since 2025": len(predictions)
    }

    choice = st.radio("Period", choices, index=1, horizontal=True, label_visibility="collapsed")

    shown = predictions. tail(choices[choice])

    lines = shown.rename(columns={"actual_volatility": "Actual", "predicted_volatility": "Forecast"})

    # wants one row per point, thus put two columns under each other
    lines = lines.melt(id_vars="day", value_vars=["Actual", "Forecast"], var_name="line", value_name="volatility")
    lines = lines.dropna()

    time_axis = alt.X("day:T", title=None, axis=alt.Axis(format="%b %d, %Y", tickCount=6))

    likely_range = alt.Chart(shown).mark_area(color=FORECAST_COLOR, opacity=0.15).encode(
        x=time_axis,
        y=alt.Y("likely_low:Q", title="Daily BTCUSDT Volatility", axis=alt.Axis(format=".0%")),
        y2="likely_high:Q",
    )

    colors = alt.Scale(domain=["Actual", "Forecast"], range=[ACTUAL_COLOR, FORECAST_COLOR])

    both_lines = alt.Chart(lines).mark_line(strokeWidth=2).encode(
        x=time_axis,
        y="volatility:Q",
        color=alt.Color("line:N", scale=colors, title=None, legend=alt.Legend(orient="top")),
    )

    # An invisible, wide bar for each day, so the tooltip is easy to hit
    hover = alt.Chart(shown).mark_rule(strokeWidth=12, opacity=0).encode(
        x=time_axis,
        tooltip=[
            alt.Tooltip("day:T", title="Day", format="%b %d, %Y"),
            alt.Tooltip("predicted_volatility:Q", title="Forecast", format=".2%"),
            alt.Tooltip("actual_volatility:Q", title="Actual", format=".2%"),
            alt.Tooltip("likely_low:Q", title="Likely low", format=".2%"),
            alt.Tooltip("likely_high:Q", title="Likely high", format=".2%"),
        ],
    )

    st.altair_chart(likely_range + both_lines + hover, width="stretch")
    st.caption("Shaded: likely range. The model never trained on these days.")


def show_model_quality(finished_days):
    # section 3: display the average error of the model, 7-day average (lowest simple guess error), and % improvement

    actual = finished_days["actual_volatility"]
    model_error = typical_error(actual, finished_days["predicted_volatility"])
    avg_error = typical_error(actual, finished_days["average_7_days"])
    improvement = 1 - (model_error / avg_error)

    st.subheader("Improvement of Next-day Volatility Prediction")

    left, middle, right = st.columns(3)

    left.metric("Model Error", f"{model_error:.3f}")
    middle.metric("7-day Average Error", f"{avg_error:.3f}")
    right.metric("Model Improvement", f"{improvement:.0%}")

    st.caption(
        f"{len(finished_days)} days since January 2025. Lower error is better."
    )


def build_equation(weights):
    # build the equation of the fitted model as LaTex equation, using resulting weights

    weight_of = dict(zip(weights["feature"], weights["weight"]))
    equation = r"\begin{aligned} \ln \hat{\sigma} =\ & " + f"{weight_of['intercept']:.3f}"

    for position, (feature, (symbol, _)) in enumerate(FEATURE_NAMES.items()):
        
        if position > 0 and position % 3 == 0:
            equation  += r" \\ & "

        equation += f" {weight_of[feature]:+.3f} \\, {symbol}"

    return equation + r" \end{aligned}"

def show_model(weights, finished_days):
    # section 4: display the equation, what each feature does, and how well it fits

    st.subheader("Linear Regression Model")
    st.latex(build_equation(weights))
    st.caption("σ: daily volatility. Bar: average. Sat, Sun, Mon: 1 on that day, otherwise 0.")
    st.caption("Fitted with ordinary least squares on September 2017 to December 2024.")

    left, right = st.columns(2)

    with left:
        st.markdown("**Each Feature's Effect on the Forecast**")

        effects = weights[weights["feature"] != "intercept"].copy()
        effects["name"] = [FEATURE_NAMES[feature][1] for feature in effects["feature"]]

        bars = alt.Chart(effects).mark_bar(size=16, color=ACTUAL_COLOR).encode(
            x=alt.X("effect:Q", title="Change in the forecast", axis=alt.Axis(format="+.0%")),
            y=alt.Y("name:N", title=None, sort=None, axis=alt.Axis(labelLimit=200)),
            tooltip=[
                alt.Tooltip("name:N", title="Feature"),
                alt.Tooltip("weight:Q", title="Weight", format="+.3f"),
                alt.Tooltip("effect:Q", title="Effect", format="+.1%"),
            ],
        )

        st.altair_chart(bars.properties(height=340), width="stretch")
        st.caption(
            "Weekdays: compared with Tuesday to Friday. Others: effect of a one standard deviation rise."
        )

    with right:
        st.markdown("**Forecast vs. Actual since 2025**")

        # both axes use a log scale, the model works on that scale
        lowest = finished_days[["predicted_volatility", "actual_volatility"]].min().min()
        highest = finished_days[["predicted_volatility", "actual_volatility"]].max().max()

        ticks = [0.005, 0.01, 0.02, 0.05, 0.1]
        scale = alt.Scale(type="log", domain=[lowest, highest], nice=False)
        axis = alt.Axis(format=".1%", values=ticks)

        dots= alt.Chart(finished_days).mark_circle(size=45, opacity=0.4, color=ACTUAL_COLOR).encode(
            x=alt.X("predicted_volatility:Q", title="Forecast", scale=scale, axis=axis),
            y=alt.Y("actual_volatility:Q", title="Actual", scale=scale, axis=axis),
            tooltip=[
                alt.Tooltip("day:T", title="Day", format="%b %d, %Y"),
                alt.Tooltip("predicted_volatility:Q", title="Forecast", format=".2%"),
                alt.Tooltip("actual_volatility:Q", title="Actual", format=".2%"),
            ],
        )

        corners = pd.DataFrame({"both": [lowest, highest]})
        perfect = alt.Chart(corners).mark_line(color=FORECAST_COLOR, strokeWidth=2).encode(x="both:Q", y="both:Q")

        st.altair_chart((dots + perfect).properties(height=340), width="stretch")
        st.caption("Orange line: perfect forecast. Dots above it: wilder than predicted.")

def main():
    st.set_page_config(page_title="BTC Volatility Forecast", layout="wide")

    predictions = load_predictions()
    weights = load_weights()

    finished_days = predictions[predictions["actual_volatility"].notna()]
    # last row
    next_day = predictions.iloc[-1]

    st.title("Bitcoin Volatility Forecast")
    st.write("Predict the magnitude of BTC volatility not direction.")
    forecast_tab, model_tab = st.tabs(["Forecast", "Model"])

    with forecast_tab:
        show_next_forecast(finished_days, next_day)
        show_forecast_vs_actual(predictions)

    with model_tab:
        show_model_quality(finished_days)
        show_model(weights, finished_days)

if __name__ == "__main__":
    main()
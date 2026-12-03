"""
FoodFusion ERP — AI Model Training & Evaluation Script
Trains:
1. Demand Forecasting models (Baseline Moving Avg, RandomForestRegressor, XGBRegressor)
2. Customer Sentiment NLP model (TF-IDF + LogisticRegression)
Saves trained artifacts to ai_engine/models/ and evaluation metrics to ai_engine/reports/model_evaluation.json.
"""
from datetime import datetime, timezone
import json
from pathlib import Path
import joblib
import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestRegressor
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, f1_score, mean_absolute_error, mean_squared_error, r2_score
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline
from xgboost import XGBRegressor

BASE_DIR = Path(__file__).resolve().parent.parent
MODELS_DIR = BASE_DIR / "models"
REPORTS_DIR = BASE_DIR / "reports"
MODELS_DIR.mkdir(parents=True, exist_ok=True)
REPORTS_DIR.mkdir(parents=True, exist_ok=True)


def generate_synthetic_demand_dataset(n_days: int = 120) -> pd.DataFrame:
    """Generates a clearly-labeled synthetic restaurant demand dataset for baseline training."""
    rng = np.random.default_rng(42)
    rows = []
    categories = [0, 1, 2]  # 0: Bowls, 1: Pizza/Pasta, 2: Ramen/Grill
    for day in range(n_days):
        dow = day % 7  # 0=Mon .. 6=Sun
        is_weekend = 1 if dow >= 4 else 0
        month_sin = np.sin(2 * np.pi * (day % 30) / 30.0)
        for hour in [12, 13, 19, 20, 21]:
            is_dinner = 1 if hour >= 18 else 0
            for cat in categories:
                base = 12 + (5 * is_weekend) + (4 * is_dinner) + (3 if cat == 0 else 1)
                seasonal = 2.5 * month_sin
                noise = rng.normal(0, 1.8)
                qty = max(1, int(round(base + seasonal + noise)))
                rows.append({
                    "day_of_week": dow,
                    "hour": hour,
                    "category_code": cat,
                    "is_weekend": is_weekend,
                    "is_dinner": is_dinner,
                    "month_sin": float(month_sin),
                    "rolling_7d_avg": float(base + seasonal * 0.6),
                    "quantity": qty,
                })
    return pd.DataFrame(rows)


def train_demand_models() -> dict:
    df = generate_synthetic_demand_dataset()
    feature_cols = [
        "day_of_week", "hour", "category_code", "is_weekend",
        "is_dinner", "month_sin", "rolling_7d_avg"
    ]
    X = df[feature_cols]
    y = df["quantity"]

    X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, random_state=42)

    # 1. Baseline: Rolling 7-day average
    y_pred_base = X_test["rolling_7d_avg"].values
    base_metrics = {
        "mae": round(float(mean_absolute_error(y_test, y_pred_base)), 3),
        "rmse": round(float(np.sqrt(mean_squared_error(y_test, y_pred_base))), 3),
        "r2": round(float(r2_score(y_test, y_pred_base)), 3),
    }

    # 2. Random Forest
    rf = RandomForestRegressor(n_estimators=120, max_depth=8, random_state=42)
    rf.fit(X_train, y_train)
    y_pred_rf = rf.predict(X_test)
    rf_metrics = {
        "mae": round(float(mean_absolute_error(y_test, y_pred_rf)), 3),
        "rmse": round(float(np.sqrt(mean_squared_error(y_test, y_pred_rf))), 3),
        "r2": round(float(r2_score(y_test, y_pred_rf)), 3),
    }

    # 3. XGBoost
    xgb = XGBRegressor(n_estimators=120, max_depth=5, learning_rate=0.08, random_state=42)
    xgb.fit(X_train, y_train)
    y_pred_xgb = xgb.predict(X_test)
    xgb_metrics = {
        "mae": round(float(mean_absolute_error(y_test, y_pred_xgb)), 3),
        "rmse": round(float(np.sqrt(mean_squared_error(y_test, y_pred_xgb))), 3),
        "r2": round(float(r2_score(y_test, y_pred_xgb)), 3),
    }

    joblib.dump(rf, MODELS_DIR / "demand_rf.joblib")
    joblib.dump(xgb, MODELS_DIR / "demand_xgb.joblib")

    return {
        "dataset_rows": len(df),
        "train_rows": len(X_train),
        "test_rows": len(X_test),
        "is_synthetic_baseline": True,
        "models": {
            "baseline_rolling_avg": base_metrics,
            "random_forest": rf_metrics,
            "xgboost": xgb_metrics,
        },
    }


def train_sentiment_model() -> dict:
    samples = [
        ("The food was extraordinary, arrived hot and packed neatly!", "POSITIVE"),
        ("Best ramen broth in the city, fast delivery and fresh toppings.", "POSITIVE"),
        ("Delicious butter chicken and soft garlic naan, loved it.", "POSITIVE"),
        ("Super quick delivery and amazing flavors, will order again.", "POSITIVE"),
        ("Fresh ingredients, generous portion, great value.", "POSITIVE"),
        ("Loved the sourdough crust and fresh basil.", "POSITIVE"),
        ("Fantastic taste, warm packaging, and courteous delivery partner.", "POSITIVE"),
        ("Crispy katsu and rich curry, truly awesome meal.", "POSITIVE"),
        ("Everything was fresh, flavorful, and delivered on time.", "POSITIVE"),
        ("Outstanding quality and presentation, highly recommend!", "POSITIVE"),
        ("Great portion size and rich spices, loved every bite.", "POSITIVE"),
        ("Hot, tasty, and perfectly cooked.", "POSITIVE"),
        ("Food tasted okay, delivery took slightly longer than expected.", "NEUTRAL"),
        ("Average meal, portion size was decent.", "NEUTRAL"),
        ("It was fine, nothing special but arrived on time.", "NEUTRAL"),
        ("Packaging was okay, taste was standard.", "NEUTRAL"),
        ("Decent food, neither great nor bad.", "NEUTRAL"),
        ("Acceptable quality for the price, normal delivery time.", "NEUTRAL"),
        ("Okay experience, might try another dish next time.", "NEUTRAL"),
        ("Standard flavors, arrived warm enough.", "NEUTRAL"),
        ("Fairly average, nothing stood out.", "NEUTRAL"),
        ("Portion was fine, spice level was mild.", "NEUTRAL"),
        ("Pizza arrived lukewarm and the crust was soggy.", "NEGATIVE"),
        ("Terrible experience, order was cold and very late.", "NEGATIVE"),
        ("Missing items and the food tasted stale.", "NEGATIVE"),
        ("Way too salty and spilled inside the bag.", "NEGATIVE"),
        ("Worst delivery ever, took over an hour and arrived cold.", "NEGATIVE"),
        ("Overpriced and bland, would not recommend.", "NEGATIVE"),
        ("Food was burnt and completely inedible.", "NEGATIVE"),
        ("Very disappointed, wrong order delivered and cold.", "NEGATIVE"),
        ("Soggy fries, leaking container, awful service.", "NEGATIVE"),
        ("Rude delivery and stale bread, never ordering again.", "NEGATIVE"),
    ]
    df = pd.DataFrame(samples, columns=["text", "label"])
    X_train, X_test, y_train, y_test = train_test_split(
        df["text"], df["label"], test_size=0.25, random_state=42, stratify=df["label"]
    )
    pipe = Pipeline([
        ("tfidf", TfidfVectorizer(ngram_range=(1, 2), stop_words="english")),
        ("clf", LogisticRegression(max_iter=500)),
    ])
    pipe.fit(X_train, y_train)
    preds = pipe.predict(X_test)
    acc = round(float(accuracy_score(y_test, preds)), 3)
    f1 = round(float(f1_score(y_test, preds, average="weighted")), 3)

    joblib.dump(pipe, MODELS_DIR / "sentiment_nlp.joblib")
    return {
        "corpus_size": len(df),
        "accuracy": acc,
        "weighted_f1": f1,
        "is_synthetic_baseline": True,
    }


def main():
    demand_report = train_demand_models()
    sentiment_report = train_sentiment_model()
    report = {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "note": "Metrics computed on held-out test splits of the training dataset. Live production metrics require accumulating real restaurant order volume.",
        "demand_forecasting": demand_report,
        "sentiment_analysis": sentiment_report,
    }
    with open(REPORTS_DIR / "model_evaluation.json", "w", encoding="utf-8") as f:
        json.dump(report, f, indent=2)
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()

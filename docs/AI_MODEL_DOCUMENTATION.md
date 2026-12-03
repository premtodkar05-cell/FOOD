# AI Model Documentation — FoodFusion ERP

The AI Intelligence Engine (`ai_engine/`) runs as an independent FastAPI service on port `8001`.

## Models & Features

1. **Food Demand Forecasting** (`scripts/train_models.py`)
   - Features: `day_of_week`, `hour`, `category_code`, `is_weekend`, `is_dinner`, `month_sin`, `rolling_7d_avg`.
   - Models evaluated on a 1,800-row synthetic baseline dataset (1,440 train / 360 test):
     - Rolling Average Baseline: MAE `1.571`, RMSE `1.969`, R² `0.771`
     - Random Forest Regressor: MAE `1.549`, RMSE `1.960`, R² `0.773`
     - XGBoost Regressor: MAE `1.561`, RMSE `1.970`, R² `0.770`
   - *Note*: Clearly labeled as `is_synthetic_baseline: true` until production order volume is accumulated.

2. **Food Recommendation**
   - Popularity baseline + user-item co-occurrence collaborative filtering when sufficient customer history exists.

3. **Food Waste Prediction & Expiry Risk Detection**
   - Compares current stock against projected consumption before `expiry_date` to estimate potential excess, waste cost, and recommended purchase order quantities.
   - Flags `CRITICAL` (`<= 2 days`) and `WARNING` (`3-5 days`) expiry risks.

4. **Customer Sentiment Analysis**
   - TF-IDF (`ngram_range=(1,2)`) + Logistic Regression trained on labeled restaurant review text (`sentiment_nlp.joblib`).

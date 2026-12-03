from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)


def test_ai_health():
    res = client.get("/health")
    assert res.status_code == 200
    data = res.json()
    assert data["status"] == "healthy"
    assert data["models_loaded"]["demand_xgb"] is True
    assert data["models_loaded"]["demand_rf"] is True
    assert data["models_loaded"]["sentiment_nlp"] is True


def test_sentiment_prediction():
    res = client.post("/predict/sentiment", json={"text": "Amazing food, hot and delicious!"})
    assert res.status_code == 200
    assert res.json()["sentiment"] in ("POSITIVE", "NEUTRAL", "NEGATIVE")


def test_overview_prediction():
    res = client.post(
        "/predict/overview",
        json={
            "orders": [
                {
                    "order_id": 1,
                    "customer_id": 7,
                    "items": [{"food_item_id": 1, "item_name": "Butter Chicken", "quantity": 2}],
                }
            ],
            "ingredients": [
                {
                    "id": 1,
                    "name": "Artisan Paneer",
                    "unit": "kg",
                    "current_stock": 8.0,
                    "reorder_level": 10.0,
                    "unit_cost": 9.2,
                    "expiry_date": "2026-12-05",
                }
            ],
            "reviews": [{"id": 1, "rating": 5, "comment": "Fantastic taste and fast delivery!"}],
        },
    )
    assert res.status_code == 200
    data = res.json()
    assert len(data["demand_forecast"]) == 7
    assert "recommendations" in data
    assert "waste_analysis" in data
    assert "expiry_risks" in data
    assert "sentiment_summary" in data

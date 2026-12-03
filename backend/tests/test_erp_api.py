from fastapi.testclient import TestClient
from app.main import app
from app.db.seed import seed_database

seed_database()
client = TestClient(app)


def _login(email: str) -> str:
    res = client.post("/api/v1/auth/login", json={"email": email, "password": "FoodFusion@2026"})
    assert res.status_code == 200, res.text
    return res.json()["access_token"]


def test_health():
    res = client.get("/health")
    assert res.status_code == 200
    assert res.json()["status"] == "healthy"


def test_auth_and_rbac_enforcement():
    cust_token = _login("customer@foodfusion.erp")
    # Customer cannot access super_admin or restaurant_admin dashboard
    res = client.get("/api/v1/admin/dashboard", headers={"Authorization": f"Bearer {cust_token}"})
    assert res.status_code == 403

    # Super admin can access dashboard
    admin_token = _login("superadmin@foodfusion.erp")
    res = client.get("/api/v1/admin/dashboard", headers={"Authorization": f"Bearer {admin_token}"})
    assert res.status_code == 200
    data = res.json()
    assert "kpis" in data
    assert data["kpis"]["active_restaurants"] >= 3


def test_order_lifecycle_and_transactional_inventory():
    cust_token = _login("customer@foodfusion.erp")
    chef_token = _login("chef@saffronember.com")
    owner_token = _login("owner@saffronember.com")
    driver_token = _login("driver@foodfusion.erp")

    # Check initial stock of Chicken Thighs (ingredient id 1)
    ing_before = client.get(
        "/api/v1/inventory/ingredients?restaurant_id=1",
        headers={"Authorization": f"Bearer {owner_token}"},
    ).json()
    chicken_before = next(i for i in ing_before if "Chicken Thighs" in i["name"])["current_stock"]

    # Place order for Smoked Butter Chicken Bowl (food_item_id=1, qty=2)
    order_res = client.post(
        "/api/v1/orders",
        headers={"Authorization": f"Bearer {cust_token}"},
        json={
            "restaurant_id": 1,
            "delivery_address": "742 Evergreen Terrace, SF",
            "payment_method": "CARD_SANDBOX",
            "items": [{"food_item_id": 1, "quantity": 2}],
        },
    )
    assert order_res.status_code == 201, order_res.text
    order = order_res.json()
    assert order["status"] == "NEW"
    assert order["invoice_number"].startswith("INV-")

    oid = order["id"]
    # Kitchen transitions: NEW -> ACCEPTED -> PREPARING -> READY
    for st in ("ACCEPTED", "PREPARING", "READY"):
        r = client.patch(
            f"/api/v1/orders/{oid}/status",
            headers={"Authorization": f"Bearer {chef_token}"},
            json={"status": st},
        )
        assert r.status_code == 200, r.text
        assert r.json()["status"] == st

    # Delivery partner accepts, picks up, and delivers
    dels = client.get("/api/v1/delivery/orders", headers={"Authorization": f"Bearer {driver_token}"}).json()
    target_del = next(d for d in dels if d["order_id"] == oid)
    assert client.post(f"/api/v1/delivery/{target_del['id']}/accept", headers={"Authorization": f"Bearer {driver_token}"}).status_code == 200
    assert client.post(f"/api/v1/delivery/{target_del['id']}/pickup", headers={"Authorization": f"Bearer {driver_token}"}).status_code == 200
    assert client.post(f"/api/v1/delivery/{target_del['id']}/deliver", headers={"Authorization": f"Bearer {driver_token}"}).status_code == 200

    # Verify Chicken Thighs stock decreased by 2 * 0.220 = 0.440 kg
    ing_after = client.get(
        "/api/v1/inventory/ingredients?restaurant_id=1",
        headers={"Authorization": f"Bearer {owner_token}"},
    ).json()
    chicken_after = next(i for i in ing_after if "Chicken Thighs" in i["name"])["current_stock"]
    assert round(chicken_before - chicken_after, 3) == 0.44


def test_negative_stock_protection():
    owner_token = _login("owner@saffronember.com")
    res = client.post(
        "/api/v1/inventory/ingredients/1/adjust",
        headers={"Authorization": f"Bearer {owner_token}"},
        json={"transaction_type": "WASTAGE", "quantity": 99999, "override_negative_stock": False},
    )
    assert res.status_code == 409

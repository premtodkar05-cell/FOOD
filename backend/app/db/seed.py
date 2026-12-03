from datetime import date, datetime, timedelta, timezone
from decimal import Decimal
import random
from sqlalchemy.orm import Session

from app.core.security import hash_password
from app.db.session import SessionLocal
from app.models import (
    Role, Permission, User, CustomerAddress, Wishlist,
    Restaurant, RestaurantStaff, FoodCategory, FoodItem, FoodImage,
    Order, OrderItem, Payment, Invoice, KitchenOrder,
    Supplier, Ingredient, Recipe, RecipeIngredient, InventoryTransaction,
    PurchaseOrder, PurchaseOrderItem,
    DeliveryPartner, Delivery, Employee, Attendance, Shift, Payroll,
    Expense, Review, Notification, AuditLog,
)


def seed_database(db: Session | None = None) -> None:
    own_session = db is None
    if own_session:
        db = SessionLocal()

    try:
        if db.query(Role).first() is not None:
            print("Database already seeded. Skipping.")
            return

        now = datetime.now(timezone.utc)
        today = date.today()

        # 1. Roles & Permissions
        perms_data = [
            ("orders:read", "View orders"),
            ("orders:write", "Create and update orders"),
            ("menu:manage", "Manage restaurant menus and pricing"),
            ("kitchen:manage", "Manage kitchen display queue"),
            ("inventory:manage", "Manage inventory and purchase orders"),
            ("inventory:override", "Override negative stock restrictions"),
            ("finance:manage", "Manage invoices, payments, expenses, payroll"),
            ("employees:manage", "Manage employees, attendance, and shifts"),
            ("delivery:manage", "Manage delivery assignments and status"),
            ("platform:admin", "Full super administrator platform access"),
        ]
        perms = {code: Permission(code=code, description=desc) for code, desc in perms_data}
        db.add_all(perms.values())
        db.flush()

        role_defs = {
            "customer": ["orders:read", "orders:write"],
            "restaurant_admin": [
                "orders:read", "orders:write", "menu:manage", "kitchen:manage",
                "inventory:manage", "inventory:override", "finance:manage", "employees:manage"
            ],
            "kitchen_staff": ["orders:read", "kitchen:manage"],
            "delivery_partner": ["orders:read", "delivery:manage"],
            "super_admin": [code for code, _ in perms_data],
        }
        roles = {}
        for rname, pcodes in role_defs.items():
            role = Role(name=rname, description=f"{rname.replace('_', ' ').title()} role")
            role.permissions = [perms[c] for c in pcodes]
            db.add(role)
            roles[rname] = role
        db.flush()

        # 2. Users (Demo Accounts)
        pw = hash_password("FoodFusion@2026")
        users_spec = [
            ("superadmin@foodfusion.erp", "Aarav Mehta", "+1-555-0100", "super_admin"),
            ("owner@saffronember.com", "Priya Sharma", "+1-555-0101", "restaurant_admin"),
            ("owner@urbanhearth.com", "Liam O'Connor", "+1-555-0102", "restaurant_admin"),
            ("chef@saffronember.com", "Marco Rossi", "+1-555-0103", "kitchen_staff"),
            ("driver@foodfusion.erp", "Devon Brooks", "+1-555-0104", "delivery_partner"),
            ("driver2@foodfusion.erp", "Sofia Chen", "+1-555-0105", "delivery_partner"),
            ("customer@foodfusion.erp", "Elena Rostova", "+1-555-0106", "customer"),
            ("alex.rivera@example.com", "Alex Rivera", "+1-555-0107", "customer"),
            ("maya.lin@example.com", "Maya Lin", "+1-555-0108", "customer"),
        ]
        users = {}
        for email, name, phone, rname in users_spec:
            u = User(
                email=email,
                full_name=name,
                phone=phone,
                password_hash=pw,
                role_id=roles[rname].id,
                is_active=True,
            )
            db.add(u)
            users[email] = u
        db.flush()

        # Customer Addresses
        db.add_all([
            CustomerAddress(
                user_id=users["customer@foodfusion.erp"].id,
                label="Home",
                street="742 Evergreen Terrace, Apt 4B",
                city="San Francisco",
                state="CA",
                postal_code="94107",
                is_default=True,
            ),
            CustomerAddress(
                user_id=users["customer@foodfusion.erp"].id,
                label="Office",
                street="450 Mission Street, Floor 12",
                city="San Francisco",
                state="CA",
                postal_code="94105",
                is_default=False,
            ),
            CustomerAddress(
                user_id=users["alex.rivera@example.com"].id,
                label="Home",
                street="1200 Market Street",
                city="San Francisco",
                state="CA",
                postal_code="94102",
                is_default=True,
            ),
        ])

        # 3. Restaurants
        r1 = Restaurant(
            name="Saffron & Ember",
            slug="saffron-and-ember",
            description="Contemporary wood-fired Indian & fusion kitchen with craft bowls and artisan breads.",
            cuisine_type="Modern Indian",
            address="318 Valencia Street",
            city="San Francisco",
            phone="+1-555-2001",
            email="hello@saffronember.com",
            image_url="https://images.unsplash.com/photo-1517248135467-4c7edcad34c4?w=900&q=80",
            rating=4.8,
            delivery_time_mins=25,
            min_order_amount=Decimal("12.00"),
            owner_id=users["owner@saffronember.com"].id,
        )
        r2 = Restaurant(
            name="Urban Hearth Bistro",
            slug="urban-hearth-bistro",
            description="Farm-to-table sourdough pizzas, roasted seasonal plates, and handmade pasta.",
            cuisine_type="Italian & Bistro",
            address="882 Polk Street",
            city="San Francisco",
            phone="+1-555-2002",
            email="hello@urbanhearth.com",
            image_url="https://images.unsplash.com/photo-1555396273-367ea4eb4db5?w=900&q=80",
            rating=4.7,
            delivery_time_mins=30,
            min_order_amount=Decimal("15.00"),
            owner_id=users["owner@urbanhearth.com"].id,
        )
        r3 = Restaurant(
            name="Kobe Street Kitchen",
            slug="kobe-street-kitchen",
            description="Precision ramen, crispy katsu sandos, and wok-charred street rice bowls.",
            cuisine_type="Japanese",
            address="510 Clement Street",
            city="San Francisco",
            phone="+1-555-2003",
            email="hello@kobestreet.com",
            image_url="https://images.unsplash.com/photo-1552566626-52f8b828add9?w=900&q=80",
            rating=4.9,
            delivery_time_mins=22,
            min_order_amount=Decimal("14.00"),
            owner_id=users["owner@saffronember.com"].id,
        )
        db.add_all([r1, r2, r3])
        db.flush()

        db.add_all([
            RestaurantStaff(restaurant_id=r1.id, user_id=users["owner@saffronember.com"].id, staff_role="manager"),
            RestaurantStaff(restaurant_id=r1.id, user_id=users["chef@saffronember.com"].id, staff_role="chef"),
            RestaurantStaff(restaurant_id=r2.id, user_id=users["owner@urbanhearth.com"].id, staff_role="manager"),
        ])

        # 4. Categories & Food Items
        categories_spec = [
            (r1.id, "Signature Bowls", 1),
            (r1.id, "Wood-Fired Grill", 2),
            (r1.id, "Artisan Breads & Sides", 3),
            (r2.id, "Sourdough Pizzas", 1),
            (r2.id, "Handmade Pasta", 2),
            (r3.id, "Ramen & Broth", 1),
            (r3.id, "Donburi & Katsu", 2),
        ]
        cats = {}
        for rid, cname, sorder in categories_spec:
            c = FoodCategory(restaurant_id=rid, name=cname, sort_order=sorder)
            db.add(c)
            cats[(rid, cname)] = c
        db.flush()

        items_spec = [
            (r1.id, "Signature Bowls", "Smoked Butter Chicken Bowl", "Charred tandoori chicken in velvety tomato-fenugreek makhani sauce over saffron basmati.", "18.50", 18, False, True, 680, "https://images.unsplash.com/photo-1603894584373-5ac82b2ae398?w=800&q=80"),
            (r1.id, "Signature Bowls", "Paneer Tikka Masala Bowl", "Grilled cottage cheese cubes, roasted peppers, spiced masala, and jeera rice.", "16.50", 16, True, True, 610, "https://images.unsplash.com/photo-1565557623262-b51c2513a641?w=800&q=80"),
            (r1.id, "Wood-Fired Grill", "Charred Lamb Seekh Skewers", "Hand-minced lamb skewers with mint-coriander chutney and pickled shallots.", "21.00", 20, False, True, 540, "https://images.unsplash.com/photo-1544025162-d76694265947?w=800&q=80"),
            (r1.id, "Artisan Breads & Sides", "Truffle Garlic Naan", "Blistered tandoor flatbread brushed with roasted garlic butter and black truffle salt.", "6.50", 8, True, False, 320, "https://images.unsplash.com/photo-1601050690597-df0568f70950?w=800&q=80"),
            (r2.id, "Sourdough Pizzas", "Margherita Di Bufala", "48-hour fermented sourdough crust, San Marzano tomatoes, fresh mozzarella, basil.", "17.00", 15, True, True, 740, "https://images.unsplash.com/photo-1574071318508-1cdbab80d002?w=800&q=80"),
            (r2.id, "Sourdough Pizzas", "Hot Honey Pepperoni", "Crisp cup-and-char pepperoni, aged provolone, chili-infused wildflower honey.", "19.50", 16, False, True, 860, "https://images.unsplash.com/photo-1628840042765-356cda07504e?w=800&q=80"),
            (r2.id, "Handmade Pasta", "Wild Mushroom Tagliatelle", "Fresh egg ribbons tossed with porcini cream, thyme, and aged Parmigiano.", "20.50", 18, True, False, 690, "https://images.unsplash.com/photo-1473093295043-cdd812d0e601?w=800&q=80"),
            (r3.id, "Ramen & Broth", "Tonkotsu Black Garlic Ramen", "18-hour pork bone broth, chashu pork belly, ajitama egg, charred scallion.", "18.00", 14, False, True, 790, "https://images.unsplash.com/photo-1569718212165-3a8278d5f624?w=800&q=80"),
            (r3.id, "Donburi & Katsu", "Crispy Chicken Katsu Curry", "Panko-crusted chicken thigh, Japanese golden curry, steamed koshihikari rice.", "17.50", 15, False, True, 820, "https://images.unsplash.com/photo-1604908176997-125f25cc6f3d?w=800&q=80"),
        ]
        food_items = []
        for rid, cname, name, desc, price, prep, veg, feat, cal, img in items_spec:
            fi = FoodItem(
                restaurant_id=rid,
                category_id=cats[(rid, cname)].id,
                name=name,
                description=desc,
                price=Decimal(price),
                prep_time_mins=prep,
                is_vegetarian=veg,
                is_available=True,
                is_featured=feat,
                calories=cal,
                rating=round(random.uniform(4.5, 4.9), 1),
            )
            db.add(fi)
            db.flush()
            db.add(FoodImage(food_item_id=fi.id, image_url=img, is_primary=True))
            food_items.append(fi)
        db.flush()

        # Wishlist
        db.add(Wishlist(user_id=users["customer@foodfusion.erp"].id, food_item_id=food_items[0].id))

        # 5. Suppliers & Ingredients (with low-stock and approaching expiry items)
        sup1 = Supplier(
            restaurant_id=r1.id, name="Pacific Valley Produce", contact_person="Hannah Kim",
            email="orders@pacificvalley.com", phone="+1-555-3001", address="100 Produce Way, Oakland, CA", rating=Decimal("4.85")
        )
        sup2 = Supplier(
            restaurant_id=r1.id, name="Golden Gate Meats & Dairy", contact_person="Marcus Vance",
            email="supply@ggmeats.com", phone="+1-555-3002", address="420 Harbor Rd, SF, CA", rating=Decimal("4.70")
        )
        sup3 = Supplier(
            restaurant_id=r2.id, name="Bay Artisan Flour & Cheese", contact_person="Elena Conti",
            email="sales@bayartisan.com", phone="+1-555-3003", address="88 Pier St, SF, CA", rating=Decimal("4.90")
        )
        db.add_all([sup1, sup2, sup3])
        db.flush()

        ing_specs = [
            (r1.id, sup2.id, "Chicken Thighs (Boneless)", "Proteins", "kg", "45.000", "15.000", "7.50", today + timedelta(days=4)),
            (r1.id, sup2.id, "Artisan Paneer", "Dairy", "kg", "8.000", "10.000", "9.20", today + timedelta(days=2)),  # Low stock + expiry soon!
            (r1.id, sup1.id, "Saffron Basmati Rice", "Grains", "kg", "60.000", "20.000", "3.40", today + timedelta(days=180)),
            (r1.id, sup1.id, "San Marzano Tomato Puree", "Produce", "L", "32.000", "12.000", "4.10", today + timedelta(days=45)),
            (r1.id, sup2.id, "Cultured Butter", "Dairy", "kg", "5.500", "8.000", "8.80", today + timedelta(days=3)),  # Low stock + expiry soon!
            (r1.id, sup2.id, "Ground Lamb", "Proteins", "kg", "18.000", "8.000", "13.50", today + timedelta(days=5)),
            (r2.id, sup3.id, "00 Sourdough Flour", "Grains", "kg", "80.000", "25.000", "2.10", today + timedelta(days=120)),
            (r2.id, sup3.id, "Mozzarella di Bufala", "Dairy", "kg", "11.000", "12.000", "14.00", today + timedelta(days=2)),  # Low stock + expiry soon!
            (r3.id, sup2.id, "Pork Belly Chashu", "Proteins", "kg", "22.000", "10.000", "10.50", today + timedelta(days=4)),
        ]
        ingredients = []
        for rid, sid, name, cat, unit, stock, reorder, cost, exp in ing_specs:
            ing = Ingredient(
                restaurant_id=rid, supplier_id=sid, name=name, category=cat, unit=unit,
                current_stock=Decimal(stock), reorder_level=Decimal(reorder),
                unit_cost=Decimal(cost), expiry_date=exp,
            )
            db.add(ing)
            ingredients.append(ing)
        db.flush()

        # Recipes for Saffron & Ember items (to demonstrate transactional stock deduction)
        rec0 = Recipe(food_item_id=food_items[0].id, instructions="Marinate chicken, grill in tandoor, simmer in makhani.", yield_servings=1)
        rec1 = Recipe(food_item_id=food_items[1].id, instructions="Sear paneer cubes, fold into spiced tomato gravy.", yield_servings=1)
        rec2 = Recipe(food_item_id=food_items[2].id, instructions="Skewer spiced lamb and roast over wood embers.", yield_servings=1)
        db.add_all([rec0, rec1, rec2])
        db.flush()

        db.add_all([
            RecipeIngredient(recipe_id=rec0.id, ingredient_id=ingredients[0].id, quantity_required=Decimal("0.220")),
            RecipeIngredient(recipe_id=rec0.id, ingredient_id=ingredients[2].id, quantity_required=Decimal("0.180")),
            RecipeIngredient(recipe_id=rec0.id, ingredient_id=ingredients[3].id, quantity_required=Decimal("0.150")),
            RecipeIngredient(recipe_id=rec0.id, ingredient_id=ingredients[4].id, quantity_required=Decimal("0.040")),
            RecipeIngredient(recipe_id=rec1.id, ingredient_id=ingredients[1].id, quantity_required=Decimal("0.200")),
            RecipeIngredient(recipe_id=rec1.id, ingredient_id=ingredients[2].id, quantity_required=Decimal("0.180")),
            RecipeIngredient(recipe_id=rec1.id, ingredient_id=ingredients[3].id, quantity_required=Decimal("0.140")),
            RecipeIngredient(recipe_id=rec2.id, ingredient_id=ingredients[5].id, quantity_required=Decimal("0.250")),
        ])

        # Purchase Orders
        po1 = PurchaseOrder(
            restaurant_id=r1.id, supplier_id=sup2.id, po_number="PO-2026-001",
            status="PENDING", total_cost=Decimal("236.00"), expected_date=today + timedelta(days=1),
        )
        db.add(po1)
        db.flush()
        db.add_all([
            PurchaseOrderItem(purchase_order_id=po1.id, ingredient_id=ingredients[1].id, quantity=Decimal("15.000"), unit_cost=Decimal("9.20")),
            PurchaseOrderItem(purchase_order_id=po1.id, ingredient_id=ingredients[4].id, quantity=Decimal("11.136"), unit_cost=Decimal("8.80")),
        ])

        # 6. Delivery Partners
        dp1 = DeliveryPartner(
            user_id=users["driver@foodfusion.erp"].id, vehicle_type="E-Bike",
            vehicle_number="SF-EB-409", is_available=True, rating=Decimal("4.92"), total_deliveries=142,
        )
        dp2 = DeliveryPartner(
            user_id=users["driver2@foodfusion.erp"].id, vehicle_type="Scooter",
            vehicle_number="SF-SC-882", is_available=True, rating=Decimal("4.85"), total_deliveries=98,
        )
        db.add_all([dp1, dp2])
        db.flush()

        # 7. Historical + Active Orders (30 days of realistic data for Analytics & AI)
        customers = [
            users["customer@foodfusion.erp"],
            users["alex.rivera@example.com"],
            users["maya.lin@example.com"],
        ]
        random.seed(42)
        order_counter = 1001

        for days_ago in range(28, 0, -1):
            orders_today = random.randint(2, 4)
            for _ in range(orders_today):
                cust = random.choice(customers)
                fi = random.choice(food_items)
                qty = random.randint(1, 3)
                sub = fi.price * qty
                tax = (sub * Decimal("0.05")).quantize(Decimal("0.01"))
                dfee = Decimal("2.99")
                tot = sub + tax + dfee
                created_ts = now - timedelta(days=days_ago, hours=random.randint(1, 10))
                ord_obj = Order(
                    order_number=f"FF-{order_counter}",
                    customer_id=cust.id,
                    restaurant_id=fi.restaurant_id,
                    delivery_address="742 Evergreen Terrace, San Francisco, CA 94107",
                    status="DELIVERED",
                    priority="NORMAL",
                    subtotal=sub,
                    tax_amount=tax,
                    delivery_fee=dfee,
                    total_amount=tot,
                    created_at=created_ts,
                    updated_at=created_ts + timedelta(minutes=35),
                )
                db.add(ord_obj)
                db.flush()
                db.add(OrderItem(
                    order_id=ord_obj.id, food_item_id=fi.id, item_name=fi.name,
                    quantity=qty, unit_price=fi.price, total_price=sub,
                ))
                db.add(Payment(
                    order_id=ord_obj.id, payment_method="CARD_SANDBOX", payment_status="PAID",
                    amount=tot, transaction_ref=f"TXN-SBX-{order_counter}", paid_at=created_ts,
                ))
                db.add(Invoice(
                    order_id=ord_obj.id, invoice_number=f"INV-{order_counter}",
                    subtotal=sub, tax_rate=Decimal("5.00"), tax_amount=tax,
                    delivery_fee=dfee, total_amount=tot, issued_at=created_ts,
                ))
                db.add(KitchenOrder(
                    order_id=ord_obj.id, restaurant_id=fi.restaurant_id, status="DELIVERED",
                    priority="NORMAL", estimated_prep_mins=fi.prep_time_mins,
                    accepted_at=created_ts + timedelta(minutes=2),
                    started_at=created_ts + timedelta(minutes=4),
                    ready_at=created_ts + timedelta(minutes=18),
                    completed_at=created_ts + timedelta(minutes=20),
                    created_at=created_ts,
                ))
                db.add(Delivery(
                    order_id=ord_obj.id, partner_id=dp1.id if order_counter % 2 == 0 else dp2.id,
                    status="DELIVERED",
                    pickup_time=created_ts + timedelta(minutes=21),
                    delivered_time=created_ts + timedelta(minutes=36),
                    created_at=created_ts,
                ))
                order_counter += 1

        # Active live orders in various Kitchen / Delivery states
        live_specs = [
            ("NEW", "HIGH", food_items[0], 2),
            ("ACCEPTED", "NORMAL", food_items[1], 1),
            ("PREPARING", "RUSH", food_items[2], 2),
            ("READY", "NORMAL", food_items[4], 1),
        ]
        for st, prio, fi, qty in live_specs:
            sub = fi.price * qty
            tax = (sub * Decimal("0.05")).quantize(Decimal("0.01"))
            dfee = Decimal("2.99")
            tot = sub + tax + dfee
            ord_obj = Order(
                order_number=f"FF-{order_counter}",
                customer_id=users["customer@foodfusion.erp"].id,
                restaurant_id=fi.restaurant_id,
                delivery_address="742 Evergreen Terrace, Apt 4B, San Francisco, CA 94107",
                status=st,
                priority=prio,
                subtotal=sub,
                tax_amount=tax,
                delivery_fee=dfee,
                total_amount=tot,
                notes="Extra napkins please",
                created_at=now - timedelta(minutes=12),
            )
            db.add(ord_obj)
            db.flush()
            db.add(OrderItem(
                order_id=ord_obj.id, food_item_id=fi.id, item_name=fi.name,
                quantity=qty, unit_price=fi.price, total_price=sub,
            ))
            db.add(Payment(
                order_id=ord_obj.id, payment_method="CARD_SANDBOX", payment_status="PAID",
                amount=tot, transaction_ref=f"TXN-SBX-{order_counter}",
            ))
            db.add(Invoice(
                order_id=ord_obj.id, invoice_number=f"INV-{order_counter}",
                subtotal=sub, tax_rate=Decimal("5.00"), tax_amount=tax,
                delivery_fee=dfee, total_amount=tot,
            ))
            db.add(KitchenOrder(
                order_id=ord_obj.id, restaurant_id=fi.restaurant_id, status=st,
                priority=prio, estimated_prep_mins=fi.prep_time_mins,
                accepted_at=now - timedelta(minutes=9) if st != "NEW" else None,
                started_at=now - timedelta(minutes=6) if st in ("PREPARING", "READY") else None,
                ready_at=now - timedelta(minutes=1) if st == "READY" else None,
            ))
            if st == "READY":
                db.add(Delivery(order_id=ord_obj.id, status="UNASSIGNED"))
            order_counter += 1

        # 8. Employees, Attendance, Shifts, Payroll, Expenses
        emp1 = Employee(
            user_id=users["chef@saffronember.com"].id, restaurant_id=r1.id, employee_code="EMP-101",
            full_name="Marco Rossi", email="chef@saffronember.com", phone="+1-555-0103",
            designation="Executive Chef", department="Kitchen", base_salary=Decimal("5800.00"),
            hire_date=today - timedelta(days=420), performance_score=Decimal("4.80"),
        )
        emp2 = Employee(
            user_id=users["owner@saffronember.com"].id, restaurant_id=r1.id, employee_code="EMP-102",
            full_name="Priya Sharma", email="owner@saffronember.com", phone="+1-555-0101",
            designation="General Manager", department="Management", base_salary=Decimal("6500.00"),
            hire_date=today - timedelta(days=600), performance_score=Decimal("4.90"),
        )
        emp3 = Employee(
            restaurant_id=r1.id, employee_code="EMP-103",
            full_name="Kieran Patel", email="kieran@saffronember.com", phone="+1-555-0111",
            designation="Sous Chef", department="Kitchen", base_salary=Decimal("4200.00"),
            hire_date=today - timedelta(days=180), performance_score=Decimal("4.55"),
        )
        db.add_all([emp1, emp2, emp3])
        db.flush()

        db.add_all([
            Attendance(employee_id=emp1.id, work_date=today, status="PRESENT", check_in="09:00", check_out="17:30"),
            Attendance(employee_id=emp2.id, work_date=today, status="PRESENT", check_in="08:45", check_out="18:00"),
            Attendance(employee_id=emp3.id, work_date=today, status="LATE", check_in="09:25", check_out="17:45"),
            Shift(employee_id=emp1.id, restaurant_id=r1.id, shift_date=today, shift_name="Morning", start_time="09:00", end_time="17:00"),
            Shift(employee_id=emp3.id, restaurant_id=r1.id, shift_date=today, shift_name="Evening", start_time="14:00", end_time="22:00"),
            Payroll(employee_id=emp1.id, pay_period="2026-11", base_salary=Decimal("5800.00"), bonus=Decimal("300.00"), deductions=Decimal("150.00"), net_pay=Decimal("5950.00")),
            Payroll(employee_id=emp2.id, pay_period="2026-11", base_salary=Decimal("6500.00"), bonus=Decimal("500.00"), deductions=Decimal("200.00"), net_pay=Decimal("6800.00")),
            Expense(restaurant_id=r1.id, category="Ingredients", description="Weekly fresh produce & dairy restock", amount=Decimal("1420.00"), expense_date=today - timedelta(days=3)),
            Expense(restaurant_id=r1.id, category="Utilities", description="Commercial gas & electricity", amount=Decimal("680.00"), expense_date=today - timedelta(days=5)),
            Expense(restaurant_id=r1.id, category="Rent", description="Monthly kitchen space lease", amount=Decimal("3200.00"), expense_date=today - timedelta(days=10)),
        ])

        # 9. Reviews (for Sentiment Analysis)
        db.add_all([
            Review(customer_id=users["customer@foodfusion.erp"].id, restaurant_id=r1.id, rating=5, comment="The Smoked Butter Chicken Bowl was extraordinary, arrived hot and packed neatly!", sentiment="POSITIVE", sentiment_score=Decimal("0.9400")),
            Review(customer_id=users["alex.rivera@example.com"].id, restaurant_id=r1.id, rating=3, comment="Food tasted good overall, though delivery took slightly longer than expected.", sentiment="NEUTRAL", sentiment_score=Decimal("0.5100")),
            Review(customer_id=users["maya.lin@example.com"].id, restaurant_id=r2.id, rating=2, comment="Pizza arrived lukewarm and the crust was soggy.", sentiment="NEGATIVE", sentiment_score=Decimal("0.1400")),
            Review(customer_id=users["customer@foodfusion.erp"].id, restaurant_id=r3.id, rating=5, comment="Best Tonkotsu ramen broth in the city! Fast delivery and fresh toppings.", sentiment="POSITIVE", sentiment_score=Decimal("0.9600")),
        ])

        # 10. Notifications & Audit Log
        db.add_all([
            Notification(user_id=users["customer@foodfusion.erp"].id, title="Order Update", message="Your order from Saffron & Ember is being prepared.", category="ORDER"),
            Notification(user_id=users["owner@saffronember.com"].id, title="Low Stock Alert", message="Artisan Paneer (8.0 kg) is below reorder level (10.0 kg) and expires in 2 days.", category="INVENTORY"),
            AuditLog(user_id=users["superadmin@foodfusion.erp"].id, action="SYSTEM_SEED", entity_type="database", details={"mode": "demo_seed"}),
        ])

        db.commit()
        print("Seeded FoodFusion ERP database successfully.")
    finally:
        if own_session:
            db.close()


if __name__ == "__main__":
    seed_database()

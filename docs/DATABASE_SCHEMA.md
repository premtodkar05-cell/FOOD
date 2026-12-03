# Database Schema — FoodFusion ERP

Managed via SQLAlchemy 2.0 ORM (`backend/app/models/`) and Alembic migrations (`backend/alembic/`). Supports PostgreSQL 16+ in production/Docker and SQLite for zero-dependency local development.

## Core Tables (33 Tables)

- **Identity & RBAC**: `users`, `roles`, `permissions`, `role_permissions`, `customer_addresses`, `wishlists`
- **Restaurants & Menu**: `restaurants`, `restaurant_staff`, `food_categories`, `food_items`, `food_images`
- **Orders & Billing**: `orders`, `order_items`, `payments`, `invoices`, `kitchen_orders`
- **Inventory & Procurement**: `ingredients`, `recipes`, `recipe_ingredients`, `inventory_transactions`, `suppliers`, `purchase_orders`, `purchase_order_items`
- **Delivery**: `delivery_partners`, `deliveries`
- **HR & Payroll**: `employees`, `attendance`, `shifts`, `payroll`
- **Finance, Feedback, AI & Governance**: `expenses`, `reviews`, `notifications`, `ai_predictions`, `audit_logs`

## Integrity & Constraints
- Foreign keys enforced across all relational links (`PRAGMA foreign_keys=ON` enabled for SQLite; native in PostgreSQL).
- Check constraints: `orders.total_amount >= 0`, `order_items.quantity > 0`, `ingredients.current_stock >= 0`.
- Atomic transaction handling during order completion ensures `ingredients.current_stock` and `inventory_transactions` update together or roll back on insufficient stock.

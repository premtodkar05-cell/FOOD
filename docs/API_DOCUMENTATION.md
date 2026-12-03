# API Documentation — FoodFusion ERP

Interactive OpenAPI/Swagger documentation is available at `http://localhost:8000/docs` when the backend is running.

## Endpoint Groups (`/api/v1`)

| Prefix | Purpose | Auth |
| :--- | :--- | :--- |
| `/auth` | Register, login, refresh token, logout, `/me`, addresses, wishlist, notifications | Public (login/register) / JWT |
| `/restaurants` | Restaurant discovery, food catalog search/filters, categories, menu CRUD, reviews | Public (read) / Admin (write) |
| `/orders` | Checkout (with invoice + payment + kitchen ticket), order list, `/kitchen/queue`, `/{id}/status` | JWT + Role-based |
| `/inventory` | Ingredients, stock adjustments (with negative-stock guard), transactions, suppliers, POs, recipes | `restaurant_admin`, `kitchen_staff`, `super_admin` |
| `/finance` | Revenue summary (daily/weekly/monthly/P&L), invoices, refunds, expenses | `restaurant_admin`, `super_admin` |
| `/employees` | Staff directory, attendance, shifts, payroll runs | `restaurant_admin`, `super_admin` |
| `/delivery` | Partner profile, delivery queue, accept, pickup, deliver | `delivery_partner`, `super_admin` |
| `/admin` | Dashboard KPIs & charts, user management, RBAC roles, audit logs, AI insights proxy | `restaurant_admin`, `super_admin` |

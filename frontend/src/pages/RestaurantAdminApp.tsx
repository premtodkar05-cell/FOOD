import React, { useEffect, useState } from 'react';
import {
  BarChart, Bar, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer, LineChart, Line,
} from 'recharts';
import {
  AlertTriangle, BarChart3, Boxes, DollarSign, FileText, LayoutDashboard, ShoppingBag, Users, Utensils, BrainCircuit,
} from 'lucide-react';
import { AppShell, NavItem } from '../components/AppShell';
import { Badge, Button, Card, StatCard } from '../components/ui/Primitives';
import { apiRequest } from '../lib/api';

interface DashboardData {
  kpis: { total_revenue: number; total_orders: number; active_customers: number; active_restaurants: number };
  revenue_trend: { date: string; revenue: number; orders: number }[];
  top_dishes: { name: string; quantity: number; revenue: number }[];
  recent_orders: { id: number; order_number: string; customer_name: string; status: string; total_amount: number }[];
  inventory_alerts: { id: number; name: string; current_stock: number; reorder_level: number; unit: string; days_to_expiry?: number; alert_type: string }[];
  kitchen_status: Record<string, number>;
  delivery_performance: { total: number; delivered: number; in_progress: number; on_time_rate_pct: number };
  recent_reviews: { id: number; rating: number; comment: string; sentiment?: string }[];
}

export const RestaurantAdminApp: React.FC = () => {
  const [tab, setTab] = useState('dashboard');
  const [dash, setDash] = useState<DashboardData | null>(null);
  const [foods, setFoods] = useState<any[]>([]);
  const [orders, setOrders] = useState<any[]>([]);
  const [ingredients, setIngredients] = useState<any[]>([]);
  const [suppliers, setSuppliers] = useState<any[]>([]);
  const [pos, setPos] = useState<any[]>([]);
  const [finance, setFinance] = useState<any>(null);
  const [invoices, setInvoices] = useState<any[]>([]);
  const [expenses, setExpenses] = useState<any[]>([]);
  const [employees, setEmployees] = useState<any[]>([]);
  const [attendance, setAttendance] = useState<any[]>([]);
  const [aiData, setAiData] = useState<any>(null);
  const [feedbackMsg, setFeedbackMsg] = useState('');

  // Form states
  const [newFood, setNewFood] = useState({ name: '', price: '16.00', description: '', is_vegetarian: false });
  const [newExp, setNewExp] = useState({ category: 'Ingredients', description: '', amount: '', expense_date: new Date().toISOString().slice(0, 10) });
  const [newEmp, setNewEmp] = useState({ full_name: '', email: '', phone: '', designation: 'Line Cook', department: 'Kitchen', base_salary: '3800', hire_date: new Date().toISOString().slice(0, 10) });

  const loadAll = async () => {
    const [d, f, o, ing, sup, po, fin, inv, exp, emp, att, ai] = await Promise.all([
      apiRequest<DashboardData>('/admin/dashboard?restaurant_id=1'),
      apiRequest<any[]>('/restaurants/foods/catalog?restaurant_id=1&available_only=false'),
      apiRequest<any[]>('/orders?restaurant_id=1'),
      apiRequest<any[]>('/inventory/ingredients?restaurant_id=1'),
      apiRequest<any[]>('/inventory/suppliers?restaurant_id=1'),
      apiRequest<any[]>('/inventory/purchase-orders?restaurant_id=1'),
      apiRequest<any>('/finance/summary?restaurant_id=1'),
      apiRequest<any[]>('/finance/invoices?restaurant_id=1'),
      apiRequest<any[]>('/finance/expenses?restaurant_id=1'),
      apiRequest<any[]>('/employees?restaurant_id=1'),
      apiRequest<any[]>('/employees/attendance'),
      apiRequest<any>('/admin/ai-insights?restaurant_id=1'),
    ]);
    setDash(d); setFoods(f); setOrders(o); setIngredients(ing); setSuppliers(sup);
    setPos(po); setFinance(fin); setInvoices(inv); setExpenses(exp);
    setEmployees(emp); setAttendance(att); setAiData(ai);
  };

  useEffect(() => {
    loadAll();
  }, []);

  const toggleFoodAvailability = async (id: number, current: boolean) => {
    await apiRequest(`/restaurants/foods/${id}`, { method: 'PATCH', body: JSON.stringify({ is_available: !current }) });
    loadAll();
  };

  const handleAddFood = async (e: React.FormEvent) => {
    e.preventDefault();
    await apiRequest('/restaurants/1/foods', {
      method: 'POST',
      body: JSON.stringify({ ...newFood, price: Number(newFood.price) }),
    });
    setNewFood({ name: '', price: '16.00', description: '', is_vegetarian: false });
    setFeedbackMsg('Menu item added.');
    loadAll();
  };

  const adjustStock = async (ingId: number, type: 'STOCK_IN' | 'WASTAGE', qty: number) => {
    try {
      await apiRequest(`/inventory/ingredients/${ingId}/adjust`, {
        method: 'POST',
        body: JSON.stringify({ transaction_type: type, quantity: qty, notes: `Manual ${type.toLowerCase()}` }),
      });
      setFeedbackMsg(`Inventory updated (${type} ${qty}).`);
      loadAll();
    } catch (err: unknown) {
      setFeedbackMsg(err instanceof Error ? err.message : 'Stock adjustment failed');
    }
  };

  const receivePO = async (poId: number) => {
    await apiRequest(`/inventory/purchase-orders/${poId}/receive`, { method: 'POST' });
    setFeedbackMsg('Purchase Order received into stock.');
    loadAll();
  };

  const handleAddExpense = async (e: React.FormEvent) => {
    e.preventDefault();
    await apiRequest('/finance/expenses', {
      method: 'POST',
      body: JSON.stringify({ ...newExp, restaurant_id: 1, amount: Number(newExp.amount) }),
    });
    setNewExp({ category: 'Ingredients', description: '', amount: '', expense_date: new Date().toISOString().slice(0, 10) });
    loadAll();
  };

  const handleAddEmployee = async (e: React.FormEvent) => {
    e.preventDefault();
    await apiRequest('/employees', {
      method: 'POST',
      body: JSON.stringify({ ...newEmp, restaurant_id: 1, base_salary: Number(newEmp.base_salary) }),
    });
    setNewEmp({ full_name: '', email: '', phone: '', designation: 'Line Cook', department: 'Kitchen', base_salary: '3800', hire_date: new Date().toISOString().slice(0, 10) });
    loadAll();
  };

  const navItems: NavItem[] = [
    { id: 'dashboard', label: 'Dashboard', icon: <LayoutDashboard className="w-4 h-4" /> },
    { id: 'menu', label: 'Menu & Pricing', icon: <Utensils className="w-4 h-4" /> },
    { id: 'orders', label: 'Orders', icon: <ShoppingBag className="w-4 h-4" /> },
    { id: 'inventory', label: 'Inventory & POs', icon: <Boxes className="w-4 h-4" /> },
    { id: 'finance', label: 'Finance & Billing', icon: <DollarSign className="w-4 h-4" /> },
    { id: 'employees', label: 'Employees & HR', icon: <Users className="w-4 h-4" /> },
    { id: 'ai', label: 'AI Intelligence', icon: <BrainCircuit className="w-4 h-4" /> },
  ];

  return (
    <AppShell
      title="Restaurant ERP — Saffron & Ember"
      subtitle="Operations, Inventory, Finance, HR & AI Analytics"
      navItems={navItems}
      activeTab={tab}
      onTabChange={setTab}
    >
      {feedbackMsg && (
        <div className="mb-4 p-3 rounded-md bg-[#FFF3EC] border border-[#F7C9AE] text-[#222222] text-sm flex justify-between">
          <span>{feedbackMsg}</span>
          <button onClick={() => setFeedbackMsg('')} className="text-xs font-semibold">Dismiss</button>
        </div>
      )}

      {tab === 'dashboard' && dash && (
        <div className="space-y-6">
          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
            <StatCard label="Total Revenue" value={`$${dash.kpis.total_revenue.toLocaleString()}`} icon={<DollarSign className="w-4 h-4" />} />
            <StatCard label="Total Orders" value={dash.kpis.total_orders} icon={<ShoppingBag className="w-4 h-4" />} />
            <StatCard label="Active Customers" value={dash.kpis.active_customers} icon={<Users className="w-4 h-4" />} />
            <StatCard label="Delivery On-Time" value={`${dash.delivery_performance.on_time_rate_pct}%`} icon={<BarChart3 className="w-4 h-4" />} />
          </div>

          <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">
            <Card className="lg:col-span-8 p-5">
              <h3 className="text-sm font-semibold text-[#222222] mb-4">14-Day Revenue Overview</h3>
              <div className="h-64">
                <ResponsiveContainer width="100%" height="100%">
                  <BarChart data={dash.revenue_trend}>
                    <CartesianGrid strokeDasharray="3 3" stroke="#E5E5E5" />
                    <XAxis dataKey="date" tick={{ fontSize: 11, fill: '#777777' }} tickFormatter={(v) => v.slice(5)} />
                    <YAxis tick={{ fontSize: 11, fill: '#777777' }} />
                    <Tooltip />
                    <Bar dataKey="revenue" fill="#F26A21" radius={[3, 3, 0, 0]} />
                  </BarChart>
                </ResponsiveContainer>
              </div>
            </Card>

            <Card className="lg:col-span-4 p-5">
              <h3 className="text-sm font-semibold text-[#222222] mb-3 flex items-center gap-2">
                <AlertTriangle className="w-4 h-4 text-[#D89B20]" /> Inventory Alerts ({dash.inventory_alerts.length})
              </h3>
              <div className="space-y-2.5">
                {dash.inventory_alerts.map((al) => (
                  <div key={al.id} className="p-2.5 rounded border border-[#E5E5E5] bg-[#F7F7F5] text-xs">
                    <div className="flex justify-between font-semibold text-[#222222]">
                      <span>{al.name}</span>
                      <Badge tone={al.alert_type === 'EXPIRY_AND_LOW' ? 'error' : 'warning'}>{al.alert_type.replace(/_/g, ' ')}</Badge>
                    </div>
                    <p className="text-[#777777] mt-1">
                      Stock: {al.current_stock} {al.unit} (Reorder: {al.reorder_level})
                      {al.days_to_expiry !== undefined && ` · Expires in ${al.days_to_expiry}d`}
                    </p>
                  </div>
                ))}
              </div>
            </Card>
          </div>

          <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
            <Card className="p-5">
              <h3 className="text-sm font-semibold text-[#222222] mb-3">Top-Selling Dishes</h3>
              <div className="divide-y divide-[#E5E5E5]">
                {dash.top_dishes.map((d, idx) => (
                  <div key={idx} className="py-2.5 flex justify-between text-sm">
                    <span className="font-medium text-[#222222]">{d.name}</span>
                    <span className="text-[#777777]">{d.quantity} sold · <strong className="text-[#222222]">${d.revenue}</strong></span>
                  </div>
                ))}
              </div>
            </Card>

            <Card className="p-5">
              <h3 className="text-sm font-semibold text-[#222222] mb-3">Customer Feedback & Sentiment</h3>
              <div className="space-y-2.5">
                {dash.recent_reviews.map((r) => (
                  <div key={r.id} className="p-3 border border-[#E5E5E5] rounded text-xs">
                    <div className="flex justify-between mb-1">
                      <span className="font-semibold">★ {r.rating}/5</span>
                      <Badge tone={r.sentiment === 'POSITIVE' ? 'success' : r.sentiment === 'NEGATIVE' ? 'error' : 'neutral'}>
                        {r.sentiment || 'ANALYZED'}
                      </Badge>
                    </div>
                    <p className="text-[#777777]">{r.comment}</p>
                  </div>
                ))}
              </div>
            </Card>
          </div>
        </div>
      )}

      {tab === 'menu' && (
        <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">
          <Card className="lg:col-span-8 overflow-x-auto">
            <table className="w-full text-sm text-left">
              <thead className="bg-[#F7F7F5] border-b border-[#E5E5E5] text-xs uppercase text-[#777777]">
                <tr>
                  <th className="px-4 py-3">Dish</th>
                  <th className="px-4 py-3">Price</th>
                  <th className="px-4 py-3">Status</th>
                  <th className="px-4 py-3">Action</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-[#E5E5E5]">
                {foods.map((f) => (
                  <tr key={f.id}>
                    <td className="px-4 py-3 font-medium">{f.name}</td>
                    <td className="px-4 py-3">${f.price.toFixed(2)}</td>
                    <td className="px-4 py-3">
                      <Badge tone={f.is_available ? 'success' : 'error'}>{f.is_available ? 'Available' : 'Paused'}</Badge>
                    </td>
                    <td className="px-4 py-3">
                      <Button size="sm" variant="outline" onClick={() => toggleFoodAvailability(f.id, f.is_available)}>
                        Toggle
                      </Button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </Card>

          <Card className="lg:col-span-4 p-5">
            <h3 className="text-sm font-semibold mb-3">Add Menu Item</h3>
            <form onSubmit={handleAddFood} className="space-y-3">
              <input required placeholder="Dish Name" value={newFood.name} onChange={(e) => setNewFood({ ...newFood, name: e.target.value })} className="w-full px-3 py-2 text-sm border border-[#E5E5E5] rounded-md" />
              <input required type="number" step="0.01" placeholder="Price" value={newFood.price} onChange={(e) => setNewFood({ ...newFood, price: e.target.value })} className="w-full px-3 py-2 text-sm border border-[#E5E5E5] rounded-md" />
              <textarea placeholder="Description" value={newFood.description} onChange={(e) => setNewFood({ ...newFood, description: e.target.value })} className="w-full px-3 py-2 text-sm border border-[#E5E5E5] rounded-md" rows={2} />
              <label className="flex items-center gap-2 text-xs">
                <input type="checkbox" checked={newFood.is_vegetarian} onChange={(e) => setNewFood({ ...newFood, is_vegetarian: e.target.checked })} />
                Vegetarian Dish
              </label>
              <Button type="submit" className="w-full">Add to Menu</Button>
            </form>
          </Card>
        </div>
      )}

      {tab === 'orders' && (
        <Card className="overflow-x-auto">
          <table className="w-full text-sm text-left">
            <thead className="bg-[#F7F7F5] border-b border-[#E5E5E5] text-xs uppercase text-[#777777]">
              <tr>
                <th className="px-4 py-3">Order</th>
                <th className="px-4 py-3">Customer</th>
                <th className="px-4 py-3">Total</th>
                <th className="px-4 py-3">Status</th>
                <th className="px-4 py-3">Actions</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-[#E5E5E5]">
              {orders.map((o) => (
                <tr key={o.id}>
                  <td className="px-4 py-3 font-medium">{o.order_number}</td>
                  <td className="px-4 py-3 text-[#777777]">{o.customer_name}</td>
                  <td className="px-4 py-3 font-medium">${o.total_amount.toFixed(2)}</td>
                  <td className="px-4 py-3"><Badge tone="orange">{o.status}</Badge></td>
                  <td className="px-4 py-3 flex gap-2">
                    {o.status === 'NEW' && (
                      <>
                        <Button size="sm" onClick={async () => { await apiRequest(`/orders/${o.id}/status`, { method: 'PATCH', body: JSON.stringify({ status: 'ACCEPTED' }) }); loadAll(); }}>Accept</Button>
                        <Button size="sm" variant="danger" onClick={async () => { await apiRequest(`/orders/${o.id}/status`, { method: 'PATCH', body: JSON.stringify({ status: 'REJECTED' }) }); loadAll(); }}>Reject</Button>
                      </>
                    )}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </Card>
      )}

      {tab === 'inventory' && (
        <div className="space-y-6">
          <Card className="overflow-x-auto">
            <div className="px-4 py-3 border-b border-[#E5E5E5] flex justify-between items-center">
              <h3 className="text-sm font-semibold">Ingredient Stock & Expiry</h3>
              <span className="text-xs text-[#777777]">Negative stock protected</span>
            </div>
            <table className="w-full text-sm text-left">
              <thead className="bg-[#F7F7F5] border-b border-[#E5E5E5] text-xs uppercase text-[#777777]">
                <tr>
                  <th className="px-4 py-3">Ingredient</th>
                  <th className="px-4 py-3">Category</th>
                  <th className="px-4 py-3">Stock</th>
                  <th className="px-4 py-3">Value</th>
                  <th className="px-4 py-3">Expiry</th>
                  <th className="px-4 py-3">Quick Adjust</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-[#E5E5E5]">
                {ingredients.map((ing) => (
                  <tr key={ing.id}>
                    <td className="px-4 py-3 font-medium">
                      {ing.name} {ing.is_low_stock && <Badge tone="warning">Low</Badge>}
                    </td>
                    <td className="px-4 py-3 text-[#777777]">{ing.category}</td>
                    <td className="px-4 py-3 font-medium">{ing.current_stock} {ing.unit}</td>
                    <td className="px-4 py-3">${ing.stock_value.toFixed(2)}</td>
                    <td className="px-4 py-3">
                      {ing.expiry_date || '—'} {ing.is_expiring_soon && <Badge tone="error">{ing.days_to_expiry}d</Badge>}
                    </td>
                    <td className="px-4 py-3 flex gap-1.5">
                      <Button size="sm" variant="outline" onClick={() => adjustStock(ing.id, 'STOCK_IN', 5)}>+5 In</Button>
                      <Button size="sm" variant="outline" onClick={() => adjustStock(ing.id, 'WASTAGE', 1)}>-1 Waste</Button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </Card>

          <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
            <Card className="p-5">
              <h3 className="text-sm font-semibold mb-3">Purchase Orders</h3>
              <div className="space-y-2.5">
                {pos.map((po) => (
                  <div key={po.id} className="p-3 border border-[#E5E5E5] rounded flex items-center justify-between text-xs">
                    <div>
                      <p className="font-semibold text-[#222222]">{po.po_number} · {po.supplier_name}</p>
                      <p className="text-[#777777]">Total: ${po.total_cost.toFixed(2)} · Status: {po.status}</p>
                    </div>
                    {po.status === 'PENDING' && (
                      <Button size="sm" onClick={() => receivePO(po.id)}>Receive Stock</Button>
                    )}
                  </div>
                ))}
              </div>
            </Card>
            <Card className="p-5">
              <h3 className="text-sm font-semibold mb-3">Suppliers ({suppliers.length})</h3>
              <div className="space-y-2">
                {suppliers.map((s) => (
                  <div key={s.id} className="p-3 border border-[#E5E5E5] rounded text-xs">
                    <p className="font-semibold text-[#222222]">{s.name}</p>
                    <p className="text-[#777777]">{s.contact_person} · {s.phone}</p>
                  </div>
                ))}
              </div>
            </Card>
          </div>
        </div>
      )}

      {tab === 'finance' && finance && (
        <div className="space-y-6">
          <div className="grid grid-cols-1 sm:grid-cols-4 gap-4">
            <StatCard label="Daily Revenue" value={`$${finance.daily_revenue}`} />
            <StatCard label="Weekly Revenue" value={`$${finance.weekly_revenue}`} />
            <StatCard label="Total Expenses" value={`$${finance.total_expenses}`} />
            <StatCard label="Net Profit" value={`$${finance.net_profit}`} sublabel={`Margin: ${finance.profit_margin_pct}%`} />
          </div>

          <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">
            <Card className="lg:col-span-7 p-5 overflow-x-auto">
              <h3 className="text-sm font-semibold mb-3 flex items-center gap-2"><FileText className="w-4 h-4" /> Recent Invoices</h3>
              <table className="w-full text-xs text-left">
                <thead className="bg-[#F7F7F5] border-b border-[#E5E5E5] uppercase text-[#777777]">
                  <tr>
                    <th className="px-3 py-2">Invoice</th>
                    <th className="px-3 py-2">Order</th>
                    <th className="px-3 py-2">Total</th>
                    <th className="px-3 py-2">Payment</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-[#E5E5E5]">
                  {invoices.slice(0, 12).map((inv) => (
                    <tr key={inv.id}>
                      <td className="px-3 py-2 font-medium">{inv.invoice_number}</td>
                      <td className="px-3 py-2">{inv.order_number}</td>
                      <td className="px-3 py-2 font-medium">${inv.total_amount.toFixed(2)}</td>
                      <td className="px-3 py-2"><Badge tone="success">{inv.payment_status}</Badge></td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </Card>

            <Card className="lg:col-span-5 p-5 space-y-4">
              <h3 className="text-sm font-semibold">Record Expense</h3>
              <form onSubmit={handleAddExpense} className="space-y-2.5">
                <select value={newExp.category} onChange={(e) => setNewExp({ ...newExp, category: e.target.value })} className="w-full px-3 py-2 text-sm border border-[#E5E5E5] rounded-md bg-white">
                  <option>Ingredients</option><option>Utilities</option><option>Rent</option><option>Payroll</option><option>Marketing</option>
                </select>
                <input required placeholder="Description" value={newExp.description} onChange={(e) => setNewExp({ ...newExp, description: e.target.value })} className="w-full px-3 py-2 text-sm border border-[#E5E5E5] rounded-md" />
                <input required type="number" step="0.01" placeholder="Amount ($)" value={newExp.amount} onChange={(e) => setNewExp({ ...newExp, amount: e.target.value })} className="w-full px-3 py-2 text-sm border border-[#E5E5E5] rounded-md" />
                <Button type="submit" size="sm" className="w-full">Add Expense</Button>
              </form>
              <div className="pt-3 border-t border-[#E5E5E5] space-y-1.5">
                {expenses.slice(0, 5).map((ex) => (
                  <div key={ex.id} className="flex justify-between text-xs">
                    <span className="text-[#777777]">{ex.category}: {ex.description}</span>
                    <span className="font-semibold">${Number(ex.amount).toFixed(2)}</span>
                  </div>
                ))}
              </div>
            </Card>
          </div>
        </div>
      )}

      {tab === 'employees' && (
        <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">
          <Card className="lg:col-span-8 p-5 overflow-x-auto">
            <h3 className="text-sm font-semibold mb-3">Staff Directory & Attendance</h3>
            <table className="w-full text-xs text-left mb-6">
              <thead className="bg-[#F7F7F5] border-b border-[#E5E5E5] uppercase text-[#777777]">
                <tr>
                  <th className="px-3 py-2">Code</th>
                  <th className="px-3 py-2">Name</th>
                  <th className="px-3 py-2">Role</th>
                  <th className="px-3 py-2">Salary</th>
                  <th className="px-3 py-2">Score</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-[#E5E5E5]">
                {employees.map((e) => (
                  <tr key={e.id}>
                    <td className="px-3 py-2 font-mono">{e.employee_code}</td>
                    <td className="px-3 py-2 font-medium">{e.full_name}</td>
                    <td className="px-3 py-2 text-[#777777]">{e.designation} ({e.department})</td>
                    <td className="px-3 py-2">${Number(e.base_salary).toLocaleString()}</td>
                    <td className="px-3 py-2"><Badge tone="success">{e.performance_score}/5</Badge></td>
                  </tr>
                ))}
              </tbody>
            </table>

            <h4 className="text-xs font-semibold uppercase text-[#777777] mb-2">Recent Attendance</h4>
            <div className="space-y-1.5">
              {attendance.slice(0, 6).map((a) => (
                <div key={a.id} className="flex justify-between text-xs p-2 border border-[#E5E5E5] rounded">
                  <span>{a.employee_name} ({a.work_date})</span>
                  <Badge tone={a.status === 'PRESENT' ? 'success' : 'warning'}>{a.status}</Badge>
                </div>
              ))}
            </div>
          </Card>

          <Card className="lg:col-span-4 p-5">
            <h3 className="text-sm font-semibold mb-3">Onboard Employee</h3>
            <form onSubmit={handleAddEmployee} className="space-y-2.5">
              <input required placeholder="Full Name" value={newEmp.full_name} onChange={(e) => setNewEmp({ ...newEmp, full_name: e.target.value })} className="w-full px-3 py-2 text-sm border border-[#E5E5E5] rounded-md" />
              <input required type="email" placeholder="Email" value={newEmp.email} onChange={(e) => setNewEmp({ ...newEmp, email: e.target.value })} className="w-full px-3 py-2 text-sm border border-[#E5E5E5] rounded-md" />
              <input required placeholder="Phone" value={newEmp.phone} onChange={(e) => setNewEmp({ ...newEmp, phone: e.target.value })} className="w-full px-3 py-2 text-sm border border-[#E5E5E5] rounded-md" />
              <input required placeholder="Designation" value={newEmp.designation} onChange={(e) => setNewEmp({ ...newEmp, designation: e.target.value })} className="w-full px-3 py-2 text-sm border border-[#E5E5E5] rounded-md" />
              <input required type="number" placeholder="Base Salary" value={newEmp.base_salary} onChange={(e) => setNewEmp({ ...newEmp, base_salary: e.target.value })} className="w-full px-3 py-2 text-sm border border-[#E5E5E5] rounded-md" />
              <Button type="submit" size="sm" className="w-full">Add Employee</Button>
            </form>
          </Card>
        </div>
      )}

      {tab === 'ai' && (
        <div className="space-y-6">
          <div className="flex items-center justify-between">
            <div>
              <h2 className="text-base font-semibold text-[#222222]">AI Intelligence Engine</h2>
              <p className="text-xs text-[#777777]">{aiData?.data_note || 'Live ML predictions'}</p>
            </div>
            <Badge tone="warning">{aiData?.is_demo_data ? 'Demo Baseline + Live Overlay' : 'Production Model'}</Badge>
          </div>

          {aiData?.demand_forecast ? (
            <>
              <Card className="p-5">
                <h3 className="text-sm font-semibold mb-4">7-Day Demand Forecast (XGBoost vs Random Forest)</h3>
                <div className="h-64">
                  <ResponsiveContainer width="100%" height="100%">
                    <LineChart data={aiData.demand_forecast}>
                      <CartesianGrid strokeDasharray="3 3" stroke="#E5E5E5" />
                      <XAxis dataKey="day_name" tick={{ fontSize: 12, fill: '#777777' }} />
                      <YAxis tick={{ fontSize: 12, fill: '#777777' }} />
                      <Tooltip />
                      <Line type="monotone" dataKey="xgboost_predicted_orders" name="XGBoost" stroke="#F26A21" strokeWidth={2} />
                      <Line type="monotone" dataKey="random_forest_predicted_orders" name="Random Forest" stroke="#252525" strokeWidth={2} />
                    </LineChart>
                  </ResponsiveContainer>
                </div>
              </Card>

              <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
                <Card className="p-5">
                  <h3 className="text-sm font-semibold mb-3">Food Waste & Purchase Recommendations</h3>
                  <div className="space-y-2">
                    {aiData.waste_analysis?.map((w: any) => (
                      <div key={w.ingredient_id} className="p-2.5 border border-[#E5E5E5] rounded text-xs flex justify-between">
                        <div>
                          <p className="font-semibold">{w.name}</p>
                          <p className="text-[#777777]">Excess risk: {w.potential_excess} {w.unit} (${w.estimated_waste_cost})</p>
                        </div>
                        <Badge tone="orange">Order +{w.recommended_purchase_qty} {w.unit}</Badge>
                      </div>
                    ))}
                  </div>
                </Card>

                <Card className="p-5">
                  <h3 className="text-sm font-semibold mb-3">Expiry Risk Detection</h3>
                  <div className="space-y-2">
                    {aiData.expiry_risks?.map((e: any) => (
                      <div key={e.ingredient_id} className="p-2.5 border border-[#E5E5E5] rounded text-xs flex justify-between items-center">
                        <span>{e.name} ({e.current_stock} {e.unit})</span>
                        <Badge tone={e.risk_level === 'CRITICAL' ? 'error' : 'warning'}>{e.days_to_expiry}d left ({e.risk_level})</Badge>
                      </div>
                    ))}
                  </div>
                </Card>
              </div>
            </>
          ) : (
            <Card className="p-6 text-sm text-[#777777]">
              {aiData?.message || 'AI service is currently offline.'}
            </Card>
          )}
        </div>
      )}
    </AppShell>
  );
};

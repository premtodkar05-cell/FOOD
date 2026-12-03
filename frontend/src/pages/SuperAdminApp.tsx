import React, { useEffect, useState } from 'react';
import { BarChart, Bar, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer } from 'recharts';
import { Activity, BrainCircuit, Building2, DollarSign, Shield, ShoppingBag, Users } from 'lucide-react';
import { AppShell, NavItem } from '../components/AppShell';
import { Badge, Button, Card, StatCard } from '../components/ui/Primitives';
import { apiRequest } from '../lib/api';

export const SuperAdminApp: React.FC = () => {
  const [tab, setTab] = useState('overview');
  const [dash, setDash] = useState<any>(null);
  const [restaurants, setRestaurants] = useState<any[]>([]);
  const [users, setUsers] = useState<any[]>([]);
  const [roles, setRoles] = useState<any[]>([]);
  const [logs, setLogs] = useState<any[]>([]);
  const [aiData, setAiData] = useState<any>(null);

  const loadAll = async () => {
    const [d, r, u, rl, lg, ai] = await Promise.all([
      apiRequest<any>('/admin/dashboard'),
      apiRequest<any[]>('/restaurants'),
      apiRequest<any[]>('/admin/users'),
      apiRequest<any[]>('/admin/roles'),
      apiRequest<any[]>('/admin/audit-logs'),
      apiRequest<any>('/admin/ai-insights'),
    ]);
    setDash(d); setRestaurants(r); setUsers(u); setRoles(rl); setLogs(lg); setAiData(ai);
  };

  useEffect(() => {
    loadAll();
  }, []);

  const toggleUser = async (id: number) => {
    await apiRequest(`/admin/users/${id}/toggle-active`, { method: 'PATCH' });
    loadAll();
  };

  const navItems: NavItem[] = [
    { id: 'overview', label: 'Platform Overview', icon: <Activity className="w-4 h-4" /> },
    { id: 'restaurants', label: 'Restaurants', icon: <Building2 className="w-4 h-4" /> },
    { id: 'users', label: 'Users & RBAC', icon: <Shield className="w-4 h-4" /> },
    { id: 'ai', label: 'AI Analytics', icon: <BrainCircuit className="w-4 h-4" /> },
    { id: 'logs', label: 'Audit Logs', icon: <Users className="w-4 h-4" /> },
  ];

  return (
    <AppShell
      title="Super Admin Control Plane"
      subtitle="Multi-Restaurant Governance, RBAC, Financials & AI Engine"
      navItems={navItems}
      activeTab={tab}
      onTabChange={setTab}
    >
      {tab === 'overview' && dash && (
        <div className="space-y-6">
          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
            <StatCard label="Platform Revenue" value={`$${dash.kpis.total_revenue.toLocaleString()}`} icon={<DollarSign className="w-4 h-4" />} />
            <StatCard label="Total Orders" value={dash.kpis.total_orders} icon={<ShoppingBag className="w-4 h-4" />} />
            <StatCard label="Active Customers" value={dash.kpis.active_customers} icon={<Users className="w-4 h-4" />} />
            <StatCard label="Active Restaurants" value={dash.kpis.active_restaurants} icon={<Building2 className="w-4 h-4" />} />
          </div>

          <Card className="p-5">
            <h3 className="text-sm font-semibold mb-4">Platform Revenue Trend (Last 14 Days)</h3>
            <div className="h-64">
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={dash.revenue_trend}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#E5E5E5" />
                  <XAxis dataKey="date" tick={{ fontSize: 11, fill: '#777777' }} tickFormatter={(v) => v.slice(5)} />
                  <YAxis tick={{ fontSize: 11, fill: '#777777' }} />
                  <Tooltip />
                  <Bar dataKey="revenue" fill="#252525" radius={[3, 3, 0, 0]} />
                </BarChart>
              </ResponsiveContainer>
            </div>
          </Card>
        </div>
      )}

      {tab === 'restaurants' && (
        <Card className="overflow-x-auto">
          <table className="w-full text-sm text-left">
            <thead className="bg-[#F7F7F5] border-b border-[#E5E5E5] text-xs uppercase text-[#777777]">
              <tr>
                <th className="px-4 py-3">Name</th>
                <th className="px-4 py-3">Cuisine</th>
                <th className="px-4 py-3">City</th>
                <th className="px-4 py-3">Rating</th>
                <th className="px-4 py-3">Status</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-[#E5E5E5]">
              {restaurants.map((r) => (
                <tr key={r.id}>
                  <td className="px-4 py-3 font-medium">{r.name}</td>
                  <td className="px-4 py-3 text-[#777777]">{r.cuisine_type}</td>
                  <td className="px-4 py-3 text-[#777777]">{r.city}</td>
                  <td className="px-4 py-3">★ {r.rating}</td>
                  <td className="px-4 py-3"><Badge tone={r.is_open ? 'success' : 'error'}>{r.is_open ? 'Open' : 'Closed'}</Badge></td>
                </tr>
              ))}
            </tbody>
          </table>
        </Card>
      )}

      {tab === 'users' && (
        <div className="space-y-6">
          <Card className="overflow-x-auto">
            <table className="w-full text-sm text-left">
              <thead className="bg-[#F7F7F5] border-b border-[#E5E5E5] text-xs uppercase text-[#777777]">
                <tr>
                  <th className="px-4 py-3">User</th>
                  <th className="px-4 py-3">Email</th>
                  <th className="px-4 py-3">Role</th>
                  <th className="px-4 py-3">Status</th>
                  <th className="px-4 py-3">Action</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-[#E5E5E5]">
                {users.map((u) => (
                  <tr key={u.id}>
                    <td className="px-4 py-3 font-medium">{u.full_name}</td>
                    <td className="px-4 py-3 text-[#777777]">{u.email}</td>
                    <td className="px-4 py-3"><Badge tone="orange">{u.role}</Badge></td>
                    <td className="px-4 py-3"><Badge tone={u.is_active ? 'success' : 'error'}>{u.is_active ? 'Active' : 'Disabled'}</Badge></td>
                    <td className="px-4 py-3"><Button size="sm" variant="outline" onClick={() => toggleUser(u.id)}>Toggle</Button></td>
                  </tr>
                ))}
              </tbody>
            </table>
          </Card>

          <Card className="p-5">
            <h3 className="text-sm font-semibold mb-3">Role Permission Matrix</h3>
            <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-3">
              {roles.map((r) => (
                <div key={r.id} className="p-3 border border-[#E5E5E5] rounded text-xs">
                  <p className="font-semibold text-[#222222] mb-1.5">{r.name}</p>
                  <div className="flex flex-wrap gap-1">
                    {r.permissions.map((p: string) => <Badge key={p}>{p}</Badge>)}
                  </div>
                </div>
              ))}
            </div>
          </Card>
        </div>
      )}

      {tab === 'ai' && (
        <div className="space-y-6">
          <Card className="p-5">
            <div className="flex items-center justify-between mb-3">
              <h3 className="text-sm font-semibold">AI Model Evaluation Report (Held-out Test Splits)</h3>
              <Badge tone="warning">Honest Baseline Metrics</Badge>
            </div>
            {aiData?.model_evaluation?.demand_forecasting ? (
              <div className="grid grid-cols-1 md:grid-cols-3 gap-4 text-xs">
                {Object.entries(aiData.model_evaluation.demand_forecasting.models).map(([name, m]: [string, any]) => (
                  <div key={name} className="p-3 border border-[#E5E5E5] rounded bg-[#F7F7F5]">
                    <p className="font-semibold text-[#222222] uppercase">{name.replace(/_/g, ' ')}</p>
                    <p className="mt-1 text-[#777777]">MAE: {m.mae} · RMSE: {m.rmse} · R²: {m.r2}</p>
                  </div>
                ))}
              </div>
            ) : (
              <p className="text-sm text-[#777777]">Start the AI Engine service to inspect live model metrics.</p>
            )}
          </Card>
        </div>
      )}

      {tab === 'logs' && (
        <Card className="overflow-x-auto">
          <table className="w-full text-xs text-left">
            <thead className="bg-[#F7F7F5] border-b border-[#E5E5E5] uppercase text-[#777777]">
              <tr>
                <th className="px-4 py-3">Action</th>
                <th className="px-4 py-3">Entity</th>
                <th className="px-4 py-3">User ID</th>
                <th className="px-4 py-3">Timestamp</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-[#E5E5E5]">
              {logs.map((l) => (
                <tr key={l.id}>
                  <td className="px-4 py-2.5 font-mono font-semibold">{l.action}</td>
                  <td className="px-4 py-2.5">{l.entity_type} #{l.entity_id ?? '—'}</td>
                  <td className="px-4 py-2.5">{l.user_id ?? 'System'}</td>
                  <td className="px-4 py-2.5 text-[#777777]">{new Date(l.created_at).toLocaleString()}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </Card>
      )}
    </AppShell>
  );
};

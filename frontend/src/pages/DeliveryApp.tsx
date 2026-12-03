import React, { useEffect, useState } from 'react';
import { Bike, CheckCircle2, History, MapPin, PackageCheck, RefreshCw } from 'lucide-react';
import { AppShell, NavItem } from '../components/AppShell';
import { Badge, Button, Card, StatCard } from '../components/ui/Primitives';
import { apiRequest } from '../lib/api';

interface DeliveryItem {
  id: number;
  order_id: number;
  order_number: string;
  restaurant_name?: string;
  restaurant_address?: string;
  customer_name?: string;
  delivery_address?: string;
  total_amount: number;
  status: string;
  partner_id?: number;
  partner_name?: string;
  pickup_time?: string;
  delivered_time?: string;
}

interface PartnerProfile {
  id: number;
  full_name: string;
  vehicle_type: string;
  vehicle_number: string;
  is_available: boolean;
  rating: number;
  total_deliveries: number;
}

export const DeliveryApp: React.FC = () => {
  const [tab, setTab] = useState('available');
  const [profile, setProfile] = useState<PartnerProfile | null>(null);
  const [deliveries, setDeliveries] = useState<DeliveryItem[]>([]);
  const [msg, setMsg] = useState('');

  const loadData = async () => {
    const [prof, dels] = await Promise.all([
      apiRequest<PartnerProfile>('/delivery/profile'),
      apiRequest<DeliveryItem[]>('/delivery/orders'),
    ]);
    setProfile(prof);
    setDeliveries(dels);
  };

  useEffect(() => {
    loadData();
  }, []);

  const act = async (id: number, endpoint: 'accept' | 'pickup' | 'deliver', label: string) => {
    await apiRequest(`/delivery/${id}/${endpoint}`, { method: 'POST' });
    setMsg(`Delivery #${id} ${label}.`);
    loadData();
  };

  const available = deliveries.filter((d) => d.status === 'UNASSIGNED');
  const active = deliveries.filter((d) => ['ASSIGNED', 'PICKED_UP', 'IN_TRANSIT'].includes(d.status));
  const history = deliveries.filter((d) => d.status === 'DELIVERED');

  const navItems: NavItem[] = [
    { id: 'available', label: `Available (${available.length})`, icon: <Bike className="w-4 h-4" /> },
    { id: 'active', label: `Active (${active.length})`, icon: <PackageCheck className="w-4 h-4" /> },
    { id: 'history', label: 'Delivery History', icon: <History className="w-4 h-4" /> },
  ];

  return (
    <AppShell
      title="Delivery Partner Portal"
      subtitle={profile ? `${profile.vehicle_type} · ${profile.vehicle_number}` : 'Loading profile...'}
      navItems={navItems}
      activeTab={tab}
      onTabChange={setTab}
    >
      {msg && (
        <div className="mb-4 p-3 rounded-md bg-[#EDF7F0] border border-[#BBE0C8] text-[#27834A] text-sm flex justify-between">
          <span>{msg}</span>
          <button onClick={() => setMsg('')} className="text-xs underline">Dismiss</button>
        </div>
      )}

      <div className="grid grid-cols-1 sm:grid-cols-3 gap-4 mb-6">
        <StatCard label="Partner Rating" value={profile ? `★ ${profile.rating}` : '—'} />
        <StatCard label="Total Deliveries" value={profile?.total_deliveries ?? 0} />
        <StatCard label="Available Orders" value={available.length} />
      </div>

      <div className="flex justify-end mb-4">
        <Button variant="outline" size="sm" onClick={loadData}>
          <RefreshCw className="w-3.5 h-3.5" /> Refresh
        </Button>
      </div>

      {tab === 'available' && (
        <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
          {available.map((d) => (
            <Card key={d.id} className="p-5 space-y-3">
              <div className="flex items-center justify-between">
                <span className="font-semibold text-[#222222]">{d.order_number}</span>
                <Badge tone="orange">Ready for Pickup</Badge>
              </div>
              <div className="text-xs text-[#777777] space-y-1">
                <p><strong className="text-[#222222]">Pickup:</strong> {d.restaurant_name} ({d.restaurant_address})</p>
                <p className="flex items-start gap-1">
                  <MapPin className="w-3.5 h-3.5 mt-0.5 text-[#F26A21]" />
                  <span><strong className="text-[#222222]">Drop-off:</strong> {d.delivery_address}</span>
                </p>
              </div>
              <div className="flex items-center justify-between pt-2 border-t border-[#E5E5E5]">
                <span className="text-sm font-semibold">${d.total_amount.toFixed(2)}</span>
                <Button size="sm" onClick={() => act(d.id, 'accept', 'accepted')}>Accept Delivery</Button>
              </div>
            </Card>
          ))}
          {available.length === 0 && <p className="text-sm text-[#777777]">No unassigned ready orders right now.</p>}
        </div>
      )}

      {tab === 'active' && (
        <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
          {active.map((d) => (
            <Card key={d.id} className="p-5 space-y-3">
              <div className="flex items-center justify-between">
                <span className="font-semibold text-[#222222]">{d.order_number}</span>
                <Badge tone="warning">{d.status}</Badge>
              </div>
              <div className="text-xs text-[#777777] space-y-1">
                <p><strong className="text-[#222222]">Customer:</strong> {d.customer_name}</p>
                <p><strong className="text-[#222222]">Address:</strong> {d.delivery_address}</p>
              </div>
              <div className="flex gap-2 pt-2 border-t border-[#E5E5E5]">
                {d.status === 'ASSIGNED' && (
                  <Button size="sm" className="flex-1" onClick={() => act(d.id, 'pickup', 'picked up')}>
                    Confirm Pickup
                  </Button>
                )}
                {d.status === 'PICKED_UP' && (
                  <Button size="sm" variant="success" className="flex-1" onClick={() => act(d.id, 'deliver', 'delivered')}>
                    <CheckCircle2 className="w-3.5 h-3.5" /> Confirm Delivered
                  </Button>
                )}
              </div>
            </Card>
          ))}
          {active.length === 0 && <p className="text-sm text-[#777777]">No active deliveries.</p>}
        </div>
      )}

      {tab === 'history' && (
        <Card className="overflow-x-auto">
          <table className="w-full text-sm text-left">
            <thead className="bg-[#F7F7F5] border-b border-[#E5E5E5] text-xs uppercase text-[#777777]">
              <tr>
                <th className="px-4 py-3">Order</th>
                <th className="px-4 py-3">Restaurant</th>
                <th className="px-4 py-3">Customer</th>
                <th className="px-4 py-3">Amount</th>
                <th className="px-4 py-3">Status</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-[#E5E5E5]">
              {history.slice(0, 25).map((d) => (
                <tr key={d.id}>
                  <td className="px-4 py-3 font-medium">{d.order_number}</td>
                  <td className="px-4 py-3 text-[#777777]">{d.restaurant_name}</td>
                  <td className="px-4 py-3 text-[#777777]">{d.customer_name}</td>
                  <td className="px-4 py-3 font-medium">${d.total_amount.toFixed(2)}</td>
                  <td className="px-4 py-3"><Badge tone="success">{d.status}</Badge></td>
                </tr>
              ))}
            </tbody>
          </table>
        </Card>
      )}
    </AppShell>
  );
};

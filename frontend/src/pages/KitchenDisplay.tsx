import React, { useEffect, useState } from 'react';
import { Check, ChefHat, Clock, Flame, RefreshCw, X } from 'lucide-react';
import { AppShell, NavItem } from '../components/AppShell';
import { Badge, Button, Card, StatCard } from '../components/ui/Primitives';
import { apiRequest } from '../lib/api';

interface KitchenTicket {
  id: number;
  order_id: number;
  order_number: string;
  restaurant_name?: string;
  status: string;
  priority: string;
  estimated_prep_mins: number;
  notes?: string;
  items: { item_name: string; quantity: number }[];
  created_at: string;
}

export const KitchenDisplay: React.FC = () => {
  const [tab, setTab] = useState('active');
  const [tickets, setTickets] = useState<KitchenTicket[]>([]);
  const [loading, setLoading] = useState(false);

  const loadQueue = async () => {
    setLoading(true);
    try {
      const data = await apiRequest<KitchenTicket[]>('/orders/kitchen/queue');
      setTickets(data);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadQueue();
    const timer = setInterval(loadQueue, 10000);
    return () => clearInterval(timer);
  }, []);

  const updateStatus = async (orderId: number, status: string) => {
    await apiRequest(`/orders/${orderId}/status`, {
      method: 'PATCH',
      body: JSON.stringify({ status }),
    });
    await loadQueue();
  };

  const activeTickets = tickets.filter((t) => ['NEW', 'ACCEPTED', 'PREPARING', 'READY'].includes(t.status));
  const completedTickets = tickets.filter((t) => ['PICKED UP', 'DELIVERED'].includes(t.status));

  const navItems: NavItem[] = [
    { id: 'active', label: `Active Queue (${activeTickets.length})`, icon: <Flame className="w-4 h-4" /> },
    { id: 'completed', label: 'Completed Orders', icon: <Check className="w-4 h-4" /> },
  ];

  const elapsedMins = (iso: string) => {
    const diff = Math.max(0, Math.floor((Date.now() - new Date(iso).getTime()) / 60000));
    return `${diff}m`;
  };

  return (
    <AppShell
      title="Kitchen Display System (KDS)"
      subtitle="Live preparation queue · Auto-refreshes every 10s"
      navItems={navItems}
      activeTab={tab}
      onTabChange={setTab}
    >
      <div className="flex items-center justify-between mb-6">
        <div className="grid grid-cols-2 sm:grid-cols-4 gap-3 flex-1 mr-4">
          <StatCard label="New" value={tickets.filter((t) => t.status === 'NEW').length} />
          <StatCard label="Accepted" value={tickets.filter((t) => t.status === 'ACCEPTED').length} />
          <StatCard label="Preparing" value={tickets.filter((t) => t.status === 'PREPARING').length} />
          <StatCard label="Ready" value={tickets.filter((t) => t.status === 'READY').length} />
        </div>
        <Button variant="outline" onClick={loadQueue} disabled={loading}>
          <RefreshCw className={`w-4 h-4 ${loading ? 'animate-spin' : ''}`} /> Refresh
        </Button>
      </div>

      {tab === 'active' && (
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
          {activeTickets.map((t) => (
            <Card key={t.id} className="p-4 flex flex-col justify-between border-t-4 border-t-[#F26A21]">
              <div>
                <div className="flex items-center justify-between mb-2">
                  <span className="font-bold text-base text-[#222222]">{t.order_number}</span>
                  <div className="flex items-center gap-1.5">
                    <Badge tone={t.priority === 'RUSH' ? 'error' : t.priority === 'HIGH' ? 'warning' : 'neutral'}>
                      {t.priority}
                    </Badge>
                    <Badge tone={t.status === 'READY' ? 'success' : 'orange'}>{t.status}</Badge>
                  </div>
                </div>
                <p className="text-xs text-[#777777] flex items-center gap-1 mb-3">
                  <Clock className="w-3.5 h-3.5" /> Elapsed: {elapsedMins(t.created_at)} · Est: {t.estimated_prep_mins}m
                </p>

                <ul className="space-y-1.5 border-y border-[#E5E5E5] py-3 mb-3">
                  {t.items.map((it, idx) => (
                    <li key={idx} className="text-sm font-medium text-[#222222] flex justify-between">
                      <span>{it.item_name}</span>
                      <span className="font-bold text-[#F26A21]">×{it.quantity}</span>
                    </li>
                  ))}
                </ul>

                {t.notes && (
                  <p className="text-xs bg-[#FDF6E7] border border-[#F0D99C] text-[#222222] p-2 rounded mb-3">
                    Note: {t.notes}
                  </p>
                )}
              </div>

              <div className="flex gap-2">
                {t.status === 'NEW' && (
                  <>
                    <Button size="sm" className="flex-1" onClick={() => updateStatus(t.order_id, 'ACCEPTED')}>
                      Accept Order
                    </Button>
                    <Button size="sm" variant="danger" onClick={() => updateStatus(t.order_id, 'REJECTED')}>
                      <X className="w-3.5 h-3.5" />
                    </Button>
                  </>
                )}
                {t.status === 'ACCEPTED' && (
                  <Button size="sm" variant="secondary" className="flex-1" onClick={() => updateStatus(t.order_id, 'PREPARING')}>
                    <ChefHat className="w-3.5 h-3.5" /> Start Cooking
                  </Button>
                )}
                {t.status === 'PREPARING' && (
                  <Button size="sm" variant="success" className="flex-1" onClick={() => updateStatus(t.order_id, 'READY')}>
                    <Check className="w-3.5 h-3.5" /> Mark Ready for Pickup
                  </Button>
                )}
                {t.status === 'READY' && (
                  <Badge tone="success">Awaiting Delivery Partner Pickup</Badge>
                )}
              </div>
            </Card>
          ))}
          {activeTickets.length === 0 && (
            <p className="text-sm text-[#777777]">All caught up! No active kitchen tickets.</p>
          )}
        </div>
      )}

      {tab === 'completed' && (
        <Card className="overflow-x-auto">
          <table className="w-full text-sm text-left">
            <thead className="bg-[#F7F7F5] border-b border-[#E5E5E5] text-xs uppercase text-[#777777]">
              <tr>
                <th className="px-4 py-3">Order</th>
                <th className="px-4 py-3">Items</th>
                <th className="px-4 py-3">Status</th>
                <th className="px-4 py-3">Est Prep</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-[#E5E5E5]">
              {completedTickets.slice(0, 20).map((t) => (
                <tr key={t.id}>
                  <td className="px-4 py-3 font-medium">{t.order_number}</td>
                  <td className="px-4 py-3 text-[#777777]">{t.items.map((i) => `${i.quantity}× ${i.item_name}`).join(', ')}</td>
                  <td className="px-4 py-3"><Badge tone="success">{t.status}</Badge></td>
                  <td className="px-4 py-3 text-[#777777]">{t.estimated_prep_mins}m</td>
                </tr>
              ))}
            </tbody>
          </table>
        </Card>
      )}
    </AppShell>
  );
};

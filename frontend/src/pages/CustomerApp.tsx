import React, { useEffect, useState } from 'react';
import {
  Heart, MapPin, Minus, Plus, Search, ShoppingBag, Star, Store, Trash2, User as UserIcon, Clock, CheckCircle2,
} from 'lucide-react';
import { AppShell, NavItem } from '../components/AppShell';
import { Badge, Button, Card } from '../components/ui/Primitives';
import { useAuth } from '../context/AuthContext';
import { apiRequest } from '../lib/api';

interface Restaurant {
  id: number;
  name: string;
  cuisine_type: string;
  address: string;
  city: string;
  rating: number;
  delivery_time_mins: number;
  min_order_amount: number;
  image_url?: string;
  description?: string;
  is_open: boolean;
}

interface FoodItem {
  id: number;
  restaurant_id: number;
  category_name?: string;
  name: string;
  description?: string;
  price: number;
  prep_time_mins: number;
  is_vegetarian: boolean;
  is_available: boolean;
  calories?: number;
  rating: number;
  image_url?: string;
}

interface CartItem {
  food: FoodItem;
  quantity: number;
}

interface Order {
  id: number;
  order_number: string;
  restaurant_id: number;
  restaurant_name?: string;
  status: string;
  total_amount: number;
  delivery_address: string;
  payment_method?: string;
  invoice_number?: string;
  created_at: string;
  items: { id: number; item_name: string; quantity: number; total_price: number }[];
}

interface Address {
  id: number;
  label: string;
  street: string;
  city: string;
  state: string;
  postal_code: string;
  is_default: boolean;
}

export const CustomerApp: React.FC = () => {
  const { user } = useAuth();
  const [tab, setTab] = useState('discover');
  const [restaurants, setRestaurants] = useState<Restaurant[]>([]);
  const [foods, setFoods] = useState<FoodItem[]>([]);
  const [selectedRestaurant, setSelectedRestaurant] = useState<Restaurant | null>(null);
  const [search, setSearch] = useState('');
  const [vegOnly, setVegOnly] = useState(false);
  const [cart, setCart] = useState<CartItem[]>([]);
  const [orders, setOrders] = useState<Order[]>([]);
  const [addresses, setAddresses] = useState<Address[]>([]);
  const [wishlist, setWishlist] = useState<FoodItem[]>([]);
  const [notifications, setNotifications] = useState<{ id: number; title: string; message: string; is_read: boolean }[]>([]);
  const [paymentMethod, setPaymentMethod] = useState('CARD_SANDBOX');
  const [selectedAddress, setSelectedAddress] = useState('');
  const [orderNotes, setOrderNotes] = useState('');
  const [banner, setBanner] = useState<{ type: 'success' | 'error'; text: string } | null>(null);
  const [reviewForm, setReviewForm] = useState<{ restaurant_id: number; rating: number; comment: string } | null>(null);
  const [newAddr, setNewAddr] = useState({ label: 'Home', street: '', city: 'San Francisco', state: 'CA', postal_code: '94107' });

  const loadData = async () => {
    try {
      const [rests, catalog, ords, addrs, wish, notifs] = await Promise.all([
        apiRequest<Restaurant[]>('/restaurants'),
        apiRequest<FoodItem[]>('/restaurants/foods/catalog'),
        apiRequest<Order[]>('/orders'),
        apiRequest<Address[]>('/auth/addresses'),
        apiRequest<FoodItem[]>('/auth/wishlist'),
        apiRequest<{ id: number; title: string; message: string; is_read: boolean }[]>('/auth/notifications'),
      ]);
      setRestaurants(rests);
      setFoods(catalog);
      setOrders(ords);
      setAddresses(addrs);
      setWishlist(wish);
      setNotifications(notifs);
      if (addrs.length > 0 && !selectedAddress) {
        const def = addrs.find((a) => a.is_default) || addrs[0];
        setSelectedAddress(`${def.street}, ${def.city}, ${def.state} ${def.postal_code}`);
      }
    } catch (err) {
      console.error(err);
    }
  };

  useEffect(() => {
    loadData();
  }, []);

  const addToCart = (food: FoodItem) => {
    if (cart.length > 0 && cart[0].food.restaurant_id !== food.restaurant_id) {
      setBanner({ type: 'error', text: 'Your cart contains items from another restaurant. Clear cart first to switch restaurants.' });
      return;
    }
    setCart((prev) => {
      const existing = prev.find((c) => c.food.id === food.id);
      if (existing) {
        return prev.map((c) => (c.food.id === food.id ? { ...c, quantity: c.quantity + 1 } : c));
      }
      return [...prev, { food, quantity: 1 }];
    });
    setBanner({ type: 'success', text: `Added ${food.name} to cart.` });
  };

  const updateQty = (foodId: number, delta: number) => {
    setCart((prev) =>
      prev
        .map((c) => (c.food.id === foodId ? { ...c, quantity: c.quantity + delta } : c))
        .filter((c) => c.quantity > 0)
    );
  };

  const subtotal = cart.reduce((acc, c) => acc + c.food.price * c.quantity, 0);
  const tax = +(subtotal * 0.05).toFixed(2);
  const deliveryFee = cart.length > 0 ? 2.99 : 0;
  const total = +(subtotal + tax + deliveryFee).toFixed(2);

  const handleCheckout = async () => {
    if (cart.length === 0) return;
    if (!selectedAddress.trim()) {
      setBanner({ type: 'error', text: 'Please enter or select a delivery address.' });
      return;
    }
    try {
      const created = await apiRequest<Order>('/orders', {
        method: 'POST',
        body: JSON.stringify({
          restaurant_id: cart[0].food.restaurant_id,
          delivery_address: selectedAddress,
          payment_method: paymentMethod,
          notes: orderNotes || undefined,
          items: cart.map((c) => ({ food_item_id: c.food.id, quantity: c.quantity })),
        }),
      });
      setCart([]);
      setOrderNotes('');
      setBanner({ type: 'success', text: `Order ${created.order_number} confirmed! Invoice ${created.invoice_number} generated.` });
      await loadData();
      setTab('orders');
    } catch (err: unknown) {
      setBanner({ type: 'error', text: err instanceof Error ? err.message : 'Checkout failed' });
    }
  };

  const toggleWishlist = async (foodId: number) => {
    await apiRequest(`/auth/wishlist/${foodId}`, { method: 'POST' });
    const wish = await apiRequest<FoodItem[]>('/auth/wishlist');
    setWishlist(wish);
  };

  const handleAddAddress = async (e: React.FormEvent) => {
    e.preventDefault();
    await apiRequest('/auth/addresses', {
      method: 'POST',
      body: JSON.stringify({ ...newAddr, is_default: addresses.length === 0 }),
    });
    setNewAddr({ label: 'Home', street: '', city: 'San Francisco', state: 'CA', postal_code: '94107' });
    loadData();
  };

  const submitReview = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!reviewForm) return;
    await apiRequest('/restaurants/reviews', {
      method: 'POST',
      body: JSON.stringify(reviewForm),
    });
    setReviewForm(null);
    setBanner({ type: 'success', text: 'Thank you! Your review has been submitted and analyzed.' });
  };

  const filteredFoods = foods.filter((f) => {
    if (selectedRestaurant && f.restaurant_id !== selectedRestaurant.id) return false;
    if (vegOnly && !f.is_vegetarian) return false;
    if (search && !f.name.toLowerCase().includes(search.toLowerCase()) && !(f.description || '').toLowerCase().includes(search.toLowerCase())) {
      return false;
    }
    return true;
  });

  const navItems: NavItem[] = [
    { id: 'discover', label: 'Discover & Menu', icon: <Store className="w-4 h-4" /> },
    { id: 'cart', label: `Cart (${cart.reduce((a, b) => a + b.quantity, 0)})`, icon: <ShoppingBag className="w-4 h-4" /> },
    { id: 'orders', label: 'Orders & Tracking', icon: <Clock className="w-4 h-4" /> },
    { id: 'wishlist', label: `Wishlist (${wishlist.length})`, icon: <Heart className="w-4 h-4" /> },
    { id: 'profile', label: 'Profile & Addresses', icon: <UserIcon className="w-4 h-4" /> },
  ];

  const statusTone = (st: string) => {
    if (st === 'DELIVERED') return 'success';
    if (st === 'READY' || st === 'PICKED UP') return 'orange';
    if (st === 'REJECTED' || st === 'CANCELLED') return 'error';
    return 'warning';
  };

  return (
    <AppShell
      title="Customer Ordering"
      subtitle={`Welcome back, ${user?.full_name}`}
      navItems={navItems}
      activeTab={tab}
      onTabChange={setTab}
      unreadNotifications={notifications.filter((n) => !n.is_read).length}
      onOpenNotifications={() => setTab('profile')}
    >
      {banner && (
        <div
          className={`mb-4 p-3 rounded-md border text-sm flex items-center justify-between ${
            banner.type === 'success'
              ? 'bg-[#EDF7F0] border-[#BBE0C8] text-[#27834A]'
              : 'bg-[#FCECEC] border-[#F2BCBC] text-[#D94343]'
          }`}
        >
          <span>{banner.text}</span>
          <button onClick={() => setBanner(null)} className="text-xs font-semibold underline">
            Dismiss
          </button>
        </div>
      )}

      {tab === 'discover' && (
        <div className="space-y-6">
          {/* Search & Filters */}
          <Card className="p-4 flex flex-col sm:flex-row gap-3 items-stretch sm:items-center justify-between">
            <div className="relative flex-1">
              <Search className="w-4 h-4 text-[#777777] absolute left-3 top-2.5" />
              <input
                type="text"
                value={search}
                onChange={(e) => setSearch(e.target.value)}
                placeholder="Search dishes, bowls, ramen, pizza..."
                className="w-full pl-9 pr-3 py-2 text-sm border border-[#E5E5E5] rounded-md focus:outline-none focus:border-[#F26A21]"
              />
            </div>
            <div className="flex items-center gap-2">
              <button
                onClick={() => setVegOnly(!vegOnly)}
                className={`px-3 py-2 text-xs font-medium rounded-md border ${
                  vegOnly ? 'bg-[#27834A] text-white border-[#27834A]' : 'bg-white text-[#222222] border-[#E5E5E5]'
                }`}
              >
                Vegetarian Only
              </button>
              {selectedRestaurant && (
                <Button variant="outline" size="sm" onClick={() => setSelectedRestaurant(null)}>
                  All Restaurants
                </Button>
              )}
            </div>
          </Card>

          {/* Restaurants Row */}
          <div>
            <h2 className="text-sm font-semibold uppercase tracking-wider text-[#777777] mb-3">
              Partner Restaurants
            </h2>
            <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
              {restaurants.map((r) => {
                const isSel = selectedRestaurant?.id === r.id;
                return (
                  <Card
                    key={r.id}
                    className={`overflow-hidden cursor-pointer transition-colors ${
                      isSel ? 'border-[#F26A21] ring-1 ring-[#F26A21]' : 'hover:border-[#252525]'
                    }`}
                  >
                    <div onClick={() => setSelectedRestaurant(isSel ? null : r)}>
                      {r.image_url && (
                        <img src={r.image_url} alt={r.name} className="w-full h-36 object-cover border-b border-[#E5E5E5]" />
                      )}
                      <div className="p-4">
                        <div className="flex items-center justify-between">
                          <h3 className="font-semibold text-[#222222]">{r.name}</h3>
                          <Badge tone="orange">★ {r.rating}</Badge>
                        </div>
                        <p className="text-xs text-[#777777] mt-1">{r.cuisine_type} · {r.delivery_time_mins} mins</p>
                        <p className="text-xs text-[#777777] mt-2 line-clamp-2">{r.description}</p>
                      </div>
                    </div>
                  </Card>
                );
              })}
            </div>
          </div>

          {/* Food Catalog */}
          <div>
            <h2 className="text-sm font-semibold uppercase tracking-wider text-[#777777] mb-3">
              {selectedRestaurant ? `${selectedRestaurant.name} Menu` : 'All Dishes'} ({filteredFoods.length})
            </h2>
            <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
              {filteredFoods.map((f) => {
                const isWished = wishlist.some((w) => w.id === f.id);
                return (
                  <Card key={f.id} className="overflow-hidden flex flex-col justify-between">
                    <div>
                      {f.image_url && (
                        <img src={f.image_url} alt={f.name} className="w-full h-40 object-cover border-b border-[#E5E5E5]" />
                      )}
                      <div className="p-4">
                        <div className="flex items-start justify-between gap-2">
                          <div>
                            <h3 className="font-semibold text-sm text-[#222222]">{f.name}</h3>
                            <p className="text-xs text-[#777777]">{f.category_name || 'Main'} · {f.prep_time_mins}m prep</p>
                          </div>
                          <button onClick={() => toggleWishlist(f.id)} className="text-[#777777] hover:text-[#F26A21]">
                            <Heart className={`w-4 h-4 ${isWished ? 'fill-[#F26A21] text-[#F26A21]' : ''}`} />
                          </button>
                        </div>
                        <p className="text-xs text-[#777777] mt-2 line-clamp-2">{f.description}</p>
                        <div className="flex items-center gap-2 mt-3">
                          {f.is_vegetarian && <Badge tone="success">Veg</Badge>}
                          {f.calories && <Badge tone="neutral">{f.calories} kcal</Badge>}
                        </div>
                      </div>
                    </div>
                    <div className="px-4 py-3 border-t border-[#E5E5E5] flex items-center justify-between bg-[#F7F7F5]">
                      <span className="font-semibold text-[#222222]">${f.price.toFixed(2)}</span>
                      <Button size="sm" onClick={() => addToCart(f)}>
                        <Plus className="w-3.5 h-3.5" /> Add
                      </Button>
                    </div>
                  </Card>
                );
              })}
            </div>
          </div>
        </div>
      )}

      {tab === 'cart' && (
        <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">
          <Card className="lg:col-span-7 p-6">
            <h2 className="text-base font-semibold text-[#222222] mb-4">Shopping Cart</h2>
            {cart.length === 0 ? (
              <p className="text-sm text-[#777777]">Your cart is empty. Browse dishes to get started.</p>
            ) : (
              <div className="divide-y divide-[#E5E5E5]">
                {cart.map((c) => (
                  <div key={c.food.id} className="py-3 flex items-center justify-between gap-3">
                    <div>
                      <p className="text-sm font-medium text-[#222222]">{c.food.name}</p>
                      <p className="text-xs text-[#777777]">${c.food.price.toFixed(2)} each</p>
                    </div>
                    <div className="flex items-center gap-2">
                      <button
                        onClick={() => updateQty(c.food.id, -1)}
                        className="p-1 border border-[#E5E5E5] rounded hover:bg-[#F7F7F5]"
                      >
                        <Minus className="w-3.5 h-3.5" />
                      </button>
                      <span className="w-6 text-center text-sm font-medium">{c.quantity}</span>
                      <button
                        onClick={() => updateQty(c.food.id, 1)}
                        className="p-1 border border-[#E5E5E5] rounded hover:bg-[#F7F7F5]"
                      >
                        <Plus className="w-3.5 h-3.5" />
                      </button>
                      <span className="w-16 text-right text-sm font-semibold">
                        ${(c.food.price * c.quantity).toFixed(2)}
                      </span>
                    </div>
                  </div>
                ))}
              </div>
            )}
          </Card>

          <Card className="lg:col-span-5 p-6 space-y-4">
            <h2 className="text-base font-semibold text-[#222222]">Checkout</h2>
            <div>
              <label className="block text-xs font-medium text-[#222222] mb-1">Delivery Address</label>
              <input
                type="text"
                value={selectedAddress}
                onChange={(e) => setSelectedAddress(e.target.value)}
                placeholder="Enter full delivery address"
                className="w-full px-3 py-2 text-sm border border-[#E5E5E5] rounded-md"
              />
            </div>
            <div>
              <label className="block text-xs font-medium text-[#222222] mb-1">Payment Method (Sandbox)</label>
              <select
                value={paymentMethod}
                onChange={(e) => setPaymentMethod(e.target.value)}
                className="w-full px-3 py-2 text-sm border border-[#E5E5E5] rounded-md bg-white"
              >
                <option value="CARD_SANDBOX">Credit / Debit Card (Sandbox)</option>
                <option value="UPI_SANDBOX">UPI / Instant Pay (Sandbox)</option>
                <option value="CASH">Cash on Delivery</option>
              </select>
            </div>
            <div>
              <label className="block text-xs font-medium text-[#222222] mb-1">Kitchen Notes</label>
              <input
                type="text"
                value={orderNotes}
                onChange={(e) => setOrderNotes(e.target.value)}
                placeholder="No onions, extra cutlery..."
                className="w-full px-3 py-2 text-sm border border-[#E5E5E5] rounded-md"
              />
            </div>
            <div className="border-t border-[#E5E5E5] pt-3 space-y-1.5 text-sm">
              <div className="flex justify-between text-[#777777]"><span>Subtotal</span><span>${subtotal.toFixed(2)}</span></div>
              <div className="flex justify-between text-[#777777]"><span>Tax (5%)</span><span>${tax.toFixed(2)}</span></div>
              <div className="flex justify-between text-[#777777]"><span>Delivery Fee</span><span>${deliveryFee.toFixed(2)}</span></div>
              <div className="flex justify-between font-semibold text-[#222222] text-base pt-1 border-t border-[#E5E5E5]">
                <span>Total</span><span>${total.toFixed(2)}</span>
              </div>
            </div>
            <Button onClick={handleCheckout} disabled={cart.length === 0} className="w-full" size="lg">
              Place Order (${total.toFixed(2)})
            </Button>
          </Card>
        </div>
      )}

      {tab === 'orders' && (
        <div className="space-y-4">
          <h2 className="text-base font-semibold text-[#222222]">Order Tracking & History</h2>
          {orders.map((o) => (
            <Card key={o.id} className="p-5">
              <div className="flex flex-wrap items-center justify-between gap-2 pb-3 border-b border-[#E5E5E5]">
                <div>
                  <span className="font-semibold text-[#222222]">{o.order_number}</span>
                  <span className="text-xs text-[#777777] ml-2">· {o.restaurant_name}</span>
                </div>
                <div className="flex items-center gap-2">
                  <Badge tone={statusTone(o.status)}>{o.status}</Badge>
                  <span className="font-semibold text-sm">${o.total_amount.toFixed(2)}</span>
                </div>
              </div>
              <div className="mt-3 text-xs text-[#777777] space-y-1">
                {o.items.map((it) => (
                  <div key={it.id} className="flex justify-between">
                    <span>{it.quantity}× {it.item_name}</span>
                    <span>${it.total_price.toFixed(2)}</span>
                  </div>
                ))}
              </div>
              <div className="mt-3 pt-3 border-t border-[#E5E5E5] flex flex-wrap items-center justify-between gap-2 text-xs text-[#777777]">
                <span>Invoice: {o.invoice_number} · Payment: {o.payment_method}</span>
                {o.status === 'DELIVERED' && (
                  <Button
                    size="sm"
                    variant="outline"
                    onClick={() => setReviewForm({ restaurant_id: o.restaurant_id, rating: 5, comment: '' })}
                  >
                    <Star className="w-3.5 h-3.5" /> Rate Order
                  </Button>
                )}
              </div>
            </Card>
          ))}

          {reviewForm && (
            <Card className="p-5 border-[#F26A21]">
              <h3 className="text-sm font-semibold mb-3">Leave a Review</h3>
              <form onSubmit={submitReview} className="space-y-3">
                <div>
                  <label className="block text-xs font-medium mb-1">Rating (1-5)</label>
                  <select
                    value={reviewForm.rating}
                    onChange={(e) => setReviewForm({ ...reviewForm, rating: Number(e.target.value) })}
                    className="px-3 py-1.5 border border-[#E5E5E5] rounded-md text-sm bg-white"
                  >
                    {[5, 4, 3, 2, 1].map((n) => (
                      <option key={n} value={n}>{n} Stars</option>
                    ))}
                  </select>
                </div>
                <textarea
                  required
                  value={reviewForm.comment}
                  onChange={(e) => setReviewForm({ ...reviewForm, comment: e.target.value })}
                  placeholder="Share your feedback on food quality and delivery..."
                  className="w-full p-2.5 text-sm border border-[#E5E5E5] rounded-md"
                  rows={3}
                />
                <div className="flex gap-2">
                  <Button type="submit" size="sm">Submit Review</Button>
                  <Button type="button" size="sm" variant="outline" onClick={() => setReviewForm(null)}>Cancel</Button>
                </div>
              </form>
            </Card>
          )}
        </div>
      )}

      {tab === 'wishlist' && (
        <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
          {wishlist.map((w) => (
            <Card key={w.id} className="p-4 flex items-center justify-between">
              <div>
                <p className="font-medium text-sm text-[#222222]">{w.name}</p>
                <p className="text-xs text-[#777777]">${w.price.toFixed(2)}</p>
              </div>
              <Button size="sm" variant="outline" onClick={() => toggleWishlist(w.id)}>
                <Trash2 className="w-3.5 h-3.5" />
              </Button>
            </Card>
          ))}
          {wishlist.length === 0 && <p className="text-sm text-[#777777]">No saved dishes yet.</p>}
        </div>
      )}

      {tab === 'profile' && (
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
          <Card className="p-6 space-y-4">
            <h2 className="text-base font-semibold text-[#222222] flex items-center gap-2">
              <MapPin className="w-4 h-4 text-[#F26A21]" /> Saved Addresses
            </h2>
            <div className="space-y-2">
              {addresses.map((a) => (
                <div key={a.id} className="p-3 border border-[#E5E5E5] rounded-md flex items-center justify-between">
                  <div>
                    <p className="text-sm font-medium">{a.label} {a.is_default && <Badge tone="orange">Default</Badge>}</p>
                    <p className="text-xs text-[#777777]">{a.street}, {a.city}, {a.state} {a.postal_code}</p>
                  </div>
                  <button
                    onClick={async () => { await apiRequest(`/auth/addresses/${a.id}`, { method: 'DELETE' }); loadData(); }}
                    className="text-[#D94343] text-xs"
                  >
                    Remove
                  </button>
                </div>
              ))}
            </div>
            <form onSubmit={handleAddAddress} className="space-y-2.5 pt-3 border-t border-[#E5E5E5]">
              <p className="text-xs font-semibold text-[#222222]">Add New Address</p>
              <input
                required
                placeholder="Label (Home, Office)"
                value={newAddr.label}
                onChange={(e) => setNewAddr({ ...newAddr, label: e.target.value })}
                className="w-full px-3 py-1.5 text-sm border border-[#E5E5E5] rounded-md"
              />
              <input
                required
                placeholder="Street Address"
                value={newAddr.street}
                onChange={(e) => setNewAddr({ ...newAddr, street: e.target.value })}
                className="w-full px-3 py-1.5 text-sm border border-[#E5E5E5] rounded-md"
              />
              <div className="grid grid-cols-3 gap-2">
                <input required placeholder="City" value={newAddr.city} onChange={(e) => setNewAddr({ ...newAddr, city: e.target.value })} className="px-2 py-1.5 text-sm border border-[#E5E5E5] rounded-md" />
                <input required placeholder="State" value={newAddr.state} onChange={(e) => setNewAddr({ ...newAddr, state: e.target.value })} className="px-2 py-1.5 text-sm border border-[#E5E5E5] rounded-md" />
                <input required placeholder="ZIP" value={newAddr.postal_code} onChange={(e) => setNewAddr({ ...newAddr, postal_code: e.target.value })} className="px-2 py-1.5 text-sm border border-[#E5E5E5] rounded-md" />
              </div>
              <Button type="submit" size="sm">Save Address</Button>
            </form>
          </Card>

          <Card className="p-6 space-y-3">
            <h2 className="text-base font-semibold text-[#222222] flex items-center gap-2">
              <CheckCircle2 className="w-4 h-4 text-[#27834A]" /> Notifications
            </h2>
            <div className="space-y-2">
              {notifications.map((n) => (
                <div key={n.id} className="p-3 border border-[#E5E5E5] rounded-md bg-[#F7F7F5]">
                  <p className="text-xs font-semibold text-[#222222]">{n.title}</p>
                  <p className="text-xs text-[#777777] mt-0.5">{n.message}</p>
                </div>
              ))}
            </div>
          </Card>
        </div>
      )}
    </AppShell>
  );
};

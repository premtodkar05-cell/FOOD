import React, { useState } from 'react';
import { UtensilsCrossed } from 'lucide-react';
import { useAuth } from '../context/AuthContext';
import { Badge, Button, Card } from '../components/ui/Primitives';

const DEMO_ACCOUNTS = [
  { label: 'Customer', email: 'customer@foodfusion.erp', desc: 'Browse, cart, checkout & track orders' },
  { label: 'Restaurant Admin', email: 'owner@saffronember.com', desc: 'Menu, inventory, finance & HR ERP' },
  { label: 'Kitchen Staff', email: 'chef@saffronember.com', desc: 'Real-time Kitchen Display System' },
  { label: 'Delivery Partner', email: 'driver@foodfusion.erp', desc: 'Pickup & delivery dispatch' },
  { label: 'Super Admin', email: 'superadmin@foodfusion.erp', desc: 'Platform analytics, AI & RBAC' },
];

export const AuthPage: React.FC = () => {
  const { login, register } = useAuth();
  const [mode, setMode] = useState<'login' | 'register'>('login');
  const [email, setEmail] = useState('customer@foodfusion.erp');
  const [password, setPassword] = useState('FoodFusion@2026');
  const [fullName, setFullName] = useState('');
  const [phone, setPhone] = useState('');
  const [role, setRole] = useState('customer');
  const [error, setError] = useState('');
  const [submitting, setSubmitting] = useState(false);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError('');
    setSubmitting(true);
    try {
      if (mode === 'login') {
        await login(email, password);
      } else {
        await register({ email, full_name: fullName, phone, password, role });
      }
    } catch (err: unknown) {
      setError(err instanceof Error ? err.message : 'Authentication failed');
    } finally {
      setSubmitting(false);
    }
  };

  const quickLogin = async (demoEmail: string) => {
    setError('');
    setSubmitting(true);
    try {
      await login(demoEmail, 'FoodFusion@2026');
    } catch (err: unknown) {
      setError(err instanceof Error ? err.message : 'Demo login failed');
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="min-h-screen bg-[#F7F7F5] flex flex-col justify-center py-10 px-4">
      <div className="max-w-4xl w-full mx-auto grid grid-cols-1 lg:grid-cols-12 gap-6 items-start">
        {/* Left: Auth Card */}
        <Card className="lg:col-span-7 p-6 sm:p-8">
          <div className="flex items-center gap-3 mb-6">
            <div className="w-10 h-10 rounded-md bg-[#F26A21] flex items-center justify-center text-white">
              <UtensilsCrossed className="w-5 h-5" />
            </div>
            <div>
              <h1 className="text-xl font-bold text-[#222222]">FoodFusion ERP</h1>
              <p className="text-xs text-[#777777]">Smart Food Ordering & Restaurant Management System</p>
            </div>
          </div>

          <div className="flex border-b border-[#E5E5E5] mb-6">
            <button
              type="button"
              onClick={() => { setMode('login'); setError(''); }}
              className={`pb-2.5 px-4 text-sm font-medium border-b-2 transition-colors ${
                mode === 'login'
                  ? 'border-[#F26A21] text-[#222222]'
                  : 'border-transparent text-[#777777] hover:text-[#222222]'
              }`}
            >
              Sign In
            </button>
            <button
              type="button"
              onClick={() => { setMode('register'); setError(''); }}
              className={`pb-2.5 px-4 text-sm font-medium border-b-2 transition-colors ${
                mode === 'register'
                  ? 'border-[#F26A21] text-[#222222]'
                  : 'border-transparent text-[#777777] hover:text-[#222222]'
              }`}
            >
              Create Account
            </button>
          </div>

          {error && (
            <div className="mb-4 p-3 rounded-md bg-[#FCECEC] border border-[#F2BCBC] text-[#D94343] text-xs font-medium">
              {error}
            </div>
          )}

          <form onSubmit={handleSubmit} className="space-y-4">
            {mode === 'register' && (
              <>
                <div>
                  <label className="block text-xs font-medium text-[#222222] mb-1">Full Name</label>
                  <input
                    required
                    type="text"
                    value={fullName}
                    onChange={(e) => setFullName(e.target.value)}
                    placeholder="Elena Rostova"
                    className="w-full px-3 py-2 text-sm bg-white border border-[#E5E5E5] rounded-md focus:outline-none focus:border-[#F26A21]"
                  />
                </div>
                <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
                  <div>
                    <label className="block text-xs font-medium text-[#222222] mb-1">Phone</label>
                    <input
                      type="text"
                      value={phone}
                      onChange={(e) => setPhone(e.target.value)}
                      placeholder="+1-555-0199"
                      className="w-full px-3 py-2 text-sm bg-white border border-[#E5E5E5] rounded-md focus:outline-none focus:border-[#F26A21]"
                    />
                  </div>
                  <div>
                    <label className="block text-xs font-medium text-[#222222] mb-1">Account Type</label>
                    <select
                      value={role}
                      onChange={(e) => setRole(e.target.value)}
                      className="w-full px-3 py-2 text-sm bg-white border border-[#E5E5E5] rounded-md focus:outline-none focus:border-[#F26A21]"
                    >
                      <option value="customer">Customer</option>
                      <option value="delivery_partner">Delivery Partner</option>
                    </select>
                  </div>
                </div>
              </>
            )}

            <div>
              <label className="block text-xs font-medium text-[#222222] mb-1">Email Address</label>
              <input
                required
                type="email"
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                className="w-full px-3 py-2 text-sm bg-white border border-[#E5E5E5] rounded-md focus:outline-none focus:border-[#F26A21]"
              />
            </div>

            <div>
              <label className="block text-xs font-medium text-[#222222] mb-1">Password</label>
              <input
                required
                type="password"
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                className="w-full px-3 py-2 text-sm bg-white border border-[#E5E5E5] rounded-md focus:outline-none focus:border-[#F26A21]"
              />
            </div>

            <Button type="submit" disabled={submitting} className="w-full" size="lg">
              {submitting ? 'Authenticating...' : mode === 'login' ? 'Sign In to FoodFusion' : 'Create Account'}
            </Button>
          </form>
        </Card>

        {/* Right: Clearly Labeled Demo Accounts */}
        <Card className="lg:col-span-5 p-6">
          <div className="flex items-center justify-between mb-3">
            <h2 className="text-sm font-semibold text-[#222222]">Quick Demo Access</h2>
            <Badge tone="warning">Seeded Demo Data</Badge>
          </div>
          <p className="text-xs text-[#777777] mb-4">
            Select any role below to sign in with seeded credentials (password: <code className="text-[#222222] font-mono">FoodFusion@2026</code>).
          </p>
          <div className="space-y-2.5">
            {DEMO_ACCOUNTS.map((acc) => (
              <button
                key={acc.email}
                type="button"
                disabled={submitting}
                onClick={() => quickLogin(acc.email)}
                className="w-full text-left p-3 rounded-md border border-[#E5E5E5] bg-[#FFFFFF] hover:bg-[#F7F7F5] hover:border-[#F26A21] transition-colors"
              >
                <div className="flex items-center justify-between">
                  <span className="text-sm font-medium text-[#222222]">{acc.label}</span>
                  <span className="text-xs font-medium text-[#F26A21]">Sign in →</span>
                </div>
                <p className="text-xs text-[#777777] mt-0.5">{acc.desc}</p>
              </button>
            ))}
          </div>
        </Card>
      </div>
    </div>
  );
};

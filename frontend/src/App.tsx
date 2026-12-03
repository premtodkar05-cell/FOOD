import React from 'react';
import { AuthProvider, useAuth } from './context/AuthContext';
import { AuthPage } from './pages/AuthPage';
import { CustomerApp } from './pages/CustomerApp';
import { DeliveryApp } from './pages/DeliveryApp';
import { KitchenDisplay } from './pages/KitchenDisplay';
import { RestaurantAdminApp } from './pages/RestaurantAdminApp';
import { SuperAdminApp } from './pages/SuperAdminApp';

const RoleRouter: React.FC = () => {
  const { user, loading } = useAuth();

  if (loading) {
    return (
      <div className="min-h-screen bg-[#F7F7F5] flex items-center justify-center text-sm text-[#777777]">
        Loading FoodFusion ERP...
      </div>
    );
  }

  if (!user) {
    return <AuthPage />;
  }

  switch (user.role) {
    case 'customer':
      return <CustomerApp />;
    case 'restaurant_admin':
      return <RestaurantAdminApp />;
    case 'kitchen_staff':
      return <KitchenDisplay />;
    case 'delivery_partner':
      return <DeliveryApp />;
    case 'super_admin':
      return <SuperAdminApp />;
    default:
      return <CustomerApp />;
  }
};

export function App() {
  return (
    <AuthProvider>
      <RoleRouter />
    </AuthProvider>
  );
}

export default App;

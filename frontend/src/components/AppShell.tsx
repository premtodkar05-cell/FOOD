import React, { useState } from 'react';
import { Bell, LogOut, Menu, X } from 'lucide-react';
import { useAuth } from '../context/AuthContext';
import { Badge, Button } from './ui/Primitives';

export interface NavItem {
  id: string;
  label: string;
  icon: React.ReactNode;
}

interface AppShellProps {
  title: string;
  subtitle?: string;
  navItems: NavItem[];
  activeTab: string;
  onTabChange: (id: string) => void;
  unreadNotifications?: number;
  onOpenNotifications?: () => void;
  children: React.ReactNode;
}

export const AppShell: React.FC<AppShellProps> = ({
  title,
  subtitle,
  navItems,
  activeTab,
  onTabChange,
  unreadNotifications = 0,
  onOpenNotifications,
  children,
}) => {
  const { user, logout } = useAuth();
  const [mobileOpen, setMobileOpen] = useState(false);

  const sidebarContent = (
    <div className="flex flex-col h-full bg-[#252525] text-white">
      <div className="px-5 py-4 border-b border-[#383838] flex items-center justify-between">
        <div className="flex items-center gap-2.5">
          <div className="w-8 h-8 rounded-md bg-[#F26A21] flex items-center justify-center font-bold text-white text-sm">
            FF
          </div>
          <div>
            <p className="text-sm font-semibold tracking-tight text-white">FoodFusion ERP</p>
            <p className="text-[11px] text-[#A3A3A3] capitalize">{user?.role.replace('_', ' ')}</p>
          </div>
        </div>
        <button className="lg:hidden text-[#A3A3A3]" onClick={() => setMobileOpen(false)}>
          <X className="w-5 h-5" />
        </button>
      </div>

      <nav className="flex-1 px-3 py-4 space-y-1 overflow-y-auto">
        {navItems.map((item) => {
          const active = item.id === activeTab;
          return (
            <button
              key={item.id}
              onClick={() => {
                onTabChange(item.id);
                setMobileOpen(false);
              }}
              className={`w-full flex items-center gap-3 px-3 py-2 rounded-md text-sm font-medium transition-colors ${
                active
                  ? 'bg-[#F26A21] text-white'
                  : 'text-[#D4D4D4] hover:bg-[#333333] hover:text-white'
              }`}
            >
              {item.icon}
              <span>{item.label}</span>
            </button>
          );
        })}
      </nav>

      <div className="p-4 border-t border-[#383838]">
        <div className="mb-3">
          <p className="text-xs font-medium text-white truncate">{user?.full_name}</p>
          <p className="text-[11px] text-[#A3A3A3] truncate">{user?.email}</p>
        </div>
        <Button
          variant="outline"
          size="sm"
          onClick={logout}
          className="w-full bg-[#333333] text-white border-[#444444] hover:bg-[#404040]"
        >
          <LogOut className="w-3.5 h-3.5" />
          Sign Out
        </Button>
      </div>
    </div>
  );

  return (
    <div className="min-h-screen flex bg-[#F7F7F5]">
      {/* Desktop Sidebar */}
      <aside className="hidden lg:block w-64 shrink-0 border-r border-[#E5E5E5]">
        <div className="sticky top-0 h-screen">{sidebarContent}</div>
      </aside>

      {/* Mobile Drawer */}
      {mobileOpen && (
        <div className="fixed inset-0 z-50 lg:hidden flex">
          <div className="w-64 h-full">{sidebarContent}</div>
          <div className="flex-1 bg-black/40" onClick={() => setMobileOpen(false)} />
        </div>
      )}

      {/* Main Content */}
      <div className="flex-1 flex flex-col min-w-0">
        <header className="sticky top-0 z-30 bg-[#FFFFFF] border-b border-[#E5E5E5] px-4 lg:px-8 py-3.5 flex items-center justify-between">
          <div className="flex items-center gap-3">
            <button
              onClick={() => setMobileOpen(true)}
              className="lg:hidden p-1.5 rounded-md border border-[#E5E5E5] text-[#222222]"
            >
              <Menu className="w-5 h-5" />
            </button>
            <div>
              <h1 className="text-lg font-semibold text-[#222222] leading-tight">{title}</h1>
              {subtitle && <p className="text-xs text-[#777777]">{subtitle}</p>}
            </div>
          </div>

          <div className="flex items-center gap-3">
            <Badge tone="orange">Live ERP</Badge>
            {onOpenNotifications && (
              <button
                onClick={onOpenNotifications}
                className="relative p-2 rounded-md border border-[#E5E5E5] bg-[#FFFFFF] hover:bg-[#F7F7F5] text-[#222222]"
              >
                <Bell className="w-4 h-4" />
                {unreadNotifications > 0 && (
                  <span className="absolute -top-1 -right-1 w-4 h-4 rounded-full bg-[#F26A21] text-white text-[10px] font-bold flex items-center justify-center">
                    {unreadNotifications}
                  </span>
                )}
              </button>
            )}
          </div>
        </header>

        <main className="flex-1 p-4 lg:p-8 max-w-7xl w-full mx-auto">{children}</main>
      </div>
    </div>
  );
};

import React, { useEffect, useState } from 'react';
import { NavLink } from 'react-router-dom';
import {
  Activity,
  AlertTriangle,
  BarChart3,
  Building2,
  Database,
  Droplets,
  FileText,
  Gauge,
  LayoutDashboard,
  Lightbulb,
  Menu,
  Moon,
  RefreshCw,
  Settings,
  Sun,
  Wrench,
  X,
  Zap,
} from 'lucide-react';
import { useAppContext } from '../context/AppContext';
import { systemService } from '../services/api';

const NAV_GROUPS = [
  {
    group: 'Workspace',
    items: [{ to: '/dashboard', label: 'Overview', icon: LayoutDashboard }],
  },
  {
    group: 'Resource Intelligence',
    items: [
      { to: '/electricity', label: 'Electricity', icon: Zap },
      { to: '/water', label: 'Water', icon: Droplets },
      { to: '/equipment', label: 'Equipment', icon: Wrench },
    ],
  },
  {
    group: 'Performance',
    items: [
      { to: '/anomalies', label: 'Anomaly Detection', icon: AlertTriangle },
      { to: '/efficiency', label: 'Efficiency Assessment', icon: Gauge },
      { to: '/optimisation', label: 'Optimisation Centre', icon: Lightbulb },
    ],
  },
  {
    group: 'Management',
    items: [
      { to: '/data-management', label: 'Data Management', icon: Database },
      { to: '/ml-insights', label: 'Model Performance', icon: Activity },
      { to: '/reports', label: 'Reports', icon: FileText },
      { to: '/building-setup', label: 'Building Setup', icon: Building2 },
      { to: '/settings', label: 'Settings', icon: Settings },
    ],
  },
];

export const AppLayout: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const {
    buildings,
    selectedBuildingId,
    setSelectedBuildingId,
    activeDataset,
    startDate,
    endDate,
    setStartDate,
    setEndDate,
    darkMode,
    toggleDarkMode,
    triggerRefresh,
  } = useAppContext();
  const [mobileOpen, setMobileOpen] = useState(false);
  const [apiConnected, setApiConnected] = useState<boolean | null>(null);

  const checkHealth = async () => {
    try {
      const h = await systemService.health();
      setApiConnected(h.status === 'healthy');
    } catch {
      setApiConnected(false);
    }
  };

  useEffect(() => {
    checkHealth();
  }, []);

  const handleManualRefresh = () => {
    checkHealth();
    triggerRefresh();
  };

  const sidebarBody = (
    <div className="flex flex-col h-full justify-between py-5 px-3">
      <div className="space-y-5">
        <NavLink to="/" onClick={() => setMobileOpen(false)} className="flex items-center gap-3 px-2.5">
          <div className="w-8 h-8 rounded-lg bg-[#0F172A] dark:bg-[#2563EB] flex items-center justify-center text-white">
            <BarChart3 className="w-4 h-4" />
          </div>
          <div>
            <div className="font-bold text-sm tracking-tight text-[#0F172A] dark:text-white">SmartTower AI</div>
            <div className="text-[11px] text-[#64748B] dark:text-slate-400">Building Intelligence</div>
          </div>
        </NavLink>

        <nav className="space-y-4" aria-label="Primary Navigation">
          {NAV_GROUPS.map((section) => (
            <div key={section.group}>
              <div className="text-[10px] font-semibold uppercase tracking-wider text-[#64748B] px-2.5 mb-1.5">
                {section.group}
              </div>
              <div className="space-y-0.5">
                {section.items.map(({ to, label, icon: Icon }) => (
                  <NavLink
                    key={to}
                    to={to}
                    onClick={() => setMobileOpen(false)}
                    className={({ isActive }) =>
                      `flex items-center gap-2.5 px-2.5 py-2 rounded-lg text-[13px] font-medium transition ${
                        isActive
                          ? 'bg-[#2563EB]/10 text-[#2563EB] dark:bg-blue-500/20 dark:text-blue-400 font-semibold'
                          : 'text-[#1E293B] dark:text-slate-300 hover:bg-slate-100 dark:hover:bg-slate-800'
                      }`
                    }
                  >
                    <Icon className="w-4 h-4 shrink-0" />
                    <span className="truncate">{label}</span>
                  </NavLink>
                ))}
              </div>
            </div>
          ))}
        </nav>
      </div>

      <div className="px-2.5 pt-4 border-t border-[#E2E8F0] dark:border-slate-800 text-[11px] text-[#64748B] dark:text-slate-400 space-y-1">
        <div className="font-medium text-[#1E293B] dark:text-slate-300">SmartTower Platform</div>
        <div>Operational intelligence for efficient buildings.</div>
      </div>
    </div>
  );

  return (
    <div className="min-h-screen flex bg-[#F8FAFC] dark:bg-slate-950 text-[#1E293B] dark:text-slate-100">
      {/* Desktop Sidebar */}
      <aside className="hidden lg:block w-60 shrink-0 bg-white dark:bg-slate-900 border-r border-[#E2E8F0] dark:border-slate-800 sticky top-0 h-screen overflow-y-auto">
        {sidebarBody}
      </aside>

      {/* Mobile Drawer */}
      {mobileOpen && (
        <div className="fixed inset-0 z-50 lg:hidden flex">
          <div className="w-60 bg-white dark:bg-slate-900 h-full shadow-xl overflow-y-auto">{sidebarBody}</div>
          <div className="flex-1 bg-slate-900/40" onClick={() => setMobileOpen(false)} />
        </div>
      )}

      {/* Main Workspace */}
      <div className="flex-1 flex flex-col min-w-0">
        <header className="sticky top-0 z-30 bg-white/95 dark:bg-slate-900/95 backdrop-blur border-b border-[#E2E8F0] dark:border-slate-800 px-4 sm:px-6 py-2.5">
          <div className="flex flex-wrap items-center justify-between gap-3">
            <div className="flex flex-wrap items-center gap-2.5">
              <button
                type="button"
                onClick={() => setMobileOpen(!mobileOpen)}
                className="lg:hidden p-1.5 rounded-lg border border-[#E2E8F0] dark:border-slate-700"
                aria-label="Toggle navigation"
              >
                {mobileOpen ? <X className="w-4 h-4" /> : <Menu className="w-4 h-4" />}
              </button>

              <select
                value={selectedBuildingId}
                onChange={(e) => setSelectedBuildingId(Number(e.target.value))}
                aria-label="Select Building"
                className="text-xs sm:text-sm font-medium bg-[#F8FAFC] dark:bg-slate-800 border border-[#E2E8F0] dark:border-slate-700 rounded-lg px-2.5 py-1.5"
              >
                {buildings.map((b) => (
                  <option key={b.id} value={b.id}>
                    {b.name} — {b.location}
                  </option>
                ))}
              </select>

              {activeDataset && (
                <span
                  title={
                    activeDataset.is_synthetic
                      ? `Simulation Dataset (Seed ${activeDataset.random_seed ?? 42}) — historical simulation, not live meter feed`
                      : `Imported Dataset (${activeDataset.source})`
                  }
                  className="inline-flex items-center gap-1.5 px-2.5 py-1 rounded-md text-[11px] font-medium bg-slate-100 text-[#1E293B] border border-[#E2E8F0] dark:bg-slate-800 dark:text-slate-300 dark:border-slate-700"
                >
                  <span className={`w-1.5 h-1.5 rounded-full ${activeDataset.is_synthetic ? 'bg-[#D97706]' : 'bg-[#059669]'}`} />
                  {activeDataset.is_synthetic ? `Simulation Data (Seed ${activeDataset.random_seed ?? 42})` : 'Imported Dataset'}
                </span>
              )}
            </div>

            <div className="flex flex-wrap items-center gap-2">
              <div className="flex items-center gap-1.5 text-xs">
                <input
                  type="date"
                  value={startDate}
                  onChange={(e) => setStartDate(e.target.value)}
                  aria-label="Assessment period start date"
                  className="bg-[#F8FAFC] dark:bg-slate-800 border border-[#E2E8F0] dark:border-slate-700 rounded-lg px-2 py-1 text-xs"
                />
                <span className="text-[#64748B]">to</span>
                <input
                  type="date"
                  value={endDate}
                  onChange={(e) => setEndDate(e.target.value)}
                  aria-label="Assessment period end date"
                  className="bg-[#F8FAFC] dark:bg-slate-800 border border-[#E2E8F0] dark:border-slate-700 rounded-lg px-2 py-1 text-xs"
                />
                {(startDate || endDate) && (
                  <button
                    type="button"
                    onClick={() => {
                      setStartDate('');
                      setEndDate('');
                    }}
                    className="text-xs text-[#2563EB] hover:underline px-1"
                  >
                    Clear
                  </button>
                )}
              </div>

              <button
                type="button"
                onClick={handleManualRefresh}
                aria-label="Refresh analytics data"
                title="Refresh analytics"
                className="inline-flex items-center gap-1 px-2.5 py-1.5 rounded-lg border border-[#E2E8F0] dark:border-slate-700 text-xs font-medium hover:bg-slate-50 dark:hover:bg-slate-800"
              >
                <RefreshCw className="w-3.5 h-3.5 text-[#64748B]" />
                <span className="hidden sm:inline">Refresh</span>
              </button>

              {apiConnected !== null && (
                <span
                  className={`hidden md:inline-flex items-center gap-1.5 px-2 py-1 rounded-md text-[11px] font-medium border ${
                    apiConnected
                      ? 'bg-emerald-50/80 text-[#059669] border-emerald-200 dark:bg-emerald-950/40 dark:border-emerald-800'
                      : 'bg-red-50 text-[#DC2626] border-red-200 dark:bg-red-950/40 dark:border-red-800'
                  }`}
                >
                  <span className={`w-1.5 h-1.5 rounded-full ${apiConnected ? 'bg-[#059669]' : 'bg-[#DC2626]'}`} />
                  {apiConnected ? 'API Connected' : 'API Offline'}
                </span>
              )}

              <button
                type="button"
                onClick={toggleDarkMode}
                aria-label="Toggle colour theme"
                className="p-1.5 rounded-lg border border-[#E2E8F0] dark:border-slate-700 hover:bg-slate-50 dark:hover:bg-slate-800"
              >
                {darkMode ? <Sun className="w-4 h-4 text-[#D97706]" /> : <Moon className="w-4 h-4 text-[#64748B]" />}
              </button>
            </div>
          </div>
        </header>

        <main className="flex-1 p-4 sm:p-6 max-w-[1440px] w-full mx-auto">{children}</main>
      </div>
    </div>
  );
};

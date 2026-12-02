import React, { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import {
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  Legend,
  Pie,
  PieChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts';
import { AlertTriangle, ArrowUpRight, Droplets, Gauge, IndianRupee, Zap } from 'lucide-react';
import { useAppContext } from '../context/AppContext';
import { analyticsService, extractErrorMessage } from '../services/api';
import type { OverviewResponse } from '../types/api';
import { EmptyState, ErrorBanner, SeverityBadge, SkeletonGrid } from '../components/StateViews';

const PIE_COLORS = ['#2563EB', '#06B6D4', '#10B981', '#F59E0B', '#6366F1', '#64748B'];

export const OverviewDashboardPage: React.FC = () => {
  const { selectedBuildingId, startDate, endDate, refreshTick } = useAppContext();
  const [data, setData] = useState<OverviewResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  const load = async () => {
    setLoading(true);
    setError('');
    try {
      const res = await analyticsService.overview(selectedBuildingId, startDate, endDate);
      setData(res);
    } catch (err) {
      setError(extractErrorMessage(err));
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    load();
  }, [selectedBuildingId, startDate, endDate, refreshTick]);

  if (loading) return <SkeletonGrid count={4} />;
  if (error) return <ErrorBanner message={error} onRetry={load} />;
  if (!data) {
    return (
      <EmptyState
        title="No analytics available"
        subtitle="Generate a synthetic dataset or upload a building CSV in Data Hub to run ML predictions."
        action={
          <Link to="/data-management" className="px-4 py-2 rounded-xl bg-[#2563EB] text-white text-sm font-medium">
            Open Data Hub
          </Link>
        }
      />
    );
  }

  const eff = data.efficiency;
  const recentDaily = data.daily_series.slice(-30);
  const equipList = Object.values(eff.equipment_scores);

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-xl font-bold tracking-tight text-[#0F172A] dark:text-white">Building Overview</h1>
          <p className="text-xs sm:text-sm text-[#64748B]">
            {data.building.name} • {data.dataset.row_count.toLocaleString()} hourly records ({String(eff.period_start).slice(0, 10)} to{' '}
            {String(eff.period_end).slice(0, 10)})
            {data.last_processed_at && ` • Last processed ${data.last_processed_at.slice(0, 16).replace('T', ' ')}`}
          </p>
        </div>
        <div className="flex items-center gap-2">
          <Link
            to="/efficiency"
            className="inline-flex items-center gap-1.5 px-3.5 py-2 rounded-lg border border-[#E2E8F0] dark:border-slate-700 bg-white dark:bg-slate-900 text-xs font-semibold text-[#1E293B] dark:text-slate-200 hover:bg-slate-50"
          >
            Efficiency Details
          </Link>
          <Link
            to="/reports"
            className="inline-flex items-center gap-1.5 px-4 py-2 rounded-lg bg-[#2563EB] hover:bg-blue-700 text-white text-xs font-semibold transition"
          >
            Generate Report
            <ArrowUpRight className="w-4 h-4" />
          </Link>
        </div>
      </div>

      {/* KPI Cards */}
      <div className="grid grid-cols-1 sm:grid-cols-2 xl:grid-cols-4 gap-4">
        <div className="card-surface p-5 space-y-2">
          <div className="flex items-center justify-between text-xs font-medium text-[#64748B]">
            <span>Overall Building Efficiency</span>
            <Gauge className="w-4 h-4 text-[#059669]" />
          </div>
          <div className="text-3xl font-bold text-[#0F172A] dark:text-white">{eff.overall_score.toFixed(1)}%</div>
          <div className="text-xs text-[#64748B]">
            Data coverage: {eff.data_coverage_pct}% ({eff.confidence_level.toUpperCase()} confidence)
          </div>
        </div>

        <div className="card-surface p-5 space-y-2">
          <div className="flex items-center justify-between text-xs font-medium text-[#64748B]">
            <span>Total Electricity Consumption</span>
            <Zap className="w-4 h-4 text-[#2563EB]" />
          </div>
          <div className="text-3xl font-bold text-[#0F172A] dark:text-white">{eff.total_actual_electricity_kwh.toLocaleString()} kWh</div>
          <div className="text-xs text-[#64748B]">
            Expected: {eff.total_expected_electricity_kwh.toLocaleString()} kWh • EUI: {eff.eui_kwh_per_sqm} kWh/m²
          </div>
        </div>

        <div className="card-surface p-5 space-y-2">
          <div className="flex items-center justify-between text-xs font-medium text-[#64748B]">
            <span>Total Water Consumption</span>
            <Droplets className="w-4 h-4 text-[#2563EB]" />
          </div>
          <div className="text-3xl font-bold text-[#0F172A] dark:text-white">{(eff.total_actual_water_litres / 1000).toFixed(1)} kL</div>
          <div className="text-xs text-[#64748B]">
            Excess: {eff.excess_water_litres.toLocaleString()} L • WUI: {eff.wui_litres_per_sqm} L/m²
          </div>
        </div>

        <div className="card-surface p-5 space-y-2">
          <div className="flex items-center justify-between text-xs font-medium text-[#64748B]">
            <span>Potential Avoidable Cost</span>
            <IndianRupee className="w-4 h-4 text-[#D97706]" />
          </div>
          <div className="text-3xl font-bold text-[#059669]">
            ₹{eff.potential_avoidable_cost_inr.toLocaleString()}
          </div>
          <div className="text-xs text-[#64748B]">
            {data.anomaly_summary.open} active anomalies ({data.anomaly_summary.critical} critical)
          </div>
        </div>
      </div>

      {/* Main Charts Row */}
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-5">
        <div className="lg:col-span-8 card-surface p-5">
          <div className="flex items-center justify-between mb-4">
            <div>
              <h2 className="font-semibold text-base text-[#0F172A] dark:text-white">Actual vs Expected Electricity Consumption</h2>
              <p className="text-xs text-[#64748B]">Daily electricity usage vs baseline demand (kWh/day)</p>
            </div>
          </div>
          <div className="h-72">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={recentDaily}>
                <CartesianGrid strokeDasharray="3 3" stroke="#E2E8F0" />
                <XAxis dataKey="date" tick={{ fontSize: 11 }} tickFormatter={(v) => String(v).slice(5)} />
                <YAxis tick={{ fontSize: 11 }} label={{ value: 'kWh', angle: -90, position: 'insideLeft', style: { fontSize: 11, fill: '#64748B' } }} />
                <Tooltip formatter={(val: number) => `${val.toLocaleString()} kWh`} />
                <Legend />
                <Bar dataKey="actual_electricity_kwh" name="Actual (kWh)" fill="#2563EB" radius={[4, 4, 0, 0]} isAnimationActive={false} />
                <Bar dataKey="expected_electricity_kwh" name="Expected Baseline (kWh)" fill="#93C5FD" radius={[4, 4, 0, 0]} isAnimationActive={false} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>

        <div className="lg:col-span-4 card-surface p-5">
          <h2 className="font-bold text-base mb-1">Electricity Distribution</h2>
          <p className="text-xs text-[#64748B] mb-3">Subsystem share (reconciled to total kWh)</p>
          <div className="h-56">
            <ResponsiveContainer width="100%" height="100%">
              <PieChart>
                <Pie
                  data={data.resource_distribution}
                  dataKey="value_kwh"
                  nameKey="name"
                  innerRadius={52}
                  outerRadius={82}
                  paddingAngle={3}
                  isAnimationActive={false}
                >
                  {data.resource_distribution.map((_entry, idx) => (
                    <Cell key={idx} fill={PIE_COLORS[idx % PIE_COLORS.length]} />
                  ))}
                </Pie>
                <Tooltip formatter={(val: number) => `${val.toLocaleString()} kWh`} />
              </PieChart>
            </ResponsiveContainer>
          </div>
          <div className="grid grid-cols-2 gap-1.5 text-xs mt-2">
            {data.resource_distribution.map((item, idx) => (
              <div key={item.name} className="flex items-center gap-1.5 truncate">
                <span className="w-2.5 h-2.5 rounded-full shrink-0" style={{ backgroundColor: PIE_COLORS[idx % PIE_COLORS.length] }} />
                <span className="truncate">{item.name}</span>
              </div>
            ))}
          </div>
        </div>
      </div>

      {/* Equipment Efficiency & Alerts/Recommendations */}
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-5">
        <div className="lg:col-span-5 card-surface p-5 space-y-4">
          <div className="flex items-center justify-between">
            <h2 className="font-bold text-base">Equipment Efficiency Overview</h2>
            <Link to="/equipment" className="text-xs font-medium text-[#2563EB] hover:underline">
              Inspect All
            </Link>
          </div>
          <div className="space-y-3">
            {equipList.map((eq) => {
              const barColor =
                eq.score >= 90 ? 'bg-[#059669]' : eq.score >= 78 ? 'bg-[#D97706]' : 'bg-[#DC2626]';
              return (
                <div key={eq.label} className="space-y-1">
                  <div className="flex justify-between text-xs font-medium">
                    <span>{eq.label}</span>
                    <span>{eq.score.toFixed(1)}%</span>
                  </div>
                  <div className="h-2 rounded-full bg-slate-100 dark:bg-slate-800 overflow-hidden">
                    <div className={`h-full rounded-full ${barColor}`} style={{ width: `${Math.min(100, eq.score)}%` }} />
                  </div>
                </div>
              );
            })}
          </div>
          <p className="text-[11px] text-[#64748B] pt-1">{eff.methodology_note}</p>
        </div>

        <div className="lg:col-span-4 card-surface p-5 space-y-3">
          <div className="flex items-center justify-between">
            <h2 className="font-semibold text-base flex items-center gap-2">
              <AlertTriangle className="w-4 h-4 text-[#D97706]" />
              Recent Anomalies
            </h2>
            <Link to="/anomalies" className="text-xs font-medium text-[#2563EB] hover:underline">
              View All
            </Link>
          </div>
          <div className="space-y-2.5">
            {data.anomaly_summary.recent.map((a) => (
              <div key={a.id} className="p-3 rounded-lg bg-[#F8FAFC] dark:bg-slate-800/70 border border-[#E2E8F0] dark:border-slate-700 text-xs space-y-1">
                <div className="flex items-center justify-between">
                  <span className="font-semibold">{a.affected_equipment}</span>
                  <SeverityBadge level={a.severity} />
                </div>
                <div className="text-[#64748B]">
                  {a.timestamp.slice(0, 16).replace('T', ' ')} • +{a.deviation_pct.toFixed(1)}% ({a.actual_value} vs {a.expected_value} {a.unit})
                </div>
              </div>
            ))}
          </div>
        </div>

        <div className="lg:col-span-3 card-surface p-5 space-y-3">
          <div className="flex items-center justify-between">
            <h2 className="font-semibold text-base">Optimisation Priorities</h2>
            <Link to="/optimisation" className="text-xs font-medium text-[#2563EB] hover:underline">
              Open Centre
            </Link>
          </div>
          <div className="space-y-2.5">
            {data.top_recommendations.slice(0, 4).map((r) => (
              <div key={r.id} className="p-3 rounded-lg bg-[#F8FAFC] dark:bg-slate-800/70 border border-[#E2E8F0] dark:border-slate-700 text-xs space-y-1">
                <div className="flex items-center justify-between font-semibold">
                  <span>{r.affected_equipment}</span>
                  <span className="text-[#059669]">₹{r.estimated_financial_savings_inr.toLocaleString()}</span>
                </div>
                <p className="text-[#64748B] line-clamp-2">{r.recommended_action}</p>
              </div>
            ))}
          </div>
        </div>
      </div>
    </div>
  );
};

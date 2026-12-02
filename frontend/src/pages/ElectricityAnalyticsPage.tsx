import React, { useEffect, useState } from 'react';
import {
  Area,
  AreaChart,
  Bar,
  BarChart,
  CartesianGrid,
  Legend,
  Line,
  LineChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts';
import { useAppContext } from '../context/AppContext';
import { analyticsService, extractErrorMessage } from '../services/api';
import { ErrorBanner, SkeletonGrid } from '../components/StateViews';

export const ElectricityAnalyticsPage: React.FC = () => {
  const { selectedBuildingId, startDate, endDate, refreshTick } = useAppContext();
  const [granularity, setGranularity] = useState<'hourly' | 'daily' | 'weekly' | 'monthly'>('daily');
  const [data, setData] = useState<any>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  const load = async () => {
    setLoading(true);
    setError('');
    try {
      const res = await analyticsService.electricity(selectedBuildingId, granularity, startDate, endDate);
      setData(res);
    } catch (err) {
      setError(extractErrorMessage(err));
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    load();
  }, [selectedBuildingId, granularity, startDate, endDate, refreshTick]);

  if (loading) return <SkeletonGrid count={4} />;
  if (error) return <ErrorBanner message={error} onRetry={load} />;
  if (!data) return null;

  const s = data.summary;

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-2xl font-bold tracking-tight">Electricity Analytics</h1>
          <p className="text-sm text-[#64748B]">Actual vs Random Forest baseline predictions and peak demand profiling</p>
        </div>
        <div className="inline-flex rounded-xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-700 p-1">
          {(['hourly', 'daily', 'weekly', 'monthly'] as const).map((g) => (
            <button
              key={g}
              onClick={() => setGranularity(g)}
              className={`px-3 py-1.5 rounded-lg text-xs font-semibold capitalize transition ${
                granularity === g ? 'bg-[#2563EB] text-white' : 'text-slate-600 dark:text-slate-300'
              }`}
            >
              {g}
            </button>
          ))}
        </div>
      </div>

      <div className="grid grid-cols-1 sm:grid-cols-2 xl:grid-cols-4 gap-4">
        <div className="card-surface p-5">
          <div className="text-xs text-[#64748B]">Total Electricity</div>
          <div className="text-2xl font-bold mt-1">{s.total_actual_kwh.toLocaleString()} kWh</div>
          <div className="text-xs text-[#64748B] mt-1">Expected: {s.total_expected_kwh.toLocaleString()} kWh</div>
        </div>
        <div className="card-surface p-5">
          <div className="text-xs text-[#64748B]">Excess Electricity</div>
          <div className="text-2xl font-bold text-[#F59E0B] mt-1">{s.excess_kwh.toLocaleString()} kWh</div>
          <div className="text-xs text-[#64748B] mt-1">Est. Excess Cost: ₹{s.estimated_excess_cost_inr.toLocaleString()}</div>
        </div>
        <div className="card-surface p-5">
          <div className="text-xs text-[#64748B]">Peak Hourly Demand</div>
          <div className="text-2xl font-bold text-[#EF4444] mt-1">{s.peak_demand_kwh.toLocaleString()} kWh</div>
          <div className="text-xs text-[#64748B] mt-1">At {String(s.peak_timestamp).slice(0, 16).replace('T', ' ')}</div>
        </div>
        <div className="card-surface p-5">
          <div className="text-xs text-[#64748B]">Energy Use Intensity (EUI)</div>
          <div className="text-2xl font-bold text-[#2563EB] mt-1">{s.eui_kwh_per_sqm} kWh/m²</div>
          <div className="text-xs text-[#64748B] mt-1">Period cumulative intensity</div>
        </div>
      </div>

      <div className="card-surface p-5">
        <h2 className="font-bold text-base mb-3">Actual vs Expected Electricity Trend ({granularity})</h2>
        <div className="h-80">
          <ResponsiveContainer width="100%" height="100%">
            <AreaChart data={data.trend}>
              <CartesianGrid strokeDasharray="3 3" stroke="#E2E8F0" />
              <XAxis dataKey="bucket" tick={{ fontSize: 11 }} />
              <YAxis tick={{ fontSize: 11 }} />
              <Tooltip />
              <Legend />
              <Area type="monotone" dataKey="actual_kwh" name="Actual (kWh)" stroke="#2563EB" fill="#2563EB" fillOpacity={0.18} strokeWidth={2} isAnimationActive={false} />
              <Area type="monotone" dataKey="expected_kwh" name="Predicted Baseline (kWh)" stroke="#10B981" fill="#10B981" fillOpacity={0.08} strokeWidth={2} strokeDasharray="5 5" isAnimationActive={false} />
            </AreaChart>
          </ResponsiveContainer>
        </div>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-5">
        <div className="card-surface p-5">
          <h2 className="font-bold text-base mb-3">24-Hour Average & Peak Load Profile</h2>
          <div className="h-72">
            <ResponsiveContainer width="100%" height="100%">
              <LineChart data={data.hourly_profile}>
                <CartesianGrid strokeDasharray="3 3" stroke="#E2E8F0" />
                <XAxis dataKey="hour" tickFormatter={(h) => `${h}:00`} tick={{ fontSize: 11 }} />
                <YAxis tick={{ fontSize: 11 }} />
                <Tooltip />
                <Legend />
                <Line type="monotone" dataKey="avg_actual_kwh" name="Avg Actual (kWh)" stroke="#2563EB" strokeWidth={2} isAnimationActive={false} />
                <Line type="monotone" dataKey="avg_expected_kwh" name="Avg Expected (kWh)" stroke="#10B981" strokeDasharray="4 4" strokeWidth={2} isAnimationActive={false} />
                <Line type="monotone" dataKey="peak_kwh" name="Peak Observed (kWh)" stroke="#EF4444" strokeWidth={1.5} dot={false} isAnimationActive={false} />
              </LineChart>
            </ResponsiveContainer>
          </div>
        </div>

        <div className="card-surface p-5">
          <h2 className="font-bold text-base mb-3">Subsystem Actual vs Expected Breakdown</h2>
          <div className="h-72">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={data.equipment_distribution} layout="vertical">
                <CartesianGrid strokeDasharray="3 3" stroke="#E2E8F0" />
                <XAxis type="number" tick={{ fontSize: 11 }} />
                <YAxis type="category" dataKey="name" width={115} tick={{ fontSize: 11 }} />
                <Tooltip />
                <Legend />
                <Bar dataKey="actual_kwh" name="Actual (kWh)" fill="#2563EB" radius={[0, 4, 4, 0]} isAnimationActive={false} />
                <Bar dataKey="expected_kwh" name="Expected (kWh)" fill="#06B6D4" radius={[0, 4, 4, 0]} isAnimationActive={false} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>
      </div>
    </div>
  );
};

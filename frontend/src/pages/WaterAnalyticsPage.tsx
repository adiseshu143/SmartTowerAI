import React, { useEffect, useState } from 'react';
import {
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
import { ErrorBanner, SeverityBadge, SkeletonGrid } from '../components/StateViews';

export const WaterAnalyticsPage: React.FC = () => {
  const { selectedBuildingId, startDate, endDate, refreshTick } = useAppContext();
  const [data, setData] = useState<any>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  const load = async () => {
    setLoading(true);
    setError('');
    try {
      const res = await analyticsService.water(selectedBuildingId, startDate, endDate);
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
  if (!data) return null;

  const s = data.summary;

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold tracking-tight">Water Analytics & Overnight Leak Monitoring</h1>
        <p className="text-sm text-[#64748B]">
          Tracks total consumption, per-occupant demand, overnight baseline drift, and potential leakage alerts requiring inspection.
        </p>
      </div>

      <div className="grid grid-cols-1 sm:grid-cols-2 xl:grid-cols-4 gap-4">
        <div className="card-surface p-5">
          <div className="text-xs text-[#64748B]">Total Water Consumed</div>
          <div className="text-2xl font-bold mt-1">{s.total_actual_litres.toLocaleString()} L</div>
          <div className="text-xs text-[#64748B] mt-1">Expected: {s.total_expected_litres.toLocaleString()} L</div>
        </div>
        <div className="card-surface p-5">
          <div className="text-xs text-[#64748B]">Overnight Consumption</div>
          <div className="text-2xl font-bold text-[#06B6D4] mt-1">{s.overnight_actual_litres.toLocaleString()} L</div>
          <div className="text-xs text-[#64748B] mt-1">Expected Night Base: {s.overnight_expected_litres.toLocaleString()} L</div>
        </div>
        <div className="card-surface p-5">
          <div className="text-xs text-[#64748B]">Per Occupant / Day</div>
          <div className="text-2xl font-bold mt-1">{s.litres_per_occupant_day} L</div>
          <div className="text-xs text-[#64748B] mt-1">WUI: {s.wui_litres_per_sqm} L/m²</div>
        </div>
        <div className="card-surface p-5">
          <div className="text-xs text-[#64748B]">Est. Recoverable Water Savings</div>
          <div className="text-2xl font-bold text-[#10B981] mt-1">{s.potential_savings_litres.toLocaleString()} L</div>
          <div className="text-xs text-[#64748B] mt-1">Medium scenario: ₹{s.potential_savings_inr.toLocaleString()}</div>
        </div>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-5">
        <div className="card-surface p-5">
          <h2 className="font-bold text-base mb-3">Daily Water Consumption: Actual vs Expected</h2>
          <div className="h-72">
            <ResponsiveContainer width="100%" height="100%">
              <LineChart data={data.daily_trend}>
                <CartesianGrid strokeDasharray="3 3" stroke="#E2E8F0" />
                <XAxis dataKey="date" tick={{ fontSize: 11 }} tickFormatter={(v) => String(v).slice(5)} />
                <YAxis tick={{ fontSize: 11 }} />
                <Tooltip />
                <Legend />
                <Line type="monotone" dataKey="actual_litres" name="Actual (L)" stroke="#06B6D4" strokeWidth={2} dot={false} isAnimationActive={false} />
                <Line type="monotone" dataKey="expected_litres" name="Expected (L)" stroke="#0F172A" strokeDasharray="4 4" strokeWidth={1.8} dot={false} isAnimationActive={false} />
              </LineChart>
            </ResponsiveContainer>
          </div>
        </div>

        <div className="card-surface p-5">
          <h2 className="font-bold text-base mb-3">Overnight Off-Hours Water Flow</h2>
          <div className="h-72">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={data.overnight_trend}>
                <CartesianGrid strokeDasharray="3 3" stroke="#E2E8F0" />
                <XAxis dataKey="date" tick={{ fontSize: 11 }} tickFormatter={(v) => String(v).slice(5)} />
                <YAxis tick={{ fontSize: 11 }} />
                <Tooltip />
                <Legend />
                <Bar dataKey="overnight_actual_litres" name="Overnight Actual (L)" fill="#EF4444" radius={[4, 4, 0, 0]} isAnimationActive={false} />
                <Bar dataKey="overnight_expected_litres" name="Overnight Expected (L)" fill="#94A3B8" radius={[4, 4, 0, 0]} isAnimationActive={false} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>
      </div>

      <div className="card-surface p-5">
        <h2 className="font-bold text-base mb-3">Potential Water Leakage Alerts (Inspection Required)</h2>
        {data.potential_leak_alerts.length === 0 ? (
          <p className="text-sm text-[#64748B]">No abnormal water events flagged in this period.</p>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-sm text-left">
              <thead className="text-xs uppercase text-[#64748B] border-b border-slate-200 dark:border-slate-700">
                <tr>
                  <th className="py-2 pr-4">Timestamp</th>
                  <th className="py-2 pr-4">Severity</th>
                  <th className="py-2 pr-4">Actual vs Expected</th>
                  <th className="py-2 pr-4">Deviation</th>
                  <th className="py-2">Suggested Inspection</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100 dark:divide-slate-800">
                {data.potential_leak_alerts.map((a: any) => (
                  <tr key={a.id}>
                    <td className="py-2.5 pr-4 whitespace-nowrap">{a.timestamp.slice(0, 16).replace('T', ' ')}</td>
                    <td className="py-2.5 pr-4"><SeverityBadge level={a.severity} /></td>
                    <td className="py-2.5 pr-4">{a.actual_litres} L vs {a.expected_litres} L</td>
                    <td className="py-2.5 pr-4 font-semibold text-[#EF4444]">+{a.deviation_pct.toFixed(1)}%</td>
                    <td className="py-2.5 text-xs text-[#64748B]">{a.suggested_investigation}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>
    </div>
  );
};

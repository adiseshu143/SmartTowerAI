import React, { useEffect, useState } from 'react';
import { CartesianGrid, Legend, Line, LineChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts';
import { Wrench } from 'lucide-react';
import { useAppContext } from '../context/AppContext';
import { analyticsService, extractErrorMessage } from '../services/api';
import { ErrorBanner, SkeletonGrid } from '../components/StateViews';

export const EquipmentMonitoringPage: React.FC = () => {
  const { selectedBuildingId, startDate, endDate, refreshTick } = useAppContext();
  const [items, setItems] = useState<any[]>([]);
  const [selectedKey, setSelectedKey] = useState<string>('hvac');
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  const load = async () => {
    setLoading(true);
    setError('');
    try {
      const res = await analyticsService.equipment(selectedBuildingId, startDate, endDate);
      setItems(res.equipment || []);
      if (res.equipment?.length && !res.equipment.some((e: any) => e.key === selectedKey)) {
        setSelectedKey(res.equipment[0].key);
      }
    } catch (err) {
      setError(extractErrorMessage(err));
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    load();
  }, [selectedBuildingId, startDate, endDate, refreshTick]);

  if (loading) return <SkeletonGrid count={6} />;
  if (error) return <ErrorBanner message={error} onRetry={load} />;

  const active = items.find((e) => e.key === selectedKey) || items[0];

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold tracking-tight">Equipment Subsystem Monitoring</h1>
        <p className="text-sm text-[#64748B]">
          Diagnostic performance for HVAC, Lighting, Elevators, Water Pumps, Ventilation, and Auxiliary Equipment.
        </p>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-2 xl:grid-cols-3 gap-4">
        {items.map((eq) => {
          const isSelected = active?.key === eq.key;
          const badgeColor =
            eq.efficiency_score >= 90 ? 'text-[#10B981]' : eq.efficiency_score >= 78 ? 'text-[#F59E0B]' : 'text-[#EF4444]';
          return (
            <button
              key={eq.key}
              onClick={() => setSelectedKey(eq.key)}
              className={`card-surface p-5 text-left transition ${
                isSelected ? 'ring-2 ring-[#2563EB]' : 'hover:border-slate-300 dark:hover:border-slate-700'
              }`}
            >
              <div className="flex items-center justify-between">
                <div className="font-bold text-sm flex items-center gap-2">
                  <Wrench className="w-4 h-4 text-[#2563EB]" />
                  {eq.label}
                </div>
                <span className={`font-bold text-sm ${badgeColor}`}>{eq.efficiency_score.toFixed(1)}%</span>
              </div>
              <div className="grid grid-cols-3 gap-2 mt-4 text-xs">
                <div>
                  <div className="text-[#64748B]">Actual</div>
                  <div className="font-semibold">{eq.actual_kwh.toLocaleString()} kWh</div>
                </div>
                <div>
                  <div className="text-[#64748B]">Expected</div>
                  <div className="font-semibold">{eq.expected_kwh.toLocaleString()} kWh</div>
                </div>
                <div>
                  <div className="text-[#64748B]">Anomalies</div>
                  <div className="font-semibold text-[#EF4444]">{eq.anomaly_count}</div>
                </div>
              </div>
              <div className="text-[11px] text-[#64748B] mt-3">Operating Hours: {eq.operating_hours} hrs</div>
            </button>
          );
        })}
      </div>

      {active && (
        <div className="grid grid-cols-1 lg:grid-cols-12 gap-5">
          <div className="lg:col-span-8 card-surface p-5">
            <h2 className="font-bold text-base mb-1">{active.label} — Daily Actual vs Expected Consumption</h2>
            <p className="text-xs text-[#64748B] mb-3">Excess kWh: {active.excess_kwh.toLocaleString()} kWh</p>
            <div className="h-72">
              <ResponsiveContainer width="100%" height="100%">
                <LineChart data={active.daily_trend}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#E2E8F0" />
                  <XAxis dataKey="date" tick={{ fontSize: 11 }} tickFormatter={(v) => String(v).slice(5)} />
                  <YAxis tick={{ fontSize: 11 }} />
                  <Tooltip />
                  <Legend />
                  <Line type="monotone" dataKey="actual" name="Actual (kWh)" stroke="#2563EB" strokeWidth={2} dot={false} isAnimationActive={false} />
                  <Line type="monotone" dataKey="expected" name="Expected Baseline (kWh)" stroke="#10B981" strokeDasharray="4 4" strokeWidth={2} dot={false} isAnimationActive={false} />
                </LineChart>
              </ResponsiveContainer>
            </div>
          </div>

          <div className="lg:col-span-4 card-surface p-5 space-y-3">
            <h2 className="font-bold text-base">Maintenance & Optimisation Actions</h2>
            {active.recommendations.length === 0 ? (
              <p className="text-sm text-[#64748B]">No specific interventions triggered for {active.label} in this period.</p>
            ) : (
              active.recommendations.map((r: any) => (
                <div key={r.id} className="p-3.5 rounded-xl bg-slate-50 dark:bg-slate-800/70 border border-slate-200 dark:border-slate-700 text-xs space-y-1.5">
                  <div className="flex justify-between font-semibold">
                    <span className="uppercase text-[#2563EB]">{r.priority}</span>
                    <span className="text-[#10B981]">Est. ₹{r.estimated_financial_savings_inr.toLocaleString()}</span>
                  </div>
                  <p className="text-slate-700 dark:text-slate-300">{r.recommended_action}</p>
                </div>
              ))
            )}
          </div>
        </div>
      )}
    </div>
  );
};

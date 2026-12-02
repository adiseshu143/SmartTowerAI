import React, { useEffect, useState } from 'react';
import { Calculator, CheckCircle2, Gauge } from 'lucide-react';
import { useAppContext } from '../context/AppContext';
import { extractErrorMessage, opsService } from '../services/api';
import type { EfficiencyData } from '../types/api';
import { ErrorBanner, SkeletonGrid } from '../components/StateViews';

export const EfficiencyAssessmentPage: React.FC = () => {
  const { selectedBuildingId, startDate, endDate, refreshTick } = useAppContext();
  const [summary, setSummary] = useState<EfficiencyData | null>(null);
  const [loading, setLoading] = useState(true);
  const [recalculating, setRecalculating] = useState(false);
  const [notice, setNotice] = useState('');
  const [error, setError] = useState('');

  const load = async () => {
    setLoading(true);
    setError('');
    try {
      const res = await opsService.efficiencySummary(selectedBuildingId);
      setSummary(res);
    } catch (err) {
      setError(extractErrorMessage(err));
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    load();
  }, [selectedBuildingId, refreshTick]);

  const handleRecalculate = async () => {
    setRecalculating(true);
    setError('');
    setNotice('');
    try {
      const res = await opsService.assessEfficiency(selectedBuildingId, startDate, endDate);
      setSummary(res);
      setNotice('Efficiency assessment generated successfully for the selected period.');
    } catch (err) {
      setError(extractErrorMessage(err));
    } finally {
      setRecalculating(false);
    }
  };

  if (loading) return <SkeletonGrid count={4} />;
  if (error && !summary) return <ErrorBanner message={error} onRetry={load} />;
  if (!summary) return null;

  const equipItems = Object.values(summary.equipment_scores || {});

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-xl font-bold tracking-tight text-[#0F172A] dark:text-white">Efficiency Assessment</h1>
          <p className="text-sm text-[#64748B]">
            Baseline-relative operational efficiency across electricity, water, and equipment subsystems ({String(summary.period_start).slice(0, 10)} to{' '}
            {String(summary.period_end).slice(0, 10)}).
          </p>
        </div>
        <button
          type="button"
          onClick={handleRecalculate}
          disabled={recalculating}
          className="inline-flex items-center gap-2 px-4 py-2 rounded-lg bg-[#2563EB] hover:bg-blue-700 disabled:opacity-50 text-white text-xs font-semibold transition"
        >
          <Calculator className="w-4 h-4" />
          {recalculating ? 'Assessing Period...' : 'Recalculate for Selected Period'}
        </button>
      </div>

      {error && <ErrorBanner message={error} />}
      {notice && (
        <div className="rounded-xl border border-emerald-200 bg-emerald-50/80 dark:bg-emerald-950/30 px-4 py-3 text-sm text-[#059669] flex items-center gap-2">
          <CheckCircle2 className="w-4 h-4 shrink-0" />
          <span>{notice}</span>
        </div>
      )}

      {/* Score Breakdown */}
      <div className="grid grid-cols-1 sm:grid-cols-2 xl:grid-cols-4 gap-4">
        <div className="card-surface p-5 space-y-1.5">
          <div className="flex items-center justify-between text-xs font-medium text-[#64748B]">
            <span>Overall Building Efficiency</span>
            <Gauge className="w-4 h-4 text-[#059669]" />
          </div>
          <div className="text-3xl font-bold text-[#0F172A] dark:text-white">{summary.overall_score.toFixed(1)}%</div>
          <div className="text-xs text-[#64748B]">
            Coverage: {summary.data_coverage_pct}% • {summary.confidence_level.toUpperCase()} confidence
          </div>
        </div>

        <div className="card-surface p-5 space-y-1.5">
          <div className="text-xs font-medium text-[#64748B]">Electricity Efficiency ({Math.round(summary.weights_used.electricity * 100)}% weight)</div>
          <div className="text-3xl font-bold text-[#2563EB]">{summary.electricity_score.toFixed(1)}%</div>
          <div className="text-xs text-[#64748B]">
            Excess: {summary.excess_electricity_kwh.toLocaleString()} kWh • EUI: {summary.eui_kwh_per_sqm} kWh/m²
          </div>
        </div>

        <div className="card-surface p-5 space-y-1.5">
          <div className="text-xs font-medium text-[#64748B]">Water Efficiency ({Math.round(summary.weights_used.water * 100)}% weight)</div>
          <div className="text-3xl font-bold text-[#059669]">{summary.water_score.toFixed(1)}%</div>
          <div className="text-xs text-[#64748B]">
            Excess: {summary.excess_water_litres.toLocaleString()} L • WUI: {summary.wui_litres_per_sqm} L/m²
          </div>
        </div>

        <div className="card-surface p-5 space-y-1.5">
          <div className="text-xs font-medium text-[#64748B]">Equipment Diagnostic ({Math.round(summary.weights_used.equipment * 100)}% weight)</div>
          <div className="text-3xl font-bold text-[#0F172A] dark:text-white">{summary.equipment_score.toFixed(1)}%</div>
          <div className="text-xs text-[#64748B]">
            Potential Avoidable Cost: ₹{summary.potential_avoidable_cost_inr.toLocaleString()}
          </div>
        </div>
      </div>

      {/* Equipment Subsystem Breakdown Table */}
      <div className="card-surface p-5 space-y-4">
        <h2 className="font-semibold text-base text-[#0F172A] dark:text-white">Subsystem Performance Matrix</h2>
        <div className="overflow-x-auto">
          <table className="w-full text-sm text-left">
            <thead className="text-xs uppercase text-[#64748B] border-b border-[#E2E8F0] dark:border-slate-700">
              <tr>
                <th className="py-2.5 pr-4">Subsystem</th>
                <th className="py-2.5 pr-4">Actual (kWh)</th>
                <th className="py-2.5 pr-4">Expected Baseline (kWh)</th>
                <th className="py-2.5 pr-4">Excess (kWh)</th>
                <th className="py-2.5 pr-4">Efficiency Indicator</th>
                <th className="py-2.5">Evaluation Status</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100 dark:divide-slate-800">
              {equipItems.map((eq) => (
                <tr key={eq.label}>
                  <td className="py-3 pr-4 font-semibold">{eq.label}</td>
                  <td className="py-3 pr-4">{eq.actual_kwh.toLocaleString()}</td>
                  <td className="py-3 pr-4">{eq.expected_kwh.toLocaleString()}</td>
                  <td className="py-3 pr-4 text-[#D97706] font-medium">{eq.excess_kwh.toLocaleString()}</td>
                  <td className="py-3 pr-4 font-semibold text-[#059669]">{eq.score.toFixed(1)}%</td>
                  <td className="py-3 text-xs uppercase text-[#64748B]">{eq.status.replace(/_/g, ' ')}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
        <p className="text-xs text-[#64748B] border-t border-[#E2E8F0] dark:border-slate-800 pt-3">
          {summary.methodology_note}
        </p>
      </div>
    </div>
  );
};

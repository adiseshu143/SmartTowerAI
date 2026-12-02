import React, { useEffect, useState } from 'react';
import { Calculator, CheckCircle2, Sliders } from 'lucide-react';
import { useAppContext } from '../context/AppContext';
import { extractErrorMessage, opsService } from '../services/api';
import type { RecommendationItem } from '../types/api';
import { ErrorBanner, SeverityBadge, SkeletonGrid } from '../components/StateViews';

export const OptimisationCentrePage: React.FC = () => {
  const { selectedBuildingId, selectedBuilding, refreshTick } = useAppContext();
  const [recs, setRecs] = useState<RecommendationItem[]>([]);
  const [totalSavings, setTotalSavings] = useState(0);
  const [scenario, setScenario] = useState<'low' | 'medium' | 'high'>('medium');
  const [customFraction, setCustomFraction] = useState(0.65);
  const [elecTariff, setElecTariff] = useState<number>(8);
  const [waterTariff, setWaterTariff] = useState<number>(0.08);
  const [scenarioResult, setScenarioResult] = useState<any>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  useEffect(() => {
    if (selectedBuilding) {
      setElecTariff(selectedBuilding.electricity_tariff_inr);
      setWaterTariff(selectedBuilding.water_tariff_inr);
    }
  }, [selectedBuilding]);

  const load = async () => {
    setLoading(true);
    setError('');
    try {
      const [recRes, scenRes] = await Promise.all([
        opsService.recommendations(selectedBuildingId),
        opsService.savingsScenarios({
          building_id: selectedBuildingId,
          scenario,
          custom_recoverable_fraction: customFraction,
          electricity_tariff_inr: selectedBuilding?.electricity_tariff_inr,
          water_tariff_inr: selectedBuilding?.water_tariff_inr,
        }),
      ]);
      setRecs(recRes.recommendations);
      setTotalSavings(recRes.total_estimated_savings_inr);
      setScenarioResult(scenRes);
    } catch (err) {
      setError(extractErrorMessage(err));
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    load();
  }, [selectedBuildingId, refreshTick]);

  const recalculateScenario = async () => {
    try {
      const res = await opsService.savingsScenarios({
        building_id: selectedBuildingId,
        scenario,
        custom_recoverable_fraction: customFraction,
        electricity_tariff_inr: elecTariff,
        water_tariff_inr: waterTariff,
      });
      setScenarioResult(res);
    } catch (err) {
      setError(extractErrorMessage(err));
    }
  };

  const handleStatusChange = async (id: number, status: string) => {
    try {
      await opsService.updateRecommendationStatus(id, status);
      const recRes = await opsService.recommendations(selectedBuildingId);
      setRecs(recRes.recommendations);
    } catch (err) {
      setError(extractErrorMessage(err));
    }
  };

  if (loading) return <SkeletonGrid count={3} />;
  if (error) return <ErrorBanner message={error} onRetry={load} />;

  const activeScenarioData = scenarioResult?.scenarios?.custom || scenarioResult?.scenarios?.[scenario];

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-2xl font-bold tracking-tight">Optimisation Centre</h1>
          <p className="text-sm text-[#64748B]">
            Evidence-backed strategies ranked by financial impact. All operational actions require building engineer approval.
          </p>
        </div>
        <div className="card-surface px-4 py-2.5 flex items-center gap-3">
          <CheckCircle2 className="w-5 h-5 text-[#10B981]" />
          <div>
            <div className="text-[11px] text-[#64748B]">Combined Medium-Scenario Potential</div>
            <div className="text-lg font-bold text-[#10B981]">₹{totalSavings.toLocaleString()}</div>
          </div>
        </div>
      </div>

      {/* Interactive Savings Scenario Calculator */}
      <div className="card-surface p-5 space-y-4">
        <div className="flex items-center gap-2 font-bold text-base">
          <Calculator className="w-4 h-4 text-[#2563EB]" />
          Interactive Savings Scenario Calculator (No Double Counting)
        </div>
        <div className="grid grid-cols-1 md:grid-cols-4 gap-4 items-end">
          <div>
            <label className="text-xs font-medium text-[#64748B] block mb-1">Preset Scenario</label>
            <select
              value={scenario}
              onChange={(e) => {
                const val = e.target.value as 'low' | 'medium' | 'high';
                setScenario(val);
                setCustomFraction(val === 'low' ? 0.45 : val === 'high' ? 0.85 : 0.65);
              }}
              className="w-full text-sm bg-slate-50 dark:bg-slate-800 border border-slate-200 dark:border-slate-700 rounded-xl px-3 py-2"
            >
              <option value="low">Low Recovery (45%)</option>
              <option value="medium">Medium Recovery (65%)</option>
              <option value="high">High Recovery (85%)</option>
            </select>
          </div>
          <div>
            <label className="text-xs font-medium text-[#64748B] block mb-1">
              Recoverable Fraction ({Math.round(customFraction * 100)}%)
            </label>
            <input
              type="range"
              min={0.1}
              max={1.0}
              step={0.05}
              value={customFraction}
              onChange={(e) => setCustomFraction(Number(e.target.value))}
              className="w-full accent-[#2563EB]"
            />
          </div>
          <div>
            <label className="text-xs font-medium text-[#64748B] block mb-1">Electricity Tariff (₹/kWh)</label>
            <input
              type="number"
              step="0.5"
              value={elecTariff}
              onChange={(e) => setElecTariff(Number(e.target.value))}
              className="w-full text-sm bg-slate-50 dark:bg-slate-800 border border-slate-200 dark:border-slate-700 rounded-xl px-3 py-2"
            />
          </div>
          <div className="flex gap-2">
            <div className="flex-1">
              <label className="text-xs font-medium text-[#64748B] block mb-1">Water Tariff (₹/L)</label>
              <input
                type="number"
                step="0.01"
                value={waterTariff}
                onChange={(e) => setWaterTariff(Number(e.target.value))}
                className="w-full text-sm bg-slate-50 dark:bg-slate-800 border border-slate-200 dark:border-slate-700 rounded-xl px-3 py-2"
              />
            </div>
            <button
              onClick={recalculateScenario}
              className="self-end px-4 py-2 rounded-xl bg-[#2563EB] hover:bg-blue-700 text-white text-sm font-medium flex items-center gap-1.5"
            >
              <Sliders className="w-4 h-4" />
              Simulate
            </button>
          </div>
        </div>

        {activeScenarioData && (
          <div className="grid grid-cols-2 md:grid-cols-4 gap-3 pt-2">
            <div className="p-3 rounded-xl bg-slate-50 dark:bg-slate-800/60">
              <div className="text-xs text-[#64748B]">Recoverable Electricity</div>
              <div className="font-bold text-base">{activeScenarioData.recoverable_electricity_kwh.toLocaleString()} kWh</div>
            </div>
            <div className="p-3 rounded-xl bg-slate-50 dark:bg-slate-800/60">
              <div className="text-xs text-[#64748B]">Recoverable Water</div>
              <div className="font-bold text-base">{activeScenarioData.recoverable_water_litres.toLocaleString()} L</div>
            </div>
            <div className="p-3 rounded-xl bg-slate-50 dark:bg-slate-800/60">
              <div className="text-xs text-[#64748B]">Electricity + Water Value</div>
              <div className="font-bold text-base">
                ₹{activeScenarioData.electricity_savings_inr.toLocaleString()} + ₹{activeScenarioData.water_savings_inr.toLocaleString()}
              </div>
            </div>
            <div className="p-3 rounded-xl bg-emerald-50 dark:bg-emerald-950/30 border border-emerald-200 dark:border-emerald-800">
              <div className="text-xs text-emerald-700 dark:text-emerald-300">Estimated Total Savings</div>
              <div className="font-bold text-lg text-[#10B981]">₹{activeScenarioData.total_savings_inr.toLocaleString()}</div>
            </div>
          </div>
        )}
        <p className="text-[11px] text-[#64748B]">{scenarioResult?.note}</p>
      </div>

      {/* Recommendations List */}
      <div className="space-y-3">
        {recs.map((r) => (
          <div key={r.id} className="card-surface p-5 space-y-3">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <div className="flex items-center gap-2.5">
                <SeverityBadge level={r.priority} />
                <span className="font-bold text-base">{r.affected_equipment}</span>
                <span className="text-xs px-2 py-0.5 rounded-md bg-slate-100 dark:bg-slate-800 uppercase">{r.category}</span>
              </div>
              <div className="flex items-center gap-3">
                <div className="text-right">
                  <div className="text-[11px] text-[#64748B]">Est. Savings</div>
                  <div className="font-bold text-base text-[#10B981]">₹{r.estimated_financial_savings_inr.toLocaleString()}</div>
                </div>
                <select
                  value={r.status === 'open' ? 'new' : r.status}
                  onChange={(e) => handleStatusChange(r.id, e.target.value)}
                  aria-label={`Recommendation status for ${r.affected_equipment}`}
                  className="text-xs bg-[#F8FAFC] dark:bg-slate-800 border border-[#E2E8F0] dark:border-slate-700 rounded-lg px-2.5 py-1.5"
                >
                  <option value="new">New</option>
                  <option value="under_review">Under Review</option>
                  <option value="planned">Planned</option>
                  <option value="in_progress">In Progress</option>
                  <option value="implemented">Implemented</option>
                  <option value="dismissed">Dismissed</option>
                </select>
              </div>
            </div>

            <div className="grid grid-cols-1 md:grid-cols-2 gap-3 text-xs">
              <div>
                <div className="font-semibold text-slate-700 dark:text-slate-200">Identified Problem & Evidence</div>
                <p className="text-[#64748B] mt-0.5">{r.identified_problem} {r.supporting_evidence}</p>
              </div>
              <div>
                <div className="font-semibold text-slate-700 dark:text-slate-200">Recommended Corrective Action</div>
                <p className="text-slate-700 dark:text-slate-300 mt-0.5">{r.recommended_action}</p>
              </div>
            </div>

            <div className="flex flex-wrap gap-4 text-[11px] text-[#64748B] pt-1 border-t border-slate-100 dark:border-slate-800">
              <span>Root Cause: {r.possible_root_cause}</span>
              <span>Confidence: <b className="uppercase">{r.confidence}</b></span>
              <span>Difficulty: <b className="uppercase">{r.difficulty}</b></span>
              {r.estimated_electricity_savings_kwh > 0 && <span>Electricity: {r.estimated_electricity_savings_kwh.toLocaleString()} kWh</span>}
              {r.estimated_water_savings_litres > 0 && <span>Water: {r.estimated_water_savings_litres.toLocaleString()} L</span>}
            </div>
          </div>
        ))}
      </div>
    </div>
  );
};

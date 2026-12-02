import React, { useEffect, useState } from 'react';
import { Save, Settings as SettingsIcon } from 'lucide-react';
import { useAppContext } from '../context/AppContext';
import { buildingService, extractErrorMessage } from '../services/api';
import { ErrorBanner } from '../components/StateViews';

export const SettingsPage: React.FC = () => {
  const { selectedBuilding, selectedBuildingId, darkMode, toggleDarkMode, triggerRefresh } = useAppContext();
  const [weights, setWeights] = useState({
    weight_electricity: 0.5,
    weight_water: 0.25,
    weight_equipment: 0.25,
    anomaly_deviation_threshold_pct: 20,
    electricity_tariff_inr: 8,
    water_tariff_inr: 0.08,
  });
  const [saved, setSaved] = useState('');
  const [error, setError] = useState('');

  useEffect(() => {
    if (selectedBuilding) {
      setWeights({
        weight_electricity: selectedBuilding.weight_electricity,
        weight_water: selectedBuilding.weight_water,
        weight_equipment: selectedBuilding.weight_equipment,
        anomaly_deviation_threshold_pct: selectedBuilding.anomaly_deviation_threshold_pct,
        electricity_tariff_inr: selectedBuilding.electricity_tariff_inr,
        water_tariff_inr: selectedBuilding.water_tariff_inr,
      });
    }
  }, [selectedBuilding]);

  const weightSum = Math.round((weights.weight_electricity + weights.weight_water + weights.weight_equipment) * 100);

  const handleSave = async (e: React.FormEvent) => {
    e.preventDefault();
    setError('');
    setSaved('');
    try {
      await buildingService.update(selectedBuildingId, weights);
      setSaved('Scoring weights, tariffs, and anomaly threshold updated. Re-assess or retrain to apply to new runs.');
      triggerRefresh();
    } catch (err) {
      setError(extractErrorMessage(err));
    }
  };

  return (
    <div className="space-y-6 max-w-4xl">
      <div>
        <h1 className="text-2xl font-bold tracking-tight">Platform Settings</h1>
        <p className="text-sm text-[#64748B]">Configure efficiency weights, alert thresholds, tariffs, and theme preferences.</p>
      </div>

      {error && <ErrorBanner message={error} />}
      {saved && (
        <div className="rounded-2xl border border-emerald-200 bg-emerald-50 dark:bg-emerald-950/40 p-3.5 text-sm text-emerald-700 dark:text-emerald-300">
          {saved}
        </div>
      )}

      <form onSubmit={handleSave} className="card-surface p-5 space-y-4">
        <div className="flex items-center justify-between">
          <div className="flex items-center gap-2 font-bold text-base">
            <SettingsIcon className="w-4 h-4 text-[#2563EB]" />
            Efficiency Scoring Weights & Thresholds
          </div>
          <span className={`text-xs font-semibold ${weightSum === 100 ? 'text-[#10B981]' : 'text-[#EF4444]'}`}>
            Total Weight: {weightSum}% (must equal 100%)
          </span>
        </div>

        <div className="grid grid-cols-1 sm:grid-cols-3 gap-4 text-sm">
          <div>
            <label className="text-xs text-[#64748B] block mb-1">Electricity Weight (0–1)</label>
            <input
              type="number"
              step="0.05"
              min={0}
              max={1}
              value={weights.weight_electricity}
              onChange={(e) => setWeights({ ...weights, weight_electricity: Number(e.target.value) })}
              className="w-full bg-slate-50 dark:bg-slate-800 border border-slate-200 dark:border-slate-700 rounded-xl px-3 py-2"
            />
          </div>
          <div>
            <label className="text-xs text-[#64748B] block mb-1">Water Weight (0–1)</label>
            <input
              type="number"
              step="0.05"
              min={0}
              max={1}
              value={weights.weight_water}
              onChange={(e) => setWeights({ ...weights, weight_water: Number(e.target.value) })}
              className="w-full bg-slate-50 dark:bg-slate-800 border border-slate-200 dark:border-slate-700 rounded-xl px-3 py-2"
            />
          </div>
          <div>
            <label className="text-xs text-[#64748B] block mb-1">Equipment Diagnostic Weight (0–1)</label>
            <input
              type="number"
              step="0.05"
              min={0}
              max={1}
              value={weights.weight_equipment}
              onChange={(e) => setWeights({ ...weights, weight_equipment: Number(e.target.value) })}
              className="w-full bg-slate-50 dark:bg-slate-800 border border-slate-200 dark:border-slate-700 rounded-xl px-3 py-2"
            />
          </div>
          <div>
            <label className="text-xs text-[#64748B] block mb-1">Anomaly Deviation Threshold (%)</label>
            <input
              type="number"
              step="1"
              min={5}
              max={200}
              value={weights.anomaly_deviation_threshold_pct}
              onChange={(e) => setWeights({ ...weights, anomaly_deviation_threshold_pct: Number(e.target.value) })}
              className="w-full bg-slate-50 dark:bg-slate-800 border border-slate-200 dark:border-slate-700 rounded-xl px-3 py-2"
            />
          </div>
          <div>
            <label className="text-xs text-[#64748B] block mb-1">Electricity Tariff (₹/kWh)</label>
            <input
              type="number"
              step="0.5"
              value={weights.electricity_tariff_inr}
              onChange={(e) => setWeights({ ...weights, electricity_tariff_inr: Number(e.target.value) })}
              className="w-full bg-slate-50 dark:bg-slate-800 border border-slate-200 dark:border-slate-700 rounded-xl px-3 py-2"
            />
          </div>
          <div>
            <label className="text-xs text-[#64748B] block mb-1">Water Tariff (₹/Litre)</label>
            <input
              type="number"
              step="0.01"
              value={weights.water_tariff_inr}
              onChange={(e) => setWeights({ ...weights, water_tariff_inr: Number(e.target.value) })}
              className="w-full bg-slate-50 dark:bg-slate-800 border border-slate-200 dark:border-slate-700 rounded-xl px-3 py-2"
            />
          </div>
        </div>

        <button
          type="submit"
          disabled={weightSum !== 100}
          className="inline-flex items-center gap-2 px-5 py-2.5 rounded-xl bg-[#2563EB] disabled:opacity-50 text-white text-sm font-semibold"
        >
          <Save className="w-4 h-4" />
          Save Settings
        </button>
      </form>

      <div className="card-surface p-5 flex items-center justify-between">
        <div>
          <div className="font-bold text-base">Appearance Theme</div>
          <div className="text-xs text-[#64748B]">Switch between high-contrast Light Mode and Dark Mode</div>
        </div>
        <button
          onClick={toggleDarkMode}
          className="px-4 py-2 rounded-xl border border-slate-200 dark:border-slate-700 text-sm font-semibold"
        >
          {darkMode ? 'Switch to Light Mode' : 'Switch to Dark Mode'}
        </button>
      </div>
    </div>
  );
};

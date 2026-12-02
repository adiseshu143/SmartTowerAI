import React, { useEffect, useState } from 'react';
import { Building2, Plus, Save } from 'lucide-react';
import { useAppContext } from '../context/AppContext';
import { buildingService, extractErrorMessage } from '../services/api';
import type { EquipmentItem } from '../types/api';
import { ErrorBanner } from '../components/StateViews';

export const BuildingSetupPage: React.FC = () => {
  const { selectedBuilding, selectedBuildingId, triggerRefresh } = useAppContext();
  const [form, setForm] = useState({
    name: '',
    location: '',
    floors: 20,
    total_area_sqm: 25000,
    max_occupancy: 1500,
    avg_occupancy: 950,
    operating_start_hour: 8,
    operating_end_hour: 20,
    electricity_tariff_inr: 8,
    water_tariff_inr: 0.08,
  });
  const [equipment, setEquipment] = useState<EquipmentItem[]>([]);
  const [newEquip, setNewEquip] = useState({
    name: '',
    category: 'hvac' as EquipmentItem['category'],
    rated_power_kw: 50,
    rated_capacity: '',
    zone_or_floors: 'All Floors',
  });
  const [statusMsg, setStatusMsg] = useState('');
  const [error, setError] = useState('');

  const loadEquipment = async () => {
    try {
      setEquipment(await buildingService.listEquipment(selectedBuildingId));
    } catch (err) {
      setError(extractErrorMessage(err));
    }
  };

  useEffect(() => {
    if (selectedBuilding) {
      setForm({
        name: selectedBuilding.name,
        location: selectedBuilding.location,
        floors: selectedBuilding.floors,
        total_area_sqm: selectedBuilding.total_area_sqm,
        max_occupancy: selectedBuilding.max_occupancy,
        avg_occupancy: selectedBuilding.avg_occupancy,
        operating_start_hour: selectedBuilding.operating_start_hour,
        operating_end_hour: selectedBuilding.operating_end_hour,
        electricity_tariff_inr: selectedBuilding.electricity_tariff_inr,
        water_tariff_inr: selectedBuilding.water_tariff_inr,
      });
    }
    loadEquipment();
  }, [selectedBuilding, selectedBuildingId]);

  const saveBuilding = async (e: React.FormEvent) => {
    e.preventDefault();
    setError('');
    setStatusMsg('');
    try {
      await buildingService.update(selectedBuildingId, form);
      setStatusMsg('Building configuration saved.');
      triggerRefresh();
    } catch (err) {
      setError(extractErrorMessage(err));
    }
  };

  const addEquip = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!newEquip.name.trim()) return;
    setError('');
    try {
      await buildingService.addEquipment({ ...newEquip, building_id: selectedBuildingId });
      setNewEquip({ name: '', category: 'hvac', rated_power_kw: 50, rated_capacity: '', zone_or_floors: 'All Floors' });
      await loadEquipment();
    } catch (err) {
      setError(extractErrorMessage(err));
    }
  };

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-xl font-bold tracking-tight text-[#0F172A] dark:text-white">Building Setup &amp; Equipment Inventory</h1>
        <p className="text-sm text-[#64748B]">
          Configure structural parameters, operating schedules, utility tariffs, and monitored building equipment assets.
        </p>
      </div>

      {error && <ErrorBanner message={error} />}
      {statusMsg && (
        <div className="rounded-2xl border border-emerald-200 bg-emerald-50 dark:bg-emerald-950/40 p-3.5 text-sm text-emerald-700 dark:text-emerald-300">
          {statusMsg}
        </div>
      )}

      <form onSubmit={saveBuilding} className="card-surface p-5 space-y-4">
        <div className="flex items-center gap-2 font-bold text-base">
          <Building2 className="w-4 h-4 text-[#2563EB]" />
          Tower Profile & Operating Parameters
        </div>
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4 text-sm">
          <div>
            <label className="text-xs text-[#64748B] block mb-1">Building Name</label>
            <input
              type="text"
              value={form.name}
              onChange={(e) => setForm({ ...form, name: e.target.value })}
              className="w-full bg-slate-50 dark:bg-slate-800 border border-slate-200 dark:border-slate-700 rounded-xl px-3 py-2"
            />
          </div>
          <div>
            <label className="text-xs text-[#64748B] block mb-1">Location</label>
            <input
              type="text"
              value={form.location}
              onChange={(e) => setForm({ ...form, location: e.target.value })}
              className="w-full bg-slate-50 dark:bg-slate-800 border border-slate-200 dark:border-slate-700 rounded-xl px-3 py-2"
            />
          </div>
          <div>
            <label className="text-xs text-[#64748B] block mb-1">Floors</label>
            <input
              type="number"
              value={form.floors}
              onChange={(e) => setForm({ ...form, floors: Number(e.target.value) })}
              className="w-full bg-slate-50 dark:bg-slate-800 border border-slate-200 dark:border-slate-700 rounded-xl px-3 py-2"
            />
          </div>
          <div>
            <label className="text-xs text-[#64748B] block mb-1">Floor Area (m²)</label>
            <input
              type="number"
              value={form.total_area_sqm}
              onChange={(e) => setForm({ ...form, total_area_sqm: Number(e.target.value) })}
              className="w-full bg-slate-50 dark:bg-slate-800 border border-slate-200 dark:border-slate-700 rounded-xl px-3 py-2"
            />
          </div>
          <div>
            <label className="text-xs text-[#64748B] block mb-1">Max Occupancy</label>
            <input
              type="number"
              value={form.max_occupancy}
              onChange={(e) => setForm({ ...form, max_occupancy: Number(e.target.value) })}
              className="w-full bg-slate-50 dark:bg-slate-800 border border-slate-200 dark:border-slate-700 rounded-xl px-3 py-2"
            />
          </div>
          <div>
            <label className="text-xs text-[#64748B] block mb-1">Avg Occupancy</label>
            <input
              type="number"
              value={form.avg_occupancy}
              onChange={(e) => setForm({ ...form, avg_occupancy: Number(e.target.value) })}
              className="w-full bg-slate-50 dark:bg-slate-800 border border-slate-200 dark:border-slate-700 rounded-xl px-3 py-2"
            />
          </div>
          <div>
            <label className="text-xs text-[#64748B] block mb-1">Operating Hours (Start–End)</label>
            <div className="flex gap-2">
              <input
                type="number"
                min={0}
                max={23}
                value={form.operating_start_hour}
                onChange={(e) => setForm({ ...form, operating_start_hour: Number(e.target.value) })}
                className="w-1/2 bg-slate-50 dark:bg-slate-800 border border-slate-200 dark:border-slate-700 rounded-xl px-2 py-2"
              />
              <input
                type="number"
                min={1}
                max={24}
                value={form.operating_end_hour}
                onChange={(e) => setForm({ ...form, operating_end_hour: Number(e.target.value) })}
                className="w-1/2 bg-slate-50 dark:bg-slate-800 border border-slate-200 dark:border-slate-700 rounded-xl px-2 py-2"
              />
            </div>
          </div>
          <div>
            <label className="text-xs text-[#64748B] block mb-1">Tariffs (₹/kWh & ₹/L)</label>
            <div className="flex gap-2">
              <input
                type="number"
                step="0.5"
                value={form.electricity_tariff_inr}
                onChange={(e) => setForm({ ...form, electricity_tariff_inr: Number(e.target.value) })}
                className="w-1/2 bg-slate-50 dark:bg-slate-800 border border-slate-200 dark:border-slate-700 rounded-xl px-2 py-2"
              />
              <input
                type="number"
                step="0.01"
                value={form.water_tariff_inr}
                onChange={(e) => setForm({ ...form, water_tariff_inr: Number(e.target.value) })}
                className="w-1/2 bg-slate-50 dark:bg-slate-800 border border-slate-200 dark:border-slate-700 rounded-xl px-2 py-2"
              />
            </div>
          </div>
        </div>
        <button type="submit" className="inline-flex items-center gap-2 px-5 py-2.5 rounded-xl bg-[#2563EB] text-white text-sm font-semibold">
          <Save className="w-4 h-4" />
          Save Building Configuration
        </button>
      </form>

      {/* Equipment Inventory */}
      <div className="card-surface p-5 space-y-4">
        <h2 className="font-bold text-base">Registered Equipment Inventory</h2>
        <div className="overflow-x-auto">
          <table className="w-full text-sm text-left">
            <thead className="text-xs uppercase text-[#64748B] border-b border-slate-200 dark:border-slate-700">
              <tr>
                <th className="py-2 pr-4">Equipment Name</th>
                <th className="py-2 pr-4">Category</th>
                <th className="py-2 pr-4">Rated Power</th>
                <th className="py-2 pr-4">Capacity</th>
                <th className="py-2">Zone / Floors</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100 dark:divide-slate-800">
              {equipment.map((eq) => (
                <tr key={eq.id}>
                  <td className="py-2.5 pr-4 font-semibold">{eq.name}</td>
                  <td className="py-2.5 pr-4 uppercase text-xs">{eq.category}</td>
                  <td className="py-2.5 pr-4">{eq.rated_power_kw} kW</td>
                  <td className="py-2.5 pr-4">{eq.rated_capacity || '-'}</td>
                  <td className="py-2.5 text-xs text-[#64748B]">{eq.zone_or_floors}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>

        <form onSubmit={addEquip} className="grid grid-cols-1 sm:grid-cols-5 gap-2 pt-3 border-t border-slate-200 dark:border-slate-800">
          <input
            type="text"
            placeholder="Equipment Name"
            value={newEquip.name}
            onChange={(e) => setNewEquip({ ...newEquip, name: e.target.value })}
            className="sm:col-span-2 text-xs bg-slate-50 dark:bg-slate-800 border border-slate-200 dark:border-slate-700 rounded-xl px-3 py-2"
          />
          <select
            value={newEquip.category}
            onChange={(e) => setNewEquip({ ...newEquip, category: e.target.value as EquipmentItem['category'] })}
            className="text-xs bg-slate-50 dark:bg-slate-800 border border-slate-200 dark:border-slate-700 rounded-xl px-3 py-2"
          >
            <option value="hvac">HVAC</option>
            <option value="lighting">Lighting</option>
            <option value="elevator">Elevator</option>
            <option value="pump">Water Pump</option>
            <option value="ventilation">Ventilation</option>
            <option value="other">Other</option>
          </select>
          <input
            type="number"
            placeholder="Rated kW"
            value={newEquip.rated_power_kw}
            onChange={(e) => setNewEquip({ ...newEquip, rated_power_kw: Number(e.target.value) })}
            className="text-xs bg-slate-50 dark:bg-slate-800 border border-slate-200 dark:border-slate-700 rounded-xl px-3 py-2"
          />
          <button type="submit" className="inline-flex items-center justify-center gap-1 rounded-xl bg-[#0F172A] text-white text-xs font-semibold px-3 py-2">
            <Plus className="w-3.5 h-3.5" />
            Add Equipment
          </button>
        </form>
      </div>
    </div>
  );
};

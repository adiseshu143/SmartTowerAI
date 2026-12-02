import React, { useEffect, useState } from 'react';
import { Download, FileSpreadsheet, PlusCircle, Sliders, Upload } from 'lucide-react';
import { useAppContext } from '../context/AppContext';
import { datasetService, extractErrorMessage } from '../services/api';
import type { DatasetMeta } from '../types/api';
import { ConfirmModal, ErrorBanner } from '../components/StateViews';

export const DataManagementPage: React.FC = () => {
  const { selectedBuildingId, triggerRefresh } = useAppContext();
  const [datasets, setDatasets] = useState<DatasetMeta[]>([]);
  const [preview, setPreview] = useState<any>(null);
  const [selectedFile, setSelectedFile] = useState<File | null>(null);
  const [uploadName, setUploadName] = useState('Building Operational Log');
  const [synthDays, setSynthDays] = useState(90);
  const [synthSeed, setSynthSeed] = useState(42);
  const [confirmSimOpen, setConfirmSimOpen] = useState(false);
  const [busy, setBusy] = useState(false);
  const [message, setMessage] = useState('');
  const [error, setError] = useState('');

  // Manual entry state
  const [manual, setManual] = useState({
    timestamp: '2026-12-01T10:00',
    occupancy: 950,
    outdoor_temperature_c: 31.5,
    indoor_temperature_c: 23.5,
    humidity_percent: 52,
    water_litres: 2800,
    hvac_kwh: 245,
    lighting_kwh: 78,
    elevator_kwh: 48,
    pump_kwh: 29,
    ventilation_kwh: 46,
    other_equipment_kwh: 54,
    equipment_operating_hours: 1.0,
  });

  const load = async () => {
    try {
      const list = await datasetService.list(selectedBuildingId);
      setDatasets(list);
      if (list.length > 0) {
        const pv = await datasetService.preview(list[0].id, 25, 0);
        setPreview(pv);
      }
    } catch (err) {
      setError(extractErrorMessage(err));
    }
  };

  useEffect(() => {
    load();
  }, [selectedBuildingId]);

  const handleGenerateSynthetic = async () => {
    setBusy(true);
    setError('');
    setMessage('');
    try {
      const res = await datasetService.generateSynthetic(
        selectedBuildingId,
        synthDays,
        synthSeed,
        `Simulation Dataset (${synthDays}d, Seed ${synthSeed})`,
      );
      setMessage(
        `Simulation dataset (${res.summary.row_count} hourly records) generated and consumption baseline model ${res.ml_pipeline.version} updated (Overall Efficiency: ${res.ml_pipeline.overall_score}%).`,
      );
      triggerRefresh();
      await load();
    } catch (err) {
      setError(extractErrorMessage(err));
    } finally {
      setBusy(false);
    }
  };

  const handleUpload = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!selectedFile) return;
    setBusy(true);
    setError('');
    setMessage('');
    try {
      const res = await datasetService.uploadCsv(selectedBuildingId, uploadName, selectedFile, true);
      setMessage(
        `Uploaded ${res.dataset.row_count} valid rows (Quality Score: ${res.dataset.quality_score}%).${
          res.warnings?.length ? ' Warnings: ' + res.warnings.join(' | ') : ''
        }`,
      );
      setSelectedFile(null);
      triggerRefresh();
      await load();
    } catch (err) {
      setError(extractErrorMessage(err));
    } finally {
      setBusy(false);
    }
  };

  const handleManualSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setBusy(true);
    setError('');
    setMessage('');
    try {
      const res = await datasetService.addManualRecord({ building_id: selectedBuildingId, ...manual });
      setMessage(`Saved manual hourly record (${res.electricity_kwh} kWh total).`);
      await load();
    } catch (err) {
      setError(extractErrorMessage(err));
    } finally {
      setBusy(false);
    }
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-2xl font-bold tracking-tight">Data Management Hub</h1>
          <p className="text-sm text-[#64748B]">
            Upload validated CSV logs, generate reproducible synthetic datasets, enter manual readings, and inspect data quality.
          </p>
        </div>
        <a
          href={datasetService.templateUrl()}
          className="inline-flex items-center gap-2 px-4 py-2 rounded-xl border border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-900 text-xs font-semibold hover:bg-slate-50"
        >
          <Download className="w-4 h-4 text-[#2563EB]" />
          Download Sample CSV Template
        </a>
      </div>

      {error && <ErrorBanner message={error} />}
      {message && (
        <div className="rounded-2xl border border-emerald-200 bg-emerald-50 dark:bg-emerald-950/40 dark:border-emerald-800 p-4 text-sm text-emerald-800 dark:text-emerald-200">
          {message}
        </div>
      )}

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-5">
        {/* CSV Upload */}
        <form onSubmit={handleUpload} className="card-surface p-5 space-y-4">
          <div className="flex items-center gap-2 font-bold text-base">
            <Upload className="w-4 h-4 text-[#2563EB]" />
            Upload Commercial Building CSV
          </div>
          <input
            type="text"
            value={uploadName}
            onChange={(e) => setUploadName(e.target.value)}
            placeholder="Dataset Name"
            className="w-full text-sm bg-slate-50 dark:bg-slate-800 border border-slate-200 dark:border-slate-700 rounded-xl px-3 py-2"
          />
          <label className="block border-2 border-dashed border-slate-300 dark:border-slate-700 rounded-2xl p-6 text-center cursor-pointer hover:border-[#2563EB] transition">
            <FileSpreadsheet className="w-8 h-8 text-[#2563EB] mx-auto mb-2" />
            <div className="text-sm font-medium">{selectedFile ? selectedFile.name : 'Click or drop .csv file here (max 4 MB serverless / 15 MB local)'}</div>
            <div className="text-xs text-[#64748B] mt-1">Validates timestamps, negative values, duplicates, and subsystem sum</div>
            <input
              type="file"
              accept=".csv"
              className="hidden"
              onChange={(e) => setSelectedFile(e.target.files?.[0] || null)}
            />
          </label>
          <button
            type="submit"
            disabled={!selectedFile || busy}
            className="w-full py-2.5 rounded-xl bg-[#2563EB] disabled:opacity-50 text-white text-sm font-semibold"
          >
            {busy ? 'Validating & Training...' : 'Upload, Validate & Train ML'}
          </button>
        </form>

        {/* Simulation Dataset Generator */}
        <div className="card-surface p-5 space-y-4">
          <div className="flex items-center gap-2 font-bold text-base">
            <Sliders className="w-4 h-4 text-[#059669]" />
            Simulation Dataset Generator
          </div>
          <p className="text-xs text-[#64748B]">
            Generates reproducible hourly building telemetry with weekday/weekend occupancy profiles, weather-driven HVAC loads,
            and labelled operational anomalies for baseline evaluation.
          </p>
          <div className="grid grid-cols-2 gap-3">
            <div>
              <label className="text-xs font-medium text-[#64748B] block mb-1">Duration (Days)</label>
              <input
                type="number"
                min={30}
                max={365}
                value={synthDays}
                onChange={(e) => setSynthDays(Number(e.target.value))}
                className="w-full text-sm bg-[#F8FAFC] dark:bg-slate-800 border border-[#E2E8F0] dark:border-slate-700 rounded-lg px-3 py-2"
              />
            </div>
            <div>
              <label className="text-xs font-medium text-[#64748B] block mb-1">Random Seed</label>
              <input
                type="number"
                value={synthSeed}
                onChange={(e) => setSynthSeed(Number(e.target.value))}
                className="w-full text-sm bg-[#F8FAFC] dark:bg-slate-800 border border-[#E2E8F0] dark:border-slate-700 rounded-lg px-3 py-2"
              />
            </div>
          </div>
          <button
            type="button"
            onClick={() => setConfirmSimOpen(true)}
            disabled={busy}
            className="w-full py-2.5 rounded-lg bg-[#059669] hover:bg-emerald-700 disabled:opacity-50 text-white text-sm font-semibold transition"
          >
            {busy ? 'Generating & Updating Baseline...' : 'Generate Simulation Dataset'}
          </button>
        </div>
      </div>

      <ConfirmModal
        open={confirmSimOpen}
        title="Generate New Simulation Dataset?"
        description={`This will create a new ${synthDays}-day simulation dataset (seed ${synthSeed}) and update active baseline predictions, anomalies, and efficiency assessments for this building.`}
        confirmLabel="Generate Simulation Dataset"
        onCancel={() => setConfirmSimOpen(false)}
        onConfirm={() => {
          setConfirmSimOpen(false);
          handleGenerateSynthetic();
        }}
      />

      {/* Manual Entry */}
      <form onSubmit={handleManualSubmit} className="card-surface p-5 space-y-4">
        <div className="flex items-center gap-2 font-bold text-base">
          <PlusCircle className="w-4 h-4 text-[#06B6D4]" />
          Manual Hourly Consumption Entry
        </div>
        <div className="grid grid-cols-2 sm:grid-cols-4 lg:grid-cols-6 gap-3 text-xs">
          <div>
            <label className="text-[#64748B] block mb-1">Timestamp</label>
            <input
              type="datetime-local"
              value={manual.timestamp}
              onChange={(e) => setManual({ ...manual, timestamp: e.target.value })}
              className="w-full bg-slate-50 dark:bg-slate-800 border border-slate-200 dark:border-slate-700 rounded-lg px-2 py-1.5"
            />
          </div>
          {(
            [
              ['occupancy', 'Occupancy'],
              ['outdoor_temperature_c', 'Outdoor °C'],
              ['indoor_temperature_c', 'Indoor °C'],
              ['humidity_percent', 'Humidity %'],
              ['water_litres', 'Water (L)'],
              ['hvac_kwh', 'HVAC kWh'],
              ['lighting_kwh', 'Lighting kWh'],
              ['elevator_kwh', 'Elevator kWh'],
              ['pump_kwh', 'Pump kWh'],
              ['ventilation_kwh', 'Vent kWh'],
              ['other_equipment_kwh', 'Other kWh'],
            ] as const
          ).map(([key, label]) => (
            <div key={key}>
              <label className="text-[#64748B] block mb-1">{label}</label>
              <input
                type="number"
                step="0.1"
                value={manual[key]}
                onChange={(e) => setManual({ ...manual, [key]: Number(e.target.value) })}
                className="w-full bg-slate-50 dark:bg-slate-800 border border-slate-200 dark:border-slate-700 rounded-lg px-2 py-1.5"
              />
            </div>
          ))}
        </div>
        <button type="submit" disabled={busy} className="px-4 py-2 rounded-xl bg-[#0F172A] text-white text-xs font-semibold">
          Add Consumption Record
        </button>
      </form>

      {/* Dataset History & Preview */}
      <div className="card-surface p-5 space-y-4">
        <h2 className="font-bold text-base">Dataset History & Quality Indicators</h2>
        <div className="overflow-x-auto">
          <table className="w-full text-xs text-left">
            <thead className="uppercase text-[#64748B] border-b border-slate-200 dark:border-slate-700">
              <tr>
                <th className="py-2 pr-3">Name</th>
                <th className="py-2 pr-3">Source</th>
                <th className="py-2 pr-3">Rows</th>
                <th className="py-2 pr-3">Quality Score</th>
                <th className="py-2 pr-3">Window</th>
                <th className="py-2">Action</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100 dark:divide-slate-800">
              {datasets.map((d) => (
                <tr key={d.id}>
                  <td className="py-2.5 pr-3 font-semibold">{d.name}</td>
                  <td className="py-2.5 pr-3">{d.is_synthetic ? 'Simulation Data' : d.source}</td>
                  <td className="py-2.5 pr-3">{d.row_count.toLocaleString()}</td>
                  <td className="py-2.5 pr-3 font-semibold text-[#059669]">{d.quality_score}%</td>
                  <td className="py-2.5 pr-3">
                    {d.start_timestamp?.slice(0, 10)} to {d.end_timestamp?.slice(0, 10)}
                  </td>
                  <td className="py-2.5">
                    <button
                      onClick={async () => setPreview(await datasetService.preview(d.id, 25, 0))}
                      className="text-[#2563EB] hover:underline font-medium"
                    >
                      Preview
                    </button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>

        {preview && (
          <div className="pt-3 border-t border-slate-200 dark:border-slate-800">
            <div className="text-xs font-semibold mb-2">
              Previewing: {preview.dataset.name} (first {preview.rows.length} of {preview.total_rows} rows)
            </div>
            <div className="overflow-x-auto max-h-64">
              <table className="w-full text-[11px] text-left">
                <thead className="bg-slate-50 dark:bg-slate-800 sticky top-0">
                  <tr>
                    <th className="p-1.5">Timestamp</th>
                    <th className="p-1.5">Occ</th>
                    <th className="p-1.5">Out °C</th>
                    <th className="p-1.5">Elec kWh</th>
                    <th className="p-1.5">Water L</th>
                    <th className="p-1.5">HVAC</th>
                    <th className="p-1.5">Light</th>
                    <th className="p-1.5">Elev</th>
                    <th className="p-1.5">Pump</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-100 dark:divide-slate-800">
                  {preview.rows.map((r: any, i: number) => (
                    <tr key={i}>
                      <td className="p-1.5 whitespace-nowrap">{r.timestamp.slice(0, 16).replace('T', ' ')}</td>
                      <td className="p-1.5">{r.occupancy}</td>
                      <td className="p-1.5">{r.outdoor_temperature_c}</td>
                      <td className="p-1.5 font-semibold">{r.electricity_kwh}</td>
                      <td className="p-1.5">{r.water_litres}</td>
                      <td className="p-1.5">{r.hvac_kwh}</td>
                      <td className="p-1.5">{r.lighting_kwh}</td>
                      <td className="p-1.5">{r.elevator_kwh}</td>
                      <td className="p-1.5">{r.pump_kwh}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>
        )}
      </div>
    </div>
  );
};

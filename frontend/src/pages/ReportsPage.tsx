import React, { useEffect, useState } from 'react';
import { Download, FileSpreadsheet, FileText } from 'lucide-react';
import { useAppContext } from '../context/AppContext';
import { analyticsService, extractErrorMessage, opsService } from '../services/api';
import type { OverviewResponse, ReportItem } from '../types/api';
import { ErrorBanner } from '../components/StateViews';

export const ReportsPage: React.FC = () => {
  const { selectedBuildingId, startDate, endDate, setStartDate, setEndDate } = useAppContext();
  const [reports, setReports] = useState<ReportItem[]>([]);
  const [preview, setPreview] = useState<OverviewResponse | null>(null);
  const [title, setTitle] = useState('');
  const [busy, setBusy] = useState(false);
  const [notice, setNotice] = useState('');
  const [error, setError] = useState('');

  const load = async () => {
    setError('');
    try {
      const [repList, ov] = await Promise.all([
        opsService.listReports(selectedBuildingId),
        analyticsService.overview(selectedBuildingId, startDate, endDate),
      ]);
      setReports(repList);
      setPreview(ov);
    } catch (err) {
      setError(extractErrorMessage(err));
    }
  };

  useEffect(() => {
    load();
  }, [selectedBuildingId, startDate, endDate]);

  const handleGenerate = async () => {
    setBusy(true);
    setError('');
    setNotice('');
    try {
      await opsService.generateReport({
        building_id: selectedBuildingId,
        start_date: startDate || undefined,
        end_date: endDate || undefined,
        title: title || undefined,
      });
      setNotice('Efficiency assessment report generated successfully.');
      await load();
    } catch (err) {
      setError(extractErrorMessage(err));
    } finally {
      setBusy(false);
    }
  };

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-xl font-bold tracking-tight text-[#0F172A] dark:text-white">Efficiency Assessment Reports</h1>
        <p className="text-sm text-[#64748B]">
          Select an assessment period, review calculated indicators, and export downloadable PDF reports or analytical CSVs.
        </p>
      </div>

      {error && <ErrorBanner message={error} onRetry={load} />}
      {notice && (
        <div className="rounded-xl border border-emerald-200 bg-emerald-50/80 dark:bg-emerald-950/30 px-4 py-3 text-sm text-[#059669]">
          {notice}
        </div>
      )}

      <div className="card-surface p-5 space-y-4">
        <h2 className="font-bold text-base">Generate New Building Efficiency Report</h2>
        <div className="grid grid-cols-1 md:grid-cols-4 gap-3 items-end">
          <div>
            <label className="text-xs text-[#64748B] block mb-1">Report Title (optional)</label>
            <input
              type="text"
              value={title}
              onChange={(e) => setTitle(e.target.value)}
              placeholder="e.g., Q4 Efficiency Audit"
              className="w-full text-sm bg-slate-50 dark:bg-slate-800 border border-slate-200 dark:border-slate-700 rounded-xl px-3 py-2"
            />
          </div>
          <div>
            <label className="text-xs text-[#64748B] block mb-1">Period Start</label>
            <input
              type="date"
              value={startDate}
              onChange={(e) => setStartDate(e.target.value)}
              className="w-full text-sm bg-slate-50 dark:bg-slate-800 border border-slate-200 dark:border-slate-700 rounded-xl px-3 py-2"
            />
          </div>
          <div>
            <label className="text-xs text-[#64748B] block mb-1">Period End</label>
            <input
              type="date"
              value={endDate}
              onChange={(e) => setEndDate(e.target.value)}
              className="w-full text-sm bg-slate-50 dark:bg-slate-800 border border-slate-200 dark:border-slate-700 rounded-xl px-3 py-2"
            />
          </div>
          <div className="flex gap-2">
            <button
              onClick={handleGenerate}
              disabled={busy}
              className="flex-1 py-2 px-4 rounded-xl bg-[#2563EB] hover:bg-blue-700 disabled:opacity-50 text-white text-sm font-semibold flex items-center justify-center gap-1.5"
            >
              <FileText className="w-4 h-4" />
              {busy ? 'Generating...' : 'Generate PDF'}
            </button>
            <a
              href={opsService.exportCsvUrl(selectedBuildingId, startDate, endDate)}
              className="py-2 px-3 rounded-xl border border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-800 text-sm font-medium flex items-center gap-1"
              title="Export Analytical CSV"
            >
              <FileSpreadsheet className="w-4 h-4 text-[#10B981]" />
              CSV
            </a>
          </div>
        </div>
      </div>

      {preview && (
        <div className="card-surface p-5 space-y-3">
          <h2 className="font-bold text-base">Live Assessment Preview (Selected Period)</h2>
          <div className="grid grid-cols-2 md:grid-cols-4 gap-3 text-xs">
            <div className="p-3 rounded-xl bg-slate-50 dark:bg-slate-800/60">
              <div className="text-[#64748B]">Overall Efficiency</div>
              <div className="font-bold text-lg text-[#10B981]">{preview.efficiency.overall_score}%</div>
            </div>
            <div className="p-3 rounded-xl bg-slate-50 dark:bg-slate-800/60">
              <div className="text-[#64748B]">Excess Electricity</div>
              <div className="font-bold text-lg">{preview.efficiency.excess_electricity_kwh.toLocaleString()} kWh</div>
            </div>
            <div className="p-3 rounded-xl bg-slate-50 dark:bg-slate-800/60">
              <div className="text-[#64748B]">Excess Water</div>
              <div className="font-bold text-lg">{preview.efficiency.excess_water_litres.toLocaleString()} L</div>
            </div>
            <div className="p-3 rounded-xl bg-slate-50 dark:bg-slate-800/60">
              <div className="text-[#64748B]">Potential Avoidable Cost</div>
              <div className="font-bold text-lg text-[#2563EB]">
                ₹{preview.efficiency.potential_avoidable_cost_inr.toLocaleString()}
              </div>
            </div>
          </div>
        </div>
      )}

      <div className="card-surface p-5">
        <h2 className="font-bold text-base mb-3">Generated Report History</h2>
        {reports.length === 0 ? (
          <p className="text-sm text-[#64748B]">No reports generated yet. Click "Generate PDF" above to create one.</p>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-sm text-left">
              <thead className="text-xs uppercase text-[#64748B] border-b border-slate-200 dark:border-slate-700">
                <tr>
                  <th className="py-2 pr-4">Title</th>
                  <th className="py-2 pr-4">Assessment Period</th>
                  <th className="py-2 pr-4">Generated At</th>
                  <th className="py-2">Download</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100 dark:divide-slate-800">
                {reports.map((r) => (
                  <tr key={r.id}>
                    <td className="py-2.5 pr-4 font-semibold">{r.title}</td>
                    <td className="py-2.5 pr-4 text-xs">
                      {r.period_start.slice(0, 10)} to {r.period_end.slice(0, 10)}
                    </td>
                    <td className="py-2.5 pr-4 text-xs">{r.generated_at.slice(0, 16).replace('T', ' ')}</td>
                    <td className="py-2.5">
                      <a
                        href={opsService.downloadReportUrl(r.id)}
                        className="inline-flex items-center gap-1.5 px-3 py-1 rounded-lg bg-[#2563EB] text-white text-xs font-medium"
                      >
                        <Download className="w-3.5 h-3.5" />
                        PDF
                      </a>
                    </td>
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

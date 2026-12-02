import React, { useEffect, useState } from 'react';
import { Bar, BarChart, CartesianGrid, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts';
import { useAppContext } from '../context/AppContext';
import { extractErrorMessage, opsService } from '../services/api';
import type { AnomalyItem } from '../types/api';
import { ErrorBanner, SeverityBadge, SkeletonGrid } from '../components/StateViews';

export const AnomalyDetectionPage: React.FC = () => {
  const { selectedBuildingId, refreshTick } = useAppContext();
  const [counts, setCounts] = useState<Record<string, number>>({});
  const [anomalies, setAnomalies] = useState<AnomalyItem[]>([]);
  const [severityFilter, setSeverityFilter] = useState('');
  const [statusFilter, setStatusFilter] = useState('');
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  const load = async () => {
    setLoading(true);
    setError('');
    try {
      const res = await opsService.anomalies(selectedBuildingId, severityFilter, statusFilter);
      setCounts(res.counts);
      setAnomalies(res.anomalies);
    } catch (err) {
      setError(extractErrorMessage(err));
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    load();
  }, [selectedBuildingId, severityFilter, statusFilter, refreshTick]);

  const handleStatusChange = async (id: number, status: string) => {
    try {
      await opsService.updateAnomalyStatus(id, status);
      await load();
    } catch (err) {
      setError(extractErrorMessage(err));
    }
  };

  if (loading) return <SkeletonGrid count={4} />;
  if (error) return <ErrorBanner message={error} onRetry={load} />;

  const timelineData = anomalies
    .slice(0, 25)
    .reverse()
    .map((a) => ({
      time: a.timestamp.slice(5, 16).replace('T', ' '),
      deviation: a.deviation_pct,
      equipment: a.affected_equipment,
    }));

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-2xl font-bold tracking-tight">Anomaly Detection</h1>
          <p className="text-sm text-[#64748B]">
            Isolation Forest + prediction residual flags. Findings indicate statistical deviations requiring operator inspection.
          </p>
        </div>
        <div className="flex gap-2">
          <select
            value={severityFilter}
            onChange={(e) => setSeverityFilter(e.target.value)}
            aria-label="Filter by severity"
            className="text-xs bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-700 rounded-xl px-3 py-2"
          >
            <option value="">All Severities</option>
            <option value="critical">Critical</option>
            <option value="high">High</option>
            <option value="medium">Medium</option>
            <option value="low">Low</option>
          </select>
          <select
            value={statusFilter}
            onChange={(e) => setStatusFilter(e.target.value)}
            aria-label="Filter by status"
            className="text-xs bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-700 rounded-xl px-3 py-2"
          >
            <option value="">All Statuses</option>
            <option value="open">Open</option>
            <option value="acknowledged">Acknowledged</option>
            <option value="resolved">Resolved</option>
          </select>
        </div>
      </div>

      <div className="grid grid-cols-2 md:grid-cols-5 gap-3">
        {[
          { label: 'Total Anomalies', val: counts.total ?? 0, color: 'text-[#0F172A] dark:text-white' },
          { label: 'Critical', val: counts.critical ?? 0, color: 'text-[#EF4444]' },
          { label: 'High', val: counts.high ?? 0, color: 'text-[#F59E0B]' },
          { label: 'Medium', val: counts.medium ?? 0, color: 'text-[#2563EB]' },
          { label: 'Open Alerts', val: counts.open ?? 0, color: 'text-[#06B6D4]' },
        ].map((c) => (
          <div key={c.label} className="card-surface p-4">
            <div className="text-xs text-[#64748B]">{c.label}</div>
            <div className={`text-2xl font-bold mt-1 ${c.color}`}>{c.val}</div>
          </div>
        ))}
      </div>

      {timelineData.length > 0 && (
        <div className="card-surface p-5">
          <h2 className="font-bold text-base mb-3">Recent Anomaly Deviation Timeline (%)</h2>
          <div className="h-56">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={timelineData}>
                <CartesianGrid strokeDasharray="3 3" stroke="#E2E8F0" />
                <XAxis dataKey="time" tick={{ fontSize: 10 }} />
                <YAxis tick={{ fontSize: 11 }} />
                <Tooltip />
                <Bar dataKey="deviation" name="Deviation %" fill="#EF4444" radius={[4, 4, 0, 0]} isAnimationActive={false} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>
      )}

      <div className="card-surface p-5 overflow-x-auto">
        <table className="w-full text-sm text-left">
          <thead className="text-xs uppercase text-[#64748B] border-b border-slate-200 dark:border-slate-700">
            <tr>
              <th className="py-2 pr-3">Timestamp</th>
              <th className="py-2 pr-3">Equipment</th>
              <th className="py-2 pr-3">Severity</th>
              <th className="py-2 pr-3">Actual / Expected</th>
              <th className="py-2 pr-3">Score</th>
              <th className="py-2 pr-3">Possible Causes & Investigation</th>
              <th className="py-2">Action</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-slate-100 dark:divide-slate-800">
            {anomalies.map((a) => (
              <tr key={a.id} className="align-top">
                <td className="py-3 pr-3 whitespace-nowrap text-xs">{a.timestamp.slice(0, 16).replace('T', ' ')}</td>
                <td className="py-3 pr-3 font-semibold">{a.affected_equipment}</td>
                <td className="py-3 pr-3"><SeverityBadge level={a.severity} /></td>
                <td className="py-3 pr-3 text-xs">
                  <div>{a.actual_value} vs {a.expected_value} {a.unit}</div>
                  <div className="text-[#EF4444] font-semibold">+{a.deviation_pct.toFixed(1)}%</div>
                </td>
                <td className="py-3 pr-3 text-xs font-mono">{a.anomaly_score.toFixed(2)}</td>
                <td className="py-3 pr-3 text-xs text-[#64748B] max-w-md">
                  <div>{a.possible_causes}</div>
                  <div className="text-slate-700 dark:text-slate-300 mt-1">Check: {a.suggested_investigation}</div>
                </td>
                <td className="py-3 whitespace-nowrap">
                  <select
                    value={a.status}
                    onChange={(e) => handleStatusChange(a.id, e.target.value)}
                    aria-label={`Status for anomaly ${a.id}`}
                    className="text-xs bg-slate-50 dark:bg-slate-800 border border-slate-200 dark:border-slate-700 rounded-lg px-2 py-1"
                  >
                    <option value="open">Open</option>
                    <option value="acknowledged">Acknowledge</option>
                    <option value="resolved">Resolve</option>
                    <option value="dismissed">Dismiss</option>
                  </select>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
};

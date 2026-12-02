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
import { Cpu, RefreshCw } from 'lucide-react';
import { useAppContext } from '../context/AppContext';
import { extractErrorMessage, mlService } from '../services/api';
import { ConfirmModal, ErrorBanner, SkeletonGrid } from '../components/StateViews';

export const MLInsightsPage: React.FC = () => {
  const { selectedBuildingId, triggerRefresh, refreshTick } = useAppContext();
  const [data, setData] = useState<any>(null);
  const [training, setTraining] = useState(false);
  const [confirmRetrain, setConfirmRetrain] = useState(false);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  const load = async () => {
    setLoading(true);
    setError('');
    try {
      const res = await mlService.metrics(selectedBuildingId);
      setData(res);
    } catch (err) {
      setError(extractErrorMessage(err));
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    load();
  }, [selectedBuildingId, refreshTick]);

  const handleRetrain = async () => {
    setTraining(true);
    setError('');
    try {
      await mlService.train(selectedBuildingId);
      triggerRefresh();
      await load();
    } catch (err) {
      setError(extractErrorMessage(err));
    } finally {
      setTraining(false);
    }
  };

  if (loading) return <SkeletonGrid count={4} />;
  if (error) return <ErrorBanner message={error} onRetry={load} />;
  if (!data) return null;

  const elecRF = data.metrics?.electricity?.random_forest_test_normal || {};
  const elecLR = data.metrics?.electricity?.linear_regression_test_normal || {};
  const elecMean = data.metrics?.electricity?.historical_mean_test_normal || {};
  const waterRF = data.metrics?.water?.random_forest_test_normal || {};
  const anomEval = data.metrics?.anomaly_detection?.overall;

  const importanceData = Object.entries(data.feature_importance?.electricity || {})
    .slice(0, 8)
    .map(([feature, importance]) => ({ feature, importance: Number((Number(importance) * 100).toFixed(1)) }));

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-xl font-bold tracking-tight text-[#0F172A] dark:text-white">Model Performance &amp; Baseline Evaluation</h1>
          <p className="text-sm text-[#64748B]">
            Model {data.version} • Trained {data.trained_at.slice(0, 16).replace('T', ' ')} • Chronological Splits: Train{' '}
            {data.splits.train} / Val {data.splits.validation} / Test {data.splits.test}
          </p>
        </div>
        <button
          type="button"
          onClick={() => setConfirmRetrain(true)}
          disabled={training}
          className="inline-flex items-center gap-2 px-4 py-2 rounded-lg bg-[#2563EB] hover:bg-blue-700 disabled:opacity-50 text-white text-xs font-semibold transition"
        >
          <RefreshCw className={`w-4 h-4 ${training ? 'animate-spin' : ''}`} />
          {training ? 'Updating Baseline Models...' : 'Retrain Baseline Models'}
        </button>
      </div>

      <ConfirmModal
        open={confirmRetrain}
        title="Retrain Baseline & Anomaly Models?"
        description="This will re-run chronological training across the active dataset, regenerate baseline predictions, and refresh anomaly detection and efficiency assessments."
        confirmLabel="Retrain Models"
        onCancel={() => setConfirmRetrain(false)}
        onConfirm={() => {
          setConfirmRetrain(false);
          handleRetrain();
        }}
      />

      {/* Regression Benchmarks */}
      <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
        <div className="card-surface p-5 space-y-2">
          <div className="flex items-center gap-2 text-xs font-semibold text-[#2563EB]">
            <Cpu className="w-4 h-4" />
            Random Forest — Electricity (Primary)
          </div>
          <div className="grid grid-cols-3 gap-2 pt-1">
            <div>
              <div className="text-[11px] text-[#64748B]">MAE</div>
              <div className="font-bold text-lg">{elecRF.mae} kWh</div>
            </div>
            <div>
              <div className="text-[11px] text-[#64748B]">RMSE</div>
              <div className="font-bold text-lg">{elecRF.rmse} kWh</div>
            </div>
            <div>
              <div className="text-[11px] text-[#64748B]">R²</div>
              <div className="font-bold text-lg text-[#10B981]">{elecRF.r2}</div>
            </div>
          </div>
          <div className="text-[11px] text-[#64748B]">
            vs Linear Reg (R²={elecLR.r2}, RMSE={elecLR.rmse}) & Mean Baseline (RMSE={elecMean.rmse})
          </div>
        </div>

        <div className="card-surface p-5 space-y-2">
          <div className="text-xs font-semibold text-[#06B6D4]">Random Forest — Water Consumption</div>
          <div className="grid grid-cols-3 gap-2 pt-1">
            <div>
              <div className="text-[11px] text-[#64748B]">MAE</div>
              <div className="font-bold text-lg">{waterRF.mae} L</div>
            </div>
            <div>
              <div className="text-[11px] text-[#64748B]">RMSE</div>
              <div className="font-bold text-lg">{waterRF.rmse} L</div>
            </div>
            <div>
              <div className="text-[11px] text-[#64748B]">R²</div>
              <div className="font-bold text-lg text-[#10B981]">{waterRF.r2}</div>
            </div>
          </div>
          <div className="text-[11px] text-[#64748B]">Trained on normal periods to avoid learning leak baselines</div>
        </div>

        <div className="card-surface p-5 space-y-2">
          <div className="text-xs font-semibold text-[#EF4444]">Isolation Forest Anomaly Evaluation</div>
          {anomEval ? (
            <>
              <div className="grid grid-cols-3 gap-2 pt-1">
                <div>
                  <div className="text-[11px] text-[#64748B]">Precision</div>
                  <div className="font-bold text-lg">{(anomEval.precision * 100).toFixed(1)}%</div>
                </div>
                <div>
                  <div className="text-[11px] text-[#64748B]">Recall</div>
                  <div className="font-bold text-lg">{(anomEval.recall * 100).toFixed(1)}%</div>
                </div>
                <div>
                  <div className="text-[11px] text-[#64748B]">F1 Score</div>
                  <div className="font-bold text-lg text-[#10B981]">{(anomEval.f1 * 100).toFixed(1)}%</div>
                </div>
              </div>
              <div className="text-[11px] text-[#64748B]">
                TP={anomEval.true_positives}, FP={anomEval.false_positives}, FN={anomEval.false_negatives} (against synthetic GT)
              </div>
            </>
          ) : (
            <p className="text-xs text-[#64748B] pt-2">
              {data.metrics?.anomaly_detection?.note || 'No ground-truth anomaly labels in current dataset.'}
            </p>
          )}
        </div>
      </div>

      {/* Actual vs Predicted & Feature Importance */}
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-5">
        <div className="lg:col-span-7 card-surface p-5">
          <h2 className="font-bold text-base mb-3">Actual vs Predicted Electricity (Last 7 Days Hourly)</h2>
          <div className="h-72">
            <ResponsiveContainer width="100%" height="100%">
              <LineChart data={data.actual_vs_predicted_sample}>
                <CartesianGrid strokeDasharray="3 3" stroke="#E2E8F0" />
                <XAxis dataKey="timestamp" tick={{ fontSize: 10 }} />
                <YAxis tick={{ fontSize: 11 }} />
                <Tooltip />
                <Legend />
                <Line type="monotone" dataKey="actual_electricity_kwh" name="Actual kWh" stroke="#2563EB" strokeWidth={1.8} dot={false} isAnimationActive={false} />
                <Line type="monotone" dataKey="expected_electricity_kwh" name="Predicted kWh" stroke="#10B981" strokeDasharray="4 4" strokeWidth={1.8} dot={false} isAnimationActive={false} />
              </LineChart>
            </ResponsiveContainer>
          </div>
        </div>

        <div className="lg:col-span-5 card-surface p-5">
          <h2 className="font-bold text-base mb-3">Top Feature Importances (Electricity RF %)</h2>
          <div className="h-72">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={importanceData} layout="vertical">
                <CartesianGrid strokeDasharray="3 3" stroke="#E2E8F0" />
                <XAxis type="number" tick={{ fontSize: 11 }} />
                <YAxis type="category" dataKey="feature" width={165} tick={{ fontSize: 11 }} />
                <Tooltip formatter={(v: number) => `${v}%`} />
                <Bar dataKey="importance" name="Importance %" fill="#06B6D4" radius={[0, 4, 4, 0]} isAnimationActive={false} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>
      </div>

      {/* K-Means Clusters & Limitations */}
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-5">
        <div className="lg:col-span-7 card-surface p-5">
          <h2 className="font-bold text-base mb-3">K-Means Operational Usage Pattern Clusters</h2>
          <div className="overflow-x-auto">
            <table className="w-full text-xs text-left">
              <thead className="uppercase text-[#64748B] border-b border-slate-200 dark:border-slate-700">
                <tr>
                  <th className="py-2 pr-3">Regime Label</th>
                  <th className="py-2 pr-3">Share</th>
                  <th className="py-2 pr-3">Avg Elec</th>
                  <th className="py-2 pr-3">Avg Water</th>
                  <th className="py-2">Avg Occupancy</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100 dark:divide-slate-800">
                {(data.cluster_summary || []).map((c: any) => (
                  <tr key={c.cluster_id}>
                    <td className="py-2.5 pr-3 font-semibold">{c.label}</td>
                    <td className="py-2.5 pr-3">{c.share_pct}% ({c.record_count} hrs)</td>
                    <td className="py-2.5 pr-3">{c.avg_electricity_kwh} kWh</td>
                    <td className="py-2.5 pr-3">{c.avg_water_litres} L</td>
                    <td className="py-2.5">{c.avg_occupancy_pct}%</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>

        <div className="lg:col-span-5 card-surface p-5 space-y-2.5">
          <h2 className="font-bold text-base">Model Assumptions & Limitations</h2>
          <ul className="list-disc pl-5 text-xs text-[#64748B] space-y-2">
            {(data.metrics?.limitations || []).map((lim: string, i: number) => (
              <li key={i}>{lim}</li>
            ))}
          </ul>
        </div>
      </div>
    </div>
  );
};

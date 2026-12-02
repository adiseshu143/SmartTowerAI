import React from 'react';
import { Link } from 'react-router-dom';
import {
  Activity,
  ArrowRight,
  Building2,
  CheckCircle2,
  FileText,
  Gauge,
  ShieldCheck,
  Zap,
} from 'lucide-react';

export const LandingPage: React.FC = () => {
  return (
    <div className="space-y-8 pb-8">
      {/* Executive Header Card */}
      <section className="card-surface p-7 md:p-10">
        <div className="grid grid-cols-1 lg:grid-cols-12 gap-8 items-center">
          <div className="lg:col-span-7 space-y-5">
            <div className="text-xs font-semibold uppercase tracking-wider text-[#2563EB]">
              Commercial Building Intelligence Platform
            </div>
            <h1 className="text-2xl sm:text-4xl font-bold tracking-tight text-[#0F172A] dark:text-white leading-snug">
              Operational intelligence for efficient commercial buildings.
            </h1>
            <p className="text-sm sm:text-base text-[#64748B] dark:text-slate-300 max-w-2xl leading-relaxed">
              SmartTower AI consolidates electricity, water, occupancy, weather, and subsystem telemetry to model
              expected consumption baselines, isolate operational deviations, quantify efficiency indicators, and
              prioritise cost-reduction actions.
            </p>
            <div className="flex flex-wrap gap-3 pt-1">
              <Link
                to="/dashboard"
                className="inline-flex items-center gap-2 px-5 py-2.5 rounded-lg bg-[#2563EB] hover:bg-blue-700 text-white font-semibold text-sm transition"
              >
                Open Building Overview
                <ArrowRight className="w-4 h-4" />
              </Link>
              <Link
                to="/building-setup"
                className="inline-flex items-center gap-2 px-5 py-2.5 rounded-lg bg-white dark:bg-slate-800 border border-[#E2E8F0] dark:border-slate-700 hover:bg-slate-50 dark:hover:bg-slate-700 font-semibold text-sm text-[#1E293B] dark:text-white transition"
              >
                <Building2 className="w-4 h-4 text-[#059669]" />
                Configure Facility
              </Link>
            </div>
          </div>

          <div className="lg:col-span-5">
            <div className="rounded-xl bg-[#0F172A] text-white p-6 border border-slate-800 space-y-4">
              <div className="flex items-center justify-between border-b border-slate-800 pb-3">
                <div>
                  <div className="text-[11px] uppercase tracking-wider text-slate-400">Active Facility Profile</div>
                  <div className="font-semibold text-base">SmartTower Commercial Complex</div>
                </div>
                <span className="px-2 py-0.5 rounded-md text-[11px] bg-emerald-500/15 text-emerald-300 font-medium border border-emerald-500/30">
                  Configured
                </span>
              </div>

              <div className="grid grid-cols-2 gap-3 text-xs">
                <div className="rounded-lg bg-slate-800/70 p-3">
                  <div className="text-slate-400">Monitored Systems</div>
                  <div className="font-semibold text-sm text-white mt-0.5">6 Electrical + Water</div>
                </div>
                <div className="rounded-lg bg-slate-800/70 p-3">
                  <div className="text-slate-400">Analytical Engine</div>
                  <div className="font-semibold text-sm text-white mt-0.5">Baseline + Anomaly</div>
                </div>
                <div className="rounded-lg bg-slate-800/70 p-3">
                  <div className="text-slate-400">Tariff Currency</div>
                  <div className="font-semibold text-sm text-white mt-0.5">INR (Configurable)</div>
                </div>
                <div className="rounded-lg bg-slate-800/70 p-3">
                  <div className="text-slate-400">Audit Exports</div>
                  <div className="font-semibold text-sm text-white mt-0.5">PDF &amp; CSV Reports</div>
                </div>
              </div>
            </div>
          </div>
        </div>
      </section>

      {/* Operational Workflow */}
      <section className="space-y-4">
        <div>
          <h2 className="text-lg font-bold tracking-tight text-[#0F172A] dark:text-white">Operational Workflow</h2>
          <p className="text-xs text-[#64748B]">
            Structured pipeline from utility data ingestion to verified efficiency reporting.
          </p>
        </div>
        <div className="grid grid-cols-1 md:grid-cols-4 gap-4">
          {[
            {
              step: '01',
              title: 'Data Ingestion & Validation',
              desc: 'Import building utility CSV logs, record manual readings, or generate simulation datasets with schema checks.',
              icon: Activity,
            },
            {
              step: '02',
              title: 'Expected Demand Modelling',
              desc: 'Train leakage-free baseline models conditioned on occupancy, ambient weather, and operating hours.',
              icon: Gauge,
            },
            {
              step: '03',
              title: 'Deviation & Anomaly Review',
              desc: 'Surface off-hours HVAC operation, empty-zone lighting, and overnight water spikes for facility inspection.',
              icon: Zap,
            },
            {
              step: '04',
              title: 'Optimisation & Reporting',
              desc: 'Prioritise corrective tasks by financial impact and export downloadable PDF efficiency assessments.',
              icon: FileText,
            },
          ].map((item) => (
            <div key={item.step} className="card-surface p-5 space-y-2.5">
              <div className="flex items-center justify-between">
                <span className="text-[11px] font-semibold text-[#2563EB] bg-blue-50 dark:bg-blue-950/60 px-2 py-0.5 rounded-md">
                  STEP {item.step}
                </span>
                <item.icon className="w-4 h-4 text-[#64748B]" />
              </div>
              <h3 className="font-semibold text-sm text-[#0F172A] dark:text-white">{item.title}</h3>
              <p className="text-xs text-[#64748B] dark:text-slate-400 leading-relaxed">{item.desc}</p>
            </div>
          ))}
        </div>
      </section>

      {/* Capabilities & Governance */}
      <section className="grid grid-cols-1 lg:grid-cols-2 gap-5">
        <div className="card-surface p-6 space-y-3.5">
          <h2 className="font-semibold text-base text-[#0F172A] dark:text-white">Analytical Capabilities</h2>
          <ul className="space-y-2.5 text-sm text-[#1E293B] dark:text-slate-300">
            {[
              'Reconciled consumption tracking across HVAC, Lighting, Elevators, Water Pumps, Ventilation, and Auxiliary Loads.',
              'Chronological model validation comparing Random Forest baselines against Linear Regression and Historical Mean.',
              'Operational regime clustering for peak demand, normal office hours, weekends, and off-hours.',
              'Avoidable operating cost modelling across Low, Medium, and High recovery scenarios without double counting.',
            ].map((text) => (
              <li key={text} className="flex items-start gap-2.5">
                <CheckCircle2 className="w-4 h-4 text-[#059669] shrink-0 mt-0.5" />
                <span>{text}</span>
              </li>
            ))}
          </ul>
        </div>

        <div className="card-surface p-6 space-y-3.5">
          <h2 className="font-semibold text-base text-[#0F172A] dark:text-white">Operational Governance &amp; Safety</h2>
          <p className="text-sm text-[#64748B] dark:text-slate-400 leading-relaxed">
            SmartTower AI operates as an operator-in-the-loop decision support platform. Detected anomalies indicate
            statistical deviations requiring physical inspection rather than confirmed equipment faults, and all setpoint
            or schedule adjustments require facility engineer approval to preserve occupant comfort and indoor air quality.
          </p>
          <div className="flex items-center gap-2 text-xs text-[#64748B] pt-2 border-t border-[#E2E8F0] dark:border-slate-800">
            <ShieldCheck className="w-4 h-4 text-[#2563EB]" />
            <span>Supports resource efficiency aligned with commercial sustainability benchmarks.</span>
          </div>
        </div>
      </section>
    </div>
  );
};

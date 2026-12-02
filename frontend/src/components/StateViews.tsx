import React from 'react';
import { AlertCircle, Inbox } from 'lucide-react';

export const SkeletonGrid: React.FC<{ count?: number }> = ({ count = 4 }) => (
  <div className="grid grid-cols-1 sm:grid-cols-2 xl:grid-cols-4 gap-4 animate-pulse" aria-label="Loading analytics">
    {Array.from({ length: count }).map((_, i) => (
      <div key={i} className="card-surface p-5 h-28 bg-slate-100/80 dark:bg-slate-800/60" />
    ))}
  </div>
);

export const ErrorBanner: React.FC<{ message: string; onRetry?: () => void }> = ({ message, onRetry }) => (
  <div
    role="alert"
    className="rounded-xl border border-[#DC2626]/30 bg-red-50/80 dark:bg-red-950/40 dark:border-red-900 px-4 py-3 flex items-center justify-between gap-3 text-sm text-[#DC2626] dark:text-red-300"
  >
    <div className="flex items-center gap-2.5">
      <AlertCircle className="w-4 h-4 shrink-0" />
      <span>{message}</span>
    </div>
    {onRetry && (
      <button
        type="button"
        onClick={onRetry}
        className="px-3 py-1 rounded-lg bg-[#DC2626] hover:bg-red-700 text-white text-xs font-medium transition"
      >
        Retry
      </button>
    )}
  </div>
);

export const EmptyState: React.FC<{ title: string; subtitle: string; action?: React.ReactNode }> = ({
  title,
  subtitle,
  action,
}) => (
  <div className="card-surface p-10 text-center flex flex-col items-center justify-center gap-3">
    <div className="w-11 h-11 rounded-xl bg-slate-100 dark:bg-slate-800 flex items-center justify-center text-[#64748B]">
      <Inbox className="w-5 h-5" />
    </div>
    <h3 className="font-semibold text-base text-[#0F172A] dark:text-white">{title}</h3>
    <p className="text-sm text-[#64748B] max-w-md">{subtitle}</p>
    {action}
  </div>
);

export const SeverityBadge: React.FC<{ level: string }> = ({ level }) => {
  const normalized = level.toLowerCase();
  const styles: Record<string, string> = {
    critical: 'bg-red-50 text-[#DC2626] border-red-200 dark:bg-red-950/60 dark:text-red-300 dark:border-red-800',
    high: 'bg-amber-50 text-[#D97706] border-amber-200 dark:bg-amber-950/60 dark:text-amber-300 dark:border-amber-800',
    medium: 'bg-blue-50 text-[#2563EB] border-blue-200 dark:bg-blue-950/60 dark:text-blue-300 dark:border-blue-800',
    low: 'bg-slate-100 text-[#64748B] border-[#E2E8F0] dark:bg-slate-800 dark:text-slate-300 dark:border-slate-700',
  };
  return (
    <span className={`inline-block px-2 py-0.5 rounded-md text-[11px] font-semibold border uppercase tracking-wide ${styles[normalized] || styles.low}`}>
      {level}
    </span>
  );
};

export const ConfirmModal: React.FC<{
  open: boolean;
  title: string;
  description: string;
  confirmLabel?: string;
  onConfirm: () => void;
  onCancel: () => void;
}> = ({ open, title, description, confirmLabel = 'Confirm', onConfirm, onCancel }) => {
  if (!open) return null;
  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-slate-900/50 p-4" role="dialog" aria-modal="true">
      <div className="card-surface max-w-md w-full p-6 space-y-4 shadow-lg">
        <h3 className="text-base font-bold text-[#0F172A] dark:text-white">{title}</h3>
        <p className="text-sm text-[#64748B] dark:text-slate-300">{description}</p>
        <div className="flex justify-end gap-2 pt-2">
          <button
            type="button"
            onClick={onCancel}
            className="px-4 py-2 rounded-lg border border-[#E2E8F0] dark:border-slate-700 text-xs font-semibold text-[#1E293B] dark:text-slate-200 hover:bg-slate-50 dark:hover:bg-slate-800"
          >
            Cancel
          </button>
          <button
            type="button"
            onClick={onConfirm}
            className="px-4 py-2 rounded-lg bg-[#2563EB] hover:bg-blue-700 text-white text-xs font-semibold"
          >
            {confirmLabel}
          </button>
        </div>
      </div>
    </div>
  );
};

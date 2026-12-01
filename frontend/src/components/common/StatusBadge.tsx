import React from 'react';

export type BadgeStatus = 'healthy' | 'nominal' | 'advisory' | 'caution' | 'critical' | 'degraded' | 'offline' | 'unhealthy';

interface StatusBadgeProps {
  status: BadgeStatus | string;
  label?: string;
  size?: 'sm' | 'md';
}

const statusConfig: Record<string, { bg: string; text: string; dot: string; border: string }> = {
  healthy: { bg: 'bg-emerald-950/40', text: 'text-emerald-400', dot: 'bg-emerald-400', border: 'border-emerald-500/30' },
  nominal: { bg: 'bg-emerald-950/40', text: 'text-emerald-400', dot: 'bg-emerald-400', border: 'border-emerald-500/30' },
  advisory: { bg: 'bg-cyan-950/40', text: 'text-cyan-400', dot: 'bg-cyan-400', border: 'border-cyan-500/30' },
  caution: { bg: 'bg-amber-950/40', text: 'text-amber-400', dot: 'bg-amber-400', border: 'border-amber-500/30' },
  degraded: { bg: 'bg-amber-950/40', text: 'text-amber-400', dot: 'bg-amber-400', border: 'border-amber-500/30' },
  critical: { bg: 'bg-rose-950/40', text: 'text-rose-400', dot: 'bg-rose-400', border: 'border-rose-500/30' },
  unhealthy: { bg: 'bg-rose-950/40', text: 'text-rose-400', dot: 'bg-rose-400', border: 'border-rose-500/30' },
  offline: { bg: 'bg-slate-900/60', text: 'text-slate-400', dot: 'bg-slate-400', border: 'border-slate-700/50' },
};

export const StatusBadge: React.FC<StatusBadgeProps> = ({ status, label, size = 'sm' }) => {
  const normKey = status.toLowerCase();
  const cfg = statusConfig[normKey] || statusConfig.offline;
  const displayLabel = label || status.toUpperCase();

  return (
    <span
      className={`inline-flex items-center gap-1.5 font-mono uppercase tracking-wider rounded border ${cfg.bg} ${cfg.text} ${cfg.border} ${
        size === 'sm' ? 'px-2 py-0.5 text-xs' : 'px-2.5 py-1 text-sm'
      }`}
    >
      <span className={`inline-block w-1.5 h-1.5 rounded-full ${cfg.dot} animate-pulse`} />
      {displayLabel}
    </span>
  );
};

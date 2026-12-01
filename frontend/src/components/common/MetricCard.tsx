import React from 'react';

interface MetricCardProps {
  label: string;
  value: string | number;
  unit?: string;
  subtext?: string;
  trend?: string;
  nominalRange?: string;
  status?: 'nominal' | 'advisory' | 'caution' | 'critical' | 'neutral';
  icon?: React.ReactNode;
}

export const MetricCard: React.FC<MetricCardProps> = ({
  label,
  value,
  unit,
  subtext,
  trend,
  nominalRange,
  status = 'neutral',
  icon,
}) => {
  const statusColors = {
    nominal: 'text-emerald-400 border-emerald-500/20',
    advisory: 'text-cyan-400 border-cyan-500/20',
    caution: 'text-amber-400 border-amber-500/20',
    critical: 'text-rose-400 border-rose-500/20',
    neutral: 'text-ice-primary border-border-hairline',
  };

  return (
    <div className={`bg-space-surface border rounded-lg p-3.5 transition-all hover:bg-space-elevated ${statusColors[status]}`}>
      <div className="flex items-center justify-between text-xs text-ice-muted font-mono uppercase tracking-wider mb-1">
        <span>{label} {trend && <span className="text-[10px] text-accent-cyan lowercase">({trend})</span>}</span>
        {icon && <span className="text-ice-muted/70">{icon}</span>}
      </div>
      <div className="flex items-baseline gap-1.5 font-mono">
        <span className="text-2xl font-bold tracking-tight text-ice-primary">{value}</span>
        {unit && <span className="text-xs text-ice-muted">{unit}</span>}
      </div>
      {subtext && <div className="text-[11px] text-ice-muted/80 mt-1 font-mono">{subtext}</div>}
      {nominalRange && <div className="text-[10px] text-ice-muted/60 mt-0.5 font-mono">Nominal: {nominalRange}</div>}
    </div>
  );
};

import React from 'react';
import { StatusBadge } from './StatusBadge';

interface EmptyStateCardProps {
  title: string;
  phaseTag: string;
  description: string;
  dependencies: string[];
  icon?: React.ReactNode;
}

export const EmptyStateCard: React.FC<EmptyStateCardProps> = ({
  title,
  phaseTag,
  description,
  dependencies,
  icon,
}) => {
  return (
    <div className="bg-space-surface border border-border-hairline rounded-xl p-8 max-w-2xl mx-auto my-12 text-center shadow-lg">
      <div className="w-14 h-14 mx-auto rounded-full bg-space-elevated border border-border-hairline flex items-center justify-center text-accent-cyan mb-4">
        {icon || (
          <svg className="w-7 h-7" fill="none" viewBox="0 0 24 24" stroke="currentColor">
            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={1.5} d="M13 10V3L4 14h7v7l9-11h-7z" />
          </svg>
        )}
      </div>
      <div className="inline-block mb-3">
        <StatusBadge status="advisory" label={phaseTag} />
      </div>
      <h3 className="text-xl font-bold text-ice-primary tracking-tight mb-2">{title}</h3>
      <p className="text-sm text-ice-muted leading-relaxed max-w-lg mx-auto mb-6">
        {description}
      </p>
      <div className="bg-space-dark/60 border border-border-hairline/60 rounded-lg p-3 text-left">
        <div className="text-[11px] font-mono uppercase tracking-wider text-ice-muted mb-1.5">
          Gated Development Dependencies:
        </div>
        <ul className="text-xs font-mono text-accent-cyan space-y-1">
          {dependencies.map((dep, idx) => (
            <li key={idx} className="flex items-center gap-1.5">
              <span className="text-ice-muted">▪</span> {dep}
            </li>
          ))}
        </ul>
      </div>
    </div>
  );
};

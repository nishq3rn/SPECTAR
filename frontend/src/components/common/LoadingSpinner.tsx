import React from 'react';

export const LoadingSpinner: React.FC<{ message?: string }> = ({ message = 'Connecting to telemetry telemetry stream...' }) => {
  return (
    <div className="flex flex-col items-center justify-center p-12 text-center animate-fade-in">
      <div className="relative w-12 h-12 mb-3">
        <div className="absolute inset-0 rounded-full border-2 border-border-hairline" />
        <div className="absolute inset-0 rounded-full border-2 border-t-accent-cyan border-r-transparent border-b-transparent border-l-transparent animate-spin" />
        <div className="absolute inset-2 rounded-full border border-accent-electric/40 animate-pulse" />
      </div>
      <p className="text-xs font-mono text-ice-muted tracking-wider uppercase">{message}</p>
    </div>
  );
};

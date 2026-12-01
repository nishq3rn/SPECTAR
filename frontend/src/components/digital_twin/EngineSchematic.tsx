import React, { useState } from 'react';

export interface EngineSchematicProps {
  engineLabel?: string;
  cylinderTemperatures?: (number | null)[]; // CHT 1-4 [C]
  manifoldPressureBar?: number | null;
  oilPressureBar?: number | null;
  coolantTempC?: number | null;
  fuelFlowLph?: number | null;
  warnChtC?: number;
  critChtC?: number;
  activeFaultCodes?: string[];
  pistonPhase?: number;
  selectedSubsystem?: string | null;
  onSelectSubsystem?: (subsystem: string) => void;
}

export const EngineSchematic: React.FC<EngineSchematicProps> = ({
  engineLabel = '4-Cylinder Aero-Piston Subsystem Topology',
  cylinderTemperatures = [null, null, null, null],
  manifoldPressureBar = null,
  oilPressureBar = null,
  coolantTempC = null,
  fuelFlowLph = null,
  warnChtC = 180,
  critChtC = 215,
  activeFaultCodes = [],
  pistonPhase = 0,
  selectedSubsystem,
  onSelectSubsystem,
}) => {
  const [hoveredSubsystem, setHoveredSubsystem] = useState<string | null>(null);

  const handleSelect = (id: string) => {
    if (onSelectSubsystem) {
      onSelectSubsystem(id);
    }
  };

  const getSubsystemFill = (id: string, defaultColor: string) => {
    if (selectedSubsystem === id) return 'rgba(30, 107, 255, 0.45)';
    if (hoveredSubsystem === id) return 'rgba(30, 107, 255, 0.25)';
    return defaultColor;
  };

  const getSubsystemStroke = (id: string, defaultStroke: string) => {
    if (selectedSubsystem === id) return '#00f0ff';
    if (hoveredSubsystem === id) return '#38bdf8';
    return defaultStroke;
  };

  const hasCoolingFault = activeFaultCodes.includes('THERMAL_OVERHEAT');
  const hasOilFault = activeFaultCodes.includes('LOW_OIL_PRESSURE') || activeFaultCodes.includes('OIL_OVERHEAT');
  const hasTurboFault = activeFaultCodes.includes('INTAKE_PRESSURE_ANOMALY');
  const hasFuelFault = activeFaultCodes.includes('CYLINDER_IMBALANCE');

  return (
    <div className="relative w-full h-full bg-space-surface/90 rounded-xl border border-border-hairline p-4 flex flex-col justify-between select-none">
      <div className="flex items-center justify-between border-b border-border-hairline/60 pb-2 mb-2">
        <div className="flex items-center gap-2">
          <span className="w-2.5 h-2.5 rounded-full bg-accent-electric animate-pulse"></span>
          <span className="text-xs font-mono font-semibold uppercase tracking-wider text-ice-primary">
            {engineLabel}
          </span>
        </div>
        <div className="text-[11px] font-mono text-ice-muted">
          Active Focus: <span className="text-accent-cyan font-bold">{selectedSubsystem || 'ALL SUBSYSTEMS'}</span>
        </div>
      </div>

      {/* SVG Engine Topology Map */}
      <div className="w-full h-72 flex items-center justify-center">
        <svg
          viewBox="0 0 800 360"
          className="w-full h-full max-h-72"
        >
          <defs>
            <linearGradient id="engineBlockGrad" x1="0%" y1="0%" x2="100%" y2="100%">
              <stop offset="0%" stopColor="#1e293b" />
              <stop offset="100%" stopColor="#0f172a" />
            </linearGradient>
            <linearGradient id="cylinderGrad" x1="0%" y1="0%" x2="0%" y2="100%">
              <stop offset="0%" stopColor="#334155" />
              <stop offset="100%" stopColor="#1e293b" />
            </linearGradient>
          </defs>

          {/* Engine Outer Block Base */}
          <rect
            x="140"
            y="60"
            width="520"
            height="240"
            rx="16"
            fill="url(#engineBlockGrad)"
            stroke="#334155"
            strokeWidth="2"
          />

          {/* Coolant / Cooling Envelope Perimeter */}
          <rect
            x="155"
            y="75"
            width="490"
            height="210"
            rx="12"
            fill={getSubsystemFill('cooling', hasCoolingFault ? 'rgba(239, 68, 68, 0.16)' : 'rgba(6, 182, 212, 0.08)')}
            stroke={getSubsystemStroke('cooling', hasCoolingFault ? '#ef4444' : '#0891b2')}
            strokeWidth={hasCoolingFault ? '2.5' : '1.5'}
            strokeDasharray="4 2"
            className="cursor-pointer transition-colors"
            onMouseEnter={() => setHoveredSubsystem('cooling')}
            onMouseLeave={() => setHoveredSubsystem(null)}
            onClick={() => handleSelect('cooling')}
          />
          <text x="165" y="95" fill={coolantTempC !== null ? '#38bdf8' : '#64748b'} fontSize="10" fontFamily="monospace">
            {coolantTempC !== null ? `COOLANT JACKET (${coolantTempC.toFixed(1)} °C)` : 'COOLING JACKET / AIRFLOW (COOLANT SENSOR UNAVAIL)'}
          </text>

          {/* 4 In-line Cylinders */}
          {[0, 1, 2, 3].map((idx) => {
            const cx = 190 + idx * 115;
            const temp = cylinderTemperatures[idx];
            const isCrit = temp !== null && temp !== undefined && temp >= critChtC;
            const isWarn = temp !== null && temp !== undefined && temp >= warnChtC;
            const cylColor = temp === null || temp === undefined ? '#475569' : isCrit ? '#ef4444' : isWarn ? '#f59e0b' : '#38bdf8';
            const strokeShift = ((pistonPhase + (idx % 2 === 0 ? 0 : 1)) % 2) === 0 ? 0 : 10;

            return (
              <g
                key={`cyl-${idx}`}
                className="cursor-pointer transition-transform hover:scale-105"
                onMouseEnter={() => setHoveredSubsystem(`cylinder_${idx + 1}`)}
                onMouseLeave={() => setHoveredSubsystem(null)}
                onClick={() => handleSelect(`cylinder_${idx + 1}`)}
              >
                <rect
                  x={cx}
                  y="110"
                  width="85"
                  height="140"
                  rx="8"
                  fill="url(#cylinderGrad)"
                  stroke={getSubsystemStroke(`cylinder_${idx + 1}`, cylColor)}
                  strokeWidth={isCrit || isWarn ? '2.5' : '2'}
                />
                <rect
                  x={cx + 8}
                  y={132 + strokeShift}
                  width="69"
                  height="34"
                  rx="4"
                  fill="#475569"
                  stroke="#64748b"
                  strokeWidth="1.5"
                />
                <line
                  x1={cx + 42}
                  y1={166 + strokeShift}
                  x2={cx + 42}
                  y2="232"
                  stroke="#94a3b8"
                  strokeWidth="4"
                  strokeLinecap="round"
                />
                <text x={cx + 42} y="125" fill="#f1f5f9" fontSize="11" fontFamily="monospace" textAnchor="middle" fontWeight="bold">
                  CYL {idx + 1}
                </text>
                <text x={cx + 42} y={154 + strokeShift} fill={cylColor} fontSize="10" fontFamily="monospace" textAnchor="middle" fontWeight="bold">
                  {temp !== null && temp !== undefined ? `${temp.toFixed(0)} °C` : 'UNAVAIL'}
                </text>
              </g>
            );
          })}

          {/* Fuel Distribution Rail */}
          <g
            className="cursor-pointer"
            onMouseEnter={() => setHoveredSubsystem('fuel')}
            onMouseLeave={() => setHoveredSubsystem(null)}
            onClick={() => handleSelect('fuel')}
          >
            <rect
              x="185"
              y="32"
              width="440"
              height="18"
              rx="4"
              fill={getSubsystemFill('fuel', hasFuelFault ? '#ef4444' : '#0284c7')}
              stroke={getSubsystemStroke('fuel', hasFuelFault ? '#fca5a5' : '#38bdf8')}
              strokeWidth="1.5"
            />
            {[0, 1, 2, 3].map((idx) => (
              <line key={`inj-${idx}`} x1={232 + idx * 115} y1="50" x2={232 + idx * 115} y2="110" stroke="#38bdf8" strokeWidth="2.5" />
            ))}
            <text x="405" y="44" fill="#ffffff" fontSize="10" fontFamily="monospace" textAnchor="middle" fontWeight="bold">
              {fuelFlowLph !== null ? `FUEL INJECTION / FLOW (${fuelFlowLph.toFixed(1)} L/h)` : 'FUEL DELIVERY RAIL (UNAVAIL)'}
            </text>
          </g>

          {/* Induction / Turbo */}
          <g
            className="cursor-pointer"
            onMouseEnter={() => setHoveredSubsystem('turbocharger')}
            onMouseLeave={() => setHoveredSubsystem(null)}
            onClick={() => handleSelect('turbocharger')}
          >
            <circle
              cx="710"
              cy="160"
              r="36"
              fill={getSubsystemFill('turbocharger', hasTurboFault ? '#ef4444' : '#1e293b')}
              stroke={getSubsystemStroke('turbocharger', hasTurboFault ? '#fca5a5' : manifoldPressureBar !== null ? '#f97316' : '#64748b')}
              strokeWidth="2.5"
            />
            <circle cx="710" cy="160" r="16" fill="#0f172a" stroke={manifoldPressureBar !== null ? '#f97316' : '#64748b'} strokeWidth="1.5" />
            <text x="710" y="163" fill="#f8fafc" fontSize="9" fontFamily="monospace" textAnchor="middle" fontWeight="bold">
              INDUCTION
            </text>
            <text x="710" y="215" fill={manifoldPressureBar !== null ? '#fdba74' : '#64748b'} fontSize="10" fontFamily="monospace" textAnchor="middle">
              {manifoldPressureBar !== null ? `MAP: ${manifoldPressureBar.toFixed(2)} bar` : 'MAP: UNAVAIL'}
            </text>
            <path d="M 645 180 Q 674 180 674 160" fill="none" stroke={manifoldPressureBar !== null ? '#ea580c' : '#475569'} strokeWidth="3.5" strokeLinecap="round" />
          </g>

          {/* Reduction Gearbox / Propeller Hub */}
          <g
            className="cursor-pointer"
            onMouseEnter={() => setHoveredSubsystem('gearbox')}
            onMouseLeave={() => setHoveredSubsystem(null)}
            onClick={() => handleSelect('gearbox')}
          >
            <rect
              x="50"
              y="110"
              width="80"
              height="140"
              rx="10"
              fill={getSubsystemFill('gearbox', '#1e293b')}
              stroke={getSubsystemStroke('gearbox', '#94a3b8')}
              strokeWidth="2"
            />
            <rect x="25" y="160" width="25" height="40" rx="4" fill="#0f172a" stroke="#64748b" strokeWidth="1.5" />
            <text x="90" y="160" fill="#f1f5f9" fontSize="9" fontFamily="monospace" textAnchor="middle" fontWeight="bold">
              PROP DRIVE
            </text>
            <text x="90" y="178" fill="#94a3b8" fontSize="8" fontFamily="monospace" textAnchor="middle">
              CRANKSHAFT
            </text>
          </g>

          {/* Lubrication Loop Sump */}
          <g
            className="cursor-pointer"
            onMouseEnter={() => setHoveredSubsystem('lubrication')}
            onMouseLeave={() => setHoveredSubsystem(null)}
            onClick={() => handleSelect('lubrication')}
          >
            <rect
              x="200"
              y="265"
              width="400"
              height="25"
              rx="6"
              fill={getSubsystemFill('lubrication', hasOilFault ? 'rgba(239, 68, 68, 0.25)' : 'rgba(234, 179, 8, 0.15)')}
              stroke={getSubsystemStroke('lubrication', hasOilFault ? '#ef4444' : oilPressureBar !== null ? '#eab308' : '#64748b')}
              strokeWidth={hasOilFault ? '2.5' : '1.5'}
            />
            <text x="400" y="282" fill={hasOilFault ? '#fca5a5' : oilPressureBar !== null ? '#facc15' : '#64748b'} fontSize="10" fontFamily="monospace" textAnchor="middle">
              {oilPressureBar !== null ? `OIL CIRCUIT & SUMP — ${oilPressureBar.toFixed(2)} bar` : 'OIL CIRCUIT — SENSOR UNAVAIL'}
            </text>
          </g>
        </svg>
      </div>

      {/* Subsystem quick-filter buttons */}
      <div className="flex flex-wrap items-center justify-center gap-2 pt-2 border-t border-border-hairline/60">
        {[
          { id: 'cooling', label: 'Cooling System' },
          { id: 'fuel', label: 'Fuel / Injection' },
          { id: 'turbocharger', label: 'Induction / MAP' },
          { id: 'lubrication', label: 'Lubrication' },
          { id: 'gearbox', label: 'Propeller Drive' },
        ].map((sub) => {
          const isActive = selectedSubsystem === sub.id;
          return (
            <button
              key={sub.id}
              onClick={() => handleSelect(isActive ? '' : sub.id)}
              className={`px-2.5 py-1 rounded text-[11px] font-mono transition-all ${
                isActive
                  ? 'bg-accent-electric text-white shadow-[0_0_8px_rgba(30,107,255,0.4)]'
                  : 'bg-space-elevated text-ice-muted hover:text-ice-primary hover:bg-space-surface'
              }`}
            >
              {sub.label}
            </button>
          );
        })}
      </div>
    </div>
  );
};

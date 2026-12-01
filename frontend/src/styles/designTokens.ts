/**
 * Project SPECTAR - Design Tokens Specification
 * Formal design token constants matching FRONTEND_DESIGN_SYSTEM.md.
 */

export const SPECTAR_TOKENS = {
  colors: {
    spaceDark: '#060B14',
    surfaceBase: '#0C1425',
    surfaceElevated: '#111D35',
    borderHairline: '#1B2A4A',
    textIcePrimary: '#F0F6FC',
    textIceMuted: '#8B9BB4',
    accentElectric: '#1E6BFF',
    accentCyan: '#00D2FF',
    statusNominal: '#00E676',
    statusAdvisory: '#00D2FF',
    statusCaution: '#FFB800',
    statusCritical: '#FF3344',
    statusOffline: '#64748B',
  },
  easing: {
    aerospaceSpring: 'cubic-bezier(0.16, 1.0, 0.3, 1.0)',
  },
  typography: {
    mono: 'JetBrains Mono, ui-monospace, SFMono-Regular, Menlo, monospace',
    sans: 'Inter, -apple-system, BlinkMacSystemFont, Segoe UI, sans-serif',
  },
} as const;

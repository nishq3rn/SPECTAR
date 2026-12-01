# PROJECT SPECTAR — ENGINEERING SPECIFICATION
## Aerospace User Interface Design System & Visual Tokens
**Document ID:** `SPEC-DOC-161`  
**Classification:** Frontend User Experience & Visual Design Architecture  
**Subsystem:** Frontend UI (`frontend/src/styles/`)  
**Target Powerplant:** Austro Engine E4P / AE330 MALE UAV Propulsion System  
**Date:** November 18, 2026  
**Status:** COMPLETE / APPROVED / VERIFIED  

---

### 1. Visual Direction & Aerospace Identity

Project **SPECTAR** provides real-time digital-twin health monitoring, fault diagnostics, and mission reliability analysis for high-value MALE UAV propulsion systems.

The user interface must project:
- **Precision:** Clean lines, monospaced numeric readings with physical units, calibrated tolerances.
- **Technical Credibility:** Deep navy and charcoal surfaces, subtle borders, high contrast data hierarchies.
- **Situational Awareness:** Immediate visual distinction between nominal, advisory, warning, and emergency conditions.
- **Operational Clarity:** Multi-channel telemetry aligned with thermodynamic subsystems (induction, combustion, lubrication, cooling).

Avoid:
- Toy-like neon glow or gratuitous gaming animations.
- Undifferentiated administrative dashboard cards.
- Color as the sole indicator of state (all critical statuses must include text labels and ISO/aeronautical symbols).

---

### 2. Design System Tokens

#### 2.1 Color Palette
```css
/* Deep Space & Cockpit Surfaces */
--color-space-dark:      #060B14; /* Deep void background */
--color-space-surface:   #0C1425; /* Primary container card surface */
--color-space-elevated:  #111D35; /* Hover/elevated surface */
--color-border-hairline: #1B2A4A; /* Crisp structural border */

/* Typography & Contrast */
--color-ice-primary:     #F0F6FC; /* Primary technical readout text */
--color-ice-muted:       #8B9BB4; /* Secondary metadata / unit label */

/* Instrument Accents */
--color-accent-electric: #1E6BFF; /* Primary interactive indicator */
--color-accent-cyan:     #00D2FF; /* Telemetry streaming highlight */

/* Aeronautical Semantic Status Tokens */
--color-status-nominal:  #00E676; /* Certified normal envelope (Green) */
--color-status-advisory: #00D2FF; /* Informational / transient state (Cyan) */
--color-status-caution:  #FFB800; /* Parameter warning / derating active (Amber) */
--color-status-critical: #FF3344; /* Emergency / limit breach (Crimson Red) */
--color-status-offline:  #64748B; /* Sensor disconnected / unconfigured (Slate Grey) */
```

#### 2.2 Typography Hierarchy
- **Technical Readouts / Values / Tables:** `JetBrains Mono, ui-monospace, Menlo, monospace` (avoids numeral jitter during high-frequency live streaming).
- **Prose / Navigation / Descriptions:** `Inter, -apple-system, BlinkMacSystemFont, Segoe UI, sans-serif`.
- **Sizes:**
  - Micro Tag: `10px` (`text-[10px]`, uppercase tracking-wider)
  - Detail/Meta: `12px` (`text-xs`)
  - Body: `14px` (`text-sm`)
  - Subheader / Card Title: `16px` (`text-base font-semibold`)
  - Large Telemetry Metric: `24px – 32px` (`text-2xl font-bold font-mono`)

#### 2.3 Spacing & Radii
- Structural radius: `rounded-xl` (`12px`) for cards; `rounded-lg` (`8px`) for buttons and badges.
- Card padding: `p-4` to `p-5` with `border border-border-hairline`.
- Motion easing: `cubic-bezier(0.16, 1.0, 0.3, 1.0)` for smooth, restrained panel opening and transition.

---

### 3. Accessible Semantic Status Rules

Every operational indicator enforces the **Dual-Encoding Rule**:
1. Color indicator: Background pill or outline tint.
2. Symbol / Text label:
   - `NOMINAL` with `✓` checkmark.
   - `ADVISORY` with `ℹ` information badge.
   - `CAUTION` with `⚠` warning triangle.
   - `CRITICAL` with `⚡` or `✖` alert glyph.
   - `UNAVAILABLE` with `—` neutral dash.

### 4. Implementation References
- Token Constants: [designTokens.ts](file:///Users/nishantprajapati/Documents/antigravity/aero%20piston%20fault%20prediction%20/frontend/src/styles/designTokens.ts)
- Tailwind Config: [tailwind.config.js](file:///Users/nishantprajapati/Documents/antigravity/aero%20piston%20fault%20prediction%20/frontend/tailwind.config.js)
- Global CSS: [globals.css](file:///Users/nishantprajapati/Documents/antigravity/aero%20piston%20fault%20prediction%20/frontend/src/styles/globals.css)

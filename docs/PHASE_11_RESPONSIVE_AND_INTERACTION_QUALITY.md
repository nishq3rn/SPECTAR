# PROJECT SPECTAR — ENGINEERING SPECIFICATION
## Responsive Design & Aeronautical Interaction Quality
**Document ID:** `SPEC-DOC-174`  
**Classification:** Frontend User Experience & Accessibility  
**Subsystem:** Responsive Layouts (`frontend/src/layouts/`)  
**Target Powerplant:** Austro Engine E4P / AE330 MALE UAV Propulsion System  
**Date:** November 18, 2026  
**Status:** COMPLETE / APPROVED / VERIFIED  

---

### 1. Viewport Adaptation

While optimized for dual-display MALE UAV Ground Control Stations (1080p, 1440p, 4K), SPECTAR adapts responsively across form factors:
- **Desktop / Workstation ($\ge 1280\text{ px}$):** Full multi-column dashboard, side-by-side twin schematic and residual tables, expanded telemetry timelines.
- **Laptop ($1024 - 1279\text{ px}$):** Two-column adaptive card grid, compact collapsible left navigation rail.
- **Tablet / Field Display ($768 - 1023\text{ px}$):** Single-column stacked cards, scrollable technical tables, icon-only navigation rail.

### 2. Interaction Standards & Accessibility
- **Visible Focus States:** Crisp cyan focus rings (`focus:ring-2 focus:ring-accent-cyan/50`) for all interactive buttons and inputs.
- **Keyboard Navigation:** Full tab-order navigation across navigation tabs and replay buttons.
- **Reduced Motion:** Adheres to `@media (prefers-reduced-motion: reduce)`, disabling non-essential transitions and pulsing effects.
- **Aeronautical High Contrast:** Light text (`#F0F6FC`) on dark navy backgrounds (`#0C1425`) ensures readability under varied ambient lighting in command shelters.

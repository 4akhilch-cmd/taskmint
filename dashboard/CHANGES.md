# TaskMint Dashboard — Changes

Summary of all upgrades made inside `dashboard/` to meet the Innodata hackathon brief (`BRIEF.md`). No files outside `dashboard/` were modified, and `site_data.js` / `site_data.sample.js` were left untouched.

## New Files
- `dashboard/highlighter.js`: Zero-dependency, single-pass Python syntax highlighter, unified-diff renderer (dual old/new line numbers, `+`/`-` stats, file chips, diff line jump anchors, copy button), Python source viewer (line numbers, test function count, copy button), and upgraded safe Markdown renderer (syntax-highlighted fenced code blocks, styled `R1`–`Rn` requirement cards, indented list-item continuations, HTML escaping).
- `dashboard/CHANGES.md`: This changelog.

## Updated Files

### `dashboard/index.html`
- Added a flicker-free theme bootstrap script (`dark` default, persisted to `localStorage`, switchable to `light`) and sticky top navigation bar with section links, quick **Jump to Task** selector, and **Dark / Light** theme toggle.
- Added the flagship **Hero** with one-line pitch, CTA controls, 6 dynamically computed headline KPI tiles, and a single-row run metadata bar.
- Promoted **Verifier vs Cheaters** (`#verifier-section`) to the visual centrepiece immediately below the hero, with defense verdict seal, 4-metric defense strip, family filter bar, grouped task × probe matrix, and interactive probe inspector.
- Added the **12-Stage Verification Pipeline** section (`#pipeline-section`) with task selector, animated flow walker, clickable stage nodes, and stage evidence panel.
- Upgraded **Pipeline Selection Funnel** (`#funnel-section`), **Validation Matrix** (`#validation-section`), **Cross-Task Isolation Matrix** (`#cross-task-section`), **Task Diversity** (`#diversity-section`), and **Task Explorer** (`#tasks-section`).
- Added a dedicated **Per-Task Page** container (`#task-page-view`) with sticky breadcrumb bar, task switcher pills, and Prev/Next navigation for `#task/<slug>` routes.
- Preserved classic `<script>` loading order (`site_data.sample.js`, `site_data.js`, `highlighter.js`, `app.js`) so the page works identically via `file://` and `python -m http.server` with zero CDN dependencies or build steps.

### `dashboard/app.js`
- **100% Data-Driven Hero & KPIs**: Dynamically computes Shipped Tasks, Nop/Oracle pass status, Cheat Runs Blocked (`blocked/total` + max reward + `env_leak_ok`), Hidden Tests (`F2P` + `P2P` + host/Linux canary variants), Mean Mutation Score (`killed/total` + 100% count), Independent Solves (`exact/total` across unique models + blind solve check), and run/usage metadata directly from `window.SITE_DATA` (with graceful fallback to `window.SITE_DATA_SAMPLE`).
- **Verifier vs Cheaters Centrepiece**: Groups all `validation.probes` across every shipped task into the attack families (**Test Tampering**, **Interpreter Hooks**, **Reward Forgery**, **In-Process Forgery**, **Canary Hunting**, plus **Regression Guard** for `sabotage` and an automatic fallback bucket for any future probes). Shows each probe's attack label, key, description from `SITE_DATA`, and `0.00` verdict badge per task; supports family filtering, clickable task-column dossier links, and an expandable **Probe Inspector** showing per-task canary coverage.
- **Animated 12-Stage Pipeline**: Implements all 12 stages (`ideate → novelty → spec → reference → tests → arbitrate → mutation → upstream gate → audit → package → Docker validation → calibration`) organized into 3 phases with animated SVG flow connectors, per-task live stage metrics, an optional **Walk Stages** auto-stepper, and a live **Stage Evidence Inspector** rendering stage-specific data (funnel/seed provenance, matched `novelty` verdict, stage timing comparison bars, parsed `history` logs, structured JSON **Arbitration Blame Cards**, AST operator mutation tables, upstream gate status, audit rule coverage, cross-task isolation/diversity summary, Docker probe pills, and calibration/solve stats).
- **SVG Funnel Chart & Rejections**: Renders a custom responsive tapered SVG funnel (`46 → 37 → 12 → 6 → 5` with explicit drop-off deltas), a **Batch Breakdown by Seed** card (`s1`, `s2`, `s3`), the full **Rejected Candidates** list distinguishing quality gate rejections from infrastructure outages (`infra: true`) with seed tags and exact reasons, and a filterable **Novelty Gate Audit** (`Filtered` / `Novel` / `All`).
- **Dedicated Per-Task Page (`#task/<slug>`) & Inline Task Explorer**:
  - Supports deep-linkable `#task/<slug>` routing alongside the inline Task Explorer so every existing feature remains available on the overview page.
  - Displays **Solve Attempts by Model** (grouped horizontal reward bars + per-attempt score chips), **Measured vs Estimated Difficulty**, **Blind-Solve Check**, rendered Markdown **Instruction**, syntax-highlighted **Reference Diff**, syntax-highlighted **Hidden Tests**, **Mutation & Survivors** (with clickable `file:line →` links that jump straight to and highlight the corresponding line in the Reference Diff), **F2P List**, and **Timeline & Probes**.
  - Preserves Validation Matrix, Cross-Task Isolation Heatmap, Task Diversity table, sample-data fallback banner, clipboard copy buttons, and full keyboard tab navigation (`ArrowLeft`/`ArrowRight`/`Home`/`End`).

### `dashboard/style.css`
- Built a complete dual-theme design system (`[data-theme="dark"]` Obsidian Lab and `[data-theme="light"]` Swiss Engineering Paper) with theme-aware semantic status colors, heatmap/diversity color ramps, syntax token palette, and thin theme-matched scrollbars.
- Styled the Verifier vs Cheaters centrepiece, animated SVG pipeline flow (respecting `prefers-reduced-motion`), tapered SVG funnel, 5-column symmetric Task Explorer row, dedicated Per-Task dossier layout, dual-line-number syntax-highlighted diff/code viewer, and `R1`–`Rn` specification requirement cards.
- Added responsive breakpoints across desktop (`1440px`), laptop (`1260px`), tablet (`1024px` / `768px`), and mobile (`480px`) with zero page-level horizontal overflow.

## Browser Verification & Iterations
- Previewed live via `python -m http.server 8766` at `http://127.0.0.1:8766/dashboard/` across `1440x900` (Dark and Light themes) and `768x900` responsive viewports.
- Confirmed `0` console errors and `0` failed network requests across all views, filters, tabs, and route transitions.
- Iterated visually based on screenshot inspection to fix KPI card header baseline alignment, single-row hero metadata bar, duplicate native/custom `<select>` chevron, symmetric 5-across Task Explorer cards, `R1`–`Rn` markdown requirement cards with continuation lines, custom dark/light scrollbars, stale navbar active state on route transitions, Probe Inspector reset on filter switch, responsive `768px` Diversity table wrapping, and clickable Mutation Survivor → Reference Diff line highlighting.

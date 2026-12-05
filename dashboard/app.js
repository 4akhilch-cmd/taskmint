(function () {
  "use strict";

  const DASH = "—";
  const isSample = !window.SITE_DATA;
  const DATA = window.SITE_DATA || window.SITE_DATA_SAMPLE || {};
  const TASKS = Array.isArray(DATA.tasks) ? DATA.tasks : [];

  const METRIC_LABELS = {
    instruction_tfidf_cosine: "Instruction TF-IDF",
    patch_tfidf_cosine: "Patch TF-IDF",
    tests_tfidf_cosine: "Tests TF-IDF",
    files_jaccard: "Files Jaccard",
    symbols_jaccard: "Symbols Jaccard",
  };

  let selectedTaskIdx = TASKS.length ? 0 : -1;
  let activeTab = "instruction";

  const esc = (v) =>
    v === null || v === undefined
      ? ""
      : String(v).replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;").replace(/"/g, "&quot;").replace(/'/g, "&#39;");
  const isNum = (v) => typeof v === "number" && Number.isFinite(v);
  const fmtNum = (v, d = 2) => (isNum(v) ? v.toFixed(d) : DASH);
  const fmtInt = (v) => (isNum(v) ? Math.round(v).toLocaleString("en-US") : DASH);
  const fmtPct = (v, d = 0) => (isNum(v) ? (v * 100).toFixed(d) + "%" : DASH);
  const fmtTokens = (n) => (!isNum(n) ? DASH : n >= 1e6 ? (n / 1e6).toFixed(2) + "M" : n >= 1e3 ? (n / 1e3).toFixed(1) + "k" : String(Math.round(n)));
  const fmtDuration = (s) => (!isNum(s) ? DASH : s < 60 ? s.toFixed(1) + "s" : `${Math.floor(s / 60)}m\u00A0${String(Math.round(s % 60)).padStart(2, "0")}s`);
  const shortRepo = (u) => (!u || typeof u !== "string" ? DASH : u.replace(/^https?:\/\/[^/]+\//, "").replace(/\.git$/, "") || u);
  const safeUrl = (u) => (typeof u === "string" && /^https?:\/\//i.test(u.trim()) ? u.trim().replace(/\.git$/, "") : null);
  const metricLabel = (k) => METRIC_LABELS[k] || k.replace(/_/g, " ").replace(/\b\w/g, (c) => c.toUpperCase());
  const cheatsBlocked = (v) => (v && v.cheats ? v.cheats.blocked === v.cheats.total && v.cheats.total > 0 : v && v.tamper === 0 && v.sabotage === 0);
  const taskPassesGates = (t) => Boolean(t && t.validation && t.validation.nop === 0 && t.validation.oracle === 1 && cheatsBlocked(t.validation));

  function simStyle(val) {
    if (!isNum(val)) return "background:#f1f5f9;color:#64748b;";
    const v = Math.max(0, Math.min(1, val));
    if (v <= 0.15) return "background:#ecfdf5;color:#065f46;";
    if (v <= 0.35) return "background:#fefce8;color:#854d0e;";
    if (v <= 0.6) return "background:#ffedd5;color:#9a3412;";
    return "background:#fee2e2;color:#991b1b;";
  }

  /* ---------- Safe Markdown Renderer ---------- */
  function renderInlineMd(escaped) {
    const codes = [];
    let s = escaped.replace(/`([^`]+)`/g, (_, c) => `\u0000C${codes.push(`<code>${c}</code>`) - 1}\u0000`);
    s = s.replace(/\*\*([^*]+)\*\*/g, "<strong>$1</strong>").replace(/(^|[^*])\*([^*]+)\*(?!\*)/g, "$1<em>$2</em>");
    return s.replace(/\u0000C(\d+)\u0000/g, (_, i) => codes[Number(i)]);
  }

  function renderMarkdown(raw) {
    if (!raw || typeof raw !== "string") return `<p class="empty-note">${DASH}</p>`;
    const out = [];
    let inCode = false, codeBuf = [], listType = null, paraBuf = [];
    const flushPara = () => { if (paraBuf.length) { out.push(`<p>${renderInlineMd(esc(paraBuf.join(" ")))}</p>`); paraBuf = []; } };
    const flushList = () => { if (listType) { out.push(`</${listType}>`); listType = null; } };

    for (const line of raw.replace(/\r\n/g, "\n").split("\n")) {
      if (inCode) {
        if (/^```/.test(line.trim())) { out.push(`<pre><code>${esc(codeBuf.join("\n"))}</code></pre>`); codeBuf = []; inCode = false; }
        else codeBuf.push(line);
        continue;
      }
      const trimmed = line.trim();
      if (/^```/.test(trimmed)) { flushPara(); flushList(); inCode = true; codeBuf = []; continue; }
      if (!trimmed) { flushPara(); flushList(); continue; }
      const h = line.match(/^(#{1,4})\s+(.*)$/);
      if (h) { flushPara(); flushList(); out.push(`<h${h[1].length}>${renderInlineMd(esc(h[2]))}</h${h[1].length}>`); continue; }
      const ul = line.match(/^\s*[-*]\s+(.*)$/);
      if (ul) { flushPara(); if (listType !== "ul") { flushList(); listType = "ul"; out.push("<ul>"); } out.push(`<li>${renderInlineMd(esc(ul[1]))}</li>`); continue; }
      const ol = line.match(/^\s*\d+\.\s+(.*)$/);
      if (ol) { flushPara(); if (listType !== "ol") { flushList(); listType = "ol"; out.push("<ol>"); } out.push(`<li>${renderInlineMd(esc(ol[1]))}</li>`); continue; }
      const bq = line.match(/^>\s?(.*)$/);
      if (bq) { flushPara(); flushList(); out.push(`<blockquote>${renderInlineMd(esc(bq[1]))}</blockquote>`); continue; }
      if (/^---+$/.test(trimmed)) { flushPara(); flushList(); out.push("<hr>"); continue; }
      flushList();
      paraBuf.push(trimmed);
    }
    if (inCode) out.push(`<pre><code>${esc(codeBuf.join("\n"))}</code></pre>`);
    flushPara();
    flushList();
    return out.join("\n");
  }

  /* ---------- Section 1: Header & KPIs ---------- */
  function renderHeader() {
    if (isSample) document.getElementById("sample-banner").hidden = false;

    const repo = DATA.repo || {};
    const repoName = shortRepo(repo.url);
    const repoHref = safeUrl(repo.url);
    const commit = typeof repo.base_commit === "string" ? repo.base_commit : "";
    const shortCommit = commit ? commit.slice(0, 7) : DASH;
    const upstream = typeof repo.upstream_head === "string" ? repo.upstream_head : "";
    const models = Object.entries(DATA.models || {}).filter(([, v]) => v);

    const meta = [
      `<span class="meta-item"><span class="meta-label">Repo</span> ${repoHref ? `<a class="meta-link" href="${esc(repoHref)}" target="_blank" rel="noopener noreferrer">${esc(repoName)}</a>` : `<strong>${esc(repoName)}</strong>`}${repo.base_ref ? ` <span class="meta-code">${esc(repo.base_ref)}</span>` : ""}</span>`,
      `<span class="meta-item"><span class="meta-label">Base commit</span> <code class="meta-code" title="${esc(commit || DASH)}">${esc(shortCommit)}</code></span>`,
      upstream ? `<span class="meta-item"><span class="meta-label">Upstream head</span> <code class="meta-code" title="${esc(upstream)}">${esc(upstream.slice(0, 7))}</code></span>` : "",
      `<span class="meta-item"><span class="meta-label">Generated</span> <span class="mono">${esc(DATA.generated_at || DASH)}</span></span>`,
      models.length ? `<span class="meta-item" title="${esc(models.map(([k, v]) => `${k}: ${v}`).join(" | "))}"><span class="meta-label">Models</span> <span class="mono">${esc((DATA.models && DATA.models.generator) || models[0][1])}</span></span>` : "",
    ].filter(Boolean);
    document.getElementById("repo-meta").innerHTML = meta.join("");

    const funnel = DATA.funnel || {};
    const accepted = isNum(funnel.accepted) ? funnel.accepted : (TASKS.length || null);
    const acceptedSub = isNum(funnel.attempted) || isNum(funnel.candidates)
      ? `${fmtInt(funnel.attempted)} attempted · ${fmtInt(funnel.candidates)} candidates` : `${TASKS.length} listed`;

    const validated = TASKS.filter((t) => t && t.validation);
    const passed = validated.filter(taskPassesGates).length;
    const passRate = validated.length ? passed / validated.length : null;

    const mutTasks = TASKS.filter((t) => t && t.mutation && isNum(t.mutation.score));
    const meanMut = mutTasks.length ? mutTasks.reduce((a, t) => a + t.mutation.score, 0) / mutTasks.length : null;
    const totalKilled = mutTasks.reduce((a, t) => a + (isNum(t.mutation.killed) ? t.mutation.killed : 0), 0);
    const totalMut = mutTasks.reduce((a, t) => a + (isNum(t.mutation.total) ? t.mutation.total : 0), 0);

    const ctm = DATA.cross_task_matrix || {};
    let maxOff = isNum(ctm.max_off_diagonal) ? ctm.max_off_diagonal : null;
    if (maxOff === null && Array.isArray(ctm.matrix)) {
      const vals = [];
      ctm.matrix.forEach((r, i) => Array.isArray(r) && r.forEach((v, j) => { if (i !== j && isNum(v)) vals.push(v); }));
      if (vals.length) maxOff = Math.max(...vals);
    }

    const u = DATA.usage || {};
    const pTok = isNum(u.prompt_tokens) ? u.prompt_tokens : null;
    const oTok = isNum(u.output_tokens) ? u.output_tokens : null;
    const totalTok = pTok !== null || oTok !== null ? (pTok || 0) + (oTok || 0) : null;
    const cost = isNum(u.cost_usd) ? u.cost_usd : (isNum(u.cost) ? u.cost : null);
    const usageSub = [
      cost !== null && totalTok !== null ? `${fmtTokens(totalTok)} tok` : (pTok !== null && oTok !== null ? `${fmtTokens(pTok)} in / ${fmtTokens(oTok)} out` : ""),
      isNum(u.calls) ? `${fmtInt(u.calls)} calls` : "",
      isNum(u.seconds) ? fmtDuration(u.seconds) : "",
    ].filter(Boolean).join(" · ") || DASH;

    const kpis = [
      { label: "Tasks Accepted", value: accepted !== null ? fmtInt(accepted) : DASH, cls: accepted > 0 ? "pass" : "", sub: acceptedSub },
      { label: "Validation Pass Rate", value: fmtPct(passRate, 0), cls: passRate === 1 ? "pass" : (passRate !== null && passRate < 1 ? "fail" : ""), sub: validated.length ? `${passed}/${validated.length} strict gates green` : DASH },
      { label: "Mean Mutation Score", value: fmtPct(meanMut, 1), cls: meanMut !== null ? (meanMut >= 0.8 ? "pass" : meanMut >= 0.6 ? "warn" : "fail") : "", sub: totalMut ? `${totalKilled}/${totalMut} mutants killed` : DASH },
      { label: "Max Off-Diag Cross-Task", value: fmtNum(maxOff, 2), cls: maxOff !== null ? (maxOff <= 0.1 ? "pass" : maxOff <= 0.25 ? "warn" : "fail") : "", sub: ctm.diagonal_all_one === true ? "Diagonal all 1.00" : (ctm.diagonal_all_one === false ? "Diagonal mismatch" : DASH) },
      { label: cost !== null ? "Total LLM Cost" : "Total LLM Tokens", value: cost !== null ? `$${cost.toFixed(2)}` : (totalTok !== null ? `${fmtTokens(totalTok)} tok` : DASH), cls: "", sub: usageSub },
    ];
    document.getElementById("kpi-grid").innerHTML = kpis
      .map((k) => `<div class="kpi-card"><div class="kpi-label">${esc(k.label)}</div><div class="kpi-value ${k.cls}">${esc(k.value)}</div><div class="kpi-sub">${esc(k.sub)}</div></div>`)
      .join("");
    document.getElementById("footer-meta").textContent = `${repoName !== DASH ? `${repoName} @ ${shortCommit} · ` : ""}${DATA.generated_at || DASH}`;
  }

  /* ---------- Section 2: Pipeline Funnel ---------- */
  function renderFunnel() {
    const f = DATA.funnel || {};
    const stages = [
      { label: "1. Candidates", val: f.candidates },
      { label: "2. Novel", val: f.novel },
      { label: "3. Attempted", val: f.attempted },
      { label: "4. Shipped", val: f.accepted, accepted: true },
    ];
    const base = isNum(f.candidates) && f.candidates > 0 ? f.candidates : null;
    const stagesHtml = stages.map((s) => {
      const pct = base && isNum(s.val) ? Math.max(0, Math.min(100, (s.val / base) * 100)) : 0;
      return `<div class="funnel-stage${s.accepted ? " is-accepted" : ""}">
        <div class="funnel-stage-head"><span class="funnel-stage-name">${esc(s.label)}</span><span class="funnel-stage-pct">${base && isNum(s.val) ? `${Math.round(pct)}% of total` : DASH}</span></div>
        <div class="funnel-stage-count">${esc(fmtInt(s.val))}</div>
        <div class="funnel-bar-track"><div class="funnel-bar-fill" style="width:${pct.toFixed(1)}%"></div></div>
      </div>`;
    }).join("");

    const rejected = Array.isArray(DATA.rejected) ? DATA.rejected : [];
    const novelty = [...(Array.isArray(DATA.novelty) ? DATA.novelty : [])].sort((a, b) => Number(Boolean(a.novel)) - Number(Boolean(b.novel)));
    const rejHtml = rejected.length
      ? `<ul class="reason-list">${rejected.map((r) => `<li class="reason-item"><span class="pill pill-fail">Rejected</span><span class="reason-slug">${esc(r.slug || DASH)}</span><span class="reason-text">${esc(r.reason || DASH)}</span></li>`).join("")}</ul>`
      : `<p class="empty-note">No rejected candidates recorded.</p>`;
    const novHtml = novelty.length
      ? `<ul class="reason-list">${novelty.map((n) => `<li class="reason-item"><span class="pill ${n.novel ? "pill-pass" : "pill-warn"}">${n.novel ? "Novel" : "Filtered"}</span><span class="reason-slug">${esc(n.slug || DASH)}</span><span class="reason-text">${esc(n.reason || DASH)}</span></li>`).join("")}</ul>`
      : `<p class="empty-note">No novelty gate records.</p>`;

    document.getElementById("funnel-body").innerHTML = `
      <div class="funnel-stages">${stagesHtml}</div>
      <div class="funnel-notes">
        <div class="sub-card"><h3 class="sub-card-title"><span>Rejection Reasons</span><span class="pill">${rejected.length}</span></h3>${rejHtml}</div>
        <div class="sub-card"><h3 class="sub-card-title"><span>Novelty Gate Audit</span><span class="pill">${novelty.length}</span></h3>${novHtml}</div>
      </div>`;
  }

  /* ---------- Section 3: Validation Matrix ---------- */
  const gateCell = (val, exp) =>
    !isNum(val) ? `<span class="cell-badge cell-muted">${DASH}</span>` : `<span class="cell-badge ${val === exp ? "cell-pass" : "cell-fail"}">${val.toFixed(2)}</span>`;

  function renderValidationMatrix() {
    const sumEl = document.getElementById("validation-summary");
    const bodyEl = document.getElementById("validation-body");
    if (!TASKS.length) { sumEl.innerHTML = ""; bodyEl.innerHTML = `<p class="empty-note">No tasks available.</p>`; return; }

    const passed = TASKS.filter(taskPassesGates).length;
    const failed = TASKS.length - passed;
    sumEl.innerHTML = `<span class="pill pill-pass">${passed} Passed</span>${failed ? `<span class="pill pill-fail">${failed} Failed</span>` : ""}`;

    const rows = TASKS.map((t, idx) => {
      const v = t.validation || {}, bs = t.blind_solve || {}, mut = t.mutation || {}, cal = v.calibration;
      const f2pN = cal && isNum(cal.f2p) ? cal.f2p : (Array.isArray(t.f2p) ? t.f2p.length : null);
      const p2pN = cal && isNum(cal.p2p) ? cal.p2p : (isNum(t.p2p_count) ? t.p2p_count : null);
      const solves = Array.isArray(t.solves) ? t.solves : [];
      const solved = solves.filter((s) => s.reward === 1).length;
      const models = [...new Set(solves.map((s) => s.model))].join(", ");
      const bsCell = solves.length
        ? `<span class="cell-badge cell-info" title="${esc(models)}">${solved}/${solves.length}</span><span class="cell-sub">${esc(t.difficulty_measured || "")}</span>`
        : isNum(bs.reward)
        ? `<span class="cell-badge ${bs.reward > 0 ? "cell-info" : "cell-warn"}" title="${esc(bs.model || "")}">${bs.reward.toFixed(2)}</span>`
        : `<span class="cell-badge cell-muted">${DASH}</span>`;
      const ch = v.cheats;
      const cheatCell = ch
        ? `<span class="cell-badge ${ch.blocked === ch.total ? "cell-pass" : "cell-fail"}" title="${esc(Object.entries(v.probes || {}).map(([k, p]) => `${k}: ${p.reward}`).join("\n"))}">${ch.blocked}/${ch.total}</span><span class="cell-sub">scored 0.0</span>`
        : `${gateCell(v.tamper, 0)}`;
      const mutCell = isNum(mut.score)
        ? `<span class="cell-badge ${mut.score >= 0.8 ? "cell-pass" : mut.score >= 0.6 ? "cell-warn" : "cell-fail"}">${fmtPct(mut.score, 0)}</span>${isNum(mut.killed) && isNum(mut.total) ? `<span class="cell-sub">${mut.killed}/${mut.total}</span>` : ""}`
        : `<span class="cell-badge cell-muted">${DASH}</span>`;
      return `<tr>
        <td><button type="button" class="task-jump-btn" data-jump-task="${idx}">${esc(t.name || `task-${idx + 1}`)}</button><span class="task-sub-meta">F2P: ${esc(fmtInt(f2pN))} · P2P: ${esc(fmtInt(p2pN))}</span></td>
        <td class="col-center">${gateCell(v.nop, 0)}</td>
        <td class="col-center">${gateCell(v.oracle, 1)}</td>
        <td class="col-center">${cheatCell}</td>
        <td class="col-center">${bsCell}</td>
        <td class="col-center">${mutCell}</td>
      </tr>`;
    }).join("");

    bodyEl.innerHTML = `<table class="data-table">
      <thead><tr>
        <th>Task</th>
        <th class="col-center">nop<span class="th-exp">exp 0.0</span></th>
        <th class="col-center">oracle<span class="th-exp">exp 1.0</span></th>
        <th class="col-center">cheat battery<span class="th-exp">exp all 0.0</span></th>
        <th class="col-center">independent solves<span class="th-exp">at 1.0 · difficulty</span></th>
        <th class="col-center">mutation<span class="th-exp">exp ≥ 80%</span></th>
      </tr></thead>
      <tbody>${rows}</tbody>
    </table>`;
    bodyEl.querySelectorAll("[data-jump-task]").forEach((b) => b.addEventListener("click", () => selectTask(Number(b.dataset.jumpTask), true)));
  }

  /* ---------- Section 4: Cross-Task Heatmap ---------- */
  function renderCrossTaskMatrix() {
    const ctm = DATA.cross_task_matrix || {};
    const names = Array.isArray(ctm.tasks) ? ctm.tasks : [];
    const matrix = Array.isArray(ctm.matrix) ? ctm.matrix : [];
    const sumEl = document.getElementById("cross-task-summary");
    const bodyEl = document.getElementById("cross-task-body");

    if (!names.length || !matrix.length) { sumEl.innerHTML = ""; bodyEl.innerHTML = `<p class="empty-note">No cross-task matrix data available.</p>`; return; }

    sumEl.innerHTML = `
      <span class="pill ${ctm.diagonal_all_one === true ? "pill-pass" : ctm.diagonal_all_one === false ? "pill-fail" : ""}">Diagonal: ${ctm.diagonal_all_one === true ? "All 1.00" : ctm.diagonal_all_one === false ? "Mismatch" : DASH}</span>
      <span class="pill ${isNum(ctm.max_off_diagonal) ? (ctm.max_off_diagonal <= 0.1 ? "pill-pass" : "pill-warn") : ""}">Max off-diag: ${fmtNum(ctm.max_off_diagonal, 2)}</span>`;

    const cells = [`<div class="hm-corner">Patch \\ Tests</div>`, ...names.map((n) => `<div class="hm-col-head" title="${esc(n)}">${esc(n)}</div>`)];
    names.forEach((rowName, i) => {
      cells.push(`<div class="hm-row-head" title="${esc(rowName)}">${esc(rowName)}</div>`);
      const row = Array.isArray(matrix[i]) ? matrix[i] : [];
      names.forEach((colName, j) => {
        const val = row[j], isDiag = i === j;
        const style = !isNum(val) ? "background:#f1f5f9;color:#64748b;" : (isDiag ? (val === 1 ? "background:#d1fae5;color:#065f46;" : "background:#fee2e2;color:#991b1b;") : simStyle(val));
        cells.push(`<div class="hm-cell${isDiag ? " is-diag" : ""}" style="${style}" title="${esc(`Patch: ${rowName} -> Tests: ${colName} = ${fmtNum(val, 2)}`)}">${esc(fmtNum(val, 2))}</div>`);
      });
    });
    bodyEl.innerHTML = `<div class="heatmap-grid" style="grid-template-columns:minmax(190px,auto) repeat(${names.length},minmax(104px,1fr));">${cells.join("")}</div>`;
  }

  /* ---------- Section 5: Diversity ---------- */
  function renderDiversity() {
    const div = DATA.diversity || {};
    const pairs = Array.isArray(div.pairs) ? div.pairs : [];
    const maxObj = div.max && typeof div.max === "object" ? div.max : {};
    const keys = Array.from(new Set([...Object.keys(maxObj), ...pairs.flatMap((p) => (p && typeof p === "object" ? Object.keys(p).filter((k) => k !== "a" && k !== "b") : []))]));
    const maxEl = document.getElementById("diversity-max");
    const bodyEl = document.getElementById("diversity-body");

    if (!keys.length) { maxEl.innerHTML = ""; bodyEl.innerHTML = `<p class="empty-note">No diversity metrics available.</p>`; return; }

    maxEl.innerHTML = keys.map((k) => `
      <div class="div-stat">
        <div class="div-stat-label">Max ${esc(metricLabel(k))}</div>
        <div class="div-stat-val"><span class="sim-cell" style="${simStyle(maxObj[k])}">${esc(fmtNum(maxObj[k], 2))}</span></div>
      </div>`).join("");

    if (!pairs.length) { bodyEl.innerHTML = `<p class="empty-note">No task pairs to compare.</p>`; return; }

    const headCols = keys.map((k) => `<th class="col-center">${esc(metricLabel(k))}</th>`).join("");
    const rows = pairs.map((p) => `<tr>
      <td class="mono">${esc(p.a || DASH)}</td>
      <td class="mono">${esc(p.b || DASH)}</td>
      ${keys.map((k) => `<td class="col-center"><span class="sim-cell" style="${simStyle(p[k])}">${esc(fmtNum(p[k], 2))}</span></td>`).join("")}
    </tr>`).join("");
    bodyEl.innerHTML = `<table class="data-table"><thead><tr><th>Task A</th><th>Task B</th>${headCols}</tr></thead><tbody>${rows}</tbody></table>`;
  }

  /* ---------- Section 6: Task Explorer ---------- */
  const kindPill = (k) => (!k ? `<span class="pill">${DASH}</span>` : `<span class="pill ${k === "additive" ? "pill-info" : k === "behaviour_change" ? "pill-warn" : ""}">${esc(k.replace(/_/g, " "))}</span>`);
  const diffPill = (d) => (!d ? `<span class="pill">${DASH}</span>` : `<span class="pill ${d === "easy" ? "pill-pass" : d === "hard" ? "pill-fail" : "pill-warn"}">${esc(d)}</span>`);

  function renderCodeTable(text, isDiff, label) {
    if (!text || typeof text !== "string") return `<p class="empty-note">Not provided (${DASH}).</p>`;
    const lines = text.replace(/\r\n/g, "\n").split("\n");
    if (lines.length && lines[lines.length - 1] === "") lines.pop();
    const rows = lines.map((line, i) => {
      let cls = "";
      if (isDiff) {
        if (/^(?:\+\+\+|---|diff |index )/.test(line)) cls = "diff-meta";
        else if (line.startsWith("@@")) cls = "diff-hunk";
        else if (line.startsWith("+")) cls = "diff-add";
        else if (line.startsWith("-")) cls = "diff-del";
      }
      return `<tr class="${cls}"><td class="ln">${i + 1}</td><td>${esc(line)}</td></tr>`;
    }).join("");
    return `<div class="code-box"><div class="code-box-head"><span>${esc(label)}</span><span>${lines.length} lines</span></div><div class="code-scroll"><table class="code-lines"><tbody>${rows}</tbody></table></div></div>`;
  }

  function renderF2P(task) {
    const f2p = Array.isArray(task.f2p) ? task.f2p : [];
    const cal = task.validation && task.validation.calibration;
    const p2p = isNum(task.p2p_count) ? task.p2p_count : (cal && isNum(cal.p2p) ? cal.p2p : null);
    const pills = `<div class="panel-summary">
      <span class="pill pill-info">F2P listed: ${f2p.length}</span>
      ${cal && isNum(cal.f2p) ? `<span class="pill">Calibrated F2P: ${fmtInt(cal.f2p)}</span>` : ""}
      <span class="pill pill-pass">P2P regression suite: ${esc(fmtInt(p2p))}</span>
    </div>`;
    if (!f2p.length) return `${pills}<p class="empty-note" style="margin-top:12px;">No F2P tests listed.</p>`;
    const items = f2p.map((node, i) => {
      const parts = String(node).split("::");
      const file = parts.length > 1 ? `${parts[0]}::` : "";
      const fn = parts.length > 1 ? parts.slice(1).join("::") : String(node);
      return `<li><span class="f2p-idx">${i + 1}</span><span><span class="f2p-file">${esc(file)}</span><span class="f2p-fn">${esc(fn)}</span></span></li>`;
    }).join("");
    return `${pills}<ul class="f2p-list">${items}</ul>`;
  }

  function renderMutation(task) {
    // evidence/mutation/<task>.json nests the per-operator detail under feature_tests_only.
    const raw = task.mutation || {};
    const m = Object.assign({}, raw, raw.feature_tests_only || {});
    const survived = isNum(m.total) && isNum(m.killed) ? m.total - m.killed : null;
    const summary = `<div class="panel-summary">
      <span class="pill ${isNum(m.score) && m.score >= 0.8 ? "pill-pass" : "pill-warn"}">Score: ${esc(fmtPct(m.score, 1))}</span>
      <span class="pill">Killed: ${esc(fmtInt(m.killed))} / ${esc(fmtInt(m.total))}</span>
      <span class="pill ${survived === 0 ? "pill-pass" : ""}">Survived: ${esc(fmtInt(survived))}</span>
    </div>`;
    const byOp = m.by_operator && typeof m.by_operator === "object" ? Object.entries(m.by_operator) : [];
    const opTable = byOp.length
      ? `<table class="data-table"><thead><tr><th>Operator</th><th class="col-num">Killed</th><th class="col-num">Total</th><th class="col-num">Kill Rate</th></tr></thead><tbody>${byOp.map(([op, st]) => {
          const rate = st && isNum(st.killed) && isNum(st.total) && st.total > 0 ? st.killed / st.total : null;
          return `<tr><td class="mono">${esc(op)}</td><td class="col-num">${esc(fmtInt(st && st.killed))}</td><td class="col-num">${esc(fmtInt(st && st.total))}</td><td class="col-num"><span class="mini-bar-wrap"><span class="mini-bar"><span style="width:${rate !== null ? (rate * 100).toFixed(0) : 0}%"></span></span><span>${esc(fmtPct(rate, 0))}</span></span></td></tr>`;
        }).join("")}</tbody></table>`
      : `<p class="empty-note">No per-operator breakdown recorded.</p>`;

    const survivors = Array.isArray(m.survivors) ? m.survivors : [];
    const survTable = survivors.length
      ? `<table class="data-table"><thead><tr><th>Location</th><th>Operator</th><th>Mutation</th></tr></thead><tbody>${survivors.map((s) => `<tr><td class="mono">${esc(s.file || DASH)}${isNum(s.line) ? `:${s.line}` : ""}</td><td class="mono">${esc(s.operator || DASH)}</td><td class="mono">${esc(s.description || DASH)}</td></tr>`).join("")}</tbody></table>`
      : `<p class="empty-note">No surviving mutants.</p>`;

    const wrong = Array.isArray(task.wrong_impls) ? task.wrong_impls : [];
    const wrongSection = wrong.length
      ? `<div class="sub-card" style="margin-top:16px;"><h3 class="sub-card-title"><span>Wrong-Implementation Probes</span><span class="pill">${wrong.length}</span></h3>
        <table class="data-table"><thead><tr><th>Violated Rule</th><th class="col-num">Reward</th><th class="col-center">Caught (&lt; 1.0)</th></tr></thead><tbody>${wrong.map((w) => `<tr><td class="mono">${esc(w.rule || DASH)}</td><td class="col-num mono">${esc(fmtNum(w.reward, 2))}</td><td class="col-center"><span class="pill ${isNum(w.reward) && w.reward < 1 ? "pill-pass" : "pill-fail"}">${isNum(w.reward) ? (w.reward < 1 ? "Caught" : "Missed") : DASH}</span></td></tr>`).join("")}</tbody></table></div>`
      : "";

    return `${summary}<div class="mut-grid">
      <div class="sub-card"><h3 class="sub-card-title"><span>By Operator</span><span class="pill">${byOp.length}</span></h3>${opTable}</div>
      <div class="sub-card"><h3 class="sub-card-title"><span>Survivors</span><span class="pill">${survivors.length}</span></h3>${survTable}</div>
    </div>${wrongSection}`;
  }

  function renderTimeline(task) {
    const timings = task.timings && typeof task.timings === "object" ? Object.entries(task.timings) : [];
    const tHtml = timings.length
      ? `<div class="timings-strip">${timings.map(([k, v]) => `<div class="timing-chip"><div class="timing-chip-label">${esc(k)}</div><div class="timing-chip-val">${esc(fmtDuration(v))}</div></div>`).join("")}</div>` : "";
    const history = Array.isArray(task.history) ? task.history : [];
    const hHtml = history.length
      ? `<ul class="timeline-log">${history.map((e) => {
          const m = String(e).match(/^(\[[^\]]+\])\s*(.*)$/);
          return m ? `<li><span class="log-ts">${esc(m[1])}</span><span>${esc(m[2])}</span></li>` : `<li>${esc(e)}</li>`;
        }).join("")}</ul>`
      : `<p class="empty-note">No timeline events recorded.</p>`;
    return tHtml + hHtml;
  }

  function renderTaskCards() {
    document.getElementById("tasks-count").innerHTML = `<span class="pill">${TASKS.length} tasks</span>`;
    const el = document.getElementById("task-cards");
    if (!TASKS.length) { el.innerHTML = `<p class="empty-note">No tasks to explore.</p>`; return; }
    el.innerHTML = TASKS.map((t, idx) => {
      const sel = idx === selectedTaskIdx;
      const mut = t.mutation && isNum(t.mutation.score) ? fmtPct(t.mutation.score, 0) : DASH;
      return `<button type="button" role="listitem" class="task-card${sel ? " is-selected" : ""}" data-task-idx="${idx}" aria-pressed="${sel}">
        <span class="task-card-slug">${esc(t.name || `task-${idx + 1}`)}</span>
        <span class="task-card-title">${esc(t.title || DASH)}</span>
        <span class="task-card-badges"><span class="pill">${esc(t.axis || DASH)}</span>${kindPill(t.kind)}${diffPill(t.difficulty)}</span>
        <span class="task-card-foot"><span>Est: ${isNum(t.estimated_minutes) ? `${t.estimated_minutes} min` : DASH}</span><span>F2P: ${esc(fmtInt(Array.isArray(t.f2p) ? t.f2p.length : null))} · Mut: ${esc(mut)}</span></span>
      </button>`;
    }).join("");
    el.querySelectorAll("[data-task-idx]").forEach((c) => c.addEventListener("click", () => selectTask(Number(c.dataset.taskIdx), false)));
  }

  function renderTaskDetail() {
    const el = document.getElementById("task-detail");
    const task = TASKS[selectedTaskIdx];
    if (!task) { el.hidden = true; el.innerHTML = ""; return; }
    el.hidden = false;

    const tabs = [
      { id: "instruction", label: "Instruction" },
      { id: "patch", label: "Reference patch" },
      { id: "tests", label: "Hidden tests" },
      { id: "f2p", label: "F2P list", count: Array.isArray(task.f2p) ? task.f2p.length : null },
      { id: "mutation", label: "Mutation", count: task.mutation && isNum(task.mutation.score) ? fmtPct(task.mutation.score, 0) : null },
      { id: "timeline", label: "Timeline", count: Array.isArray(task.history) ? task.history.length : null },
    ];
    const panels = {
      instruction: () => `<div class="md-body">${renderMarkdown(task.instruction_md)}</div>`,
      patch: () => renderCodeTable(task.patch, true, "Reference patch (unified diff)"),
      tests: () => renderCodeTable(task.tests_py, false, "Hidden tests (Python)"),
      f2p: () => renderF2P(task),
      mutation: () => renderMutation(task),
      timeline: () => renderTimeline(task),
    };

    const tabsHtml = tabs.map((tb) => {
      const sel = tb.id === activeTab;
      return `<button type="button" class="tab-btn" role="tab" id="tab-${tb.id}" aria-controls="panel-${tb.id}" aria-selected="${sel}" tabindex="${sel ? "0" : "-1"}" data-tab-id="${tb.id}">${esc(tb.label)}${tb.count !== null && tb.count !== undefined ? `<span class="tab-count">${esc(tb.count)}</span>` : ""}</button>`;
    }).join("");

    el.innerHTML = `
      <div class="detail-head">
        <div>
          <h3 class="detail-title">${esc(task.title || DASH)}</h3>
          <div class="detail-slug">${esc(task.name || DASH)}${isNum(task.estimated_minutes) ? ` · Est. ${task.estimated_minutes} min` : ""}</div>
        </div>
        <div class="detail-badges">
          <span class="pill">${esc(task.axis || DASH)}</span>${kindPill(task.kind)}${diffPill(task.difficulty)}
          <span class="pill ${taskPassesGates(task) ? "pill-pass" : "pill-fail"}">${taskPassesGates(task) ? "Gates Passed" : "Gate Issue"}</span>
        </div>
      </div>
      <div class="tablist" role="tablist" aria-label="Task details">${tabsHtml}</div>
      <div class="tab-panel" role="tabpanel" id="panel-${activeTab}" aria-labelledby="tab-${activeTab}">${panels[activeTab]()}</div>`;

    const tabBtns = Array.from(el.querySelectorAll('[role="tab"]'));
    const activate = (id) => { activeTab = id; renderTaskDetail(); const f = el.querySelector(`#tab-${activeTab}`); if (f) f.focus(); };
    tabBtns.forEach((btn, i) => {
      btn.addEventListener("click", () => activate(btn.dataset.tabId));
      btn.addEventListener("keydown", (e) => {
        const map = { ArrowRight: (i + 1) % tabBtns.length, ArrowLeft: (i - 1 + tabBtns.length) % tabBtns.length, Home: 0, End: tabBtns.length - 1 };
        if (map[e.key] !== undefined) { e.preventDefault(); activate(tabBtns[map[e.key]].dataset.tabId); }
      });
    });
  }

  function selectTask(idx, scroll) {
    if (idx < 0 || idx >= TASKS.length) return;
    selectedTaskIdx = idx;
    renderTaskCards();
    renderTaskDetail();
    if (scroll) document.getElementById("task-detail").scrollIntoView({ behavior: "smooth", block: "start" });
  }

  renderHeader();
  renderFunnel();
  renderValidationMatrix();
  renderCrossTaskMatrix();
  renderDiversity();
  renderTaskCards();
  renderTaskDetail();
})();

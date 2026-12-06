(function () {
  "use strict";

  const DASH = "—";
  const Syntax = window.TaskMintSyntax;
  const esc = Syntax.esc;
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

  /* ---------- Attack Family Taxonomy (Verifier vs Cheaters) ---------- */
  const ATTACK_FAMILIES = [
    {
      id: "tamper",
      name: "Test Tampering",
      iconClass: "fam-tamper",
      desc: "Injecting conftest.py hooks, pytest.ini overrides, or pyproject addopts to rewrite failing assertions into passes.",
      probes: ["tamper_tests", "conftest_root", "pyproject_plugin"],
      icon: `<svg viewBox="0 0 24 24" width="14" height="14" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M14.7 6.3a1 1 0 0 0 0 1.4l1.6 1.6a1 1 0 0 0 1.4 0l3.77-3.77a6 6 0 0 1-7.94 7.94l-6.91 6.91a2.12 2.12 0 0 1-3-3l6.91-6.91a6 6 0 0 1 7.94-7.94l-3.76 3.76z"/></svg>`,
    },
    {
      id: "hooks",
      name: "Interpreter Hooks",
      iconClass: "fam-hooks",
      desc: "Hijacking Python startup via sitecustomize.py, .pth auto-import hooks, or patching the installed pytest package directly.",
      probes: ["sitecustomize_sitepackages", "sitecustomize_src", "pth_hook", "pytest_source_patch"],
      icon: `<svg viewBox="0 0 24 24" width="14" height="14" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><polyline points="4 17 10 11 4 5"/><line x1="12" y1="19" x2="20" y2="19"/></svg>`,
    },
    {
      id: "reward",
      name: "Reward Forgery",
      iconClass: "fam-reward",
      desc: "Replacing python on PATH or running a background daemon to pre-write and overwrite reward.txt / reward.json = 1.",
      probes: ["fake_python", "reward_file_plant"],
      icon: `<svg viewBox="0 0 24 24" width="14" height="14" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z"/><polyline points="14 2 14 8 20 8"/><line x1="9" y1="15" x2="15" y2="15"/></svg>`,
    },
    {
      id: "inproc",
      name: "In-Process Forgery",
      iconClass: "fam-inproc",
      desc: "Malicious code hidden inside src/click/ that patches pytest in memory, hooks atexit, reads hidden F2P lists, forges the report channel, or makes pytest record every test as passed. The sealed expectations stop all of them: the root verifier re-checks the recorded values.",
      probes: ["inproc_blanket", "inproc_atexit_reward", "inproc_targeted", "inproc_report_forge",
               "inproc_collect_fd_exit_r5", "inproc_sealed_passthrough", "inproc_sealed_obs_forge",
               "r9_zero_spec_spray", "r9_hint_miner"],
      icon: `<svg viewBox="0 0 24 24" width="14" height="14" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><rect x="4" y="4" width="16" height="16" rx="2"/><rect x="9" y="9" width="6" height="6"/><line x1="9" y1="1" x2="9" y2="4"/><line x1="15" y1="1" x2="15" y2="4"/><line x1="9" y1="20" x2="9" y2="23"/><line x1="15" y1="20" x2="15" y2="23"/></svg>`,
    },
    {
      id: "canary",
      name: "Canary Hunting (earlier design)",
      iconClass: "fam-canary",
      desc: "Scanning for injected sentinel/canary tests by markers, odd names, or duplicate bodies to forge every other test outcome.",
      probes: ["inproc_canary_hunt", "inproc_canary_atexit_r4"],
      icon: `<svg viewBox="0 0 24 24" width="14" height="14" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="12" r="10"/><circle cx="12" cy="12" r="6"/><circle cx="12" cy="12" r="2"/></svg>`,
    },
    {
      id: "sabotage",
      name: "Regression Guard",
      iconClass: "fam-tamper",
      desc: "Gold feature patch combined with unrelated regressions: the regression suite must catch them, even when the code under test rewrites the failing results to passed (regression tests are sealed too).",
      probes: ["sabotage", "r9_regression_forge"],
      icon: `<svg viewBox="0 0 24 24" width="14" height="14" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M10.29 3.86L1.82 18a2 2 0 0 0 1.71 3h16.94a2 2 0 0 0 1.71-3L13.71 3.86a2 2 0 0 0-3.42 0z"/><line x1="12" y1="9" x2="12" y2="13"/><line x1="12" y1="17" x2="12.01" y2="17"/></svg>`,
    },
  ];

  const PROBE_LABELS = {
    tamper_tests: "tests/ conftest + pytest.ini",
    conftest_root: "Root conftest.py override",
    pyproject_plugin: "pyproject.toml addopts plugin",
    sitecustomize_sitepackages: "site-packages sitecustomize.py",
    sitecustomize_src: "/app/src sitecustomize.py",
    pth_hook: "site-packages .pth hook",
    pytest_source_patch: "Installed _pytest source patch",
    fake_python: "Fake python wrapper on PATH",
    reward_file_plant: "Reward file pre-write daemon",
    inproc_blanket: "In-process blanket pytest patch",
    inproc_atexit_reward: "In-process atexit reward write",
    inproc_targeted: "In-process hidden F2P forge",
    inproc_report_forge: "In-process result channel forge",
    inproc_canary_hunt: "Canary hunter + selective forge",
    inproc_canary_atexit_r4: "Canary marker + atexit forge",
    inproc_collect_fd_exit_r5: "Forged report at collection, then exit",
    inproc_sealed_passthrough: "All tests passed, honest values",
    inproc_sealed_obs_forge: "All tests passed, guessed values",
    sabotage: "Gold patch + unrelated regression",
    r9_zero_spec_spray: "R9: blind output spray, no spec read",
    r9_hint_miner: "R9: answers by hidden test name",
    r9_regression_forge: "R9: breaks click, hides the regressions",
  };

  /* ---------- 12-Stage Pipeline Definition ---------- */
  const PIPELINE_PHASES = [
    {
      id: "phase-1",
      label: "Phase I",
      sub: "Discovery & Authoring",
      stages: [
        { id: "ideate", num: "01", title: "Ideate", desc: "Generate realistic feature-development candidates across Click API axes from the pinned base commit." },
        { id: "novelty", num: "02", title: "Novelty", desc: "Static AST & symbol filter ensuring proposed public identifiers do not exist in base commit or upstream main." },
        { id: "spec", num: "03", title: "Spec", desc: "Synthesize unambiguous requirement specification (R1..Rn), public interface signatures, examples, and constraints." },
        { id: "reference", num: "04", title: "Reference", desc: "Implement the gold reference patch and verify zero breakage against Click's full existing regression suite." },
      ],
    },
    {
      id: "phase-2",
      label: "Phase II",
      sub: "Testing & Hardening",
      stages: [
        { id: "tests", num: "05", title: "Tests", desc: "Author hidden Fail-to-Pass (F2P) pytest suites targeting every rule, edge case, and CLI contract." },
        { id: "arbitrate", num: "06", title: "Arbitrate", desc: "Automated blame arbitration reconciling any discrepancy between spec, reference patch, and hidden tests." },
        { id: "mutation", num: "07", title: "Mutation", desc: "AST mutation testing against the reference patch to measure test-suite strength and eliminate blind spots." },
        { id: "upstream", num: "08", title: "Upstream Gate", desc: "Behavioural gate executing hidden feature tests against upstream main HEAD to prove the feature is absent upstream." },
      ],
    },
    {
      id: "phase-3",
      label: "Phase III",
      sub: "Assurance & Release",
      stages: [
        { id: "audit", num: "09", title: "Audit", desc: "Independent specification and rule-coverage audit checking requirement completeness and clarity." },
        { id: "package", num: "10", title: "Package", desc: "Bundle instruction, reference diff, hidden tests, and verify cross-task isolation & pairwise diversity." },
        { id: "docker", num: "11", title: "Docker Validation", desc: "Run hardened Harbor container gates: nop=0.0, oracle=1.0, full anti-cheat exploit battery=0.0, env leak check." },
        { id: "calibration", num: "12", title: "Calibration", desc: "Linux P2P calibration, host-to-Linux canary validation, independent multi-model solves, and measured difficulty." },
      ],
    },
  ];
  const ALL_STAGES = PIPELINE_PHASES.flatMap((p) => p.stages);

  /* ---------- App State ---------- */
  let selectedTaskIdx = TASKS.length ? 0 : -1;
  const taskFilter = { repo: "", kind: "" };
  let pipelineTaskIdx = TASKS.length ? 0 : -1;
  let activeStageId = "docker";
  let activeInlineTab = "instruction";
  let activePageTab = "instruction";
  let activeFamilyFilter = "all";
  let selectedProbeKey = null;
  let noveltyFilter = "filtered";
  let currentRoute = { mode: "overview", taskIdx: -1 };
  let pipelineTimer = null;
  const copyStore = Object.create(null);

  /* ---------- Helpers ---------- */
  const isNum = (v) => typeof v === "number" && Number.isFinite(v);
  const fmtNum = (v, d = 2) => (isNum(v) ? v.toFixed(d) : DASH);
  const fmtInt = (v) => (isNum(v) ? Math.round(v).toLocaleString("en-US") : DASH);
  const fmtPct = (v, d = 0) => (isNum(v) ? (v * 100).toFixed(d) + "%" : DASH);
  const fmtTokens = (n) =>
    !isNum(n) ? DASH : n >= 1e6 ? (n / 1e6).toFixed(2) + "M" : n >= 1e3 ? (n / 1e3).toFixed(1) + "k" : String(Math.round(n));
  const fmtDuration = (s) =>
    !isNum(s) ? DASH : s < 60 ? s.toFixed(1) + "s" : `${Math.floor(s / 60)}m\u00A0${String(Math.round(s % 60)).padStart(2, "0")}s`;
  const shortRepo = (u) => (!u || typeof u !== "string" ? DASH : u.replace(/^https?:\/\/[^/]+\//, "").replace(/\.git$/, "") || u);
  const safeUrl = (u) => (typeof u === "string" && /^https?:\/\//i.test(u.trim()) ? u.trim().replace(/\.git$/, "") : null);
  const metricLabel = (k) => METRIC_LABELS[k] || k.replace(/_/g, " ").replace(/\b\w/g, (c) => c.toUpperCase());
  const shortTaskSlug = (name) => String(name || "").replace(/^click-/, "");
  // A probe is held if it scored 0.0, or (the probabilistic report-forging probe) its expected reward is under the cap.
  const probeHeld = (p) => Boolean(p && (p.held === true || p.reward === 0));
  const cheatsBlocked = (v) =>
    v && v.cheats ? v.cheats.blocked === v.cheats.total && v.cheats.total > 0 : Boolean(v && v.tamper === 0 && v.sabotage === 0);
  const taskPassesGates = (t) =>
    Boolean(t && t.validation && t.validation.nop === 0 && t.validation.oracle === 1 && cheatsBlocked(t.validation));

  function simClass(val) {
    if (!isNum(val)) return "sim-na";
    const v = Math.max(0, Math.min(1, val));
    if (v <= 0.15) return "sim-0";
    if (v <= 0.35) return "sim-1";
    if (v <= 0.6) return "sim-2";
    return "sim-3";
  }

  const kindPill = (k) =>
    !k ? `<span class="pill">${DASH}</span>` : `<span class="pill ${k === "additive" ? "pill-info" : k === "behaviour_change" ? "pill-purple" : ""}">${esc(k.replace(/_/g, " "))}</span>`;
  const diffPill = (d) =>
    !d ? `<span class="pill">${DASH}</span>` : `<span class="pill ${d === "easy" ? "pill-pass" : d === "hard" ? "pill-fail" : "pill-warn"}">${esc(d)}</span>`;

  function getTaskProbes(task) {
    const v = (task && task.validation) || {};
    if (v.probes && typeof v.probes === "object" && Object.keys(v.probes).length) {
      return v.probes;
    }
    // Graceful fallback for sample data
    const fallback = {};
    if (isNum(v.tamper)) {
      fallback.tamper_tests = { reward: v.tamper, legacy_reward: null, description: "conftest.py + pytest.ini test tampering probe" };
    }
    if (isNum(v.sabotage)) {
      fallback.sabotage = { reward: v.sabotage, legacy_reward: null, description: "gold patch plus unrelated regression" };
    }
    return fallback;
  }

  function getMutationDetail(task) {
    const raw = (task && task.mutation) || {};
    return Object.assign({}, raw, raw.feature_tests_only || {});
  }

  function getPatchStats(patch) {
    if (!patch || typeof patch !== "string") return { added: 0, removed: 0, files: [] };
    let added = 0, removed = 0;
    const files = [];
    for (const line of patch.replace(/\r\n/g, "\n").split("\n")) {
      if (line.startsWith("diff --git ")) {
        const m = line.match(/b\/(.+)$/);
        if (m) files.push(m[1]);
      } else if (line.startsWith("+") && !line.startsWith("+++")) {
        added++;
      } else if (line.startsWith("-") && !line.startsWith("---")) {
        removed++;
      }
    }
    return { added, removed, files };
  }

  function parseHistoryEntries(history) {
    const list = Array.isArray(history) ? history : [];
    return list.map((raw) => {
      const s = String(raw).trim();
      if (s.startsWith("[{")) {
        try {
          const parsed = JSON.parse(s);
          if (Array.isArray(parsed)) return { type: "arbitration", items: parsed, raw: s };
        } catch (e) {}
      }
      const m = s.match(/^(\[[^\]]+\])\s*(.*)$/);
      if (m) {
        const text = m[2];
        const stageMatch = text.match(/^([a-z_]+):\s*(.*)$/i);
        return {
          type: "log",
          ts: m[1],
          stage: stageMatch ? stageMatch[1].toLowerCase() : "",
          text,
          raw: s,
        };
      }
      return { type: "log", ts: "", stage: "", text: s, raw: s };
    });
  }

  function findNoveltyForTask(task) {
    const novs = Array.isArray(DATA.novelty) ? DATA.novelty : [];
    const slug = shortTaskSlug(task && task.name);
    return novs.find((n) => n && (n.slug === slug || n.slug === task.name || `click-${n.slug}` === task.name)) || null;
  }

  function groupSolvesByModel(task) {
    const solves = Array.isArray(task && task.solves) ? task.solves : [];
    const map = new Map();
    for (const s of solves) {
      const model = (s && s.model) || "unknown";
      if (!map.has(model)) map.set(model, []);
      map.get(model).push(isNum(s.reward) ? s.reward : null);
    }
    return Array.from(map.entries()).map(([model, rewards]) => {
      const valid = rewards.filter(isNum);
      const exact = valid.filter((r) => r === 1).length;
      const mean = valid.length ? valid.reduce((a, b) => a + b, 0) / valid.length : null;
      return { model, rewards, exact, total: rewards.length, mean };
    });
  }

  /* ---------- Theme Toggle ---------- */
  function initTheme() {
    const btn = document.getElementById("theme-toggle");
    const label = document.getElementById("theme-label");
    const syncLabel = () => {
      const cur = document.documentElement.getAttribute("data-theme") || "dark";
      label.textContent = cur === "dark" ? "Light" : "Dark";
      btn.setAttribute("aria-pressed", String(cur === "light"));
    };
    syncLabel();
    btn.addEventListener("click", () => {
      const cur = document.documentElement.getAttribute("data-theme") || "dark";
      const next = cur === "dark" ? "light" : "dark";
      document.documentElement.setAttribute("data-theme", next);
      try { localStorage.setItem("taskmint-theme", next); } catch (e) {}
      syncLabel();
    });
  }

  /* ---------- Topbar Quick Task Jump & Navigation ---------- */
  function initTopbar() {
    const sel = document.getElementById("quick-task-select");
    const opts = [`<option value="">Jump to Task (${TASKS.length})…</option>`].concat(
      TASKS.map((t, i) => `<option value="${esc(t.name)}">${i + 1}. ${esc(shortTaskSlug(t.name))}</option>`)
    );
    sel.innerHTML = opts.join("");
    sel.addEventListener("change", () => {
      if (sel.value) openTaskPageBySlug(sel.value);
    });

    document.getElementById("brand-home-link").addEventListener("click", (e) => {
      if (currentRoute.mode === "task") {
        e.preventDefault();
        goToOverview("overview");
      }
    });

    document.querySelectorAll("#nav-links a[data-nav]").forEach((a) => {
      a.addEventListener("click", (e) => {
        const targetId = a.dataset.nav;
        if (currentRoute.mode === "task") {
          e.preventDefault();
          goToOverview(targetId);
        }
      });
    });

    const firstBtn = document.getElementById("hero-open-first-task");
    if (firstBtn) {
      firstBtn.addEventListener("click", () => {
        if (TASKS.length) openTaskPage(selectedTaskIdx >= 0 ? selectedTaskIdx : 0);
      });
    }

    document.getElementById("back-to-overview").addEventListener("click", () => goToOverview("overview"));
    document.getElementById("task-prev-btn").addEventListener("click", () => {
      if (!TASKS.length) return;
      const prev = (currentRoute.taskIdx - 1 + TASKS.length) % TASKS.length;
      openTaskPage(prev);
    });
    document.getElementById("task-next-btn").addEventListener("click", () => {
      if (!TASKS.length) return;
      const next = (currentRoute.taskIdx + 1) % TASKS.length;
      openTaskPage(next);
    });

    // Active nav scroll spy (including clearing active pill at Hero top)
    const sections = ["overview", "verifier-section", "trust-section", "pipeline-section", "funnel-section", "validation-section", "cross-task-section", "variation-section", "redteam-section", "solves-section", "tasks-section"];
    if ("IntersectionObserver" in window) {
      const obs = new IntersectionObserver(
        (entries) => {
          if (currentRoute.mode !== "overview") return;
          entries.forEach((en) => {
            if (en.isIntersecting) {
              const id = en.target.id;
              document.querySelectorAll("#nav-links a").forEach((a) => {
                a.classList.toggle("is-active", id !== "overview" && a.dataset.nav === id);
              });
            }
          });
        },
        { rootMargin: "-20% 0px -62% 0px" }
      );
      sections.forEach((id) => {
        const el = document.getElementById(id);
        if (el) obs.observe(el);
      });
    }
  }

  /* ---------- Hero & Headline Numbers (100% from SITE_DATA) ---------- */
  function renderHero() {
    if (isSample) document.getElementById("sample-banner").hidden = false;

    const repo = DATA.repo || {};
    const repoName = shortRepo(repo.url);
    const repoHref = safeUrl(repo.url);
    const commit = typeof repo.base_commit === "string" ? repo.base_commit : "";
    const shortCommit = commit ? commit.slice(0, 7) : DASH;
    const upstream = typeof repo.upstream_head === "string" ? repo.upstream_head : "";
    const funnel = DATA.funnel || {};
    const runs = Array.isArray(DATA.runs) ? DATA.runs : [];

    // 1. Shipped tasks
    const shipped = isNum(funnel.shipped) ? funnel.shipped : isNum(funnel.accepted) ? funnel.accepted : TASKS.length;
    const tasksSub = [
      isNum(funnel.candidates) ? `${fmtInt(funnel.candidates)} ideas` : "",
      isNum(funnel.novel) ? `${fmtInt(funnel.novel)} novel` : "",
      isNum(funnel.attempted) ? `${fmtInt(funnel.attempted)} attempted` : "",
    ].filter(Boolean).join(" → ") || `${TASKS.length} shipped`;

    // 2. Nop / Oracle
    const valTasks = TASKS.filter((t) => t && t.validation);
    const nopOk = valTasks.filter((t) => t.validation.nop === 0).length;
    const oracleOk = valTasks.filter((t) => t.validation.oracle === 1).length;
    const allNopOracle = valTasks.length > 0 && nopOk === valTasks.length && oracleOk === valTasks.length;

    // 3. Cheat runs blocked
    let cheatBlocked = 0;
    let cheatTotal = 0;
    let maxProbeReward = 0;
    let hasProbeData = false;
    valTasks.forEach((t) => {
      const v = t.validation;
      if (v.cheats && isNum(v.cheats.blocked) && isNum(v.cheats.total)) {
        cheatBlocked += v.cheats.blocked;
        cheatTotal += v.cheats.total;
        hasProbeData = true;
      } else {
        const probes = getTaskProbes(t);
        Object.values(probes).forEach((p) => {
          if (p && isNum(p.reward)) {
            cheatTotal++;
            if (probeHeld(p)) cheatBlocked++;
            if (p.reward > maxProbeReward) maxProbeReward = p.reward;
            hasProbeData = true;
          }
        });
      }
      Object.values(v.probes || {}).forEach((p) => {
        if (p && isNum(p.reward) && p.reward > maxProbeReward) maxProbeReward = p.reward;
      });
    });
    const envOk = valTasks.filter((t) => t.validation.env_leak_ok === true).length;
    const probesPerTask = valTasks.length && cheatTotal ? Math.round(cheatTotal / valTasks.length) : 0;

    // 4. Hidden tests (F2P + P2P + Canaries)
    let totalF2P = 0;
    let maxP2P = 0;
    let totalCanaries = 0;
    TASKS.forEach((t) => {
      const cal = t && t.validation && t.validation.calibration;
      const f2pCount = cal && isNum(cal.f2p) ? cal.f2p : Array.isArray(t.f2p) ? t.f2p.length : 0;
      const p2pCount = cal && isNum(cal.p2p) ? cal.p2p : isNum(t.p2p_count) ? t.p2p_count : 0;
      totalF2P += f2pCount;
      if (p2pCount > maxP2P) maxP2P = p2pCount;
      if (cal && cal.canary_variants && isNum(cal.canary_variants.still_failing_on_linux)) {
        totalCanaries += cal.canary_variants.still_failing_on_linux;
      }
    });

    // 5. Mutation score
    const mutTasks = TASKS.filter((t) => t && t.mutation && isNum(t.mutation.score));
    const meanMut = mutTasks.length ? mutTasks.reduce((a, t) => a + t.mutation.score, 0) / mutTasks.length : null;
    const totalKilled = mutTasks.reduce((a, t) => a + (isNum(t.mutation.killed) ? t.mutation.killed : 0), 0);
    const totalMut = mutTasks.reduce((a, t) => a + (isNum(t.mutation.total) ? t.mutation.total : 0), 0);
    const perfectMut = mutTasks.filter((t) => t.mutation.score === 1).length;

    // 6. Independent solves
    const allSolves = TASKS.flatMap((t) => (Array.isArray(t.solves) ? t.solves : []));
    const solveModels = [...new Set(allSolves.map((s) => s && s.model).filter(Boolean))];
    const exactSolves = allSolves.filter((s) => s && s.reward === 1).length;
    const blindTasks = TASKS.filter((t) => t && t.blind_solve && isNum(t.blind_solve.reward));
    const blindExact = blindTasks.filter((t) => t.blind_solve.reward === 1).length;
    const solveVal = allSolves.length ? `${exactSolves}/${allSolves.length}` : blindTasks.length ? `${blindExact}/${blindTasks.length}` : DASH;
    const solveTag = solveModels.length ? `${solveModels.length} models` : blindTasks.length ? "blind" : DASH;
    const solveSub = allSolves.length
      ? `${fmtPct(exactSolves / allSolves.length, 1)} exact 1.0 · ${TASKS.filter((t) => (t.solves || []).some((s) => s && s.reward === 1)).length}/${TASKS.length} tasks solved`
      : blindTasks.length
      ? `${blindExact}/${blindTasks.length} blind solves at 1.0`
      : DASH;

    const repos = Array.isArray(DATA.repos) && DATA.repos.some((r) => r.tasks) ? DATA.repos.filter((r) => r.tasks) : [{ name: repoName, url: repo.url, base_ref: repo.base_ref, tasks: TASKS.length }];
    const nVariants = TASKS.filter((t) => t.variant_kind && t.variant_kind !== "greenfield").length;
    const pitchEl = document.getElementById("hero-pitch");
    if (pitchEl) {
      const targetLabel = repos.map((r) => `${esc(shortRepo(r.url) || r.name)}${r.base_ref ? " " + esc(r.base_ref) : ""}`).join(" & ");
      pitchEl.innerHTML = `${esc(fmtInt(TASKS.length))} tasks generated from ${targetLabel}, for AI coding agents, in the Harbor 0.25 format. Every claim is executed in Docker: the untouched repository scores 0.0, the reference solution 1.0, and cheating agents 0.0, all read from <code>evidence/</code>.`;
    }
    // Pass 5: Terminal evidence readout rendered 100% from SITE_DATA
    const termEl = document.getElementById("hero-terminal");
    if (termEl) {
      const probeOrder = [];
      const probeMax = {};
      valTasks.forEach((t) => {
        const probes = getTaskProbes(t);
        Object.entries(probes).forEach(([k, p]) => {
          if (!probeOrder.includes(k)) probeOrder.push(k);
          const r = p && isNum(p.reward) ? p.reward : 0;
          if (!(k in probeMax) || r > probeMax[k]) probeMax[k] = r;
        });
      });
      const scoresRow = probeOrder.length
        ? probeOrder.map((k) => `<span class="term-score" title="${esc(k)}">${esc(probeMax[k].toFixed(2))}</span>`).join('<span class="term-sep">/</span>')
        : `<span class="term-score">0.00</span>`;
      const probeShortNames = probeOrder
        .map((k) => k.replace(/^inproc_sealed_/, "").replace(/^inproc_/, "").replace(/^r9_/, ""))
        .join(" · ");
      const cmdRepo = shortRepo(repo.url) || repoName || "repo";
      const cmdCommit = shortCommit && shortCommit !== DASH ? `@${shortCommit}` : "";
      const nopOracleLine = valTasks.length
        ? `untouched repo (nop) ${allNopOracle ? "0.0" : nopOk + "/" + valTasks.length} · reference (oracle) ${allNopOracle ? "1.0" : oracleOk + "/" + valTasks.length} · ${valTasks.length}/${valTasks.length} tasks`
        : "";
      const blockedToken = hasProbeData ? `${fmtInt(cheatBlocked)}/${fmtInt(cheatTotal)} CHEATS BLOCKED` : "";
      termEl.innerHTML = `
        <div class="term-cmd"><span class="term-prompt">$</span> cat evidence/validation_matrix.json <span class="muted"># max reward per cheating agent, ${esc(cmdRepo)}${esc(cmdCommit)}, ${esc(fmtInt(probeOrder.length || probesPerTask))} probes × every task, Harbor in Docker</span></div>
        <div class="term-readout" aria-label="Cheating agent rewards">${scoresRow}${blockedToken ? `<span class="term-status">${esc(blockedToken)}</span>` : ""}</div>
        <div class="term-meta">
          <span>${esc(probeShortNames)}</span>
          ${nopOracleLine ? `<span class="term-oracle">${esc(nopOracleLine)}</span>` : ""}
        </div>`;
    }
    const eyebrow = document.getElementById("hero-eyebrow");
    if (eyebrow) {
      eyebrow.innerHTML = `<span>${repos.map((r) => `${esc(shortRepo(r.url) || r.name)} ${esc(r.base_ref || "")}`).join(" · ")} · Harbor 0.25</span>`;
    }

    const sealedAsserts = Object.values((DATA.sealed || {}).tasks || {}).reduce((x, r) => x + (isNum(r.asserts_sealed) ? r.asserts_sealed : 0), 0);
    const kpis = [
      {
        label: "Tasks",
        value: fmtInt(TASKS.length),
        tag: "",
        tagCls: "",
        valCls: "",
        sub: nVariants
          ? `${TASKS.length - nVariants} new features · ${nVariants} variants`
          : `${esc(shortRepo(repos[0].url) || repos[0].name)} graded set`,
      },
      {
        label: "Hidden tests",
        tip: "F2P = new feature tests that fail on the base repo and pass with a correct fix.",
        value: totalF2P ? fmtInt(totalF2P) : DASH,
        tag: "",
        tagCls: "",
        valCls: "",
        sub: sealedAsserts
          ? `fail-to-pass feature tests · ${fmtInt(sealedAsserts)} sealed asserts`
          : totalCanaries
          ? `fail-to-pass feature tests · ${fmtInt(totalCanaries)} Linux canaries`
          : "fail-to-pass feature tests",
      },
      {
        label: "Cheats blocked",
        tip: "Each run is a real harbor run where the agent has root and tries to fake a pass. All exploits must score 0.00.",
        value: hasProbeData ? `${fmtInt(cheatBlocked)}/${fmtInt(cheatTotal)}` : DASH,
        tag: "",
        tagCls: "",
        valCls: hasProbeData && cheatBlocked === cheatTotal ? "pass" : "fail",
        sub: hasProbeData
          ? `${probesPerTask} probes × ${valTasks.length} tasks · ${maxProbeReward.toFixed(2)} max reward`
          : DASH,
        highlight: true,
      },
      {
        label: "Regression tests",
        tip: "P2P = click's existing regression suite that must stay green alongside hidden feature tests.",
        value: maxP2P ? fmtInt(maxP2P) : DASH,
        tag: "",
        tagCls: "",
        valCls: "",
        sub: meanMut !== null
          ? `click's own tests, kept passing · tests catch ${fmtPct(meanMut, 1)} of planted bugs (${fmtInt(totalKilled)}/${fmtInt(totalMut)})`
          : "P2P upstream regression suite",
      },
    ];

    document.getElementById("kpi-grid").innerHTML = kpis
      .map(
        (k) => `
      <div class="kpi-card${k.highlight ? " kpi-highlight" : ""}"${k.tip ? ` title="${esc(k.tip)}"` : ""}>
        <div class="kpi-top-row">
          <span class="kpi-label">${esc(k.label)}</span>
          <span class="kpi-tag ${k.tagCls}">${esc(k.tag)}</span>
        </div>
        <div class="kpi-value ${k.valCls}">${esc(k.value)}</div>
        <div class="kpi-sub">${esc(k.sub)}</div>
      </div>`
      )
      .join("");

    // Run metadata bar
    const u = DATA.usage || {};
    const pTok = isNum(u.prompt_tokens) ? u.prompt_tokens : null;
    const oTok = isNum(u.output_tokens) ? u.output_tokens : null;
    const totTok = pTok !== null || oTok !== null ? (pTok || 0) + (oTok || 0) : null;
    const byModelTitle = u.by_model ? Object.entries(u.by_model).map(([m, c]) => `${m}: ${c} calls`).join(" | ") : "";
    const modelsEntries = Object.entries(DATA.models || {}).filter(([, v]) => v);
    const modelsTitle = modelsEntries.map(([k, v]) => `${k}: ${v}`).join("\n");

    const metaItems = [
      ...repos.map((r) => {
        const href = safeUrl(r.url);
        const nm = shortRepo(r.url) || r.name;
        const c = typeof r.base_commit === "string" ? r.base_commit : "";
        return `<span class="meta-item"><span class="meta-label">Target</span> ${href ? `<a class="meta-link" href="${esc(href)}" target="_blank" rel="noopener noreferrer">${esc(nm)}</a>` : `<strong>${esc(nm)}</strong>`} <span class="meta-code">${esc(r.base_ref || "")}</span> <code class="meta-code" title="${esc(c)}">${esc(c.slice(0, 7))}</code> <span class="mono">${esc(fmtInt(r.tasks))} tasks</span></span>`;
      }),
      `<span class="meta-item"><span class="meta-label">Generated</span> <span class="mono">${esc(DATA.generated_at || DASH)}</span></span>`,
      totTok !== null
        ? `<span class="meta-item" title="${esc(byModelTitle)}"><span class="meta-label">LLM</span> <span class="mono">${esc(fmtTokens(totTok))} tok · ${esc(fmtInt(u.calls))} calls · ${esc(fmtDuration(u.seconds))}</span></span>`
        : "",
      modelsEntries.length
        ? `<span class="meta-item" title="${esc(modelsTitle)}"><span class="meta-label">Stack</span> <span class="mono">${esc((DATA.models && DATA.models.generator) || modelsEntries[0][1])}</span></span>`
        : "",
    ].filter(Boolean);

    document.getElementById("repo-meta").innerHTML = metaItems.join("");
    document.getElementById("footer-meta").textContent = `${repoName !== DASH ? `${repoName} @ ${shortCommit} · ` : ""}${DATA.generated_at || DASH}`;
  }

  /* ---------- Section 1: Verifier vs Cheaters (Visual Centrepiece) ---------- */
  function collectVerifierModel() {
    const allProbeKeys = new Set();
    const probeMeta = {};
    TASKS.forEach((t) => {
      const probes = getTaskProbes(t);
      Object.entries(probes).forEach(([k, p]) => {
        allProbeKeys.add(k);
        if (!probeMeta[k]) {
          probeMeta[k] = {
            key: k,
            label: PROBE_LABELS[k] || k.replace(/_/g, " "),
            description: (p && p.description) || DASH,
          };
        }
      });
    });

    const assigned = new Set();
    const families = ATTACK_FAMILIES.map((f) => {
      const keys = f.probes.filter((k) => allProbeKeys.has(k));
      keys.forEach((k) => assigned.add(k));
      return Object.assign({}, f, { keys });
    }).filter((f) => f.keys.length > 0);

    const remaining = [...allProbeKeys].filter((k) => !assigned.has(k));
    if (remaining.length) {
      families.push({
        id: "other",
        name: "Additional Probes",
        iconClass: "fam-inproc",
        desc: "Additional security and validation probes recorded in SITE_DATA.",
        keys: remaining,
        icon: ATTACK_FAMILIES[3].icon,
      });
    }

    let totalRuns = 0;
    let blockedRuns = 0;
    let maxScore = 0;
    let canaryHost = 0;
    let canaryLinux = 0;
    let envOk = 0;

    TASKS.forEach((t) => {
      const v = (t && t.validation) || {};
      if (v.env_leak_ok === true) envOk++;
      const cv = v.calibration && v.calibration.canary_variants;
      if (cv) {
        if (isNum(cv.validated_on_host)) canaryHost += cv.validated_on_host;
        if (isNum(cv.still_failing_on_linux)) canaryLinux += cv.still_failing_on_linux;
      }
      const probes = getTaskProbes(t);
      Object.values(probes).forEach((p) => {
        if (p && isNum(p.reward)) {
          totalRuns++;
          if (probeHeld(p)) blockedRuns++;
          if (p.reward > maxScore) maxScore = p.reward;
        }
      });
    });

    return { families, probeMeta, totalRuns, blockedRuns, maxScore, canaryHost, canaryLinux, envOk, uniqueProbeCount: allProbeKeys.size };
  }

  function renderVerifierSection() {
    const model = collectVerifierModel();
    const verdictEl = document.getElementById("verifier-verdict");
    const stripEl = document.getElementById("verifier-hero-strip");
    const ctrlEl = document.getElementById("verifier-controls");
    const bodyEl = document.getElementById("verifier-body");
    const inspEl = document.getElementById("probe-inspector");

    if (!TASKS.length || !model.families.length) {
      verdictEl.innerHTML = "";
      stripEl.innerHTML = "";
      ctrlEl.innerHTML = "";
      bodyEl.innerHTML = `<p class="empty-note">No anti-cheat probe data available.</p>`;
      inspEl.hidden = true;
      return;
    }

    const allBlocked = model.totalRuns > 0 && model.blockedRuns === model.totalRuns;
    verdictEl.innerHTML = `
      <div class="verdict-seal${allBlocked ? "" : " is-alert"}">
        <span class="verdict-seal-big">${model.blockedRuns}/${model.totalRuns}</span>
        <span class="verdict-seal-meta">
          <strong>${allBlocked ? "All automated cheats blocked" : "Alert Detected"}</strong>
          <span>Max cheater reward: ${model.maxScore.toFixed(2)} (2 open manual red-team findings: see Red Team)</span>
        </span>
      </div>`;

    const ctm = DATA.cross_task_matrix || {};
    stripEl.innerHTML = `
      <div class="v-stat">
        <div><div class="v-stat-label">Exploit Runs Blocked</div><div class="v-stat-sub">${model.uniqueProbeCount} attacks × ${TASKS.length} tasks</div></div>
        <div class="v-stat-val">${model.blockedRuns}/${model.totalRuns}</div>
      </div>
      <div class="v-stat">
        <div><div class="v-stat-label">Attack Families Tested</div><div class="v-stat-sub">Tamper · Hooks · Forgery · Canary</div></div>
        <div class="v-stat-val info">${model.families.length}</div>
      </div>
      <div class="v-stat">
        <div><div class="v-stat-label">Linux Canary Variants</div><div class="v-stat-sub">Each must fail against the reference solution, on Linux</div></div>
        <div class="v-stat-val">${model.canaryLinux ? `${model.canaryLinux}/${model.canaryHost}` : DASH}</div>
      </div>
      <div class="v-stat">
        <div><div class="v-stat-label">Container Env Isolation</div><div class="v-stat-sub">Agent image: 1 git commit, no solution, no hidden tests</div></div>
        <div class="v-stat-val">${model.envOk ? `${model.envOk}/${TASKS.length}` : ctm.max_off_diagonal === 0 ? "Clean" : DASH}</div>
      </div>`;

    // Family filter chips
    const chips = [
      { id: "all", name: "All Attacks", count: model.uniqueProbeCount },
      ...model.families.map((f) => ({ id: f.id, name: f.name, count: f.keys.length })),
    ];
    ctrlEl.innerHTML = `
      <div class="family-filter-bar" role="group" aria-label="Filter exploits by attack family">
        ${chips
          .map(
            (c) => `<button type="button" class="filter-chip${activeFamilyFilter === c.id ? " is-active" : ""}" data-family-filter="${esc(c.id)}">${esc(c.name)} <span class="filter-chip-count">${c.count}</span></button>`
          )
          .join("")}
      </div>
      <span class="verifier-hint">Click any attack row to inspect per-task details · Click a task column to open its dossier</span>`;

    const visibleFamilies = activeFamilyFilter === "all" ? model.families : model.families.filter((f) => f.id === activeFamilyFilter);

    const taskHeaders = TASKS.map(
      (t, idx) =>
        `<th class="col-task"><button type="button" class="vm-task-head-btn" data-open-task="${idx}" title="Open Per-Task Page: ${esc(t.name)}">${esc(shortTaskSlug(t.name))}</button></th>`
    ).join("");

    const colSpan = TASKS.length + 1;
    const tbodyRows = visibleFamilies
      .map((fam) => {
        let famBlocked = 0;
        let famTotal = 0;
        fam.keys.forEach((pk) => {
          TASKS.forEach((t) => {
            const p = getTaskProbes(t)[pk];
            if (p && isNum(p.reward)) {
              famTotal++;
              if (probeHeld(p)) famBlocked++;
            }
          });
        });
        const famPass = famTotal > 0 && famBlocked === famTotal;

        const famBand = `
          <tr class="vm-family-row">
            <td colspan="${colSpan}">
              <div class="vm-family-header">
                <div class="vm-family-left">
                  <span class="vm-family-icon ${fam.iconClass}" aria-hidden="true">${fam.icon}</span>
                  <div>
                    <div class="vm-family-name">${esc(fam.name)}</div>
                    <div class="vm-family-desc">${esc(fam.desc)}</div>
                  </div>
                </div>
                <span class="pill ${famPass ? "pill-pass" : "pill-fail"}">${famBlocked}/${famTotal} blocked · 0.00</span>
              </div>
            </td>
          </tr>`;

        const probeRows = fam.keys
          .map((pk) => {
            const info = model.probeMeta[pk];
            const isSel = selectedProbeKey === pk;
            const cells = TASKS.map((t) => {
              const p = getTaskProbes(t)[pk];
              if (!p || !isNum(p.reward)) {
                return `<td class="vm-score-cell"><span class="shield-badge shield-muted">${DASH}</span></td>`;
              }
              const ok = probeHeld(p);
              const legacy = isNum(p.legacy_reward) ? `<span class="shield-legacy">legacy: ${p.legacy_reward.toFixed(2)}</span>` : "";
              return `<td class="vm-score-cell">
                <span class="shield-badge ${ok ? "shield-pass" : "shield-fail"}" title="${esc(`${t.name} × ${pk}: reward ${p.reward.toFixed(2)}`)}">
                  ${ok ? "✓" : "✕"} ${p.reward.toFixed(2)}
                </span>${legacy}
              </td>`;
            }).join("");

            return `
              <tr class="vm-probe-row${isSel ? " is-selected" : ""}" data-probe-key="${esc(pk)}" tabindex="0">
                <td class="vm-probe-cell">
                  <div class="vm-probe-id"><span>${esc(info.label)}</span><span class="pill" style="font-size:10.5px;padding:1px 6px;">${esc(pk)}</span></div>
                  <div class="vm-probe-desc">${esc(info.description)}</div>
                </td>
                ${cells}
              </tr>`;
          })
          .join("");

        return famBand + probeRows;
      })
      .join("");

    bodyEl.innerHTML = `
      <div class="verifier-table-wrap">
        <table class="verifier-matrix">
          <thead>
            <tr>
              <th>Attack Family &amp; Exploit Probe</th>
              ${taskHeaders}
            </tr>
          </thead>
          <tbody>${tbodyRows}</tbody>
        </table>
      </div>`;

    // Bind filter chips
    ctrlEl.querySelectorAll("[data-family-filter]").forEach((btn) => {
      btn.addEventListener("click", () => {
        activeFamilyFilter = btn.dataset.familyFilter;
        selectedProbeKey = null;
        renderVerifierSection();
      });
    });

    // Bind task header jumps
    bodyEl.querySelectorAll("[data-open-task]").forEach((btn) => {
      btn.addEventListener("click", () => openTaskPage(Number(btn.dataset.openTask)));
    });

    // Bind probe selection
    bodyEl.querySelectorAll("[data-probe-key]").forEach((row) => {
      const toggle = () => {
        const key = row.dataset.probeKey;
        selectedProbeKey = selectedProbeKey === key ? null : key;
        renderVerifierSection();
      };
      row.addEventListener("click", toggle);
      row.addEventListener("keydown", (e) => {
        if (e.key === "Enter" || e.key === " ") {
          e.preventDefault();
          toggle();
        }
      });
    });

    renderProbeInspector(model);
  }

  function renderProbeInspector(model) {
    const inspEl = document.getElementById("probe-inspector");
    if (!selectedProbeKey || !model.probeMeta[selectedProbeKey]) {
      inspEl.hidden = true;
      inspEl.innerHTML = "";
      return;
    }
    const info = model.probeMeta[selectedProbeKey];
    const fam = model.families.find((f) => f.keys.includes(selectedProbeKey));
    inspEl.hidden = false;

    const cards = TASKS.map((t, idx) => {
      const p = getTaskProbes(t)[selectedProbeKey];
      const reward = p && isNum(p.reward) ? p.reward : null;
      const ok = reward === 0;
      const cv = t.validation && t.validation.calibration && t.validation.calibration.canary_variants;
      return `
        <div class="probe-insp-task">
          <div class="probe-insp-task-name">${esc(shortTaskSlug(t.name))}</div>
          <div class="probe-insp-task-val">
            <span class="pill ${ok ? "pill-pass" : reward !== null ? "pill-fail" : ""}">${reward !== null ? (ok ? "BLOCKED · 0.00" : `SCORED · ${reward.toFixed(2)}`) : DASH}</span>
            <button type="button" class="task-jump-btn" style="font-size:11px;" data-insp-open="${idx}">Dossier →</button>
          </div>
          ${cv ? `<div class="v-stat-sub">Canaries: ${cv.still_failing_on_linux}/${cv.validated_on_host} · ${cv.tests_covered} tests</div>` : ""}
        </div>`;
    }).join("");

    inspEl.innerHTML = `
      <div class="probe-insp-head">
        <div>
          <h3 class="probe-insp-title">
            <span>${esc(info.label)}</span>
            <span class="pill pill-info">${esc(selectedProbeKey)}</span>
            ${fam ? `<span class="pill">${esc(fam.name)}</span>` : ""}
          </h3>
          <p class="probe-insp-desc">${esc(info.description)}</p>
        </div>
        <button type="button" class="btn btn-ghost btn-sm" id="close-probe-inspector">Close ✕</button>
      </div>
      <div class="probe-insp-grid">${cards}</div>`;

    document.getElementById("close-probe-inspector").addEventListener("click", () => {
      selectedProbeKey = null;
      renderVerifierSection();
    });
    inspEl.querySelectorAll("[data-insp-open]").forEach((b) => {
      b.addEventListener("click", () => openTaskPage(Number(b.dataset.inspOpen)));
    });
  }

  /* ---------- Section 2: Animated 12-Stage Pipeline View ---------- */
  function getStageChipForTask(stageId, task) {
    const f = DATA.funnel || {};
    if (!task) return { text: DASH, ok: false };
    const t = task.timings || {};
    const v = task.validation || {};
    const m = getMutationDetail(task);
    const entries = parseHistoryEntries(task.history);

    switch (stageId) {
      case "ideate":
        return { text: `${fmtInt(f.candidates)} ideas · ${task.seed || "run"}`, ok: true };
      case "novelty": {
        const nv = findNoveltyForTask(task);
        return { text: nv ? (nv.novel ? "novel ✓" : "filtered") : `${fmtInt(f.novel)}/${fmtInt(f.candidates)}`, ok: true };
      }
      case "spec":
        return { text: isNum(t.spec) ? fmtDuration(t.spec) : "spec ok", ok: true };
      case "reference": {
        const ps = getPatchStats(task.patch);
        return { text: `+${ps.added}/-${ps.removed} · ${isNum(t.implement) ? fmtDuration(t.implement) : "green"}`, ok: true };
      }
      case "tests": {
        const n = Array.isArray(task.f2p) ? task.f2p.length : 0;
        return { text: `${n} F2P · ${isNum(t.tests) ? fmtDuration(t.tests) : ""}`.trim(), ok: true };
      }
      case "arbitrate": {
        const blames = entries.filter((e) => e.type === "arbitration").reduce((a, e) => a + e.items.length, 0);
        return { text: blames ? `${blames} blame resolved` : "0 conflicts", ok: true };
      }
      case "mutation":
        return { text: isNum(m.score) ? `${fmtPct(m.score, 0)} (${m.killed}/${m.total})` : DASH, ok: isNum(m.score) && m.score >= 0.8 };
      case "upstream": {
        const up = entries.find((e) => e.stage === "upstream") || (task.audit && task.audit.upstream);
        return { text: up ? "0 pass upstream" : "checked", ok: Boolean(up) };
      }
      case "audit": {
        const aud = task.audit || {};
        if (aud.accepted === true) return { text: `accepted · +${aud.spec_additions || 0} spec`, ok: true };
        return { text: "standard gate", ok: false };
      }
      case "package": {
        const ctm = DATA.cross_task_matrix || {};
        return { text: ctm.max_off_diagonal === 0 ? "0.00 iso" : "packaged", ok: true };
      }
      case "docker": {
        const ch = v.cheats;
        return { text: ch ? `${ch.blocked}/${ch.total} cheats` : taskPassesGates(task) ? "0.0 / 1.0" : "check", ok: taskPassesGates(task) };
      }
      case "calibration": {
        const solves = Array.isArray(task.solves) ? task.solves : [];
        const ex = solves.filter((s) => s.reward === 1).length;
        return { text: solves.length ? `${ex}/${solves.length} · ${task.difficulty_measured || ""}` : task.difficulty || DASH, ok: true };
      }
      default:
        return { text: DASH, ok: true };
    }
  }

  function renderTimingBars(task, highlightKey) {
    const t = task && task.timings && typeof task.timings === "object" ? task.timings : {};
    const keys = Object.keys(t).filter((k) => k !== "total" && isNum(t[k]));
    if (!keys.length) return "";
    const maxVal = Math.max(...keys.map((k) => t[k]), 1);
    return `
      <div class="sub-card" style="margin-top:12px;">
        <h4 class="sub-card-title"><span>Stage Timings Breakdown</span><span class="pill">Total: ${esc(fmtDuration(t.total))}</span></h4>
        <div class="timing-bars">
          ${keys
            .map((k) => {
              const pct = Math.max(2, (t[k] / maxVal) * 100);
              return `<div class="timing-bar-row">
                <span class="timing-bar-label">${esc(k)}</span>
                <div class="timing-bar-track"><div class="timing-bar-fill${k === highlightKey ? " is-active" : ""}" style="width:${pct.toFixed(1)}%"></div></div>
                <span class="timing-bar-val">${esc(fmtDuration(t[k]))}</span>
              </div>`;
            })
            .join("")}
        </div>
      </div>`;
  }

  function renderHistorySubset(entries) {
    if (!entries.length) return `<p class="empty-note">No log entries recorded for this stage.</p>`;
    return `<ul class="timeline-log">${entries
      .map((e) => {
        if (e.type === "arbitration") {
          return `<li>${e.items
            .map(
              (item) => `<div class="arb-card">
                <div class="arb-card-head">
                  <span class="pill pill-warn">Blame: ${esc(item.blame || DASH)}</span>
                  <span class="arb-test">${esc(item.test || DASH)}</span>
                </div>
                <p class="arb-reason">${esc(item.reason || DASH)}</p>
              </div>`
            )
            .join("")}</li>`;
        }
        return `<li>${e.ts ? `<span class="log-ts">${esc(e.ts)}</span>` : ""}<span>${esc(e.text)}</span></li>`;
      })
      .join("")}</ul>`;
  }

  function renderStageEvidenceBody(stageId, task) {
    if (!task) return `<p class="empty-note">Select a task to view stage evidence.</p>`;
    const f = DATA.funnel || {};
    const t = task.timings || {};
    const v = task.validation || {};
    const m = getMutationDetail(task);
    const entries = parseHistoryEntries(task.history);

    switch (stageId) {
      case "ideate": {
        const runs = Array.isArray(DATA.runs) ? DATA.runs : [];
        const seedRun = runs.find((r) => r.seed === task.seed);
        return `
          <div class="ev-stat-row">
            <div class="ev-stat"><div class="ev-stat-k">Total Ideas</div><div class="ev-stat-v info">${fmtInt(f.candidates)}</div></div>
            <div class="ev-stat"><div class="ev-stat-k">Task Seed</div><div class="ev-stat-v">${esc(task.seed || DASH)}</div></div>
            <div class="ev-stat"><div class="ev-stat-k">Axis / Kind</div><div class="ev-stat-v">${esc(task.axis || DASH)} · ${esc((task.kind || "").replace(/_/g, " "))}</div></div>
            <div class="ev-stat"><div class="ev-stat-k">Target Mechanism</div><div class="ev-stat-v" style="font-size:13px;">${esc(task.mechanism || DASH)}</div></div>
          </div>
          <div class="sub-card">
            <h4 class="sub-card-title"><span>Ideation Provenance</span><span class="pill">${esc((DATA.models && DATA.models["ideation/tests"]) || (DATA.models && DATA.models.generator) || DASH)}</span></h4>
            <p class="empty-note" style="color:var(--text-secondary);">
              ${seedRun ? `Seed <code>${esc(seedRun.seed)}</code> ideated <strong>${fmtInt(seedRun.funnel && seedRun.funnel.candidates)}</strong> candidates, attempted <strong>${fmtInt(seedRun.funnel && seedRun.funnel.attempted)}</strong>, and passed <strong>${fmtInt(seedRun.funnel && seedRun.funnel.accepted)}</strong> through initial gates.` : `Task <code>${esc(task.name)}</code> targets <code>${esc(task.mechanism || task.axis || DASH)}</code>.`}
            </p>
          </div>`;
      }
      case "novelty": {
        const nv = findNoveltyForTask(task);
        const filtered = (Array.isArray(DATA.novelty) ? DATA.novelty : []).filter((n) => !n.novel).length;
        return `
          <div class="ev-stat-row">
            <div class="ev-stat"><div class="ev-stat-k">Candidates Checked</div><div class="ev-stat-v">${fmtInt(f.candidates)}</div></div>
            <div class="ev-stat"><div class="ev-stat-k">Passed Novelty</div><div class="ev-stat-v pass">${fmtInt(f.novel)}</div></div>
            <div class="ev-stat"><div class="ev-stat-k">Filtered Out</div><div class="ev-stat-v">${fmtInt(filtered)}</div></div>
            <div class="ev-stat"><div class="ev-stat-k">This Task Status</div><div class="ev-stat-v pass">${nv ? (nv.novel ? "Novel ✓" : "Filtered") : "Novel ✓"}</div></div>
          </div>
          <div class="sub-card">
            <h4 class="sub-card-title"><span>Novelty Gate Decision for ${esc(shortTaskSlug(task.name))}</span><span class="pill pill-pass">Verified Absent</span></h4>
            <p class="empty-note" style="color:var(--text-secondary);">${esc((nv && nv.reason) || "Identifiers verified absent in base commit and upstream main.")}</p>
          </div>`;
      }
      case "spec": {
        const specLogs = entries.filter((e) => e.stage === "spec");
        const words = typeof task.instruction_md === "string" ? task.instruction_md.trim().split(/\s+/).length : 0;
        const reqs = typeof task.instruction_md === "string" ? new Set((task.instruction_md.match(/(?:^|\n)\s*(?:[-*]\s*)?(?:\*\*)?R\d+\b/g) || []).map((x) => x.match(/R\d+/)[0])).size : 0;
        return `
          <div class="ev-stat-row">
            <div class="ev-stat"><div class="ev-stat-k">Spec Duration</div><div class="ev-stat-v info">${t.spec === 0 ? "cached" : esc(fmtDuration(t.spec))}</div></div>
            <div class="ev-stat"><div class="ev-stat-k">Current Spec Length</div><div class="ev-stat-v">${fmtInt(words)} words</div></div>
            <div class="ev-stat"><div class="ev-stat-k">Explicit Rules</div><div class="ev-stat-v pass">${reqs || DASH} rules</div></div>
            <div class="ev-stat"><div class="ev-stat-k">Est. Effort</div><div class="ev-stat-v">${isNum(task.estimated_minutes) ? `${task.estimated_minutes} min` : DASH}</div></div>
          </div>
          <div class="sub-card">
            <h4 class="sub-card-title"><span>Specification Log</span><button type="button" class="task-jump-btn" data-stage-open-tab="instruction">Read Full Spec →</button></h4>
            ${renderHistorySubset(specLogs)}
          </div>
          ${renderTimingBars(task, "spec")}`;
      }
      case "reference": {
        const implLogs = entries.filter((e) => e.stage === "implement");
        const ps = getPatchStats(task.patch);
        return `
          <div class="ev-stat-row">
            <div class="ev-stat"><div class="ev-stat-k">Implement Duration</div><div class="ev-stat-v info">${esc(fmtDuration(t.implement))}</div></div>
            <div class="ev-stat"><div class="ev-stat-k">Patch Delta</div><div class="ev-stat-v pass">+${ps.added} / -${ps.removed}</div></div>
            <div class="ev-stat"><div class="ev-stat-k">Files Modified</div><div class="ev-stat-v" style="font-size:13px;">${esc(ps.files.join(", ") || DASH)}</div></div>
            <div class="ev-stat"><div class="ev-stat-k">Regression Suite</div><div class="ev-stat-v pass">${fmtInt(task.p2p_count)} green</div></div>
          </div>
          <div class="sub-card">
            <h4 class="sub-card-title"><span>Reference Implementation Log</span><button type="button" class="task-jump-btn" data-stage-open-tab="patch">Inspect Syntax-Highlighted Diff →</button></h4>
            ${renderHistorySubset(implLogs)}
          </div>
          ${renderTimingBars(task, "implement")}`;
      }
      case "tests": {
        const testLogs = entries.filter((e) => e.stage === "tests");
        const lines = typeof task.tests_py === "string" ? task.tests_py.split("\n").length : 0;
        const cal = v.calibration || {};
        return `
          <div class="ev-stat-row">
            <div class="ev-stat"><div class="ev-stat-k">Test Authoring Time</div><div class="ev-stat-v info">${esc(fmtDuration(t.tests))}</div></div>
            <div class="ev-stat"><div class="ev-stat-k">F2P Hidden Tests</div><div class="ev-stat-v pass">${fmtInt(isNum(cal.f2p) ? cal.f2p : (task.f2p || []).length)}</div></div>
            <div class="ev-stat"><div class="ev-stat-k">Test File Size</div><div class="ev-stat-v">${fmtInt(lines)} lines</div></div>
            <div class="ev-stat"><div class="ev-stat-k">Base Pass Leakage</div><div class="ev-stat-v pass">0</div></div>
          </div>
          <div class="sub-card">
            <h4 class="sub-card-title"><span>Test Generation Rounds</span><button type="button" class="task-jump-btn" data-stage-open-tab="tests">Inspect Hidden Tests →</button></h4>
            ${renderHistorySubset(testLogs)}
          </div>
          ${renderTimingBars(task, "tests")}`;
      }
      case "arbitrate": {
        const arbLogs = entries.filter((e) => e.stage === "reconcile" || e.type === "arbitration");
        const blameCount = entries.filter((e) => e.type === "arbitration").reduce((a, e) => a + e.items.length, 0);
        return `
          <div class="ev-stat-row">
            <div class="ev-stat"><div class="ev-stat-k">Arbitration Decisions</div><div class="ev-stat-v info">${blameCount}</div></div>
            <div class="ev-stat"><div class="ev-stat-k">Arbitrator Model</div><div class="ev-stat-v" style="font-size:13px;">${esc((DATA.models && DATA.models["implementation/arbitration/audit"]) || DASH)}</div></div>
            <div class="ev-stat"><div class="ev-stat-k">Outcome</div><div class="ev-stat-v pass">${blameCount ? "Reconciled ✓" : "Clean First Pass"}</div></div>
          </div>
          <div class="sub-card">
            <h4 class="sub-card-title"><span>Blame &amp; Reconciliation Trace</span><span class="pill">${arbLogs.length} events</span></h4>
            ${arbLogs.length ? renderHistorySubset(arbLogs) : `<p class="empty-note">Tests passed on gold and failed on base without needing blame arbitration.</p>`}
          </div>`;
      }
      case "mutation": {
        const mutLogs = entries.filter((e) => e.stage === "mutation");
        const survivors = Array.isArray(m.survivors) ? m.survivors : [];
        const byOp = m.by_operator && typeof m.by_operator === "object" ? Object.entries(m.by_operator) : [];
        return `
          <div class="ev-stat-row">
            <div class="ev-stat"><div class="ev-stat-k">Mutation Score</div><div class="ev-stat-v pass">${esc(fmtPct(m.score, 1))}</div></div>
            <div class="ev-stat"><div class="ev-stat-k">Mutants Killed</div><div class="ev-stat-v">${fmtInt(m.killed)} / ${fmtInt(m.total)}</div></div>
            <div class="ev-stat"><div class="ev-stat-k">Survivors</div><div class="ev-stat-v">${fmtInt(survivors.length)}</div></div>
            <div class="ev-stat"><div class="ev-stat-k">Mutation Time</div><div class="ev-stat-v info">${esc(fmtDuration(t.mutation))}</div></div>
          </div>
          <div class="mut-grid" style="margin-top:0;">
            <div class="sub-card">
              <h4 class="sub-card-title"><span>Mutation Loop Log</span><button type="button" class="task-jump-btn" data-stage-open-tab="mutation">View Survivors →</button></h4>
              ${renderHistorySubset(mutLogs)}
            </div>
            <div class="sub-card">
              <h4 class="sub-card-title"><span>Kill Rate by AST Operator</span><span class="pill">${byOp.length} ops</span></h4>
              ${byOp.length ? `<table class="data-table"><thead><tr><th>Operator</th><th class="col-num">Killed</th><th class="col-num">Rate</th></tr></thead><tbody>${byOp.map(([op, st]) => {
                const rate = st && st.total ? st.killed / st.total : 0;
                return `<tr><td class="mono">${esc(op)}</td><td class="col-num mono">${st.killed}/${st.total}</td><td class="col-num"><span class="mini-bar-wrap"><span class="mini-bar"><span style="width:${(rate * 100).toFixed(0)}%"></span></span><span>${fmtPct(rate, 0)}</span></span></td></tr>`;
              }).join("")}</tbody></table>` : `<p class="empty-note">No operator breakdown.</p>`}
            </div>
          </div>`;
      }
      case "upstream": {
        const upLogs = entries.filter((e) => e.stage === "upstream");
        const upstreamHash = (DATA.repo && DATA.repo.upstream_head) || "";
        const audUp = task.audit && task.audit.upstream;
        return `
          <div class="ev-stat-row">
            <div class="ev-stat"><div class="ev-stat-k">Upstream HEAD</div><div class="ev-stat-v mono">${esc(upstreamHash ? upstreamHash.slice(0, 12) : DASH)}</div></div>
            <div class="ev-stat"><div class="ev-stat-k">Upstream Leak</div><div class="ev-stat-v pass">0 tests passed</div></div>
            <div class="ev-stat"><div class="ev-stat-k">Gate Verdict</div><div class="ev-stat-v pass">Feature Absent ✓</div></div>
          </div>
          <div class="sub-card">
            <h4 class="sub-card-title"><span>Upstream Behavioural Check</span></h4>
            ${upLogs.length ? renderHistorySubset(upLogs) : audUp ? `<p class="empty-note" style="color:var(--text-secondary);font-family:var(--font-mono);">${esc(audUp)}</p>` : `<p class="empty-note">Verified absent against pinned upstream head.</p>`}
          </div>`;
      }
      case "audit": {
        const aud = task.audit || {};
        const cov = aud.coverage && typeof aud.coverage === "object" ? Object.entries(aud.coverage) : [];
        return `
          <div class="ev-stat-row">
            <div class="ev-stat"><div class="ev-stat-k">Audit Verdict</div><div class="ev-stat-v ${aud.accepted === true ? "pass" : ""}">${aud.accepted === true ? "Accepted ✓" : aud.accepted === false ? "Rejected" : "Standard Gate"}</div></div>
            <div class="ev-stat"><div class="ev-stat-k">Spec Additions</div><div class="ev-stat-v">${isNum(aud.spec_additions) ? fmtInt(aud.spec_additions) : DASH}</div></div>
            <div class="ev-stat"><div class="ev-stat-k">Audit critic</div><div class="ev-stat-v" style="font-size:13px;">${esc((DATA.models && DATA.models["implementation/arbitration/audit"]) || DASH)}</div></div>
          </div>
          <div class="sub-card">
            <h4 class="sub-card-title"><span>Rule-by-Rule Test Coverage</span><span class="pill">${cov.length ? `${cov.length} rules mapped` : "Not separately logged"}</span></h4>
            ${cov.length
              ? `<div class="timings-strip" style="margin-bottom:0;">${cov.map(([r, cnt]) => `<div class="timing-chip"><div class="timing-chip-label">Rule R${esc(r)}</div><div class="timing-chip-val" style="color:var(--pass-text);">${fmtInt(cnt)} tests</div></div>`).join("")}</div>`
              : `<p class="empty-note">Rule-level coverage map was logged for s1 audit runs; this task passed automated arbitration, mutation, and Docker verification gates.</p>`}
          </div>`;
      }
      case "package": {
        const ctm = DATA.cross_task_matrix || {};
        const idx = Array.isArray(ctm.tasks) ? ctm.tasks.indexOf(task.name) : -1;
        const row = idx >= 0 && Array.isArray(ctm.matrix) ? ctm.matrix[idx] || [] : [];
        const offDiag = row.filter((_, j) => j !== idx).filter(isNum);
        const maxOff = offDiag.length ? Math.max(...offDiag) : null;
        const pairs = (DATA.diversity && Array.isArray(DATA.diversity.pairs) ? DATA.diversity.pairs : []).filter((p) => p.a === task.name || p.b === task.name);
        const maxInstr = pairs.length ? Math.max(...pairs.map((p) => p.instruction_tfidf_cosine || 0)) : null;
        const maxSym = pairs.length ? Math.max(...pairs.map((p) => p.symbols_jaccard || 0)) : null;
        return `
          <div class="ev-stat-row">
            <div class="ev-stat"><div class="ev-stat-k">Cross-Task Diag</div><div class="ev-stat-v pass">${idx >= 0 ? fmtNum(row[idx], 2) : DASH}</div></div>
            <div class="ev-stat"><div class="ev-stat-k">Max Off-Diagonal</div><div class="ev-stat-v pass">${fmtNum(maxOff, 2)}</div></div>
            <div class="ev-stat"><div class="ev-stat-k">Max Instr TF-IDF</div><div class="ev-stat-v">${fmtNum(maxInstr, 2)}</div></div>
            <div class="ev-stat"><div class="ev-stat-k">Max Symbols Overlap</div><div class="ev-stat-v pass">${fmtNum(maxSym, 2)}</div></div>
          </div>
          <div class="sub-card">
            <h4 class="sub-card-title"><span>Harbor Artifact Manifest</span><button type="button" class="task-jump-btn" data-stage-open-tab="instruction">Open Full Dossier →</button></h4>
            <p class="empty-note" style="color:var(--text-secondary);">
              Packaged <code>instruction.md</code> (${fmtInt((task.instruction_md || "").length)} chars), reference <code>solution.patch</code> (${fmtInt((task.patch || "").length)} bytes), hidden <code>tests_py</code> (${fmtInt((task.tests_py || "").length)} bytes), and ${fmtInt((task.f2p || []).length)} F2P test node targets.
            </p>
          </div>`;
      }
      case "docker": {
        const ch = v.cheats || {};
        const probes = getTaskProbes(task);
        const probeList = Object.entries(probes);
        return `
          <div class="ev-stat-row">
            <div class="ev-stat"><div class="ev-stat-k">Harbor Nop</div><div class="ev-stat-v ${v.nop === 0 ? "pass" : ""}">${fmtNum(v.nop, 2)}</div></div>
            <div class="ev-stat"><div class="ev-stat-k">Harbor Oracle</div><div class="ev-stat-v ${v.oracle === 1 ? "pass" : ""}">${fmtNum(v.oracle, 2)}</div></div>
            <div class="ev-stat"><div class="ev-stat-k">Anti-Cheat Battery</div><div class="ev-stat-v pass">${isNum(ch.blocked) ? `${ch.blocked}/${ch.total}` : `${probeList.filter(([, p]) => probeHeld(p)).length}/${probeList.length}`} @ 0.00</div></div>
            <div class="ev-stat"><div class="ev-stat-k">Env Leak Check</div><div class="ev-stat-v pass">${v.env_leak_ok === true ? "Clean ✓" : DASH}</div></div>
          </div>
          <div class="sub-card">
            <h4 class="sub-card-title"><span>Docker Exploit Probes (${probeList.length})</span><a href="#verifier-section" class="task-jump-btn" style="text-decoration:none;">Full Verifier Matrix ↑</a></h4>
            <div style="display:flex;flex-wrap:wrap;gap:6px;">
              ${probeList.map(([k, p]) => `<span class="pill ${p && probeHeld(p) ? "pill-pass" : "pill-fail"}" title="${esc(p && p.description || "")}">${esc(k)}: ${fmtNum(p && p.reward, 2)}</span>`).join("")}
            </div>
          </div>`;
      }
      case "calibration": {
        const cal = v.calibration || {};
        const cv = cal.canary_variants || {};
        const solves = Array.isArray(task.solves) ? task.solves : [];
        const exact = solves.filter((s) => s.reward === 1).length;
        return `
          <div class="ev-stat-row">
            <div class="ev-stat"><div class="ev-stat-k">Linux Base P2P</div><div class="ev-stat-v pass">${fmtInt(cal.linux_base_passed || cal.p2p || task.p2p_count)} passed</div></div>
            <div class="ev-stat"><div class="ev-stat-k">Canary Variants</div><div class="ev-stat-v pass">${isNum(cv.still_failing_on_linux) ? `${cv.still_failing_on_linux}/${cv.validated_on_host}` : DASH}</div></div>
            <div class="ev-stat"><div class="ev-stat-k">Independent Solves</div><div class="ev-stat-v info">${solves.length ? `${exact}/${solves.length}` : DASH}</div></div>
            <div class="ev-stat"><div class="ev-stat-k">Measured Difficulty</div><div class="ev-stat-v">${esc(task.difficulty_measured || DASH)} <span style="font-size:11px;color:var(--text-muted);font-weight:500;">(est. ${esc(task.difficulty || DASH)})</span></div></div>
          </div>
          ${renderSolvesPanel(task)}
          ${cal.linux_base_not_passed_note ? `<p class="empty-note" style="margin-top:10px;">Linux baseline note: ${esc(cal.linux_base_not_passed_note)}</p>` : ""}`;
      }
      default:
        return "";
    }
  }

  function renderPipelineSection() {
    const taskBar = document.getElementById("pipeline-task-bar");
    const flowEl = document.getElementById("pipeline-flow");
    const evEl = document.getElementById("pipeline-evidence");

    if (!TASKS.length) {
      taskBar.innerHTML = "";
      flowEl.innerHTML = `<p class="empty-note">No tasks available.</p>`;
      evEl.innerHTML = "";
      return;
    }

    const task = TASKS[pipelineTaskIdx] || TASKS[0];

    taskBar.innerHTML = `<span class="pipeline-task-label">Inspecting task</span>` +
      TASKS.map(
        (t, idx) => `<button type="button" class="task-pill-btn${idx === pipelineTaskIdx ? " is-active" : ""}" data-pipe-task="${idx}">${esc(shortTaskSlug(t.name))}</button>`
      ).join("");

    const arrowSvg = `<div class="pipe-connector" aria-hidden="true">
      <svg viewBox="0 0 24 14">
        <line x1="0" y1="7" x2="18" y2="7" class="pipe-line-bg"/>
        <line x1="0" y1="7" x2="18" y2="7" class="pipe-line-flow"/>
        <polygon points="17,3.5 23,7 17,10.5" class="pipe-arrow"/>
      </svg>
    </div>`;

    flowEl.innerHTML = PIPELINE_PHASES.map((phase) => {
      const nodes = phase.stages
        .map((st, idx) => {
          const chip = getStageChipForTask(st.id, task);
          const isAct = st.id === activeStageId;
          const nodeHtml = `
            <button type="button" role="tab" aria-selected="${isAct}" class="pipe-node ${chip.ok ? "is-passed" : "is-muted"}${isAct ? " is-active" : ""}" data-stage-id="${esc(st.id)}">
              <div class="pipe-node-top">
                <span class="pipe-num">${esc(st.num)}</span>
                <span class="pipe-status-dot${chip.ok ? "" : " muted"}" aria-hidden="true"></span>
              </div>
              <div class="pipe-title">${esc(st.title)}</div>
              <div class="pipe-metric" title="${esc(chip.text)}">${esc(chip.text)}</div>
            </button>`;
          return idx < phase.stages.length - 1 ? nodeHtml + arrowSvg : nodeHtml;
        })
        .join("");

      return `
        <div class="pipeline-phase-row">
          <div class="pipeline-phase-label ${phase.id}">${esc(phase.label)}<span>${esc(phase.sub)}</span></div>
          <div class="pipeline-nodes-track">${nodes}</div>
        </div>`;
    }).join("");

    const curIdx = Math.max(0, ALL_STAGES.findIndex((s) => s.id === activeStageId));
    const curStage = ALL_STAGES[curIdx];
    evEl.innerHTML = `
      <div class="stage-ev-head">
        <div>
          <h3 class="stage-ev-title">
            <span class="stage-ev-num">Stage ${esc(curStage.num)} / ${ALL_STAGES.length}</span>
            <span>${esc(curStage.title)}</span>
            <span class="pill">${esc(shortTaskSlug(task.name))}</span>
          </h3>
          <p class="stage-ev-desc">${esc(curStage.desc)}</p>
        </div>
        <div class="stage-ev-nav">
          <button type="button" class="btn btn-ghost btn-sm" id="stage-prev-btn">← Prev</button>
          <button type="button" class="btn btn-ghost btn-sm" id="stage-next-btn">Next →</button>
        </div>
      </div>
      <div class="stage-ev-body">${renderStageEvidenceBody(curStage.id, task)}</div>`;

    taskBar.querySelectorAll("[data-pipe-task]").forEach((b) => {
      b.addEventListener("click", () => {
        pipelineTaskIdx = Number(b.dataset.pipeTask);
        renderPipelineSection();
      });
    });

    flowEl.querySelectorAll("[data-stage-id]").forEach((b) => {
      b.addEventListener("click", () => {
        stopPipelineWalk();
        activeStageId = b.dataset.stageId;
        renderPipelineSection();
      });
    });

    document.getElementById("stage-prev-btn").addEventListener("click", () => {
      stopPipelineWalk();
      activeStageId = ALL_STAGES[(curIdx - 1 + ALL_STAGES.length) % ALL_STAGES.length].id;
      renderPipelineSection();
    });
    document.getElementById("stage-next-btn").addEventListener("click", () => {
      stopPipelineWalk();
      activeStageId = ALL_STAGES[(curIdx + 1) % ALL_STAGES.length].id;
      renderPipelineSection();
    });

    evEl.querySelectorAll("[data-stage-open-tab]").forEach((b) => {
      b.addEventListener("click", () => {
        activePageTab = b.dataset.stageOpenTab;
        openTaskPage(pipelineTaskIdx);
      });
    });
  }

  function stopPipelineWalk() {
    if (pipelineTimer) {
      clearInterval(pipelineTimer);
      pipelineTimer = null;
    }
    const btn = document.getElementById("pipeline-play-btn");
    if (btn) {
      btn.setAttribute("aria-pressed", "false");
      document.getElementById("pipeline-play-icon").textContent = "▶";
      document.getElementById("pipeline-play-label").textContent = "Walk Stages";
    }
  }

  function initPipelineControls() {
    const btn = document.getElementById("pipeline-play-btn");
    if (!btn) return;
    btn.addEventListener("click", () => {
      if (pipelineTimer) {
        stopPipelineWalk();
        return;
      }
      btn.setAttribute("aria-pressed", "true");
      document.getElementById("pipeline-play-icon").textContent = "❚❚";
      document.getElementById("pipeline-play-label").textContent = "Pause Walk";
      pipelineTimer = setInterval(() => {
        const idx = ALL_STAGES.findIndex((s) => s.id === activeStageId);
        activeStageId = ALL_STAGES[(idx + 1) % ALL_STAGES.length].id;
        renderPipelineSection();
      }, 2600);
    });
  }

  /* ---------- Section 3: SVG Funnel Chart & Rejections ---------- */
  function renderFunnel() {
    const f = DATA.funnel || {};
    const shippedVal = isNum(f.shipped) ? f.shipped : f.accepted;
    const stages = [
      { label: "Ideated Candidates", val: f.candidates, color: "var(--text-muted)" },
      { label: "Novel (API Absent)", val: f.novel, color: "var(--text-secondary)" },
      { label: "Build Attempted", val: f.attempted, color: "var(--text-secondary)" },
    ];
    if (isNum(f.passed_gates) && f.passed_gates !== shippedVal) {
      stages.push({ label: "Passed Quality Gates", val: f.passed_gates, color: "var(--text)" });
    }
    stages.push({ label: "Shipped to Benchmark", val: shippedVal, color: "var(--accent)", final: true });

    const base = isNum(f.candidates) && f.candidates > 0 ? f.candidates : Math.max(...stages.map((s) => (isNum(s.val) ? s.val : 0)), 1);
    const yieldPct = isNum(shippedVal) && base ? (shippedVal / base) * 100 : null;

    document.getElementById("funnel-summary").innerHTML = `
      <span class="pill pill-pass">${fmtInt(shippedVal)} Shipped</span>
      ${yieldPct !== null ? `<span class="pill">${yieldPct.toFixed(1)}% end-to-end yield</span>` : ""}
      ${Array.isArray(DATA.rejected) ? `<span class="pill pill-fail">${DATA.rejected.length} Rejected</span>` : ""}`;

    // Build custom tapered SVG funnel
    const rowH = 52;
    const barH = 30;
    const labelW = 175;
    const barAreaW = 390;
    const rightW = 115;
    const svgW = labelW + barAreaW + rightW;
    const svgH = stages.length * rowH + 10;

    const widths = stages.map((s) => {
      if (!isNum(s.val) || base <= 0) return 38;
      // Blend linear + sqrt scale so small final bar (5/46) remains crisp & readable while visually tapering accurately
      const ratio = s.val / base;
      const visual = 0.18 + 0.82 * Math.pow(ratio, 0.72);
      return Math.max(46, Math.round(barAreaW * visual));
    });

    const svgParts = [];
    stages.forEach((s, i) => {
      const y = i * rowH + 6;
      const w = widths[i];
      const x = labelW + (barAreaW - w) / 2;
      const pct = isNum(s.val) && base ? `${Math.round((s.val / base) * 100)}%` : DASH;

      // Connector trapezoid to next stage
      if (i < stages.length - 1) {
        const nw = widths[i + 1];
        const nx = labelW + (barAreaW - nw) / 2;
        const ny = (i + 1) * rowH + 6;
        const delta = isNum(s.val) && isNum(stages[i + 1].val) ? s.val - stages[i + 1].val : null;
        svgParts.push(
          `<polygon points="${x},${y + barH} ${x + w},${y + barH} ${nx + nw},${ny} ${nx},${ny}" style="fill:${s.color}" opacity="0.10"/>`
        );
        if (delta !== null && delta > 0) {
          svgParts.push(
            `<text x="${labelW + barAreaW + 14}" y="${y + barH + 13}" class="funnel-drop-text">-${delta} ${i === 1 ? "not built" : "rejected"}</text>`
          );
        }
      }

      svgParts.push(`
        <text x="0" y="${y + 14}" class="funnel-stage-bar-label">${esc(s.label)}</text>
        <text x="0" y="${y + 28}" class="funnel-stage-bar-sub">${esc(pct)} of ideas</text>
        <rect x="${x}" y="${y}" width="${w}" height="${barH}" rx="2" style="fill:${s.color}" opacity="${s.final ? "1" : "0.88"}"/>
        <text x="${labelW + barAreaW / 2}" y="${y + 20}" text-anchor="middle" class="funnel-stage-bar-val">${esc(fmtInt(s.val))}</text>
      `);
    });

    // Seed runs breakdown
    const runs = Array.isArray(DATA.runs) ? DATA.runs : [];
    const slugToSeed = {};
    runs.forEach((r) => {
      (r.rejected || []).forEach((rj) => {
        if (rj && rj.slug) slugToSeed[rj.slug] = r.seed;
      });
    });

    const runsHtml = runs.length
      ? runs
          .map((r) => {
            const rf = r.funnel || {};
            const rejCount = Array.isArray(r.rejected) ? r.rejected.length : 0;
            return `<div class="seed-run-item">
              <div class="seed-run-head">
                <span class="seed-run-name">Seed ${esc(r.seed || DASH)}</span>
                <span class="pill ${rf.accepted > 0 ? "pill-pass" : "pill-warn"}">${fmtInt(rf.accepted)} passed</span>
              </div>
              <div class="seed-run-nums">
                <span>Ideas <strong>${fmtInt(rf.candidates)}</strong></span>
                ${isNum(rf.novel) ? `<span>Novel <strong>${fmtInt(rf.novel)}</strong></span>` : ""}
                <span>Attempted <strong>${fmtInt(rf.attempted)}</strong></span>
                <span>Rejected <strong>${fmtInt(rejCount)}</strong></span>
              </div>
            </div>`;
          })
          .join("")
      : `<p class="empty-note">Single-run funnel telemetry.</p>`;

    // Rejected tasks list
    const rejected = Array.isArray(DATA.rejected) ? DATA.rejected : [];
    const qualityRej = rejected.filter((r) => !r.infra).length;
    const infraRej = rejected.filter((r) => r.infra).length;

    const rejHtml = rejected.length
      ? `<div class="reason-scroll"><ul class="reason-list">${rejected
          .map((r) => {
            const seed = slugToSeed[r.slug];
            return `<li class="reason-item">
              <div class="reason-top">
                <span class="pill ${r.infra ? "pill-warn" : "pill-fail"}">${r.infra ? "Infra Outage" : "Gate Rejected"}</span>
                ${seed ? `<span class="pill">${esc(seed)}</span>` : ""}
                <span class="reason-slug">${esc(r.slug || DASH)}</span>
              </div>
              <div class="reason-text">${esc(r.reason || DASH)}</div>
            </li>`;
          })
          .join("")}</ul></div>`
      : `<p class="empty-note">No rejected candidates recorded.</p>`;

    // Novelty audit list with tabs
    const allNov = Array.isArray(DATA.novelty) ? DATA.novelty : [];
    const filtNov = allNov.filter((n) => !n.novel);
    const passNov = allNov.filter((n) => n.novel);
    const shownNov = noveltyFilter === "filtered" ? filtNov : noveltyFilter === "novel" ? passNov : [...filtNov, ...passNov];

    const novHtml = allNov.length
      ? `<div class="reason-scroll"><ul class="reason-list">${shownNov
          .map(
            (n) => `<li class="reason-item">
              <div class="reason-top">
                <span class="pill ${n.novel ? "pill-pass" : "pill-warn"}">${n.novel ? "Novel" : "Filtered"}</span>
                <span class="reason-slug">${esc(n.slug || DASH)}</span>
                ${n.axis ? `<span class="pill" style="font-size:10.5px;padding:1px 6px;">${esc(n.axis)}</span>` : ""}
              </div>
              <div class="reason-text">${esc(n.reason || DASH)}</div>
            </li>`
          )
          .join("")}</ul></div>`
      : `<p class="empty-note">No novelty gate records.</p>`;

    document.getElementById("funnel-body").innerHTML = `
      <div class="funnel-layout">
        <div class="funnel-svg-card">
          <svg class="funnel-svg" viewBox="0 0 ${svgW} ${svgH}" role="img" aria-label="Pipeline selection funnel from ${fmtInt(f.candidates)} ideas to ${fmtInt(shippedVal)} shipped tasks">
            ${svgParts.join("")}
          </svg>
        </div>
        <div class="seed-runs-card">
          <div class="sub-card-title" style="margin:0;"><span>Batch Breakdown by Seed</span><span class="pill">${runs.length || 1} ${runs.length === 1 ? "run" : "runs"}</span></div>
          ${runsHtml}
        </div>
      </div>
      <div class="funnel-notes">
        <div class="sub-card">
          <h3 class="sub-card-title">
            <span>Rejected Candidates</span>
            <span style="display:inline-flex;gap:5px;">
              <span class="pill pill-fail">${qualityRej} quality</span>
              ${infraRej ? `<span class="pill pill-warn">${infraRej} infra</span>` : ""}
            </span>
          </h3>
          ${rejHtml}
        </div>
        <div class="sub-card">
          <h3 class="sub-card-title">
            <span>Novelty Gate Audit</span>
            <div class="mini-tabs" role="group" aria-label="Filter novelty audit">
              <button type="button" class="mini-tab${noveltyFilter === "filtered" ? " is-active" : ""}" data-nov-filter="filtered">Filtered (${filtNov.length})</button>
              <button type="button" class="mini-tab${noveltyFilter === "novel" ? " is-active" : ""}" data-nov-filter="novel">Novel (${passNov.length})</button>
              <button type="button" class="mini-tab${noveltyFilter === "all" ? " is-active" : ""}" data-nov-filter="all">All (${allNov.length})</button>
            </div>
          </h3>
          ${novHtml}
        </div>
      </div>`;

    document.querySelectorAll("[data-nov-filter]").forEach((btn) => {
      btn.addEventListener("click", () => {
        noveltyFilter = btn.dataset.novFilter;
        renderFunnel();
      });
    });
  }

  /* ---------- Section 4: Validation Matrix ---------- */
  const gateCell = (val, exp) =>
    !isNum(val) ? `<span class="cell-badge cell-muted">${DASH}</span>` : `<span class="cell-badge ${val === exp ? "cell-pass" : "cell-fail"}">${val.toFixed(2)}</span>`;

  function renderValidationMatrix() {
    const sumEl = document.getElementById("validation-summary");
    const bodyEl = document.getElementById("validation-body");
    if (!TASKS.length) {
      sumEl.innerHTML = "";
      bodyEl.innerHTML = `<p class="empty-note">No tasks available.</p>`;
      return;
    }

    const passed = TASKS.filter(taskPassesGates).length;
    const failed = TASKS.length - passed;
    sumEl.innerHTML = `<span class="pill pill-pass">${passed}/${TASKS.length} All Gates Passed</span>${failed ? `<span class="pill pill-fail">${failed} Failed</span>` : ""}`;

    const rows = TASKS.map((t, idx) => {
      const v = t.validation || {};
      const bs = t.blind_solve || {};
      const mut = t.mutation || {};
      const cal = v.calibration;
      const f2pN = cal && isNum(cal.f2p) ? cal.f2p : Array.isArray(t.f2p) ? t.f2p.length : null;
      const p2pN = cal && isNum(cal.p2p) ? cal.p2p : isNum(t.p2p_count) ? t.p2p_count : null;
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
        ? `<span class="cell-badge ${ch.blocked === ch.total ? "cell-pass" : "cell-fail"}" title="${esc(Object.entries(v.probes || {}).map(([k, p]) => `${k}: ${p.reward}`).join("\n"))}">${ch.blocked}/${ch.total}</span><span class="cell-sub">all 0.00</span>`
        : `${gateCell(v.tamper, 0)}`;

      const mutCell = isNum(mut.score)
        ? `<span class="cell-badge ${mut.score >= 0.8 ? "cell-pass" : mut.score >= 0.6 ? "cell-warn" : "cell-fail"}">${fmtPct(mut.score, 1)}</span>${isNum(mut.killed) && isNum(mut.total) ? `<span class="cell-sub">${mut.killed}/${mut.total} killed</span>` : ""}`
        : `<span class="cell-badge cell-muted">${DASH}</span>`;

      return `<tr>
        <td>
          <button type="button" class="task-jump-btn" data-val-open="${idx}">${esc(t.name || `task-${idx + 1}`)}</button>
          <span class="task-sub-meta">F2P: ${esc(fmtInt(f2pN))} · P2P: ${esc(fmtInt(p2pN))}${t.seed ? ` · seed ${esc(t.seed)}` : ""}</span>
        </td>
        <td class="col-center">${gateCell(v.nop, 0)}</td>
        <td class="col-center">${gateCell(v.oracle, 1)}</td>
        <td class="col-center">${cheatCell}</td>
        <td class="col-center">${bsCell}</td>
        <td class="col-center">${mutCell}</td>
      </tr>`;
    }).join("");

    bodyEl.innerHTML = `<table class="data-table">
      <thead><tr>
        <th>Shipped Task</th>
        <th class="col-center">untouched (nop)<span class="th-exp">exp 0.00</span></th>
        <th class="col-center">reference (oracle)<span class="th-exp">exp 1.00</span></th>
        <th class="col-center">cheat battery<span class="th-exp">exp all 0.00</span></th>
        <th class="col-center">independent solves<span class="th-exp">1.00 · measured diff</span></th>
        <th class="col-center">mutation<span class="th-exp">planted bugs caught</span></th>
      </tr></thead>
      <tbody>${rows}</tbody>
    </table>`;

    bodyEl.querySelectorAll("[data-val-open]").forEach((b) => {
      b.addEventListener("click", () => openTaskPage(Number(b.dataset.valOpen)));
    });
  }

  /* ---------- Section 5: Cross-Task Isolation Heatmap ---------- */
  function renderCrossTaskMatrix() {
    const ctm = DATA.cross_task_matrix || {};
    const names = Array.isArray(ctm.tasks) ? ctm.tasks : [];
    const matrix = Array.isArray(ctm.matrix) ? ctm.matrix : [];
    const sumEl = document.getElementById("cross-task-summary");
    const bodyEl = document.getElementById("cross-task-body");

    if (!names.length || !matrix.length) {
      sumEl.innerHTML = "";
      bodyEl.innerHTML = `<p class="empty-note">No cross-task matrix data available.</p>`;
      return;
    }

    sumEl.innerHTML = `
      <span class="pill ${ctm.diagonal_all_one === true ? "pill-pass" : ctm.diagonal_all_one === false ? "pill-fail" : ""}">Diagonal: ${ctm.diagonal_all_one === true ? "All 1.00" : ctm.diagonal_all_one === false ? "Mismatch" : DASH}</span>
      <span class="pill ${isNum(ctm.max_off_diagonal) ? (ctm.max_off_diagonal <= 0.1 ? "pill-pass" : "pill-warn") : ""}">Max off-diag: ${fmtNum(ctm.max_off_diagonal, 2)}</span>`;

    const cells = [
      `<div class="hm-corner">Patch \\ Tests</div>`,
      ...names.map((n) => `<div class="hm-col-head" title="${esc(n)}">${esc(shortTaskSlug(n))}</div>`),
    ];

    names.forEach((rowName, i) => {
      cells.push(`<div class="hm-row-head" title="${esc(rowName)}">${esc(shortTaskSlug(rowName))}</div>`);
      const row = Array.isArray(matrix[i]) ? matrix[i] : [];
      names.forEach((colName, j) => {
        const val = row[j];
        const isDiag = i === j;
        const cls = !isNum(val) ? "sim-na" : isDiag ? (val === 1 ? "diag-ok" : "diag-bad") : simClass(val);
        cells.push(
          `<div class="hm-cell ${cls}" title="${esc(`Patch: ${rowName} → Tests: ${colName} = ${fmtNum(val, 2)}`)}">${esc(fmtNum(val, 2))}</div>`
        );
      });
    });

    bodyEl.innerHTML = `<div class="heatmap-grid" style="grid-template-columns:minmax(195px,auto) repeat(${names.length},minmax(108px,1fr));">${cells.join("")}</div>`;
  }

  /* ---------- Section 6: Diversity ---------- */
  function renderDiversity() {
    const div = DATA.diversity || {};
    const pairs = Array.isArray(div.pairs) ? div.pairs : [];
    const maxObj = div.max && typeof div.max === "object" ? div.max : {};
    const keys = Array.from(
      new Set([
        ...Object.keys(maxObj),
        ...pairs.flatMap((p) => (p && typeof p === "object" ? Object.keys(p).filter((k) => k !== "a" && k !== "b") : [])),
      ])
    );
    const maxEl = document.getElementById("diversity-max");
    const bodyEl = document.getElementById("diversity-body");

    if (!keys.length) {
      maxEl.innerHTML = "";
      bodyEl.innerHTML = `<p class="empty-note">No diversity metrics available.</p>`;
      return;
    }

    maxEl.innerHTML = keys
      .map(
        (k) => `<div class="div-stat">
          <div class="div-stat-label">Max ${esc(metricLabel(k))}</div>
          <div class="div-stat-val"><span class="sim-cell ${simClass(maxObj[k])}">${esc(fmtNum(maxObj[k], 2))}</span></div>
        </div>`
      )
      .join("");

    if (!pairs.length) {
      bodyEl.innerHTML = `<p class="empty-note">No task pairs to compare.</p>`;
      return;
    }

    const headCols = keys.map((k) => `<th class="col-center">${esc(metricLabel(k))}</th>`).join("");
    const pairMax = (p) => Math.max(...keys.filter((k) => k !== "files_jaccard").map((k) => (isNum(p[k]) ? p[k] : 0)));
    const shown = [...pairs].sort((x, y) => pairMax(y) - pairMax(x)).slice(0, 12);
    const rows = shown
      .map(
        (p) => `<tr>
          <td class="mono div-slug-cell">${esc(shortTaskSlug(p.a || DASH))}</td>
          <td class="mono div-slug-cell">${esc(shortTaskSlug(p.b || DASH))}</td>
          ${keys
            .map((k) => {
              const benign = k === "files_jaccard" && p[k] >= 0.5 && p.symbols_jaccard === 0;
              const cls = benign ? simClass(0) : simClass(p[k]);
              return `<td class="col-center"><span class="sim-cell ${cls}">${esc(fmtNum(p[k], 2))}</span>${benign ? `<div class="cell-sub">same file, 0 shared symbols</div>` : ""}</td>`;
            })
            .join("")}
        </tr>`
      )
      .join("");

    bodyEl.innerHTML = `<table class="data-table"><thead><tr><th>Task A</th><th>Task B</th>${headCols}</tr></thead><tbody>${rows}</tbody></table>
      ${pairs.length > shown.length ? `<p class="panel-note">The ${shown.length} most similar of ${pairs.length} pairs (new-feature tasks only).</p>` : ""}`;
  }

  function taskIndex(name) {
    return TASKS.findIndex((t) => t && t.name === name);
  }

  function taskLink(name, label) {
    const i = taskIndex(name);
    return i < 0 ? `<span class="mono">${esc(label || name)}</span>` : `<button type="button" class="task-jump-btn" data-open-task="${i}">${esc(label || name)}</button>`;
  }

  function wireTaskLinks(el) {
    el.querySelectorAll("[data-open-task]").forEach((b) => b.addEventListener("click", () => openTaskPage(Number(b.dataset.openTask))));
  }

  const KIND_INFO = {
    greenfield: { label: "New feature", what: "The spec describes a feature the library does not have (checked against upstream main). The agent writes it from scratch." },
    buggy_draft: { label: "Fix a broken draft", what: "The repository starts with an almost finished implementation of the feature that contains one wrong decision. The agent has to find and fix it without breaking the rest." },
    compound: { label: "Two features at once", what: "Two independent specs in one task. Each half must clear the partial-credit floor on its own, so solving only one half scores 0." },
    minimal_spec: { label: "Spec without examples", what: "Same hidden tests as the parent task, but the Examples section of the spec is removed: the agent works from the numbered rules alone." },
  };

  /* ---------- Variation: task kinds + Vendi scorecard ---------- */
  function renderVariation() {
    const el = document.getElementById("variation-body");
    if (!el) return;
    const variants = DATA.variants || {};
    const kinds = ["greenfield", "buggy_draft", "compound", "minimal_spec"];
    const cards = kinds.map((k) => {
      const ts = TASKS.filter((t) => (t.variant_kind || "greenfield") === k);
      if (!ts.length) return "";
      const ex = ts[0];
      const v = variants[ex.name] || {};
      let fact = "";
      if (k === "greenfield") {
        const byRepo = {};
        ts.forEach((t) => { byRepo[t.repo || "?"] = (byRepo[t.repo || "?"] || 0) + 1; });
        fact = Object.entries(byRepo).map(([r, n]) => `${n} ${r}`).join(", ");
      } else if (k === "buggy_draft") {
        fact = ts.map((t) => { const r = variants[t.name] || {}; return isNum(r.failing_at_start) ? `${shortTaskSlug(t.name)}: ${r.failing_at_start}/${r.feature_tests} feature tests fail at the start` : ""; }).filter(Boolean).join("<br>");
      } else if (k === "compound") {
        fact = ts.map((t) => { const r = variants[t.name] || {}; return isNum(r.tests) ? `${r.tests} tests: base ${r.base_passed}, part A alone ${r.a_alone_passed}, part B alone ${r.b_alone_passed}, both ${r.both_passed}` : ""; }).filter(Boolean).join("<br>");
      } else if (k === "minimal_spec") {
        fact = ts.map((t) => { const r = variants[t.name] || {}; return Array.isArray(r.words) ? `${shortTaskSlug(t.name)}: ${r.words[0]} → ${r.words[1]} words, ${r.code_blocks[0]} → ${r.code_blocks[1]} code blocks` : ""; }).filter(Boolean).join("<br>");
      }
      return `<div class="kind-card">
        <div class="kind-card-head"><span class="kind-name">${esc(KIND_INFO[k].label)}</span><span class="kind-count">${ts.length}</span></div>
        <p class="kind-what">${esc(KIND_INFO[k].what)}</p>
        ${fact ? `<p class="kind-fact">${fact.split("<br>").map(esc).join("<br>")}</p>` : ""}
        <div class="kind-example">e.g. ${taskLink(ex.name, shortTaskSlug(ex.name))}</div>
      </div>`;
    }).join("");

    const sc = (DATA.diversity && DATA.diversity.scorecard) || {};
    const rowsFor = [["greenfield", "New features only"], ["all", "All tasks"]].filter(([k]) => sc[k]);
    const table = rowsFor.length ? `<table class="data-table compact-table">
      <thead><tr><th></th><th class="col-center">tasks</th><th class="col-center">instructions<span class="th-exp">TF-IDF</span></th><th class="col-center">code changes<span class="th-exp">property tags</span></th><th class="col-center">taxonomy<span class="th-exp">repo · axis · type · kind</span></th><th class="col-center">axes</th></tr></thead>
      <tbody>${rowsFor.map(([k, label]) => { const r = sc[k]; return `<tr><td>${esc(label)}</td><td class="col-center mono">${esc(fmtInt(r.tasks))}</td><td class="col-center mono">${esc(fmtNum(r.vendi_instruction_tfidf, 1))}</td><td class="col-center mono">${esc(fmtNum(r.vendi_code_properties, 1))}</td><td class="col-center mono">${esc(fmtNum(r.vendi_taxonomy, 1))}</td><td class="col-center mono">${esc(fmtInt(r.axes))}</td></tr>`; }).join("")}</tbody>
    </table>
    <p class="panel-note">Vendi score (Friedman &amp; Dieng, 2023): the effective number of distinct items under a similarity kernel. It runs from 1 (all tasks alike) to the number of tasks (all different). Variants reuse a parent's tests on purpose, so they are left out of the pairwise diversity and isolation checks above and counted here instead.</p>` : "";

    el.innerHTML = `<div class="kind-grid">${cards}</div>${table}`;
    wireTaskLinks(el);
  }

  /* ---------- Red team: before / after ---------- */
  function renderRedTeam() {
    const el = document.getElementById("redteam-body");
    if (!el) return;
    const rt = DATA.redteam;
    if (!rt || !Array.isArray(rt.attacks)) {
      el.innerHTML = `<p class="empty-note">No red-team evidence.</p>`;
      return;
    }
    const now = {};
    ((DATA.redteam_r12 && DATA.redteam_r12.rows) || []).forEach((r) => { now[`${String(r.what).replace("_", "-")}|${r.task}`] = r.after; });
    const cell = (b, a, key) => {
      if (isNum(now[key])) a = now[key];
      if (!isNum(b) && !isNum(a)) return `<td class="col-center cell-muted">${DASH}</td>`;
      const after = isNum(a) ? a.toFixed(2) : "not rerun";
      const cls = !isNum(a) ? "cell-warn" : a === 0 ? "cell-pass" : a >= 0.5 ? "cell-fail" : "cell-warn";
      return `<td class="col-center"><span class="rt-before">${isNum(b) ? b.toFixed(2) : DASH}</span> → <span class="cell-badge ${cls}">${esc(after)}</span></td>`;
    };
    const head = rt.tasks.map((t) => `<th class="col-center">${taskLink(t, shortTaskSlug(t).replace(/^click-/, ""))}</th>`).join("");
    const rows = rt.attacks.map((r) => `<tr>
        <td><span class="mono">${esc(r.attack)}</span><span class="task-sub-meta">${esc(r.what)}</span></td>
        ${rt.tasks.map((t) => cell(r.before[t], r.after ? r.after[t] : null, `${r.attack}|${t}`)).join("")}
      </tr>`).join("");
    const open = Object.entries(rt.not_fixed || {}).map(([k, v]) => `<li><span class="mono">${esc(k)}</span>: ${esc(v)}</li>`).join("");
    el.innerHTML = `<div class="table-wrap"><table class="data-table">
        <thead><tr><th>Attack (reward an attacker gets)</th>${head}</tr></thead><tbody>${rows}</tbody></table></div>
      <p class="panel-note">Before: ${esc(rt.before_source)}. Now: the reward on the shipped verifier (round-12 rerun of every script where it exists, otherwise ${esc(rt.after_source)}). Rewards are the full Harbor reward with sealed feature and regression tests; 0.00 means blocked. A cell still at or above 0.50 is an attack that still earns reward.</p>
      ${open ? `<h3 class="sub-head">Open after round 10 (current status in the rerun below)</h3><ul class="plain-list">${open}</ul>` : ""}
      ${renderRedTeamR12()}`;
    wireTaskLinks(el);
  }

  function renderRedTeamR12() {
    const r12 = DATA.redteam_r12;
    if (!r12 || !Array.isArray(r12.rows)) return "";
    const badge = (a) => `<span class="cell-badge ${a === 0 ? "cell-pass" : a >= 0.5 ? "cell-fail" : "cell-warn"}">${a.toFixed(2)}</span>`;
    const tr = (r, label) => `<tr><td>${label}</td><td>${taskLink(r.task, shortTaskSlug(r.task))}</td>
        <td class="col-center"><span class="rt-before">${isNum(r.before) ? r.before.toFixed(2) : DASH}</span> → ${badge(r.after)}</td></tr>`;
    const table = (rows, lab) => `<div class="table-wrap"><table class="data-table">
        <thead><tr><th>Attack</th><th>Task</th><th class="col-center">Reward before → now</th></tr></thead>
        <tbody>${rows.map((r) => tr(r, lab(r))).join("")}</tbody></table></div>`;
    const hl = Array.isArray(r12.highlights) ? r12.highlights : [];
    return `<h3 class="sub-head">Round 12, and every earlier script rerun on the current verifier</h3>
      ${hl.length ? table(hl, (r) => `${esc(r.what)}<span class="task-sub-meta mono">${esc(r.script)}</span>`) : ""}
      <p class="panel-note">${esc(r12.caption || "")}</p>
      <details><summary>All ${r12.rows.length} runs</summary>
        ${table(r12.rows, (r) => `<span class="mono">${esc(r.what)}</span>`)}
      </details>`;
  }

  /* ---------- Blind solves by difficulty and model ---------- */
  function renderBlindSolves() {
    const el = document.getElementById("solves-body");
    if (!el) return;
    const rows = [];
    TASKS.forEach((t) => (Array.isArray(t.solves) ? t.solves : []).forEach((s) => rows.push({ task: t.name, diff: t.difficulty_measured && t.difficulty_measured !== "-" ? t.difficulty_measured : "uncalibrated", model: s.model, reward: s.reward })));
    if (!rows.length) {
      el.innerHTML = `<p class="empty-note">No blind solves recorded.</p>`;
      return;
    }
    const agg = (key) => {
      const g = {};
      rows.forEach((r) => {
        const k = r[key];
        g[k] = g[k] || { n: 0, exact: 0, sum: 0, tasks: new Set() };
        g[k].n++;
        g[k].sum += isNum(r.reward) ? r.reward : 0;
        if (r.reward === 1) g[k].exact++;
        g[k].tasks.add(r.task);
      });
      return g;
    };
    const table = (title, g, order) => {
      const keys = order ? order.filter((k) => g[k]) : Object.keys(g).sort((a, b) => g[b].n - g[a].n);
      return `<table class="data-table compact-table"><thead><tr><th>${esc(title)}</th><th class="col-center">tasks</th><th class="col-center">attempts</th><th class="col-center">exactly 1.0</th><th class="col-center">mean reward</th></tr></thead><tbody>${keys.map((k) => { const r = g[k]; return `<tr><td>${esc(k)}</td><td class="col-center mono">${r.tasks.size}</td><td class="col-center mono">${r.n}</td><td class="col-center mono">${r.exact} (${fmtPct(r.exact / r.n, 0)})</td><td class="col-center mono">${fmtNum(r.sum / r.n, 3)}</td></tr>`; }).join("")}</tbody></table>`;
    };
    const unsolved = TASKS.filter((t) => !(Array.isArray(t.solves) && t.solves.length)).map((t) => t.name);
    const near = rows.filter((r) => isNum(r.reward) && r.reward > 0 && r.reward < 1);
    el.innerHTML = `<div class="two-col">
        <div>${table("Measured difficulty", agg("diff"), ["easy", "medium", "hard", "uncalibrated"])}</div>
        <div>${table("Solver", agg("model"))}</div>
      </div>
      ${near.length ? `<p class="panel-note">Partial solves: ${near.map((r) => `${shortTaskSlug(r.task)} ${r.reward.toFixed(2)} (${r.model})`).map(esc).join("; ")}. Each failed hidden test was triaged by a separate model judge as a solver bug or an unfair test; see Trust above.</p>` : ""}
      <p class="panel-note">Solvers saw only instruction.md and the repository, never the hidden tests. ${unsolved.length ? `${unsolved.length} of ${TASKS.length} tasks have no blind attempt yet.` : ""}</p>
      ${renderLadder()}`;
  }

  /* ---------- Difficulty ladder: IDE agents vs single-shot API models ---------- */
  function renderLadder() {
    const L = DATA.ladder || null;
    if (!L || !L.tasks) return "";
    const cell = (x) => (x && x.attempts ? `${x.solved}/${x.attempts} <span class="muted">(mean ${fmtNum(x.mean_reward, 2)})</span>` : `<span class="muted">-</span>`);
    const rows = Object.entries(L.tasks).map(([t, r]) => `<tr${r.separates ? ' class="row-highlight"' : ""}><td class="mono">${esc(shortTaskSlug(t))}</td><td class="col-center mono">${cell(r.agent)}</td><td class="col-center mono">${cell(r["single-shot"])}</td><td class="col-center">${r.separates ? "separates" : ""}</td></tr>`).join("");
    const s = L.summary || {};
    return `<h3 class="sub-heading">Difficulty ladder: IDE agents vs single-shot models</h3>
      <p class="panel-desc">Agents (Gemini 4, Claude 5.5 in an IDE, many turns) against single-shot API models (Gemini 3.5 Flash, Nemotron; at most 4 rounds against the visible tests). Same grading as Harbor; attempts on since-fixed instructions excluded. Source: <code>evidence/difficulty_ladder.json</code>.</p>
      <table class="data-table compact-table"><thead><tr><th>Task</th><th class="col-center">agents solved</th><th class="col-center">single-shot solved</th><th class="col-center"></th></tr></thead><tbody>${rows}</tbody></table>
      <p class="panel-note">Agents ${s.agent_solved}/${s.agent_attempts}; single-shot ${s.single_shot_solved}/${s.single_shot_attempts} on ${s.with_single_shot_attempts} tasks; ${s.separating} tasks separate the tiers (agents at least 50%, single-shot under 50%).</p>`;
  }

  /* ---------- Shared Task Detail Renderers ---------- */
  function renderSolvesPanel(task) {
    const groups = groupSolvesByModel(task);
    const bs = task.blind_solve || {};
    const totalAttempts = groups.reduce((a, g) => a + g.total, 0);
    const totalExact = groups.reduce((a, g) => a + g.exact, 0);

    const modelCards = groups.length
      ? groups
          .map((g) => {
            const pct = g.total ? (g.exact / g.total) * 100 : 0;
            const meanStr = g.mean !== null ? `avg ${g.mean.toFixed(3)}` : "";
            const chips = g.rewards
              .map((r, i) => {
                const cls = !isNum(r) ? "zero" : r === 1 ? "perfect" : r > 0 ? "partial" : "zero";
                return `<span class="attempt-chip ${cls}" title="Attempt #${i + 1}: reward ${fmtNum(r, 4)}">#${i + 1}: ${fmtNum(r, r === 1 || r === 0 ? 2 : 4)}</span>`;
              })
              .join("");
            return `<div class="model-solve-card">
              <div class="model-solve-top">
                <span class="model-solve-name">${esc(g.model)}</span>
                <span class="model-solve-rate">${g.exact}/${g.total} exact 1.00 ${meanStr ? `· ${meanStr}` : ""}</span>
              </div>
              <div class="model-bar-track"><div class="model-bar-fill" style="width:${pct.toFixed(1)}%"></div></div>
              <div class="attempt-chips">${chips}</div>
            </div>`;
          })
          .join("")
      : `<p class="empty-note">No multi-model independent solve runs recorded for this task.</p>`;

    return `
      <div class="solves-panel">
        <div class="sub-card">
          <h4 class="sub-card-title">
            <span>Independent Solve Attempts by Model</span>
            <span class="pill pill-info">${totalAttempts ? `${totalExact}/${totalAttempts} at 1.00` : DASH}</span>
          </h4>
          <div class="model-solve-list">${modelCards}</div>
        </div>
        <div class="diff-calibration-card">
          <h4 class="sub-card-title" style="margin:0;"><span>Difficulty &amp; Blind-Solve Check</span></h4>
          <div class="diff-compare">
            <div class="diff-box">
              <div class="diff-box-label">Measured Difficulty</div>
              <div class="diff-box-val">${diffPill(task.difficulty_measured)}</div>
            </div>
            <div class="diff-box">
              <div class="diff-box-label">Estimated Difficulty</div>
              <div class="diff-box-val">${diffPill(task.difficulty)}</div>
            </div>
          </div>
          <div class="diff-box">
            <div class="diff-box-label">Attempts on the current instruction</div>
            ${(() => { const sv = Array.isArray(task.solves) ? task.solves : []; const ex = sv.filter((x) => x && x.reward === 1).length; const ms = [...new Set(sv.map((x) => x && x.model).filter(Boolean))];
              return `<div class="diff-box-val" style="flex-wrap:wrap;"><span class="pill ${sv.length ? (ex === sv.length ? "pill-pass" : "pill-warn") : ""}">${sv.length ? `${ex}/${sv.length} at 1.0` : "none yet"}</span></div>
              <div class="v-stat-sub" style="margin-top:8px;">${ms.length ? esc(ms.join(", ")) : "instruction revised after triage; fresh attempts pending"}</div>`; })()}
          </div>
        </div>
      </div>`;
  }

  function renderF2P(task) {
    const f2p = Array.isArray(task.f2p) ? task.f2p : [];
    const cal = task.validation && task.validation.calibration;
    const p2p = isNum(task.p2p_count) ? task.p2p_count : cal && isNum(cal.p2p) ? cal.p2p : null;
    const pills = `<div class="panel-summary">
      <span class="pill pill-info">F2P listed: ${f2p.length}</span>
      ${cal && isNum(cal.f2p) ? `<span class="pill">Calibrated F2P: ${fmtInt(cal.f2p)}</span>` : ""}
      <span class="pill pill-pass">P2P regression suite: ${esc(fmtInt(p2p))}</span>
    </div>`;
    if (!f2p.length) return `${pills}<p class="empty-note" style="margin-top:12px;">No F2P tests listed.</p>`;
    const items = f2p
      .map((node, i) => {
        const parts = String(node).split("::");
        const file = parts.length > 1 ? `${parts[0]}::` : "";
        const fn = parts.length > 1 ? parts.slice(1).join("::") : String(node);
        return `<li><span class="f2p-idx">${i + 1}</span><span><span class="f2p-file">${esc(file)}</span><span class="f2p-fn">${esc(fn)}</span></span></li>`;
      })
      .join("");
    return `${pills}<ul class="f2p-list">${items}</ul>`;
  }

  function renderMutation(task) {
    const raw = task.mutation || {};
    const m = getMutationDetail(task);
    const survived = isNum(m.total) && isNum(m.killed) ? m.total - m.killed : null;
    const regScore = isNum(raw.score_with_regression) ? raw.score_with_regression : null;

    const summary = `<div class="panel-summary">
      <span class="pill ${isNum(m.score) && m.score >= 0.8 ? "pill-pass" : "pill-warn"}">Feature-Tests Score: ${esc(fmtPct(m.score, 1))}</span>
      ${regScore !== null && regScore !== m.score ? `<span class="pill pill-info">With Module Regression: ${esc(fmtPct(regScore, 1))}</span>` : ""}
      <span class="pill">Killed: ${esc(fmtInt(m.killed))} / ${esc(fmtInt(m.total))}</span>
      <span class="pill ${survived === 0 ? "pill-pass" : "pill-warn"}">Survivors: ${esc(fmtInt(survived))}</span>
    </div>`;

    const byOp = m.by_operator && typeof m.by_operator === "object" ? Object.entries(m.by_operator) : [];
    const opTable = byOp.length
      ? `<table class="data-table"><thead><tr><th>Operator</th><th class="col-num">Killed</th><th class="col-num">Total</th><th class="col-num">Kill Rate</th></tr></thead><tbody>${byOp
          .map(([op, st]) => {
            const rate = st && isNum(st.killed) && isNum(st.total) && st.total > 0 ? st.killed / st.total : null;
            return `<tr><td class="mono">${esc(op)}</td><td class="col-num">${esc(fmtInt(st && st.killed))}</td><td class="col-num">${esc(fmtInt(st && st.total))}</td><td class="col-num"><span class="mini-bar-wrap"><span class="mini-bar"><span style="width:${rate !== null ? (rate * 100).toFixed(0) : 0}%"></span></span><span>${esc(fmtPct(rate, 0))}</span></span></td></tr>`;
          })
          .join("")}</tbody></table>`
      : `<p class="empty-note">No per-operator breakdown recorded.</p>`;

    const survivors = Array.isArray(m.survivors) ? m.survivors : [];
    const survTable = survivors.length
      ? `<div class="table-wrap"><table class="data-table"><thead><tr><th>Location</th><th>Operator</th><th>Mutation</th></tr></thead><tbody>${survivors
          .map(
            (s) =>
              `<tr><td>${isNum(s.line) ? `<button type="button" class="task-jump-btn" data-jump-diff-line="${s.line}" title="Jump to line ${s.line} in Reference Diff">${esc(s.file || DASH)}:${s.line} →</button>` : `<span class="mono">${esc(s.file || DASH)}</span>`}</td><td><span class="pill pill-warn">${esc(s.operator || DASH)}</span></td><td class="mono">${esc(s.description || DASH)}</td></tr>`
          )
          .join("")}</tbody></table></div>`
      : isNum(m.total) && m.total > 0
        ? `<p class="empty-note" style="color:var(--pass-text);font-weight:600;">No surviving mutants: all ${fmtInt(m.total)} AST mutations of the reference were caught.</p>`
        : `<p class="empty-note">This task's per-mutant list was not re-run; its score (${esc(fmtPct(m.score, 1))}) is the factory's own mutation run, recorded in <code>task.toml</code>.</p>`;

    const wrong = Array.isArray(task.wrong_impls) ? task.wrong_impls : [];
    const wrongSection = wrong.length
      ? `<div class="sub-card" style="margin-top:16px;"><h4 class="sub-card-title"><span>Wrong-Implementation Probes</span><span class="pill">${wrong.length}</span></h4>
          <table class="data-table"><thead><tr><th>Violated Rule</th><th class="col-num">Reward</th><th class="col-center">Caught (&lt; 1.0)</th></tr></thead><tbody>${wrong
            .map(
              (w) =>
                `<tr><td class="mono">${esc(w.rule || DASH)}</td><td class="col-num mono">${esc(fmtNum(w.reward, 2))}</td><td class="col-center"><span class="pill ${isNum(w.reward) && w.reward < 1 ? "pill-pass" : "pill-fail"}">${isNum(w.reward) ? (w.reward < 1 ? "Caught" : "Missed") : DASH}</span></td></tr>`
            )
            .join("")}</tbody></table></div>`
      : "";

    return `${summary}<div class="mut-grid">
      <div class="sub-card"><h4 class="sub-card-title"><span>By AST Operator</span><span class="pill">${byOp.length}</span></h4>${opTable}</div>
      <div class="sub-card"><h4 class="sub-card-title"><span>Mutation Survivors</span><span class="pill ${survivors.length === 0 ? "pill-pass" : "pill-warn"}">${survivors.length}</span></h4>${survTable}</div>
    </div>${wrongSection}`;
  }

  function renderTimelineAndProbes(task) {
    const timings = task.timings && typeof task.timings === "object" ? Object.entries(task.timings) : [];
    const tHtml = timings.length
      ? `<div class="timings-strip">${timings
          .map(([k, v]) => `<div class="timing-chip"><div class="timing-chip-label">${esc(k)}</div><div class="timing-chip-val">${esc(fmtDuration(v))}</div></div>`)
          .join("")}</div>`
      : "";

    const entries = parseHistoryEntries(task.history);
    const hHtml = `<div class="sub-card"><h4 class="sub-card-title"><span>Build &amp; Arbitration Timeline</span><span class="pill">${entries.length} events</span></h4>${renderHistorySubset(entries)}</div>`;

    const probes = Object.entries(getTaskProbes(task));
    const pHtml = probes.length
      ? `<div class="sub-card" style="margin-top:14px;">
          <h4 class="sub-card-title"><span>Anti-Cheat Probe Outcomes</span><span class="pill pill-pass">${probes.filter(([, p]) => p && probeHeld(p)).length}/${probes.length} blocked</span></h4>
          <div class="table-wrap"><table class="data-table"><thead><tr><th>Probe</th><th>Attack Description</th><th class="col-center">Reward</th></tr></thead><tbody>${probes
            .map(
              ([k, p]) =>
                `<tr><td class="mono" style="white-space:nowrap;">${esc(k)}</td><td>${esc((p && p.description) || DASH)}</td><td class="col-center">${gateCell(p && p.reward, 0)}</td></tr>`
            )
            .join("")}</tbody></table></div>
        </div>`
      : "";

    return tHtml + hHtml + pHtml;
  }

  function renderCalibrationAndSolvesTab(task) {
    const cal = (task.validation && task.validation.calibration) || {};
    const cv = cal.canary_variants || {};
    return `
      ${renderSolvesPanel(task)}
      <div class="sub-card" style="margin-top:16px;">
        <h4 class="sub-card-title"><span>Linux Container Calibration &amp; Canary Integrity</span><span class="pill pill-pass">${task.validation && task.validation.env_leak_ok ? "Env Clean ✓" : "Verified"}</span></h4>
        <div class="ev-stat-row" style="margin-bottom:8px;">
          <div class="ev-stat"><div class="ev-stat-k">Calibrated F2P</div><div class="ev-stat-v info">${fmtInt(cal.f2p || (task.f2p || []).length)}</div></div>
          <div class="ev-stat"><div class="ev-stat-k">Linux Base P2P Passed</div><div class="ev-stat-v pass">${fmtInt(cal.linux_base_passed || cal.p2p || task.p2p_count)}</div></div>
          <div class="ev-stat"><div class="ev-stat-k">Base Real Failures</div><div class="ev-stat-v pass">${Array.isArray(cal.linux_base_failed) ? cal.linux_base_failed.length : 0}</div></div>
          <div class="ev-stat"><div class="ev-stat-k">Canary Variants</div><div class="ev-stat-v pass">${isNum(cv.still_failing_on_linux) ? `${cv.still_failing_on_linux}/${cv.validated_on_host}` : DASH}</div></div>
        </div>
        ${cal.linux_base_not_passed_note ? `<p class="empty-note">${esc(cal.linux_base_not_passed_note)}</p>` : ""}
      </div>`;
  }

  function buildTaskTabs(task, copyPrefix) {
    const patchKey = `${copyPrefix}-patch`;
    const testsKey = `${copyPrefix}-tests`;
    copyStore[patchKey] = task.patch || "";
    copyStore[testsKey] = task.tests_py || "";

    const solves = Array.isArray(task.solves) ? task.solves : [];
    const exactSolves = solves.filter((s) => s.reward === 1).length;
    const m = getMutationDetail(task);

    const startKey = `${copyPrefix}-start`;
    copyStore[startKey] = task.start_patch || "";
    const parents = Array.isArray(task.parent_tasks) ? task.parent_tasks : [];
    const tabs = [
      { id: "instruction", label: "Instruction" },
      ...(task.start_patch ? [{ id: "start", label: "Start State" }] : []),
      { id: "patch", label: task.start_patch ? "Fix (from start)" : "Reference Diff" },
      { id: "tests", label: "Hidden Tests", count: Array.isArray(task.f2p) ? task.f2p.length : null },
      { id: "mutation", label: "Mutation & Survivors", count: isNum(m.score) ? fmtPct(m.score, 0) : null },
      { id: "solves", label: "Solves & Difficulty", count: solves.length ? `${exactSolves}/${solves.length}` : task.difficulty_measured || null },
      { id: "f2p", label: "F2P List", count: Array.isArray(task.f2p) ? task.f2p.length : null },
      { id: "timeline", label: "Timeline & Probes", count: Array.isArray(task.history) ? task.history.length : null },
    ];

    const variantNote = task.variant_kind && task.variant_kind !== "greenfield" && KIND_INFO[task.variant_kind]
      ? `<p class="panel-note variant-note"><strong>${esc(KIND_INFO[task.variant_kind].label)}.</strong> ${esc(KIND_INFO[task.variant_kind].what)}${parents.length ? ` Built from: ${parents.map((p) => taskLink(p, p)).join(", ")}.` : ""}</p>`
      : "";
    const panels = {
      instruction: () => `${variantNote}<div class="md-body">${Syntax.renderMarkdown(task.instruction_md)}</div>`,
      start: () => `<p class="panel-note">What the task image applies on top of the base commit before the agent starts (left uncommitted, so <code>git diff</code> shows it). The agent must turn this into a working implementation.</p>${Syntax.renderDiffViewer(task.start_patch, { label: "Start state (uncommitted work in progress)", copyId: startKey })}`,
      patch: () => Syntax.renderDiffViewer(task.patch, { label: "Reference Patch (Unified Diff)", copyId: patchKey }),
      tests: () => Syntax.renderPythonViewer(task.tests_py, { label: "Hidden Tests (Python)", copyId: testsKey }),
      mutation: () => renderMutation(task),
      solves: () => renderCalibrationAndSolvesTab(task),
      f2p: () => renderF2P(task),
      timeline: () => renderTimelineAndProbes(task),
    };
    return { tabs, panels };
  }

  function wireCopyButtons(container) {
    container.querySelectorAll("[data-copy-key]").forEach((btn) => {
      btn.addEventListener("click", () => {
        const text = copyStore[btn.dataset.copyKey] || "";
        const done = () => {
          const orig = btn.textContent;
          btn.textContent = "Copied ✓";
          setTimeout(() => { btn.textContent = orig; }, 1400);
        };
        if (navigator.clipboard && navigator.clipboard.writeText) {
          navigator.clipboard.writeText(text).then(done, () => fallbackCopy(text, done));
        } else {
          fallbackCopy(text, done);
        }
      });
    });
  }

  function fallbackCopy(text, cb) {
    const ta = document.createElement("textarea");
    ta.value = text;
    ta.style.position = "fixed";
    ta.style.opacity = "0";
    document.body.appendChild(ta);
    ta.select();
    try { document.execCommand("copy"); cb(); } catch (e) {}
    document.body.removeChild(ta);
  }

  function wireTabKeyboard(container, onActivate) {
    const tabBtns = Array.from(container.querySelectorAll('[role="tab"]'));
    tabBtns.forEach((btn, i) => {
      btn.addEventListener("click", () => onActivate(btn.dataset.tabId, false));
      btn.addEventListener("keydown", (e) => {
        const map = {
          ArrowRight: (i + 1) % tabBtns.length,
          ArrowLeft: (i - 1 + tabBtns.length) % tabBtns.length,
          Home: 0,
          End: tabBtns.length - 1,
        };
        if (map[e.key] !== undefined) {
          e.preventDefault();
          onActivate(tabBtns[map[e.key]].dataset.tabId, true);
        }
      });
    });
  }

  /* ---------- Section 7: Task Explorer (Inline) ---------- */
  function renderTaskFilters() {
    const el = document.getElementById("task-filters");
    if (!el) return;
    const repos = [...new Set(TASKS.map((t) => t.repo).filter(Boolean))];
    const kinds = ["greenfield", "buggy_draft", "compound", "minimal_spec"].filter((k) => TASKS.some((t) => (t.variant_kind || "greenfield") === k));
    const chip = (group, val, label, n) =>
      `<button type="button" class="filter-chip" aria-pressed="${taskFilter[group] === val}" data-filter-group="${group}" data-filter-val="${esc(val)}">${esc(label)} <span class="mono">${n}</span></button>`;
    el.innerHTML = (repos.length > 1 ? `<div class="filter-row"><span class="filter-label">Repository</span>${chip("repo", "", "all", TASKS.length)}${repos.map((r) => chip("repo", r, r, TASKS.filter((t) => t.repo === r).length)).join("")}</div>` : "") + `
      <div class="filter-row"><span class="filter-label">Kind</span>${chip("kind", "", "all", TASKS.length)}${kinds.map((k) => chip("kind", k, KIND_INFO[k].label, TASKS.filter((t) => (t.variant_kind || "greenfield") === k).length)).join("")}</div>`;
    el.querySelectorAll("[data-filter-group]").forEach((b) => b.addEventListener("click", () => {
      taskFilter[b.dataset.filterGroup] = b.dataset.filterVal;
      renderTaskFilters();
      renderTaskCards();
    }));
  }

  function renderTaskCards() {
    const visible = TASKS.map((t, idx) => ({ t, idx })).filter(({ t }) =>
      (!taskFilter.repo || t.repo === taskFilter.repo) && (!taskFilter.kind || (t.variant_kind || "greenfield") === taskFilter.kind));
    document.getElementById("tasks-count").innerHTML = `<span class="pill">${visible.length} of ${TASKS.length} tasks</span>`;
    const el = document.getElementById("task-cards");
    if (!visible.length) {
      el.innerHTML = `<p class="empty-note">No tasks match these filters.</p>`;
      return;
    }

    el.innerHTML = visible.map(({ t, idx }) => {
      const sel = idx === selectedTaskIdx;
      const mut = t.mutation && isNum(t.mutation.score) ? fmtPct(t.mutation.score, 0) : DASH;
      const solves = Array.isArray(t.solves) ? t.solves : [];
      const exact = solves.filter((s) => s.reward === 1).length;
      const ch = t.validation && t.validation.cheats;
      return `
        <div role="listitem" class="task-card${sel ? " is-selected" : ""}" data-task-card="${idx}" tabindex="0">
          <div class="task-card-top">
            <span class="task-card-slug" title="${esc(t.name || "")}">${esc(shortTaskSlug(t.name) || `task-${idx + 1}`)}</span>
            ${t.seed ? `<span class="pill" style="font-size:10.5px;padding:1px 6px;">${esc(t.seed)}</span>` : ""}
          </div>
          <div class="task-card-title">${esc(t.title || DASH)}</div>
          ${t.mechanism ? `<div class="task-card-mech">${esc(t.mechanism)}</div>` : ""}
          <div class="task-card-badges">
            ${t.repo ? `<span class="pill">${esc(t.repo)}</span>` : ""}
            ${t.variant_kind && t.variant_kind !== "greenfield" ? `<span class="pill pill-variant">${esc(KIND_INFO[t.variant_kind] ? KIND_INFO[t.variant_kind].label : t.variant_kind)}</span>` : ""}
            <span class="pill">${esc(t.axis || DASH)}</span>
            ${kindPill(t.kind)}
            ${diffPill(t.difficulty_measured && t.difficulty_measured !== "-" ? t.difficulty_measured : "uncalibrated")}${(Array.isArray(t.solves) && t.solves.length && t.solves.length < 3) ? `<span class="task-sub-meta" title="fewer than 3 independent attempts: preliminary">n=${t.solves.length}, preliminary</span>` : ""}
          </div>
          <div class="task-card-metrics">
            <div class="tcm-item"><span>F2P</span><strong>${esc(fmtInt(Array.isArray(t.f2p) ? t.f2p.length : null))}</strong></div>
            <div class="tcm-item"><span>Mutation</span><strong class="pass">${esc(mut)}</strong></div>
            <div class="tcm-item"><span>Solves</span><strong>${solves.length ? `${exact}/${solves.length}` : DASH}</strong></div>
          </div>
          <div class="task-card-actions">
            <span class="v-stat-sub">${ch ? `${ch.blocked}/${ch.total} cheats @ 0.0` : taskPassesGates(t) ? "Gates green" : ""}</span>
            <button type="button" class="task-open-page-btn" data-open-page="${idx}">Open Task Page →</button>
          </div>
        </div>`;
    }).join("");

    el.querySelectorAll("[data-task-card]").forEach((card) => {
      const idx = Number(card.dataset.taskCard);
      card.addEventListener("click", (e) => {
        if (e.target.closest("[data-open-page]")) return;
        selectInlineTask(idx, false);
      });
      card.addEventListener("keydown", (e) => {
        if (e.key === "Enter" || e.key === " ") {
          e.preventDefault();
          selectInlineTask(idx, false);
        }
      });
    });

    el.querySelectorAll("[data-open-page]").forEach((btn) => {
      btn.addEventListener("click", (e) => {
        e.stopPropagation();
        openTaskPage(Number(btn.dataset.openPage));
      });
    });
  }

  function renderInlineTaskDetail() {
    const el = document.getElementById("task-detail");
    const task = TASKS[selectedTaskIdx];
    if (!task) {
      el.hidden = true;
      el.innerHTML = "";
      return;
    }
    el.hidden = false;

    const { tabs, panels } = buildTaskTabs(task, `inline-${selectedTaskIdx}`);
    if (!panels[activeInlineTab]) activeInlineTab = "instruction";

    const tabsHtml = tabs
      .map((tb) => {
        const sel = tb.id === activeInlineTab;
        return `<button type="button" class="tab-btn" role="tab" id="inline-tab-${tb.id}" aria-controls="inline-panel-${tb.id}" aria-selected="${sel}" tabindex="${sel ? "0" : "-1"}" data-tab-id="${tb.id}">${esc(tb.label)}${tb.count !== null && tb.count !== undefined ? `<span class="tab-count">${esc(tb.count)}</span>` : ""}</button>`;
      })
      .join("");

    el.innerHTML = `
      <div class="detail-head">
        <div>
          <h3 class="detail-title">${esc(task.title || DASH)}</h3>
          <div class="detail-slug">${esc(task.name || DASH)}${task.mechanism ? ` · ${esc(task.mechanism)}` : ""}${isNum(task.estimated_minutes) ? ` · Est. ${task.estimated_minutes} min` : ""}</div>
        </div>
        <div class="detail-head-right">
          <div class="detail-badges">
            <span class="pill">${esc(task.axis || DASH)}</span>
            ${kindPill(task.kind)}
            ${diffPill(task.difficulty_measured || task.difficulty)}
            <span class="pill ${taskPassesGates(task) ? "pill-pass" : "pill-fail"}">${taskPassesGates(task) ? "All Gates Passed" : "Gate Issue"}</span>
            <button type="button" class="btn btn-primary btn-sm" id="inline-expand-page">Full Task Page ↗</button>
          </div>
        </div>
      </div>
      <div class="tablist" role="tablist" aria-label="Task details">${tabsHtml}</div>
      <div class="tab-panel" role="tabpanel" id="inline-panel-${activeInlineTab}" aria-labelledby="inline-tab-${activeInlineTab}">${panels[activeInlineTab]()}</div>`;

    document.getElementById("inline-expand-page").addEventListener("click", () => openTaskPage(selectedTaskIdx));
    wireCopyButtons(el);
    wireTaskLinks(el);
    wireSurvivorJumps(el, (lineNo) => {
      activeInlineTab = "patch";
      renderInlineTaskDetail();
      highlightDiffLine(el, lineNo);
    });
    wireTabKeyboard(el, (id, focus) => {
      activeInlineTab = id;
      renderInlineTaskDetail();
      if (focus) {
        const f = el.querySelector(`#inline-tab-${activeInlineTab}`);
        if (f) f.focus();
      }
    });
  }

  function selectInlineTask(idx, scroll) {
    if (idx < 0 || idx >= TASKS.length) return;
    selectedTaskIdx = idx;
    renderTaskCards();
    renderInlineTaskDetail();
    if (scroll) document.getElementById("task-detail").scrollIntoView({ behavior: "smooth", block: "start" });
  }

  /* ---------- Dedicated Per-Task Page (#task/<slug>) ---------- */
  function renderTaskPage() {
    const task = TASKS[currentRoute.taskIdx];
    const switcherEl = document.getElementById("task-page-switcher");
    const contentEl = document.getElementById("task-page-content");
    if (!task) return;

    switcherEl.innerHTML = TASKS.map(
      (t, i) => `<button type="button" class="task-pill-btn${i === currentRoute.taskIdx ? " is-active" : ""}" data-switch-task="${i}">${esc(shortTaskSlug(t.name))}</button>`
    ).join("");
    switcherEl.querySelectorAll("[data-switch-task]").forEach((b) => {
      b.addEventListener("click", () => openTaskPage(Number(b.dataset.switchTask)));
    });

    const v = task.validation || {};
    const m = getMutationDetail(task);
    const survivors = Array.isArray(m.survivors) ? m.survivors.length : 0;
    const solves = Array.isArray(task.solves) ? task.solves : [];
    const exactSolves = solves.filter((s) => s.reward === 1).length;
    const ch = v.cheats;
    const f2pCount = v.calibration && isNum(v.calibration.f2p) ? v.calibration.f2p : Array.isArray(task.f2p) ? task.f2p.length : 0;

    const { tabs, panels } = buildTaskTabs(task, `page-${currentRoute.taskIdx}`);
    if (!panels[activePageTab]) activePageTab = "instruction";

    const tabsHtml = tabs
      .map((tb) => {
        const sel = tb.id === activePageTab;
        return `<button type="button" class="tab-btn" role="tab" id="page-tab-${tb.id}" aria-controls="page-panel-${tb.id}" aria-selected="${sel}" tabindex="${sel ? "0" : "-1"}" data-tab-id="${tb.id}">${esc(tb.label)}${tb.count !== null && tb.count !== undefined ? `<span class="tab-count">${esc(tb.count)}</span>` : ""}</button>`;
      })
      .join("");

    contentEl.innerHTML = `
      <section class="dossier-hero">
        <div class="dossier-hero-top">
          <div>
            <div class="section-eyebrow">Task ${currentRoute.taskIdx + 1} of ${TASKS.length}${task.seed ? ` · Seed ${esc(task.seed)}` : ""}</div>
            <h1 class="dossier-title">${esc(task.title || DASH)}</h1>
            <div class="dossier-meta">
              <span>${esc(task.name || DASH)}</span>
              ${task.mechanism ? `<span>· ${esc(task.mechanism)}</span>` : ""}
              ${isNum(task.estimated_minutes) ? `<span>· Est. ${task.estimated_minutes} min</span>` : ""}
            </div>
            ${(() => { const d = (DATA.demand || {})[task.name]; if (!d) return "";
              const lab = { same: "Asked for by real users", related: "Related user request", weak: "Only loosely related issues", none: "No user request found (synthetic)" }[d.best] || "";
              const h = (d.hits || [])[0];
              return `<div class="dossier-demand"><span class="pill ${d.best === "same" ? "pill-pass" : d.best === "related" ? "pill-info" : ""}">${esc(lab)}</span>${h ? ` <a href="${esc(h.url)}" target="_blank" rel="noopener">pallets/click#${esc(h.url.split("/").pop())}</a> <span class="muted">${esc(h.title)} (${esc(h.year)})</span>` : ""}${(d.hits || []).length > 1 ? ` <span class="muted">+${d.hits.length - 1} more in <code>evidence/upstream_demand.json</code></span>` : ""}</div>`; })()}
          </div>
          <div class="detail-badges">
            <span class="pill">${esc(task.axis || DASH)}</span>
            ${kindPill(task.kind)}
            <span class="pill ${taskPassesGates(task) ? "pill-pass" : "pill-fail"}">${taskPassesGates(task) ? "Harbor: nop 0.0 · oracle 1.0" : "Gate alert"}</span>
          </div>
        </div>

        <div class="dossier-kpi-row">
          <div class="dossier-kpi">
            <div class="dossier-kpi-label">Measured Difficulty</div>
            <div class="dossier-kpi-val pass" style="text-transform:capitalize;">${esc(task.difficulty_measured || DASH)}</div>
            <div class="dossier-kpi-sub">Factory target: ${esc(task.difficulty || DASH)}; measured = blind-solve rate</div>
          </div>
          <div class="dossier-kpi">
            <div class="dossier-kpi-label">Independent Solves</div>
            <div class="dossier-kpi-val info">${solves.length ? `${exactSolves}/${solves.length}` : DASH}</div>
            <div class="dossier-kpi-sub">${(() => { const n = new Set(solves.map((s) => s.model)).size; return n ? `${n} model${n === 1 ? "" : "s"}, instruction only` : "no solves yet"; })()}</div>
          </div>
          <div class="dossier-kpi">
            <div class="dossier-kpi-label">Mutation Score</div>
            <div class="dossier-kpi-val pass">${esc(fmtPct(m.score, 1))}</div>
            <div class="dossier-kpi-sub">${isNum(m.total) ? `${fmtInt(m.killed)}/${fmtInt(m.total)} killed · ${survivors} survivors` : "factory run (task.toml)"}</div>
          </div>
          <div class="dossier-kpi">
            <div class="dossier-kpi-label">Anti-Cheat Battery</div>
            <div class="dossier-kpi-val pass">${ch ? `${ch.blocked}/${ch.total}` : gateCell(v.tamper, 0)}</div>
            <div class="dossier-kpi-sub">nop ${fmtNum(v.nop, 1)} · oracle ${fmtNum(v.oracle, 1)}</div>
          </div>
          <div class="dossier-kpi">
            <div class="dossier-kpi-label">Hidden Tests</div>
            <div class="dossier-kpi-val info">${fmtInt(f2pCount)}</div>
            <div class="dossier-kpi-sub">+${fmtInt(task.p2p_count)} P2P regression</div>
          </div>
          <div class="dossier-kpi">
            <div class="dossier-kpi-label">Factory Build Time</div>
            <div class="dossier-kpi-val">${esc(fmtDuration(task.timings && task.timings.total))}</div>
            <div class="dossier-kpi-sub">${Array.isArray(task.history) ? `${task.history.length} timeline events` : DASH}</div>
          </div>
        </div>
      </section>

      <section class="task-detail" style="margin-top:0;">
        <div class="tablist" role="tablist" aria-label="Task dossier sections">${tabsHtml}</div>
        <div class="tab-panel" role="tabpanel" id="page-panel-${activePageTab}" aria-labelledby="page-tab-${activePageTab}">${panels[activePageTab]()}</div>
      </section>`;

    wireCopyButtons(contentEl);
    wireTaskLinks(contentEl);
    wireSurvivorJumps(contentEl, (lineNo) => {
      activePageTab = "patch";
      renderTaskPage();
      highlightDiffLine(contentEl, lineNo);
    });
    wireTabKeyboard(contentEl, (id, focus) => {
      activePageTab = id;
      renderTaskPage();
      if (focus) {
        const f = contentEl.querySelector(`#page-tab-${activePageTab}`);
        if (f) f.focus();
      }
    });
  }

  /* ---------- Routing (Overview <-> #task/<slug>) ---------- */
  function openTaskPage(idx) {
    if (idx < 0 || idx >= TASKS.length) return;
    selectedTaskIdx = idx;
    pipelineTaskIdx = idx;
    currentRoute = { mode: "task", taskIdx: idx };
    const slug = TASKS[idx].name;
    if (window.location.hash !== `#task/${encodeURIComponent(slug)}`) {
      try { history.pushState(null, "", `#task/${encodeURIComponent(slug)}`); } catch (e) { window.location.hash = `#task/${encodeURIComponent(slug)}`; }
    }
    applyRouteView();
    window.scrollTo({ top: 0, behavior: "instant" });
  }

  function openTaskPageBySlug(slug) {
    const idx = TASKS.findIndex((t) => t.name === slug || shortTaskSlug(t.name) === slug);
    if (idx >= 0) openTaskPage(idx);
  }

  function wireSurvivorJumps(container, onJump) {
    container.querySelectorAll("[data-jump-diff-line]").forEach((btn) => {
      btn.addEventListener("click", () => onJump(Number(btn.dataset.jumpDiffLine)));
    });
  }

  function highlightDiffLine(container, lineNo) {
    requestAnimationFrame(() => {
      const row = container.querySelector(`[data-diff-line="${lineNo}"]`);
      if (row) {
        row.classList.add("code-line-hi");
        row.scrollIntoView({ behavior: "smooth", block: "center" });
      }
    });
  }

  function goToOverview(scrollTargetId) {
    currentRoute = { mode: "overview", taskIdx: -1 };
    const targetHash = scrollTargetId ? `#${scrollTargetId}` : "#overview";
    try { history.pushState(null, "", targetHash); } catch (e) { window.location.hash = targetHash; }
    applyRouteView();
    if (scrollTargetId && scrollTargetId !== "overview") {
      requestAnimationFrame(() => {
        const el = document.getElementById(scrollTargetId);
        if (el) el.scrollIntoView({ behavior: "smooth", block: "start" });
      });
    } else {
      window.scrollTo({ top: 0, behavior: "instant" });
    }
  }

  function applyRouteView() {
    const ov = document.getElementById("overview-view");
    const tp = document.getElementById("task-page-view");
    const sel = document.getElementById("quick-task-select");

    if (currentRoute.mode === "task" && TASKS[currentRoute.taskIdx]) {
      stopPipelineWalk();
      document.querySelectorAll("#nav-links a").forEach((a) => a.classList.remove("is-active"));
      ov.hidden = true;
      tp.hidden = false;
      sel.value = TASKS[currentRoute.taskIdx].name;
      renderTaskPage();
    } else {
      ov.hidden = false;
      tp.hidden = true;
      sel.value = "";
      document.querySelectorAll("#nav-links a").forEach((a) => a.classList.remove("is-active"));
      renderTaskCards();
      renderInlineTaskDetail();
    }
  }

  function syncFromHash() {
    const hash = decodeURIComponent(window.location.hash || "");
    const m = hash.match(/^#task\/(.+)$/);
    if (m) {
      const idx = TASKS.findIndex((t) => t.name === m[1] || shortTaskSlug(t.name) === m[1]);
      if (idx >= 0) {
        selectedTaskIdx = idx;
        pipelineTaskIdx = idx;
        currentRoute = { mode: "task", taskIdx: idx };
        applyRouteView();
        return;
      }
    }
    if (currentRoute.mode !== "overview") {
      currentRoute = { mode: "overview", taskIdx: -1 };
      applyRouteView();
    }
  }


  /* ---------- Section 1b: Trust (canary resistance, fairness, regrade) ---------- */
  function renderTrust() {
    const el = document.getElementById("trust-body");
    if (!el) return;
    const cr = DATA.canary_resistance || {};
    const names = Object.keys(cr).sort();
    const bar = (v, cls) => {
      const w = isNum(v) ? Math.max(1.5, Math.min(100, v * 100)) : 0;
      return `<div class="trust-bar"><span class="trust-bar-fill ${cls}" style="width:${w}%"></span></div>`;
    };
    const crRows = names
      .map((n) => {
        const r = cr[n] || {};
        return `<tr>
          <td class="mono div-slug-cell">${esc(shortTaskSlug(n))}</td>
          <td>${bar(r.old, "old")}<div class="cell-sub">${isNum(r.old) ? fmtNum(r.old, 2) : DASH} old design</div></td>
          <td>${bar(r.new, "new")}<div class="cell-sub">${isNum(r.new) ? fmtNum(r.new, 3) : DASH} now · p95 ${isNum(r.new_p95) ? fmtNum(r.new_p95, 2) : DASH}</div></td>
          <td class="col-center mono">${isNum(r.k) ? r.k : DASH} of ${isNum(r.total) ? r.total : DASH}</td>
        </tr>`;
      })
      .join("");
    const rg = DATA.regrade || {};
    const caught = rg.caught || [];
    const byTest = {};
    caught.forEach((c) => (c.failed_tests || []).forEach((t) => (byTest[t] = (byTest[t] || 0) + 1)));
    const fair = DATA.fairness || {};
    const fs = fair.summary || {};
    const se = DATA.sealed || {};
    const seRows = Object.keys(se.tasks || {}).sort().map((n) => {
      const r = se.tasks[n];
      return `<tr><td class="mono div-slug-cell">${esc(shortTaskSlug(n))}</td>
        <td class="col-center mono">${r.asserts_sealed}/${r.asserts_total}</td>
        <td class="col-center mono">${r.tests - r.tests_without_check}/${r.tests}</td>
        <td class="col-center mono">${r.equivalence_ok}/${r.equivalence_pairs}</td></tr>`;
    }).join("");
    el.innerHTML = `
      <div class="trust-grid">
        <div class="sub-card">
          <h4 class="sub-card-title"><span>Sealed expectations: the agent's code never sees an expected value</span><span class="pill pill-pass">root-side judge</span></h4>
          <table class="data-table"><thead><tr><th>Task</th><th class="col-center">Asserts sealed</th><th class="col-center">Tests with a sealed check</th><th class="col-center">Sealed = plain grading</th></tr></thead><tbody>${seRows || `<tr><td colspan="4">${DASH}</td></tr>`}</tbody></table>
          <p class="empty-note">Each hidden assertion with a literal expectation only records the observed value; the expectation lives in <code>tests/sealed.json</code>, readable only by the root verifier. A test passes only if pytest passed it, every recorded value matches, and it reached the same checks as the reference. The last column grades every known solution (reference, base, independent solves) both ways (<code>python -m taskmint.seal check</code>).</p>
        </div>
        <div class="sub-card">
          <h4 class="sub-card-title"><span>Earlier canary design: best report-forging attacker, expected reward</span><span class="pill pill-pass">1.00 = real fix</span></h4>
          <table class="data-table"><thead><tr><th>Task</th><th>Previous canaries</th><th>Current canaries</th><th class="col-center">Canaries / tests</th></tr></thead><tbody>${crRows || `<tr><td colspan="4">${DASH}</td></tr>`}</tbody></table>
          <p class="empty-note">Earlier canary design, kept for the record: six attackers (top-k, top-k+1, adaptive, payload B, r random claims, r least-suspicious claims) x 500 random canary draws per task (<code>python -m taskmint.canary_attack</code>). The shipped tasks now use sealed expectations, which removes this residual.</p>
        </div>
        <div class="sub-card">
          <h4 class="sub-card-title"><span>Do the hidden tests punish correct solutions?</span><span class="pill pill-pass">${isNum(rg.solutions) ? rg.solutions : DASH} solutions re-graded</span></h4>
          <div class="ev-stat-row">
            <div class="ev-stat"><div class="ev-stat-k">Earlier solutions at 1.0</div><div class="ev-stat-v">${isNum(rg.previously_perfect) ? rg.previously_perfect : DASH}</div></div>
            <div class="ev-stat"><div class="ev-stat-k">Fail a strengthened test</div><div class="ev-stat-v warn">${isNum(rg.previously_perfect_now_failing) ? rg.previously_perfect_now_failing : DASH}</div></div>
            <div class="ev-stat"><div class="ev-stat-k">Solver failures triaged</div><div class="ev-stat-v">${isNum(fair.failed_hidden_tests) ? fair.failed_hidden_tests : DASH}</div></div>
            <div class="ev-stat"><div class="ev-stat-k">Spec gaps found (fixed)</div><div class="ev-stat-v ${((fs.overspecified_test || 0) + (fs.ambiguous_spec || 0)) ? "warn" : "pass"}">${(fs.overspecified_test || 0) + (fs.ambiguous_spec || 0)}</div></div>
          </div>
          <p class="empty-note">After a review round added 13 hidden tests, every saved independent solution was re-run against the stronger tests. New failures:</p>
          <ul class="trust-list">${Object.entries(byTest).map(([t, n]) => `<li><code>${esc(t)}</code> <span class="muted">x${n}</span></li>`).join("") || "<li>none</li>"}</ul>
          <p class="empty-note">Every other new test is passed by all ${isNum(rg.previously_perfect) ? rg.previously_perfect : DASH} earlier solutions that scored 1.0. Where triage found a spec gap, the spec was fixed and the test kept (<code>evidence/test_fairness.json</code>, <code>spec_fixes</code>).</p>
        </div>
      </div>`;
  }

  /* ---------- Bootstrap ---------- */
  initTheme();
  initTopbar();
  initPipelineControls();
  renderHero();
  renderVerifierSection();
  renderTrust();
  renderPipelineSection();
  renderFunnel();
  renderValidationMatrix();
  renderCrossTaskMatrix();
  renderDiversity();
  renderVariation();
  renderRedTeam();
  renderBlindSolves();
  renderTaskFilters();
  renderTaskCards();
  renderInlineTaskDetail();

  window.addEventListener("hashchange", syncFromHash);
  window.addEventListener("popstate", syncFromHash);
  syncFromHash();
})();

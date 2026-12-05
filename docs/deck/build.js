// TaskMint submission deck (Innodata AI Hackathon, Track 1). Numbers come from deck_data.json,
// which is generated from the repository's evidence files (make_data.py).
const pptxgen = require("pptxgenjs");
const fs = require("fs");
const path = require("path");
const React = require("react");
const ReactDOMServer = require("react-dom/server");
const sharp = require("sharp");
const fa = require("react-icons/fa6");
const { applyTheme } = require(process.env.PPTX_SKILL + "/scripts/apply_theme.js");

const D = JSON.parse(fs.readFileSync(path.join(__dirname, "deck_data.json"), "utf8"));

const THEME = {
  name: "TaskMint",
  headFontFace: "Calibri",
  bodyFontFace: "Calibri",
  colors: {
    dk1: "14241E", lt1: "FFFFFF", dk2: "0E3B2E", lt2: "EEF6F2",
    accent1: "1F9D6B", accent2: "0E3B2E", accent3: "F2A541", accent4: "5B6B66",
    accent5: "C8E6D8", accent6: "D9534F", hlink: "1F9D6B", folHlink: "0E3B2E",
  },
};
const HEX = THEME.colors;

async function icon(Comp, color, size = 256) {
  const svg = ReactDOMServer.renderToStaticMarkup(React.createElement(Comp, { color: "#" + color, size: String(size) }));
  const buf = await sharp(Buffer.from(svg)).png().toBuffer();
  return "image/png;base64," + buf.toString("base64");
}

(async () => {
  const pres = new pptxgen();
  pres.layout = "LAYOUT_16x9"; // 10 x 5.625
  pres.title = "TaskMint: verified coding-task factory";
  pres.theme = { headFontFace: THEME.headFontFace, bodyFontFace: THEME.bodyFontFace };
  const C = pres.SchemeColor;

  // ---------- layouts
  pres.defineSlideMaster({
    title: "DARK_TITLE",
    background: { color: C.text2 },
    objects: [
      { placeholder: { options: { name: "title", type: "title", x: 0.6, y: 1.55, w: 8.8, h: 1.1, fontSize: 48, bold: true, color: C.background1, valign: "bottom", margin: 0 }, text: "" } },
      { placeholder: { options: { name: "body", type: "body", x: 0.6, y: 2.75, w: 8.4, h: 1.0, fontSize: 20, color: C.accent5, valign: "top", margin: 0 }, text: "" } },
    ],
  });
  pres.defineSlideMaster({
    title: "CONTENT",
    background: { color: C.background1 },
    margin: [0.5, 0.5, 0.5, 0.5],
    objects: [
      { placeholder: { options: { name: "title", type: "title", x: 0.5, y: 0.3, w: 9.0, h: 0.7, fontSize: 30, bold: true, color: C.text2, valign: "middle", margin: 0 }, text: "" } },
      { text: { text: "TaskMint · Innodata AI Hackathon · Track 1", options: { x: 0.5, y: 5.25, w: 6, h: 0.25, fontSize: 10, color: C.accent4, margin: 0 } } },
    ],
    slideNumber: { x: 9.1, y: 5.25, w: 0.4, h: 0.25, fontSize: 10, color: C.accent4 },
  });

  const card = (s, x, y, w, h, fill = C.background2) =>
    s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x, y, w, h, fill: { color: fill }, line: { color: fill }, rectRadius: 0.08 });
  const txt = (s, text, o) => s.addText(text, { isTextBox: true, margin: 0, fontSize: 14, color: C.text1, valign: "top", ...o });

  const ic = {
    ban: await icon(fa.FaBan, HEX.accent6), copy: await icon(fa.FaClone, HEX.accent6),
    weak: await icon(fa.FaFeather, HEX.accent6), mask: await icon(fa.FaMask, HEX.accent6),
    check: await icon(fa.FaCircleCheck, HEX.accent1), flask: await icon(fa.FaFlask, HEX.accent1),
    shield: await icon(fa.FaShieldHalved, HEX.accent1), eye: await icon(fa.FaEyeSlash, HEX.accent1),
    bug: await icon(fa.FaBug, HEX.accent1), code: await icon(fa.FaCodeBranch, HEX.accent1),
    box: await icon(fa.FaBoxOpen, HEX.lt1), docker: await icon(fa.FaDocker, HEX.lt1),
    user: await icon(fa.FaUserCheck, HEX.accent1), github: await icon(fa.FaGithub, HEX.dk2),
  };

  // ---------- 1. title
  pres.addSection({ title: "Intro" });
  let s = pres.addSlide({ masterName: "DARK_TITLE", sectionTitle: "Intro" });
  s.addText("TaskMint", { placeholder: "title" });
  s.addText("Turns a real repository into feature-development tasks for AI coding agents, and proves every task is real, fair and un-gameable", { placeholder: "body" });
  txt(s, [
    { text: "Team: ", options: { bold: true } }, { text: D.team, options: { breakLine: true } },
    { text: "Problem statement: ", options: { bold: true } }, { text: "Track 1, Coding Task Factory (Harbor)", options: { breakLine: true } },
    { text: "Team leader: ", options: { bold: true } }, { text: D.leader },
  ], { x: 0.6, y: 4.1, w: 8.8, h: 1.0, fontSize: 14, color: C.background1, objectName: "team" });
  s.addNotes("TaskMint is a factory for Harbor coding tasks built on pallets/click.");

  // ---------- 2. problem
  pres.addSection({ title: "Idea" });
  s = pres.addSlide({ masterName: "CONTENT", sectionTitle: "Idea" });
  s.addText("Generated coding tasks fail in four quiet ways", { placeholder: "title" });
  const probs = [
    [ic.copy, "Not actually new", "The \"feature\" already exists in the library, or in its next release"],
    [ic.ban, "Only one right answer", "Tests copy the reference design, so a different correct solution fails"],
    [ic.weak, "Weak tests", "A broken implementation still scores full reward"],
    [ic.mask, "Gameable verifier", "An agent rewrites conftest.py or the tests and passes without coding"],
  ];
  probs.forEach(([im, h, b], i) => {
    const x = 0.5 + (i % 2) * 4.6, y = 1.25 + Math.floor(i / 2) * 1.9;
    card(s, x, y, 4.4, 1.7);
    s.addImage({ data: im, x: x + 0.25, y: y + 0.3, w: 0.5, h: 0.5 });
    txt(s, h, { x: x + 0.95, y: y + 0.25, w: 3.25, h: 0.4, fontSize: 18, bold: true, color: C.text2 });
    txt(s, b, { x: x + 0.95, y: y + 0.7, w: 3.25, h: 0.85, fontSize: 14 });
  });
  s.addNotes("Manual benchmark creation is slow; naive LLM generation produces tasks that look right but measure nothing.");

  // ---------- 3. USP
  s = pres.addSlide({ masterName: "CONTENT", sectionTitle: "Idea" });
  s.addText("Our USP: every claim a task makes is executed", { placeholder: "title" });
  const rows = [
    ["Is it new?", "Prompted \"don't repeat\"", "AST gate vs base AND upstream main, plus the hidden tests run on upstream main"],
    ["Fair to other designs?", "Tests written from the patch", "Tests written blind from the spec; disagreements arbitrated; an independent model attempts it from instruction.md alone"],
    ["Are the tests strong?", "Test count", "Diff-scoped AST mutation testing with survivor-driven strengthening"],
    ["Can it be gamed?", "Trusted", "Verifier restores tests/config; tamper and sabotage probes must score 0"],
    ["Does it hold in Linux?", "Assumed", "F2P/P2P re-calibrated inside the task image on GitHub Actions"],
  ];
  const head = (t) => ({ text: t, options: { bold: true, color: C.background1, fill: { color: C.text2 } } });
  s.addTable([[head("Question"), head("Typical generator"), head("TaskMint")],
    ...rows.map((r) => [{ text: r[0], options: { bold: true } }, { text: r[1], options: { color: C.accent4 } }, r[2]])], {
    x: 0.5, y: 1.2, w: 9.0, colW: [2.0, 2.2, 4.8], fontSize: 12, color: C.text1,
    border: { type: "solid", pt: 0.5, color: HEX.accent5 }, rowH: 0.62, valign: "middle", margin: 0.06,
  });

  // ---------- 4. pipeline
  pres.addSection({ title: "Solution" });
  s = pres.addSlide({ masterName: "CONTENT", sectionTitle: "Solution" });
  s.addText("Process flow: from repository to validated task", { placeholder: "title" });
  const steps = [
    ["Ideate", "6 axes, realism rules"], ["Novelty gate", "AST vs base + upstream"], ["Spec", "numbered rules R1..Rn"],
    ["Reference patch", "repair loop vs 2,410 tests"], ["Blind tests", "from the spec only"], ["Reconcile", "blame test / code / spec"],
    ["Mutation", "kill mutants of the patch"], ["Upstream gate", "tests must fail on main"], ["Audit + review", "independent critic, recheck"],
    ["Package", "Harbor 0.25 task"], ["Docker CI", "calibrate, nop/oracle, probes"], ["Blind solve", "reward from real grader"],
  ];
  steps.forEach(([h, b], i) => {
    const row = Math.floor(i / 4), col = row === 1 ? 3 - (i % 4) : i % 4;
    const x = 0.5 + col * 2.3, y = 1.2 + row * 1.3;
    const fill = row === 2 ? C.accent1 : C.background2;
    card(s, x, y, 2.0, 1.0, fill);
    txt(s, `${i + 1}. ${h}`, { x: x + 0.12, y: y + 0.12, w: 1.8, h: 0.35, fontSize: 14, bold: true, color: row === 2 ? C.background1 : C.text2 });
    txt(s, b, { x: x + 0.12, y: y + 0.5, w: 1.8, h: 0.45, fontSize: 11, color: row === 2 ? C.background1 : C.text1 });
    if (i % 4 !== 3) {
      const ax = row === 1 ? x - 0.3 : x + 2.0;
      s.addShape(pres.shapes.LINE, { x: ax, y: y + 0.5, w: 0.3, h: 0, line: { color: HEX.accent4, width: 1.5, endArrowType: row === 1 ? undefined : "triangle", beginArrowType: row === 1 ? "triangle" : undefined } });
    } else if (i < 11) {
      s.addShape(pres.shapes.LINE, { x: x + 1.0, y: y + 1.0, w: 0, h: 0.3, line: { color: HEX.accent4, width: 1.5, endArrowType: "triangle" } });
    }
  });
  txt(s, "Rejected at any gate → the task is dropped and the reason is recorded in the evidence", { x: 0.5, y: 4.95, w: 9, h: 0.25, fontSize: 11, italic: true, color: C.accent4 });

  // ---------- 5. architecture
  s = pres.addSlide({ masterName: "CONTENT", sectionTitle: "Solution" });
  s.addText("Architecture", { placeholder: "title" });
  const lanes = [
    ["Models", ["DeepSeek v4-pro (code, arbitration, audit)", "DeepSeek flash (ideas, tests)", "Gemini (early runs)", "Replay cache: every call reproducible offline"]],
    ["Factory (Python)", ["stages: ideate → spec → implement → tests → reconcile", "mutate: AST mutator on the patch's own lines", "audit / recheck: critic + re-run every gate", "package: Harbor 0.25 task.toml, Dockerfile, grader"]],
    ["Verification", ["git worktrees per task, 2,410-test baseline", "GitHub Actions: Docker + Harbor per task", "Independent agents: reviewer + blind solver", "report: diversity, cross-task matrix, dashboard"]],
  ];
  lanes.forEach(([h, items], i) => {
    const x = 0.5 + i * 3.05;
    card(s, x, 1.2, 2.85, 3.8, i === 1 ? C.text2 : C.background2);
    txt(s, h, { x: x + 0.2, y: 1.35, w: 2.5, h: 0.45, fontSize: 16, bold: true, color: i === 1 ? C.background1 : C.text2 });
    txt(s, items.map((t, k) => ({ text: t, options: { bullet: true, breakLine: k < items.length - 1 } })),
      { x: x + 0.2, y: 1.9, w: 2.5, h: 3.0, fontSize: 12, color: i === 1 ? C.background1 : C.text1, paraSpaceAfter: 6 });
  });

  // ---------- 6. results stats
  pres.addSection({ title: "Results" });
  s = pres.addSlide({ masterName: "CONTENT", sectionTitle: "Results" });
  s.addText("Results: 5 tasks, all green in real Docker", { placeholder: "title" });
  const stats = [
    [String(D.n_tasks), "feature tasks shipped"], [String(D.f2p_total), "hidden fail-to-pass tests"],
    [D.p2p.toLocaleString("en-US"), "regression tests per task"], [`${D.harbor_pass}/${D.n_tasks}`, "pass nop 0 · oracle 1 · tamper 0 · sabotage 0"],
    [D.mutation_avg, "mean mutation score"], [String(D.max_off_diag), "max cross-task leakage"],
  ];
  stats.forEach(([n, l], i) => {
    const x = 0.5 + (i % 3) * 3.05, y = 1.2 + Math.floor(i / 3) * 1.95;
    card(s, x, y, 2.85, 1.75);
    txt(s, n, { x: x + 0.2, y: y + 0.2, w: 2.45, h: 0.8, fontSize: 40, bold: true, color: C.accent1 });
    txt(s, l, { x: x + 0.2, y: y + 1.05, w: 2.45, h: 0.6, fontSize: 13 });
  });

  // ---------- 7. per task table
  s = pres.addSlide({ masterName: "CONTENT", sectionTitle: "Results" });
  s.addText("Validation evidence per task", { placeholder: "title" });
  const th = ["Task", "Area", "F2P", "Mutation", "nop", "oracle", "tamper", "sabotage", "blind"].map(head);
  s.addTable([th, ...D.tasks.map((t) => [t.name, t.axis, String(t.f2p), t.mutation, t.nop, t.oracle, t.tamper, t.sabotage, t.blind])], {
    x: 0.5, y: 1.2, w: 9.0, colW: [2.55, 1.45, 0.55, 0.9, 0.6, 0.7, 0.7, 0.8, 0.75], fontSize: 11, color: C.text1,
    border: { type: "solid", pt: 0.5, color: HEX.accent5 }, rowH: 0.42, valign: "middle", margin: 0.05,
  });
  txt(s, `Harbor ${D.harbor_version} in Docker on GitHub Actions; ${D.p2p.toLocaleString("en-US")} pass-to-pass tests per task, any P2P failure → reward 0. Cross-task matrix: each reference patch solves only its own task (off-diagonal ${D.max_off_diag}). Blind: a fresh Gemini 4 agent given only instruction.md, graded by the real verifier.`,
    { x: 0.5, y: 4.0, w: 9, h: 0.8, fontSize: 12, color: C.accent4 });

  // ---------- 8. quality funnel + review loop
  s = pres.addSlide({ masterName: "CONTENT", sectionTitle: "Results" });
  s.addText("Most ideas are rejected, and that is the point", { placeholder: "title" });
  s.addChart(pres.charts.BAR, [{ name: "Tasks", labels: D.funnel.map((f) => f[0]), values: D.funnel.map((f) => f[1]) }], {
    x: 0.5, y: 1.2, w: 4.6, h: 3.8, barDir: "bar", chartColors: [HEX.accent1], showValue: true, dataLabelPosition: "outEnd",
    dataLabelColor: HEX.dk1, dataLabelFontSize: 12, dataLabelFontFace: "+mn-lt", catAxisLabelFontFace: "+mn-lt", valAxisLabelFontFace: "+mn-lt",
    catAxisLabelColor: HEX.accent4, valAxisHidden: true, valGridLine: { style: "none" }, catGridLine: { style: "none" }, showLegend: false,
    catAxisOrientation: "maxMin", catAxisLabelFontSize: 12,
  });
  card(s, 5.4, 1.2, 4.1, 3.8);
  txt(s, "Real defects the review loop caught", { x: 5.6, y: 1.35, w: 3.7, h: 0.4, fontSize: 16, bold: true, color: C.text2 });
  const caught = [
    "\"Distance-two\" tests were all distance one: an off-by-one threshold passed",
    "A rule that only held because of a Dockerfile ENV (found by Linux calibration)",
    "A reference that silently changed bytes-argv handling: task withdrawn",
    "Self-contradicting usage-line rule left by arbitration",
  ];
  txt(s, caught.map((t, k) => ({ text: t, options: { bullet: true, breakLine: k < caught.length - 1 } })),
    { x: 5.6, y: 1.85, w: 3.7, h: 3.0, fontSize: 12, paraSpaceAfter: 8 });

  // ---------- 9. variation
  s = pres.addSlide({ masterName: "CONTENT", sectionTitle: "Results" });
  s.addText("Variation across tasks", { placeholder: "title" });
  D.tasks.forEach((t, i) => {
    const y = 1.2 + i * 0.72;
    card(s, 0.5, y, 5.6, 0.62);
    txt(s, t.title, { x: 0.65, y: y + 0.08, w: 4.45, h: 0.25, fontSize: 12, bold: true, color: C.text2, fit: "shrink" });
    txt(s, `${t.axis} · ${t.kind} · ${t.files}`, { x: 0.65, y: y + 0.33, w: 5.3, h: 0.25, fontSize: 11, color: C.accent4 });
    txt(s, t.difficulty, { x: 5.2, y: y + 0.08, w: 0.75, h: 0.25, fontSize: 11, color: C.accent1, bold: true, align: "right" });
  });
  card(s, 6.4, 1.2, 3.1, 3.5, C.text2);
  txt(s, "Measured similarity (max over pairs)", { x: 6.6, y: 1.35, w: 2.7, h: 0.5, fontSize: 14, bold: true, color: C.background1 });
  const dv = [["instruction text", D.div.instruction_tfidf_cosine], ["reference patch", D.div.patch_tfidf_cosine], ["hidden tests", D.div.tests_tfidf_cosine], ["functions changed", D.div.symbols_jaccard]];
  dv.forEach(([k, v], i) => {
    txt(s, String(v), { x: 6.6, y: 2.0 + i * 0.65, w: 0.9, h: 0.45, fontSize: 22, bold: true, color: C.accent5 });
    txt(s, k, { x: 7.55, y: 2.1 + i * 0.65, w: 1.8, h: 0.35, fontSize: 12, color: C.background1 });
  });

  // ---------- 10. dashboard
  pres.addSection({ title: "Delivery" });
  s = pres.addSlide({ masterName: "CONTENT", sectionTitle: "Delivery" });
  s.addText("Interface: CLI + evidence dashboard", { placeholder: "title" });
  if (fs.existsSync(path.join(__dirname, "dashboard.png"))) {
    s.addImage({ path: path.join(__dirname, "dashboard.png"), x: 0.5, y: 1.15, w: 5.6, h: 3.85, sizing: { type: "contain", w: 5.6, h: 3.85 }, altText: "TaskMint evidence dashboard" });
  }
  card(s, 6.4, 1.15, 3.1, 3.85);
  const cmds = ["generate", "audit", "recheck", "validate", "report"];
  txt(s, "python -m taskmint …", { x: 6.6, y: 1.3, w: 2.8, h: 0.35, fontSize: 13, bold: true, color: C.text2, fontFace: "Courier New" });
  txt(s, cmds.map((t, k) => ({ text: t, options: { bullet: true, breakLine: k < cmds.length - 1 } })),
    { x: 6.6, y: 1.75, w: 2.8, h: 2.0, fontSize: 14, fontFace: "Courier New", paraSpaceAfter: 6 });
  txt(s, "Dashboard: funnel, per-task validation, mutation, cross-task matrix, diversity, full task browser", { x: 6.6, y: 3.85, w: 2.8, h: 1.0, fontSize: 11, color: C.accent4 });

  // ---------- 11. tech + cost
  s = pres.addSlide({ masterName: "CONTENT", sectionTitle: "Delivery" });
  s.addText("Technologies and cost", { placeholder: "title" });
  const tech = [
    ["Pipeline", "Python 3.12, pytest 9.0.2, git worktrees, AST"],
    ["Evaluation", "Harbor 0.25, Docker, GitHub Actions"],
    ["Generation models", "DeepSeek v4-pro / flash, Gemini 3.x flash"],
    ["Independent checks", "Claude Opus 5.5 reviewer, Gemini 4 blind solver (Antigravity)"],
    ["Engineering", "built with Claude Code"],
  ];
  tech.forEach(([k, v], i) => {
    txt(s, k, { x: 0.5, y: 1.25 + i * 0.68, w: 2.2, h: 0.5, fontSize: 14, bold: true, color: C.text2 });
    txt(s, v, { x: 2.7, y: 1.25 + i * 0.68, w: 3.6, h: 0.5, fontSize: 14 });
  });
  card(s, 6.6, 1.2, 2.9, 3.6, C.text2);
  txt(s, D.cost, { x: 6.8, y: 1.5, w: 2.5, h: 0.9, fontSize: 40, bold: true, color: C.accent5 });
  txt(s, "total model API spend for every run, including failed ones. CI and review agents: $0. Replay cache makes re-runs free.",
    { x: 6.8, y: 2.5, w: 2.5, h: 2.1, fontSize: 13, color: C.background1 });

  // ---------- 12. deliverables
  s = pres.addSlide({ masterName: "DARK_TITLE", sectionTitle: "Delivery" });
  s.addText("Deliverables", { placeholder: "title" });
  s.addText("Runnable factory + README · 5 Harbor task packages · validation evidence (Docker matrix, mutation, blind solves, reviews) · TECHNICAL.md + DATASET_CARD.md · walkthrough video", { placeholder: "body" });
  txt(s, D.repo, { x: 0.6, y: 4.2, w: 8.8, h: 0.4, fontSize: 16, color: C.background1, bold: true });

  const out = path.join(__dirname, "TaskMint_Innodata_Track1.pptx");
  await pres.writeFile({ fileName: out });
  await applyTheme(out, THEME);
  console.log("wrote", out);
})();

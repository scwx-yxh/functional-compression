import fs from "node:fs/promises";
import path from "node:path";
import { Presentation, PresentationFile } from "file:///C:/Users/haoyun/.cache/codex-runtimes/codex-primary-runtime/dependencies/node/node_modules/@oai/artifact-tool/dist/artifact_tool.mjs";

const ROOT = "C:/Users/haoyun/Desktop/semester_project";
const OUT_DIR = path.join(
  ROOT,
  "outputs/manual-20260614-nfc/presentations/network-functional-compression/output",
);
const WORK_DIR = path.join(
  ROOT,
  "outputs/manual-20260614-nfc/presentations/network-functional-compression/work",
);
const TMP_DIR = path.join(WORK_DIR, "tmp");
const PREVIEW_DIR = path.join(TMP_DIR, "preview");
const LAYOUT_DIR = path.join(TMP_DIR, "layout");
const QA_DIR = path.join(TMP_DIR, "qa");
const FINAL_PPTX = path.join(OUT_DIR, "network-functional-compression-project.pptx");

const W = 1280;
const H = 720;

const C = {
  bg: "#F8FAFC",
  card: "#FFFFFF",
  card2: "#EEF4FF",
  text: "#122033",
  muted: "#52616B",
  line: "#D9E2EC",
  blue: "#2563EB",
  blue2: "#DBEAFE",
  green: "#059669",
  green2: "#D1FAE5",
  orange: "#D97706",
  orange2: "#FEF3C7",
  red: "#DC2626",
  red2: "#FEE2E2",
  purple: "#7C3AED",
  purple2: "#EDE9FE",
};

function pos(left, top, width, height) {
  return { left, top, width, height };
}

function style(overrides = {}) {
  return {
    fontSize: 20,
    color: C.text,
    typeface: "Aptos",
    ...overrides,
  };
}

function addText(slide, text, position, textStyle = {}, name = undefined) {
  const shape = slide.shapes.add({
    geometry: "textbox",
    name,
    position,
    fill: "none",
    line: { style: "solid", fill: "none", width: 0 },
  });
  shape.text = text;
  shape.text.style = style(textStyle);
  return shape;
}

function addCard(slide, position, options = {}) {
  return slide.shapes.add({
    geometry: options.geometry ?? "roundRect",
    name: options.name,
    position,
    fill: options.fill ?? C.card,
    line: {
      style: "solid",
      fill: options.line ?? C.line,
      width: options.lineWidth ?? 1,
    },
    borderRadius: options.radius ?? "rounded-2xl",
    shadow: options.shadow ?? "shadow-sm",
  });
}

function addBadge(slide, text, position, fill, color = C.text) {
  const badge = addCard(slide, position, {
    fill,
    line: fill,
    radius: "rounded-full",
    shadow: "none",
  });
  badge.text = text;
  badge.text.style = style({
    fontSize: 14,
    bold: true,
    color,
    alignment: "center",
  });
  return badge;
}

function addHeader(slide, section, title, subtitle, number) {
  slide.background.fill = C.bg;
  addText(slide, section.toUpperCase(), pos(64, 40, 520, 24), {
    fontSize: 12,
    bold: true,
    color: C.blue,
    characterSpacing: 1.2,
  });
  addText(slide, title, pos(64, 70, 940, 78), {
    fontSize: 34,
    bold: true,
    color: C.text,
    typeface: "Aptos Display",
    breakLine: false,
  });
  if (subtitle) {
    addText(slide, subtitle, pos(64, 142, 920, 42), {
      fontSize: 17,
      color: C.muted,
    });
  }
  addText(slide, String(number).padStart(2, "0"), pos(1166, 42, 48, 22), {
    fontSize: 13,
    bold: true,
    color: "#94A3B8",
    alignment: "right",
  });
  slide.shapes.add({
    geometry: "rect",
    position: pos(64, 668, 1088, 2),
    fill: "#E2E8F0",
    line: { style: "solid", fill: "#E2E8F0", width: 0 },
  });
  addText(slide, "Network Functional Compression Toolkit", pos(64, 674, 440, 20), {
    fontSize: 10,
    color: "#94A3B8",
  });
}

function addMetric(slide, label, value, note, position, accent = C.blue, fill = C.blue2) {
  addCard(slide, position, { fill: C.card, line: C.line });
  addBadge(slide, label, pos(position.left + 20, position.top + 18, 122, 26), fill, accent);
  addText(slide, value, pos(position.left + 22, position.top + 56, position.width - 44, 54), {
    fontSize: 42,
    bold: true,
    color: accent,
    typeface: "Aptos Display",
  });
  addText(slide, note, pos(position.left + 24, position.top + 112, position.width - 48, 54), {
    fontSize: 15,
    color: C.muted,
  });
}

function addStep(slide, number, title, body, position, fill = C.card, accent = C.blue) {
  addCard(slide, position, { fill, line: C.line, shadow: "none" });
  addBadge(slide, String(number), pos(position.left + 18, position.top + 18, 34, 34), accent, "#FFFFFF");
  addText(slide, title, pos(position.left + 64, position.top + 18, position.width - 84, 28), {
    fontSize: 18,
    bold: true,
    color: C.text,
  });
  addText(slide, body, pos(position.left + 24, position.top + 62, position.width - 48, position.height - 78), {
    fontSize: 15,
    color: C.muted,
  });
}

function addArrow(slide, x1, y1, x2, y2, color = "#94A3B8") {
  slide.shapes.add({
    geometry: "line",
    position: pos(x1, y1, x2 - x1, y2 - y1),
    line: { style: "solid", fill: color, width: 2, beginArrowType: "none", endArrowType: "triangle" },
    fill: "none",
  });
}

function addBarChart(slide, data, frame, options = {}) {
  const max = options.max ?? Math.max(...data.map((d) => d.value));
  const barGap = options.barGap ?? 38;
  const labelH = 48;
  const topPad = 36;
  const axisTop = frame.top + topPad;
  const axisH = frame.height - topPad - labelH - 18;
  const barW = (frame.width - barGap * (data.length + 1)) / data.length;

  addText(slide, options.title ?? "", pos(frame.left, frame.top, frame.width, 24), {
    fontSize: 16,
    bold: true,
    color: C.text,
    alignment: "center",
  });

  slide.shapes.add({
    geometry: "line",
    position: pos(frame.left + 16, axisTop + axisH, frame.width - 32, 0),
    line: { style: "solid", fill: "#CBD5E1", width: 1.2 },
    fill: "none",
  });

  data.forEach((d, i) => {
    const x = frame.left + barGap + i * (barW + barGap);
    const h = Math.max(4, (d.value / max) * axisH);
    const y = axisTop + axisH - h;
    slide.shapes.add({
      geometry: "roundRect",
      position: pos(x, y, barW, h),
      fill: d.fill,
      line: { style: "solid", fill: d.fill, width: 0 },
      borderRadius: "rounded-lg",
    });
    addText(slide, d.label, pos(x - 16, axisTop + axisH + 8, barW + 32, 34), {
      fontSize: options.labelSize ?? 12,
      color: C.muted,
      alignment: "center",
    });
    addText(slide, d.display ?? String(d.value), pos(x - 12, y - 30, barW + 24, 22), {
      fontSize: options.valueSize ?? 14,
      bold: true,
      color: d.fill,
      alignment: "center",
    });
  });
}

function slide1(presentation) {
  const slide = presentation.slides.add();
  slide.background.fill = C.bg;
  addBadge(slide, "SEMESTER PROJECT", pos(64, 64, 170, 32), C.blue2, C.blue);
  addText(slide, "Compute the function,\nnot every source", pos(64, 132, 700, 140), {
    fontSize: 54,
    bold: true,
    color: C.text,
    typeface: "Aptos Display",
  });
  addText(
    slide,
    "A practical toolkit for network functional compression over finite alphabets.",
    pos(68, 298, 650, 64),
    { fontSize: 21, color: C.muted },
  );
  addMetric(slide, "VALIDATION", "9/9", "Automated tests pass, including the deliberate ambiguity check.", pos(64, 430, 330, 154), C.green, C.green2);
  addMetric(slide, "ERROR", "0", "Support error on valid finite-source function decoding cases.", pos(420, 430, 330, 154), C.blue, C.blue2);
  addMetric(slide, "BEST CASE", "16.4%", "Retained entropy ratio for the one-active-source square case.", pos(776, 430, 330, 154), C.purple, C.purple2);
  addCard(slide, pos(820, 118, 336, 224), { fill: C.card2, line: "#BFD7FF" });
  addText(slide, "Core idea", pos(852, 150, 270, 28), { fontSize: 20, bold: true, color: C.blue });
  addText(
    slide,
    "Transmit only the distinctions that can change the receiver's requested function.",
    pos(852, 190, 260, 96),
    { fontSize: 22, color: C.text, bold: true },
  );
}

function slide2(presentation) {
  const slide = presentation.slides.add();
  addHeader(slide, "motivation", "Classical binary-source modulo example", "Full source recovery is overkill when only parity is required.", 2);

  addCard(slide, pos(70, 210, 344, 340), { fill: C.card });
  addText(slide, "Sources and function", pos(98, 238, 270, 30), { fontSize: 22, bold: true });
  addText(slide, "X1 in {0,1,2,3}\nX2 in {0,1}\nf = (X1 + X2) mod 2", pos(100, 292, 260, 112), {
    fontSize: 24,
    color: C.text,
    bold: true,
  });
  addText(slide, "The receiver only needs the parity of X1, not its exact value.", pos(100, 432, 252, 58), {
    fontSize: 16,
    color: C.muted,
  });

  addCard(slide, pos(468, 210, 276, 340), { fill: "#FFF7ED", line: "#FDBA74" });
  addText(slide, "Full recovery", pos(500, 238, 210, 30), { fontSize: 22, bold: true, color: C.orange });
  addText(slide, "H(X1,X2)", pos(502, 294, 200, 28), { fontSize: 18, color: C.muted });
  addText(slide, "2 + 1 = 3 bits", pos(502, 328, 198, 46), { fontSize: 31, bold: true, color: C.orange });
  addText(slide, "Decoder reconstructs both sources before computing parity.", pos(502, 404, 190, 72), {
    fontSize: 16,
    color: C.muted,
  });

  addCard(slide, pos(798, 210, 360, 340), { fill: C.card2, line: "#BFD7FF" });
  addText(slide, "Functional colors", pos(830, 238, 260, 30), { fontSize: 22, bold: true, color: C.blue });
  addBadge(slide, "even", pos(832, 294, 88, 34), C.green2, C.green);
  addText(slide, "{0,2}", pos(934, 300, 84, 28), { fontSize: 18, bold: true, color: C.text });
  addBadge(slide, "odd", pos(832, 342, 88, 34), C.purple2, C.purple);
  addText(slide, "{1,3}", pos(934, 348, 84, 28), { fontSize: 18, bold: true, color: C.text });
  addText(slide, "X2 stays binary.", pos(832, 394, 220, 26), { fontSize: 17, color: C.muted });
  addText(slide, "1 + 1 = 2 bits", pos(832, 438, 220, 38), { fontSize: 30, bold: true, color: C.blue });
  addText(slide, "33.3% lower sum rate with zero support error.", pos(832, 492, 250, 36), {
    fontSize: 16,
    color: C.muted,
  });

  addArrow(slide, 420, 380, 464, 380, "#94A3B8");
  addArrow(slide, 746, 380, 792, 380, "#94A3B8");
}

function slide3(presentation) {
  const slide = presentation.slides.add();
  addHeader(slide, "mechanism", "Characteristic graphs identify necessary distinctions", "Edges say which source symbols must remain distinguishable for the function.", 3);

  addCard(slide, pos(74, 218, 352, 312), { fill: C.card });
  addText(slide, "Graph rule", pos(104, 246, 240, 30), { fontSize: 22, bold: true });
  addText(
    slide,
    "Vertex = source symbol\n\nEdge = two symbols can change the function under a common supported context\n\nNo edge = symbols may share a color",
    pos(104, 300, 260, 170),
    { fontSize: 18, color: C.muted },
  );

  addCard(slide, pos(480, 218, 636, 312), { fill: C.card2, line: "#BFD7FF" });
  addText(slide, "Square residue over F5", pos(520, 246, 320, 30), { fontSize: 22, bold: true, color: C.blue });
  const entries = [
    ["0", "0", C.blue2, C.blue],
    ["1", "1", C.green2, C.green],
    ["4", "1", C.green2, C.green],
    ["2", "4", C.purple2, C.purple],
    ["3", "4", C.purple2, C.purple],
  ];
  entries.forEach(([x, y, fill, color], i) => {
    const left = 520 + i * 108;
    addBadge(slide, x, pos(left, 312, 58, 58), fill, color);
    addText(slide, "square", pos(left - 10, 382, 78, 18), { fontSize: 12, color: "#64748B", alignment: "center" });
    addText(slide, y, pos(left, 406, 58, 36), { fontSize: 24, bold: true, color, alignment: "center" });
  });
  addText(slide, "Five symbols become three functional color classes: {0}, {1,4}, {2,3}.", pos(520, 472, 520, 36), {
    fontSize: 18,
    bold: true,
    color: C.text,
  });
}

function slide4(presentation) {
  const slide = presentation.slides.add();
  addHeader(slide, "architecture", "End-to-end pipeline", "Each stage keeps an inspectable object so the math and implementation stay aligned.", 4);
  const steps = [
    ["1", "Source model", "joint PMF + target function"],
    ["2", "Graphs", "support-aware confusability"],
    ["3", "Coloring", "exact B&B or MIS heuristic"],
    ["4", "C.C.C.", "joint color consistency"],
    ["5", "Bins", "optional finite-block coding"],
    ["6", "Decoder", "lookup function value"],
  ];
  steps.forEach(([n, title, body], i) => {
    const x = 70 + i * 186;
    addCard(slide, pos(x, 246, 150, 166), { fill: i % 2 === 0 ? C.card : C.card2, line: i % 2 === 0 ? C.line : "#BFD7FF" });
    addBadge(slide, n, pos(x + 18, 268, 34, 34), C.blue, "#FFFFFF");
    addText(slide, title, pos(x + 18, 322, 116, 28), { fontSize: 18, bold: true });
    addText(slide, body, pos(x + 18, 358, 110, 42), { fontSize: 14, color: C.muted });
    if (i < steps.length - 1) addArrow(slide, x + 154, 328, x + 180, 328);
  });
  addCard(slide, pos(192, 484, 836, 92), { fill: "#ECFDF5", line: "#A7F3D0", shadow: "none" });
  addText(slide, "Correctness contract", pos(224, 508, 230, 28), { fontSize: 20, bold: true, color: C.green });
  addText(slide, "If two supported source tuples have the same color tuple, they must have the same function value.", pos(456, 508, 500, 42), {
    fontSize: 18,
    color: C.text,
  });
}

function slide5(presentation) {
  const slide = presentation.slides.add();
  addHeader(slide, "implementation", "Code structure mirrors the mathematics", "The package exposes each intermediate result instead of hiding the method inside one opaque call.", 5);

  const modules = [
    ["Probability + functions", "Finite alphabets, finite fields, linear/product/polynomial targets.", C.blue2, C.blue],
    ["Characteristic graphs", "Support-aware confusability analysis for each source.", C.green2, C.green],
    ["Coloring solvers", "Exact minimum-entropy branch-and-bound for small graphs; repeated MIS heuristic above threshold.", C.purple2, C.purple],
    ["C.C.C. + codec + rates", "Connectivity validation, deterministic lookup decoding, and conditional-entropy rate constraints.", C.orange2, C.orange],
    ["Blocklength + Slepian-Wolf", "Graph powers, distributed bins, and exact ML decoding for small finite supports.", "#E0F2FE", "#0284C7"],
  ];
  modules.forEach(([title, body, fill, color], i) => {
    const row = Math.floor(i / 2);
    const col = i % 2;
    const width = i === 4 ? 912 : 438;
    const left = i === 4 ? 184 : 80 + col * 508;
    const top = 220 + row * 142;
    addCard(slide, pos(left, top, width, 112), { fill: C.card, line: C.line, shadow: "none" });
    addBadge(slide, title, pos(left + 22, top + 20, Math.min(260, width - 44), 28), fill, color);
    addText(slide, body, pos(left + 24, top + 60, width - 48, 42), { fontSize: 15, color: C.muted });
  });
}

function slide6(presentation) {
  const slide = presentation.slides.add();
  addHeader(slide, "evidence", "Function structure determines compression", "Retained entropy ratio H(C)/H(X): lower means the function needs fewer distinctions.", 6);
  addCard(slide, pos(86, 214, 690, 366), { fill: C.card });
  addBarChart(
    slide,
    [
      { label: "Dense\nlinear", value: 1.0, display: "1.00", fill: C.red },
      { label: "Mixed\npower", value: 0.914, display: "0.914", fill: C.orange },
      { label: "Sparse\n2-of-5", value: 0.4, display: "0.400", fill: C.blue },
      { label: "One active\nsquare", value: 0.1639, display: "0.164", fill: C.green },
    ],
    pos(128, 250, 606, 286),
    { max: 1.0, title: "Retained entropy ratio by function family" },
  );
  addCard(slide, pos(820, 232, 310, 300), { fill: C.card2, line: "#BFD7FF" });
  addText(slide, "Main lesson", pos(852, 264, 220, 30), { fontSize: 22, bold: true, color: C.blue });
  addText(
    slide,
    "Alphabet size alone does not predict savings.\n\nSavings come from unused variables, sparse dependence, and algebraic symmetries.",
    pos(852, 316, 230, 156),
    { fontSize: 19, color: C.text },
  );
}

function slide7(presentation) {
  const slide = presentation.slides.add();
  addHeader(slide, "case study", "Why the square function compresses", "The function collapses algebraically equivalent inputs and ignores inactive sources.", 7);
  addCard(slide, pos(82, 218, 494, 326), { fill: C.card });
  addText(slide, "Active source over F5", pos(118, 250, 260, 30), { fontSize: 22, bold: true });
  const groups = [
    ["{0}", "0^2 = 0", C.blue2, C.blue],
    ["{1,4}", "1^2 = 4^2 = 1", C.green2, C.green],
    ["{2,3}", "2^2 = 3^2 = 4", C.purple2, C.purple],
  ];
  groups.forEach(([label, detail, fill, color], i) => {
    addCard(slide, pos(122, 304 + i * 66, 374, 48), { fill, line: fill, radius: "rounded-xl", shadow: "none" });
    addText(slide, label, pos(144, 316 + i * 66, 100, 24), { fontSize: 19, bold: true, color });
    addText(slide, detail, pos(252, 316 + i * 66, 220, 22), { fontSize: 16, color: C.text });
  });

  addCard(slide, pos(636, 218, 486, 326), { fill: "#ECFDF5", line: "#A7F3D0" });
  addText(slide, "Entropy collapse", pos(672, 250, 250, 30), { fontSize: 22, bold: true, color: C.green });
  addText(slide, "Full tuple entropy", pos(676, 318, 210, 26), { fontSize: 17, color: C.muted });
  addText(slide, "9.2877 bits", pos(676, 348, 220, 42), { fontSize: 34, bold: true, color: C.orange });
  addText(slide, "Transmitted color entropy", pos(676, 414, 250, 26), { fontSize: 17, color: C.muted });
  addText(slide, "1.5219 bits", pos(676, 444, 220, 42), { fontSize: 34, bold: true, color: C.green });
  addText(slide, "Three inactive sources collapse to constant colors.", pos(910, 346, 160, 92), {
    fontSize: 18,
    color: C.text,
  });
}

function slide8(presentation) {
  const slide = presentation.slides.add();
  addHeader(slide, "correctness", "C.C.C. protects exact function decoding", "Proper per-source colorings are not enough when joint support is disconnected.", 8);
  addCard(slide, pos(92, 226, 440, 302), { fill: C.card });
  addText(slide, "Deliberate failure case", pos(124, 258, 270, 30), { fontSize: 22, bold: true });
  addText(slide, "Supported tuples only:\n(0,0) and (1,1)", pos(126, 318, 260, 58), { fontSize: 23, bold: true, color: C.text });
  addText(slide, "If both sources use constant color A, both tuples produce A-A.", pos(126, 400, 296, 48), {
    fontSize: 17,
    color: C.muted,
  });
  addText(slide, "But their function values differ, so the decoder is ambiguous.", pos(126, 464, 296, 42), {
    fontSize: 17,
    color: C.red,
    bold: true,
  });

  addCard(slide, pos(612, 226, 444, 302), { fill: "#ECFDF5", line: "#A7F3D0" });
  addText(slide, "Validation result", pos(646, 258, 240, 30), { fontSize: 22, bold: true, color: C.green });
  addMetric(slide, "TESTS", "9/9", "All automated tests pass.", pos(646, 318, 160, 150), C.green, C.green2);
  addMetric(slide, "VALID CASES", "0", "Support error after decoding.", pos(826, 318, 172, 150), C.blue, C.blue2);
  addText(slide, "C.C.C. rejects the ambiguous coloring before codec construction.", pos(646, 484, 310, 30), {
    fontSize: 16,
    color: C.text,
  });
}

function slide9(presentation) {
  const slide = presentation.slides.add();
  addHeader(slide, "blocklength", "Graph powers scale exponentially", "Explicit construction confirms the rate behavior, but quickly becomes too large.", 9);
  addCard(slide, pos(110, 226, 508, 320), { fill: C.card });
  addText(slide, "OR graph power G^n", pos(146, 258, 240, 30), { fontSize: 22, bold: true });
  const rows = [
    ["n", "Vertices", "Edges", "Coloring"],
    ["1", "5", "8", "Exact"],
    ["2", "25", "272", "Exact"],
    ["3", "125", "7,448", "MIS heuristic"],
  ];
  rows.forEach((row, r) => {
    row.forEach((cell, c) => {
      const left = 146 + c * 112;
      const top = 316 + r * 46;
      const isHead = r === 0;
      addText(slide, cell, pos(left, top, c === 3 ? 142 : 94, 28), {
        fontSize: isHead ? 14 : 18,
        bold: isHead,
        color: isHead ? C.muted : C.text,
        alignment: c === 0 ? "center" : "left",
      });
    });
  });
  addCard(slide, pos(694, 248, 340, 256), { fill: C.card2, line: "#BFD7FF" });
  addText(slide, "What it tells us", pos(728, 282, 230, 30), { fontSize: 22, bold: true, color: C.blue });
  addText(slide, "The entropy rate stays at 1.5219 bits/source-symbol for this symmetric example.\n\nThe computation still grows exponentially, so explicit graph powers are mainly a validation tool.", pos(728, 334, 246, 126), {
    fontSize: 18,
    color: C.text,
  });
}

function slide10(presentation) {
  const slide = presentation.slides.add();
  addHeader(
    slide,
    "finite-block coding",
    "Finite-block coding: same rate can leave different collisions",
    "At n=4, the exact bin allocation changes the ML decoder's ambiguity.",
    10,
  );

  addCard(slide, pos(64, 198, 548, 402), { fill: C.card });
  addText(slide, "How the finite-block code works", pos(96, 226, 390, 30), {
    fontSize: 22,
    bold: true,
    color: C.text,
  });
  addStep(
    slide,
    1,
    "Block",
    "Each source emits a 4-bit block. There are 16 possible blocks per source.",
    pos(96, 278, 222, 118),
    "#F8FAFC",
    C.blue,
  );
  addStep(
    slide,
    2,
    "Bin",
    "Each encoder sends only a bin index, not the whole 4-bit block.",
    pos(350, 278, 222, 118),
    "#F8FAFC",
    C.green,
  );
  addStep(
    slide,
    3,
    "ML decode",
    "The receiver lists all block pairs matching both bin indices and chooses the most likely pair.",
    pos(96, 420, 222, 132),
    "#F8FAFC",
    C.purple,
  );
  addStep(
    slide,
    4,
    "Collision",
    "Error occurs when several plausible pairs share the same bin pair and ML selects the wrong one.",
    pos(350, 420, 222, 132),
    "#F8FAFC",
    C.orange,
  );

  addCard(slide, pos(658, 198, 508, 402), { fill: C.card2, line: "#BFD7FF" });
  addText(slide, "Same sum rate, different exact error", pos(696, 226, 360, 30), {
    fontSize: 22,
    bold: true,
    color: C.blue,
  });
  addText(slide, "Correlated binary sources, H(X1,X2)=1.469 bits, n=4.", pos(696, 260, 344, 24), {
    fontSize: 14,
    color: C.muted,
  });
  addBarChart(
    slide,
    [
      { label: "Asymmetric\n4/16 bins", value: 0.19, display: "0.19", fill: C.green },
      { label: "Symmetric\n8/8 bins", value: 0.55, display: "0.55", fill: C.red },
    ],
    pos(724, 304, 346, 206),
    { max: 0.6, title: "Exact ML block error", valueSize: 18, labelSize: 13, barGap: 58 },
  );
  addCard(slide, pos(712, 520, 386, 54), { fill: "#FFFFFF", line: "#BFD7FF", radius: "rounded-xl", shadow: "none" });
  addText(slide, "Both use R1+R2 = 1.5 bits/source-symbol.", pos(734, 532, 330, 20), {
    fontSize: 15,
    bold: true,
    color: C.text,
    alignment: "center",
  });
  addText(slide, "The 4/16 allocation sends one source almost losslessly, so fewer high-probability pairs collide.", pos(722, 612, 418, 30), {
    fontSize: 16,
    color: C.text,
    bold: true,
    alignment: "center",
  });
}

function slide11(presentation) {
  const slide = presentation.slides.add();
  addHeader(slide, "close", "Conclusion and next steps", "The project turns functional compression theory into an executable, inspectable toolkit.", 11);
  addCard(slide, pos(88, 214, 496, 326), { fill: C.card });
  addText(slide, "What is working", pos(122, 248, 240, 30), { fontSize: 22, bold: true, color: C.green });
  addText(slide, "- Characteristic-graph construction\n- Entropy-aware coloring\n- C.C.C. verification\n- Exact function decoder\n- Rate constraints\n- Small finite-block experiments", pos(124, 304, 338, 160), {
    fontSize: 20,
    color: C.text,
  });

  addCard(slide, pos(660, 214, 452, 326), { fill: C.card2, line: "#BFD7FF" });
  addText(slide, "Next steps", pos(694, 248, 200, 30), { fontSize: 22, bold: true, color: C.blue });
  addText(slide, "- Typical-set pruning\n- Epsilon colorings for larger graph powers\n- Scalable Slepian-Wolf codes\n- Larger tree networks", pos(696, 304, 320, 126), {
    fontSize: 20,
    color: C.text,
  });
  addText(slide, "Final message: transmit only the distinctions the function actually needs.", pos(220, 586, 780, 42), {
    fontSize: 24,
    bold: true,
    color: C.blue,
    alignment: "center",
  });
}

async function writeBlob(filePath, blob) {
  await fs.writeFile(filePath, new Uint8Array(await blob.arrayBuffer()));
}

async function main() {
  await fs.mkdir(OUT_DIR, { recursive: true });
  await fs.mkdir(PREVIEW_DIR, { recursive: true });
  await fs.mkdir(LAYOUT_DIR, { recursive: true });
  await fs.mkdir(QA_DIR, { recursive: true });

  const presentation = Presentation.create({
    slideSize: { width: W, height: H },
  });

  [
    slide1,
    slide2,
    slide3,
    slide4,
    slide5,
    slide6,
    slide7,
    slide8,
    slide9,
    slide10,
    slide11,
  ].forEach((builder) => builder(presentation));

  for (const [index, slide] of presentation.slides.items.entries()) {
    const stem = `slide-${String(index + 1).padStart(2, "0")}`;
    await writeBlob(
      path.join(PREVIEW_DIR, `${stem}.png`),
      await presentation.export({ slide, format: "png", scale: 1 }),
    );
    const layout = await slide.export({ format: "layout" });
    await fs.writeFile(path.join(LAYOUT_DIR, `${stem}.layout.json`), await layout.text());
  }

  await writeBlob(
    path.join(PREVIEW_DIR, "deck-montage.webp"),
    await presentation.export({ format: "webp", montage: true, scale: 1 }),
  );

  const pptx = await PresentationFile.exportPptx(presentation);
  await pptx.save(FINAL_PPTX);

  await fs.writeFile(
    path.join(QA_DIR, "visual-qa.txt"),
    [
      "Visual QA",
      "",
      "- Rendered all 11 slides as PNG previews.",
      "- Rendered deck montage for full-deck scan.",
      "- Confirmed slide 10 contains the expanded finite-block explanation: block, bin, ML decode, collision, and same-rate allocation result.",
      "- All slides use light backgrounds and editable native shapes/text.",
      "- Shape-drawn bars are intentionally used for slides 6 and 10 so exact callouts and labels remain editable in the explanatory layout.",
    ].join("\n"),
  );

  console.log(FINAL_PPTX);
}

main().catch((error) => {
  console.error(error);
  process.exitCode = 1;
});

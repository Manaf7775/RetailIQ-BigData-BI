// Build the RetailIQ final deck (editable PowerPoint) from reports/checks/deck_data.json.
// Usage (from RetailIQ/): node tools/deck/build_deck.js
const path = require("path");
const fs = require("fs");
const pptxgen = require("pptxgenjs");

const ROOT = path.resolve(__dirname, "..", "..");
const OUT = path.resolve(ROOT, "..", "Presentation", "RetailIQ_Final_Presentation.pptx");
const D = JSON.parse(fs.readFileSync(path.join(ROOT, "reports/checks/deck_data.json"), "utf8"));
const SHOT = path.join(ROOT, "reports/qa/screenshots/01_full_1366x768.png");
const SKILL = process.env.PPTX_SKILL || "/mnt/skills/public/pptx";
const LOGO = path.join(__dirname, "assets", "srh_logo.png");
const HAS_LOGO = fs.existsSync(LOGO);
let LOGO_W = 1.6, LOGO_H = 0.5;
if (HAS_LOGO) {  // keep the logo's aspect ratio (PNG header: width/height at bytes 16-23)
  const b = fs.readFileSync(LOGO); const pw = b.readUInt32BE(16), ph = b.readUInt32BE(20);
  LOGO_H = 0.5; LOGO_W = Math.min(2.2, LOGO_H * pw / ph); LOGO_H = LOGO_W * ph / pw;
}

const THEME = {
  name: "RetailIQ", headFontFace: "Cambria", bodyFontFace: "Calibri",
  colors: { dk1: "17222D", lt1: "FFFFFF", dk2: "10283E", lt2: "F1F4F7", accent1: "257DE0", accent2: "F47230",
            accent3: "00B894", accent4: "F2A600", accent5: "6A4CE2", accent6: "008A17", hlink: "257DE0", folHlink: "6A4CE2" },
};
const HEX = { navy: "10283E", ink: "17222D", ink2: "4F5D6B", blue: "257DE0", orange: "F47230", orangeText: "B4501D",
              panel: "F1F4F7", line: "D5DCE3", grid: "E3E7EC", white: "FFFFFF", mist: "C9DBEA", muted: "8A96A3" };

const pres = new pptxgen();
pres.layout = "LAYOUT_WIDE"; // 13.333 x 7.5 in
pres.author = "Manaf Abbas";
pres.title = "RetailIQ: net booked value and credit exposure";
pres.subject = "Big Data and Business Intelligence (BST-CS4BD-08) project presentation";
pres.theme = { headFontFace: THEME.headFontFace, bodyFontFace: THEME.bodyFontFace };
const C = pres.SchemeColor;

const FOOT = "RetailIQ · Big Data and Business Intelligence (BST-CS4BD-08) · build " + D.output_version;
pres.defineSlideMaster({
  title: "RIQ_CONTENT", background: { color: HEX.white },
  objects: [
    { placeholder: { options: { name: "title", type: "title", x: 0.6, y: 0.32, w: 12.1, h: 0.8, fontFace: "Cambria", fontSize: 30, bold: true, color: HEX.navy, valign: "top", align: "left", margin: 0 }, text: "" } },
    { placeholder: { options: { name: "sub", type: "body", x: 0.6, y: 1.08, w: 12.1, h: 0.45, fontFace: "Calibri", fontSize: 16, color: HEX.ink2, valign: "top", margin: 0 }, text: "" } },
    { text: { text: FOOT, options: { x: 0.6, y: 7.05, w: 9, h: 0.3, fontFace: "Calibri", fontSize: 10, color: HEX.muted, margin: 0 } } },
    ...(HAS_LOGO ? [{ image: { path: LOGO, x: 12.73 - LOGO_W * 0.7, y: 6.98, w: LOGO_W * 0.7, h: LOGO_H * 0.7 } }] : []),
  ],
  slideNumber: { x: 9.7, y: 7.05, w: 0.45, h: 0.3, fontFace: "Calibri", fontSize: 10, color: HEX.muted, align: "right" },
});
pres.defineSlideMaster({
  title: "RIQ_BACKUP", background: { color: HEX.white },
  objects: [
    { placeholder: { options: { name: "title", type: "title", x: 0.6, y: 0.32, w: 10.9, h: 0.8, fontFace: "Cambria", fontSize: 28, bold: true, color: HEX.navy, valign: "top", align: "left", margin: 0 }, text: "" } },
    { placeholder: { options: { name: "sub", type: "body", x: 0.6, y: 1.08, w: 12.1, h: 0.45, fontFace: "Calibri", fontSize: 15, color: HEX.ink2, valign: "top", margin: 0 }, text: "" } },
    { text: { text: "BACKUP", options: { x: 11.65, y: 0.36, w: 1.05, h: 0.32, fontFace: "Calibri", fontSize: 10, bold: true, color: HEX.ink2, align: "center", fill: { color: HEX.panel }, margin: 0 } } },
    { text: { text: FOOT, options: { x: 0.6, y: 7.05, w: 9, h: 0.3, fontFace: "Calibri", fontSize: 10, color: HEX.muted, margin: 0 } } },
    ...(HAS_LOGO ? [{ image: { path: LOGO, x: 12.73 - LOGO_W * 0.7, y: 6.98, w: LOGO_W * 0.7, h: LOGO_H * 0.7 } }] : []),
  ],
  slideNumber: { x: 9.7, y: 7.05, w: 0.45, h: 0.3, fontFace: "Calibri", fontSize: 10, color: HEX.muted, align: "right" },
});
pres.defineSlideMaster({ title: "RIQ_DARK", background: { color: HEX.navy }, objects: [],
  slideNumber: { x: 12.3, y: 7.05, w: 0.45, h: 0.3, fontFace: "Calibri", fontSize: 10, color: HEX.mist, align: "right" } });

// ---------- helpers ----------
const eurM = v => "€" + (v / 1e6).toFixed(2) + "M";
const eurK = v => "€" + Math.round(v / 1e3).toLocaleString("en-GB") + "k";
const n0 = v => Math.round(v).toLocaleString("en-GB");
const pct = (v, d = 2) => (100 * v).toFixed(d) + "%";
function title(s, t, sub) { s.addText(t, { placeholder: "title" }); if (sub) s.addText(sub, { placeholder: "sub" }); }
function source(s, text) { s.addText("Source: " + text, { x: 0.6, y: 6.68, w: 12.1, h: 0.3, fontSize: 10, color: HEX.muted, margin: 0, isTextBox: true, objectName: "source" }); }
function panel(s, x, y, w, h, name, fill = HEX.panel) { s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x, y, w, h, fill: { color: fill }, line: { color: fill }, rectRadius: 0.08, objectName: name }); }
function stat(s, x, y, w, big, label, opts = {}) {
  s.addText(big, { x, y, w, h: 0.85, fontFace: "Cambria", fontSize: opts.size || 40, bold: true, color: opts.color || HEX.navy, margin: 0, isTextBox: true, valign: "bottom" });
  s.addText(label, { x, y: y + 0.9, w, h: opts.lh || 0.7, fontSize: opts.ls || 14, color: HEX.ink2, margin: 0, isTextBox: true, valign: "top" });
}
function num(s, x, y, n, color = HEX.blue) {
  s.addShape(pres.shapes.OVAL, { x, y, w: 0.42, h: 0.42, fill: { color }, line: { color } });
  s.addText(String(n), { x, y, w: 0.42, h: 0.42, fontSize: 14, bold: true, color: HEX.white, align: "center", valign: "middle", margin: 0, isTextBox: true });
}
function box(s, x, y, w, h, head, body, opts = {}) {
  const dashed = opts.dashed;
  s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x, y, w, h, rectRadius: 0.08, fill: { color: dashed ? HEX.white : (opts.fill || HEX.panel) },
    line: { color: dashed ? HEX.muted : (opts.line || opts.fill || HEX.panel), width: dashed ? 1.25 : 1, dashType: dashed ? "dash" : "solid" }, objectName: "box " + head });
  s.addText([{ text: head, options: { bold: true, fontSize: opts.hs || 15, color: dashed ? HEX.ink2 : (opts.hc || HEX.navy), breakLine: true } },
             { text: body, options: { fontSize: opts.bs || 12.5, color: dashed ? HEX.ink2 : (opts.bc || HEX.ink) } }],
    { x: x + 0.12, y: y + 0.08, w: w - 0.24, h: h - 0.16, valign: "top", margin: 0, isTextBox: true, paraSpaceAfter: 3 });
}
function arrow(s, x1, y1, x2, y2, color = HEX.ink2) { s.addShape(pres.shapes.LINE, { x: x1, y: y1, w: x2 - x1, h: y2 - y1, line: { color, width: 1.5, endArrowType: "triangle" } }); }
const AX = { catAxisLabelColor: HEX.ink2, valAxisLabelColor: HEX.ink2, catAxisLabelFontFace: "+mn-lt", valAxisLabelFontFace: "+mn-lt",
             catAxisLabelFontSize: 11, valAxisLabelFontSize: 11, dataLabelFontFace: "+mn-lt", dataLabelFontSize: 11, dataLabelColor: HEX.ink,
             valGridLine: { color: HEX.grid, size: 0.75 }, catGridLine: { style: "none" }, catAxisLineShow: true, valAxisLineShow: false,
             catAxisLineColor: "B9C3CD", showLegend: false };

// Speaker notes with time cues computed from word count (140 words per minute); demo slide uses a fixed allowance.
let CLOCK = 0;
const mmss = t => Math.floor(t / 60) + ":" + String(Math.round(t % 60)).padStart(2, "0");
function notes(s, text, fixedSecs) {
  const secs = fixedSecs || Math.round(text.split(/\s+/).length / 140 * 60);
  s.addNotes(`[${mmss(CLOCK)}–${mmss(CLOCK + secs)}] ` + text);
  CLOCK += secs;
}

// ---------- 1 Title ----------
let s = pres.addSlide({ masterName: "RIQ_DARK" });
if (HAS_LOGO) {
  s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x: 0.8, y: 0.5, w: LOGO_W * 1.3 + 0.4, h: LOGO_H * 1.3 + 0.3, rectRadius: 0.08, fill: { color: HEX.white }, line: { color: HEX.white }, objectName: "logo panel" });
  s.addImage({ path: LOGO, x: 1.0, y: 0.65, w: LOGO_W * 1.3, h: LOGO_H * 1.3, altText: "SRH University logo", objectName: "SRH logo" });
}
s.addText("RetailIQ", { x: 0.8, y: 1.8, w: 11.5, h: 1.0, fontFace: "Cambria", fontSize: 58, bold: true, color: HEX.white, margin: 0, isTextBox: true });
s.addText("Where is net booked value made, and where should credits be investigated?", { x: 0.8, y: 2.85, w: 11.0, h: 1.1, fontFace: "Cambria", fontSize: 28, color: HEX.white, margin: 0, isTextBox: true, valign: "top" });
s.addText("UK online retailer · 1 Dec 2009 – 9 Dec 2011 · 1.07 million invoice lines in EUR · cloud copy on AWS S3",
  { x: 0.8, y: 4.05, w: 11.5, h: 0.45, fontSize: 17, color: HEX.mist, margin: 0, isTextBox: true });
s.addText([{ text: "Manaf Abbas", options: { bold: true, breakLine: true } }, { text: "SRH University · Big Data and Business Intelligence (BST-CS4BD-08)" }],
  { x: 0.8, y: 5.2, w: 9, h: 0.9, fontSize: 18, color: HEX.white, margin: 0, isTextBox: true });
s.addText("Verified build " + D.output_version + " · github.com/Manaf7775/RetailIQ-BigData-BI", { x: 0.8, y: 6.6, w: 9.5, h: 0.35, fontSize: 12, color: HEX.mist, margin: 0, isTextBox: true });
notes(s, `Good morning. I'm Manaf Abbas. My project is RetailIQ, and it answers one business question for a UK online retailer: which markets and months bring in the most net booked value, and where should the manager investigate credits, the money that is given back? To answer it, I turned about a million raw sales lines into numbers a manager can trust. The one idea I want you to take away: an answer is only as good as the data behind it, and in this project, checking the data properly changed the answer.`);

// ---------- 2 Answer first ----------
s = pres.addSlide({ masterName: "RIQ_CONTENT" });
title(s, `UK makes ${D.uk_share} of net value; half of credits are not returns`, "The answer first");
panel(s, 0.6, 1.75, 3.85, 2.45, "tile net"); panel(s, 4.74, 1.75, 3.85, 2.45, "tile uk"); panel(s, 8.88, 1.75, 3.82, 2.45, "tile credit");
stat(s, 0.85, 1.95, 3.4, D.figs.net_eur, `net booked value (gross ${D.figs.gross_eur} − credits ${D.figs.credit_eur})`, { size: 46, lh: 1.0, ls: 16 });
stat(s, 4.99, 1.95, 3.4, D.uk_share, `of net value comes from the United Kingdom (${D.uk_net})`, { size: 46, lh: 1.0, ls: 16 });
stat(s, 9.13, 1.95, 3.35, D.figs.credit_share, `credit share; ${D.credit_type_shares.nonmerch} of credits are manual, fee or other lines`, { size: 46, color: HEX.orangeText, lh: 1.0, ls: 16 });
s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x: 0.6, y: 4.65, w: 12.1, h: 1.3, rectRadius: 0.08, fill: { color: "EAF2FC" }, line: { color: "EAF2FC" }, objectName: "recommendation" });
s.addText([
  { text: "Recommendation", options: { bold: true, color: HEX.navy, fontSize: 18, breakLine: true } },
  { text: `Investigate UK manual credits (${D.uk_manual}) and marketplace and bank fees (${D.uk_fees}) first. Then assess Ireland and the Netherlands once margin and shipping costs are known.`, options: { color: HEX.ink, fontSize: 17 } }],
  { x: 0.85, y: 4.78, w: 11.6, h: 1.05, margin: 0, isTextBox: true, valign: "top", paraSpaceAfter: 4 });
s.addText("Scope: descriptive and diagnostic. Booked value is not profit or cash; credits are not verified returns.", { x: 0.6, y: 6.15, w: 12.1, h: 0.35, fontSize: 13, color: HEX.ink2, italic: true, margin: 0, isTextBox: true });
source(s, "Gold build " + D.output_version + "; reports/checks/independent_check.json; mart_credit_drivers.");
notes(s, `Here is the answer first. The shop booked ${D.figs.net_eur} net over two years. ${D.uk_share} of it comes from the UK, so this is a UK business with an international tail. The surprise is in the credits: ${D.figs.credit_share} of sales is given back, but only about half of that is merchandise. The other half is manual adjustments and marketplace and bank fees. So my recommendation is to investigate those first: UK manual credits of ${D.uk_manual} and fees of ${D.uk_fees}. The rest of the talk shows how I got here, and why you can trust these numbers.`);

// ---------- 3 Sources ----------
s = pres.addSlide({ masterName: "RIQ_CONTENT" });
title(s, "Two open sources, one euro basis", "Invoice lines are priced in GBP; ECB daily reference rates convert every line to EUR");
box(s, 0.6, 1.75, 5.2, 2.0, "UCI Online Retail II", `${n0(D.rows.raw)} invoice lines in 2 worksheets\nDec 2009 – Dec 2011 · 43 country labels\nXLSX in a ZIP · CC BY 4.0 (D. Chen)`, { hs: 18, bs: 16 });
box(s, 7.5, 1.75, 5.2, 2.0, "ECB EXR.D.GBP.EUR.SP00.A", `Pounds per one euro, daily\n${D.fx.obs} observations, ${D.fx.valid} with a value\nREST API CSV · holidays have no value`, { hs: 18, bs: 16 });
s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x: 5.95, y: 2.18, w: 1.4, h: 1.15, rectRadius: 0.08, fill: { color: HEX.navy }, line: { color: HEX.navy }, objectName: "formula" });
s.addText([{ text: "EUR =", options: { breakLine: true } }, { text: "GBP ÷ rate" }], { x: 5.95, y: 2.18, w: 1.4, h: 1.15, fontSize: 15, bold: true, color: HEX.white, align: "center", valign: "middle", margin: 0, isTextBox: true });
s.addText(`Join rule: latest rate on or before the invoice date, at most 7 days back, never a future rate. All ${n0(D.rows.accepted)} retained lines matched (max lag ${D.fx.max_lag} days).`,
  { x: 0.6, y: 4.0, w: 12.1, h: 0.65, fontSize: 16, color: HEX.ink, margin: 0, isTextBox: true, valign: "top" });
[["Volume", "1.07M lines · 45.6 MB workbook"], ["Variety", "XLSX + API CSV"], ["Velocity", "Frozen batch + daily rates"], ["Veracity", "Duplicates, holidays, missing IDs"]]
  .forEach((v, i) => { const x = 0.6 + i * 3.07; panel(s, x, 4.95, 2.9, 1.3, "V " + v[0]);
    s.addText([{ text: v[0], options: { bold: true, color: HEX.blue, fontSize: 15, breakLine: true } }, { text: v[1], options: { color: HEX.ink, fontSize: 14 } }],
      { x: x + 0.18, y: 5.05, w: 2.6, h: 1.1, margin: 0, isTextBox: true, valign: "middle" }); });
source(s, "archive.ics.uci.edu/dataset/502; data.ecb.europa.eu EXR.D.GBP.EUR.SP00.A; reports/pipeline/source_manifest.json (SHA-256).");
notes(s, `Two open datasets. UCI Online Retail II has every invoice line of the shop: just over a million rows in two Excel sheets, priced in pounds. The European Central Bank publishes the daily euro rate as pounds per euro, so I divide. Each sale takes the latest rate on or before its date, never a future one, and every line found a rate. Why euros? The reader and the four biggest markets outside the UK use euros. I keep pounds alongside, so an exchange-rate effect is never mistaken for a change in trading.`);

// ---------- 4 Architecture ----------
s = pres.addSlide({ masterName: "RIQ_CONTENT" });
title(s, "Medallion pipeline, from raw files to a verified cloud copy", "One command (python run_pipeline.py) rebuilds every layer; outputs change only after all checks pass");
const stages = [["Bronze · raw", "UCI ZIP + ECB CSV\nSHA-256 pinned, read-only", "8A5A2B"],
                ["Silver · validated", "Typed lines with sheet + row lineage\nFX as-of join to EUR\nQuarantine with reasons", "5D6B7A"],
                ["Gold · model", "Star schema: 1 fact, 4 dimensions\n2 marts · Parquet + DuckDB", "8A6A00"],
                ["Serve", "Offline HTML dashboard\nExecuted notebook\nPower BI kit", HEX.navy]];
stages.forEach((st, i) => { const x = 0.6 + i * 3.12; box(s, x, 1.8, 2.74, 2.1, st[0], st[1], { hs: 17, bs: 14.5, hc: st[2] });
  if (i < 3) arrow(s, x + 2.76, 2.85, x + 3.1, 2.85); });
box(s, 0.6, 4.55, 5.86, 1.5, "Checks on every run", "Source hashes · independent DuckDB SQL from Silver\n35 automated tests · two clean builds identical", { hs: 16, bs: 14 });
s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x: 6.84, y: 4.55, w: 5.86, h: 1.5, rectRadius: 0.08, fill: { color: HEX.white }, line: { color: HEX.orange, width: 1.75 }, objectName: "aws box" });
s.addText([{ text: "AWS S3 · Frankfurt (eu-central-1)", options: { bold: true, fontSize: 16, color: HEX.orangeText, breakLine: true } },
           { text: "Gold copied with s3_sync.py, downloaded again and verified\nPrivate, encrypted, versioned bucket from CloudFormation", options: { fontSize: 14, color: HEX.ink } }],
  { x: 6.96, y: 4.63, w: 5.62, h: 1.34, margin: 0, isTextBox: true, valign: "top", paraSpaceAfter: 3 });
arrow(s, 8.21, 3.92, 8.21, 4.53, HEX.orange);
source(s, "src/retailiq/*.py; sql/independent_check.sql; cloud/; reports/tests/verify_runs.json.");
notes(s, `This is how the data flows. Bronze keeps the raw files untouched and checks their fingerprints. Silver cleans every line, converts it to euros and sets rejected rows aside with a reason, so nothing disappears silently. Gold is a star schema with two summary tables for the dashboard, the notebook and Power BI. The key design choice: a run replaces the old results only if every check passes. The verified Gold layer is also stored in AWS in Frankfurt. So this architecture is about trust and traceability, not size.`);

// ---------- 5 Data quality ----------
s = pres.addSlide({ masterName: "RIQ_CONTENT" });
title(s, "Every source row is accounted for exactly once", "Mutually exclusive categories; a failed check stops the run before outputs change");
const eq = [[0.6, 3.0, n0(D.rows.raw), "source rows", HEX.navy], [4.1, 3.0, n0(D.rows.accepted), "accepted lines", HEX.blue],
            [7.6, 2.4, n0(D.rows.overlap), "exact copies (sheet overlap)", HEX.orangeText], [10.5, 2.2, String(D.rows.quarantined), "bad-debt adjustments", HEX.ink2]];
eq.forEach(e => { s.addText(e[2], { x: e[0], y: 1.85, w: e[1], h: 0.9, fontFace: "Cambria", fontSize: 40, bold: true, color: e[4], align: "center", margin: 0, isTextBox: true, valign: "bottom" });
  s.addText(e[3], { x: e[0], y: 2.8, w: e[1], h: 0.45, fontSize: 14, color: HEX.ink2, align: "center", margin: 0, isTextBox: true }); });
[[3.6, "="], [7.1, "+"], [10.0, "+"]].forEach(o => s.addText(o[1], { x: o[0], y: 1.85, w: 0.5, h: 0.9, fontSize: 34, color: HEX.ink2, align: "center", valign: "bottom", margin: 0, isTextBox: true }));
const qc = [["Copies, not new sales", `Both sheets hold 1–9 Dec 2010. All ${n0(D.overlap.rows)} rows match on all 8 fields; ${n0(D.overlap.invoices)} invoices identical. Paired copies removed (−${eurK(D.overlap.value_eur)}).`],
            ["DISTINCT would be wrong", `A blanket DISTINCT also deletes ${n0(D.distinct_extra_removed)} legitimate repeated lines. Pairwise matching keeps them.`],
            ["Every line has a rate", `${n0(D.fx.same_day)} same-day and ${n0(D.fx.earlier)} earlier rates (max ${D.fx.max_lag} days). 0 unmatched, 0 future rates.`]];
qc.forEach((c, i) => box(s, 0.6 + i * 4.1, 3.75, 3.9, 2.15, c[0], c[1], { hs: 17, bs: 15.5 }));
source(s, "reports/pipeline/results.json (row_accounting, overlap, fx); data/quarantine/overlap_excluded.parquet.");
notes(s, `This is the slide that changed the answer. Every one of the ${n0(D.rows.raw)} source rows ends up in exactly one place. While checking, I found that both Excel sheets contain the same nine days of December 2010: ${n0(D.rows.overlap)} rows, each with an identical twin. Counting both would have added about ${eurK(D.overlap.value_eur)} of sales that never happened. I removed only the exact copies. A simple DISTINCT would have been wrong, because it also deletes ${n0(D.distinct_extra_removed)} real repeated lines. Cleaning has to be precise, or you fix one error by creating another.`);

// ---------- 6 Model + KPIs ----------
s = pres.addSlide({ masterName: "RIQ_CONTENT" });
title(s, "Star schema with one fact per invoice line, one KPI contract", "The grain is declared first, so every total traces back to source rows");
const fcx = 3.45, fcy = 3.925;
[[1.7, 2.325, false], [5.2, 2.325, true], [1.7, 5.525, true], [5.2, 5.525, false]].forEach(d => {
  const x = Math.min(d[0], fcx), y = Math.min(d[1], fcy);
  s.addShape(pres.shapes.LINE, { x, y, w: Math.abs(d[0] - fcx), h: Math.abs(d[1] - fcy), flipV: d[2], line: { color: "B9C3CD", width: 1.5 } }); });
[[0.6, 1.85, "dim_date", `${n0(D.model.dim_date)} days`], [4.1, 1.85, "dim_country", `${D.model.dim_country} country labels`],
 [0.6, 5.05, "dim_product", `${n0(D.model.dim_product)} stock codes`], [4.1, 5.05, "dim_customer", `${n0(D.model.dim_customer)} (unknown = key 0)`]]
  .forEach(d => box(s, d[0], d[1], 2.2, 0.95, d[2], d[3], { hs: 15, bs: 13 }));
s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x: 2.15, y: 3.4, w: 2.6, h: 1.05, rectRadius: 0.08, fill: { color: HEX.navy }, line: { color: HEX.navy }, objectName: "fact" });
s.addText([{ text: "fact_invoice_line", options: { bold: true, breakLine: true } }, { text: `${n0(D.model.fact_invoice_line)} rows`, options: { fontSize: 13 } }],
  { x: 2.15, y: 3.4, w: 2.6, h: 1.05, fontSize: 15, color: HEX.white, align: "center", valign: "middle", margin: 0, isTextBox: true });
const kpi = [["KPI", "Definition", "Value"], ["Net booked value", "Gross − credits", D.figs.net_eur], ["Gross value", "Sum of positive lines", D.figs.gross_eur],
             ["Credit value", "Size of negative lines", D.figs.credit_eur], ["Positive invoices", "Distinct invoices with a sale", D.figs.positive_invoices],
             ["Credit share", "Credits ÷ gross (ratio of sums)", D.figs.credit_share]];
s.addTable(kpi.map((r, i) => r.map((c, j) => ({ text: c, options: { bold: i === 0 || j === 0, color: i === 0 ? HEX.white : HEX.ink, fill: { color: i === 0 ? HEX.navy : (i % 2 ? HEX.white : HEX.panel) },
  align: j === 2 ? "right" : "left", fontSize: 14 } }))), { x: 6.85, y: 1.85, w: 5.85, colW: [1.95, 2.75, 1.15], rowH: 0.55, border: { type: "solid", pt: 0.5, color: HEX.grid }, fontFace: "Calibri", valign: "middle" });
s.addText(`Marts: market-month (${D.model.mart_market_month} rows) and credit drivers (${D.model.mart_credit_drivers}). Hashed surrogate keys stay stable across refreshes; joins are many-to-one.`,
  { x: 6.85, y: 5.4, w: 5.85, h: 0.9, fontSize: 13.5, color: HEX.ink2, margin: 0, isTextBox: true, valign: "top" });
source(s, "src/retailiq/model.py, kpi.py; reports/pipeline/results.json (model, integrity).");
notes(s, `To make the numbers easy to query and hard to get wrong, I used a star schema: one fact row per invoice line, linked to date, country, product and customer. Customers without an ID are kept under an unknown key, so no value is lost. All five KPIs are defined once in the code, and the dashboard, the SQL check and Power BI use those same definitions. The credit share, for example, is total credits divided by total sales, never an average of percentages. One definition means one answer, wherever you look.`);

// ---------- 7 Markets ----------
s = pres.addSlide({ masterName: "RIQ_CONTENT" });
title(s, "Outside the UK, Ireland and the Netherlands lead", "Net booked value by market, Dec 2009 – Dec 2011, EUR thousands (UK shown separately)");
s.addChart(pres.charts.BAR, [{ name: "Net EUR k", labels: D.markets.map(m => m[0]), values: D.markets.map(m => Math.round(m[1] / 1e3)) }], {
  x: 0.6, y: 1.7, w: 8.2, h: 4.85, barDir: "bar", chartColors: [HEX.blue], ...AX, catAxisLabelFontSize: 13, dataLabelFontSize: 12, showValue: true, dataLabelPosition: "outEnd",
  dataLabelFormatCode: '#,##0', valAxisHidden: true, valGridLine: { style: "none" }, catAxisOrientation: "maxMin", barGapWidthPct: 45 });
panel(s, 9.1, 1.85, 3.6, 4.55, "uk panel");
s.addText(D.uk_share, { x: 9.35, y: 2.0, w: 3.1, h: 1.0, fontFace: "Cambria", fontSize: 50, bold: true, color: HEX.navy, margin: 0, isTextBox: true, valign: "bottom" });
s.addText(`of net value is the United Kingdom (${D.uk_net})`, { x: 9.35, y: 3.05, w: 3.1, h: 0.75, fontSize: 15, color: HEX.ink2, margin: 0, isTextBox: true, valign: "top" });
s.addText([{ text: "Credit share", options: { bold: true, color: HEX.navy, breakLine: true } },
           { text: `UK ${D.figs.uk_credit_share}\nIreland ${pct(D.markets[0][2])}\nNetherlands ${pct(D.markets[1][2])}`, options: { color: HEX.ink } }],
  { x: 9.35, y: 3.95, w: 3.1, h: 1.45, fontSize: 15, margin: 0, isTextBox: true, valign: "top" });
s.addText("Ranking unchanged by the overlap fix", { x: 9.35, y: 5.6, w: 3.1, h: 0.6, fontSize: 13, italic: true, color: HEX.ink2, margin: 0, isTextBox: true, valign: "top" });
source(s, "Gold mart_market_month; reports/pipeline/country_summary.csv. EIRE is the source label for Ireland.");
notes(s, `Now the findings. The UK makes ${D.uk_share} of net value, so I show it separately. Outside the UK, Ireland and the Netherlands lead, followed by Germany and France. The Netherlands stands out: its credit share is about one percent, against about seven for the UK. The ranking held after the duplicate fix. But these are bookings, not profit, so before calling any market an opportunity we would need margin and shipping costs.`);

// ---------- 8 Months ----------
s = pres.addSlide({ masterName: "RIQ_CONTENT" });
title(s, "November is the strongest complete month in both years", "Net booked value per complete month, EUR millions (December 2011 has 9 days and is excluded)");
const mlab = D.months.map(m => { const [y, mo] = m[0].split("-"); return ["Jan","Feb","Mar","Apr","May","Jun","Jul","Aug","Sep","Oct","Nov","Dec"][+mo - 1] + " " + y.slice(2); });
const isNov = D.months.map(m => m[0].endsWith("-11"));
s.addChart(pres.charts.BAR, [
  { name: "Other months", labels: mlab, values: D.months.map((m, i) => isNov[i] ? 0 : +(m[1] / 1e6).toFixed(3)) },
  { name: "November", labels: mlab, values: D.months.map((m, i) => isNov[i] ? +(m[1] / 1e6).toFixed(3) : 0) }], {
  x: 0.6, y: 1.7, w: 8.5, h: 4.85, barDir: "col", barGrouping: "stacked", chartColors: [HEX.blue, HEX.orange], ...AX, catAxisLabelFontSize: 10, catAxisLabelRotate: -45,
  valAxisMinVal: 0, valAxisLabelFormatCode: '0.0', barGapWidthPct: 35, showLegend: false });
[["November peak", `2010: ${D.nov.eur_2010} · 2011: ${D.nov.eur_2011}\n${D.nov.eur_change} in EUR, ${D.nov.gbp_change} in GBP: trading, not the rate`],
 ["December 2010 corrected", "€0.89M after removing duplicate copies (€1.33M in the original baseline)"],
 ["December 2011", `${D.dec2011} in 9 days; credit share ${D.dec2011_share} from one bulk reversal`]]
  .forEach((c, i) => box(s, 9.35, 1.85 + i * 1.55, 3.35, 1.4, c[0], c[1], { hs: 15, bs: 13.5, hc: i === 0 ? HEX.orangeText : HEX.navy }));
source(s, "Gold mart_market_month (complete months); GBP from the same mart. Two Novembers suggest a pattern, not a proven seasonal law.");
notes(s, `Over time, sales build from September and peak in November in both years: ${D.nov.eur_2010} and ${D.nov.eur_2011}, the pre-Christmas season. The change is similar in euros and pounds, so it is real trading, not the exchange rate. This chart also shows why the duplicate fix matters: December 2010 looked like 1.33 million euros in the original baseline, and the real value is 0.89 million. December 2011 has only nine days, so I leave it out of the comparison.`);

// ---------- 9 Credits ----------
s = pres.addSlide({ masterName: "RIQ_CONTENT" });
title(s, "Investigate manual and fee credits before product returns", `Credit value by line type, all markets, EUR thousands (total ${D.figs.credit_eur})`);
s.addChart(pres.charts.BAR, [{ name: "Credit EUR k", labels: D.credit_types.map(c => c[0]), values: D.credit_types.map(c => Math.round(c[1] / 1e3)) }], {
  x: 0.6, y: 1.7, w: 6.6, h: 3.7, barDir: "bar", chartColors: [HEX.orange], ...AX, catAxisLabelFontSize: 13, dataLabelFontSize: 13, showValue: true, dataLabelPosition: "outEnd",
  dataLabelFormatCode: '#,##0', valAxisHidden: true, valGridLine: { style: "none" }, catAxisOrientation: "maxMin", barGapWidthPct: 45 });
s.addText(`Only ${D.credit_type_shares.merch} of credit value is merchandise; manual adjustments are ${D.credit_type_shares.manual} and marketplace or bank fees ${D.credit_type_shares.fees}.`,
  { x: 0.6, y: 5.55, w: 6.6, h: 0.85, fontSize: 15, color: HEX.ink, margin: 0, isTextBox: true, valign: "top" });
[[`UK manual credits: ${D.uk_manual}`, "Large one-line credit notes; ask finance for the reason behind each"],
 [`UK marketplace and bank fees: ${D.uk_fees}`, "AMAZONFEE and BANK CHARGES are costs booked as credits, not returns"],
 [`Two bulk orders reversed: ${D.bulk_reversals} (${D.bulk_share})`, "80,995 and 74,215 units credited back within minutes"]]
  .forEach((a, i) => { const y = 1.85 + i * 1.3; num(s, 7.6, y + 0.05, i + 1, HEX.orange);
    s.addText([{ text: a[0], options: { bold: true, color: HEX.navy, fontSize: 16, breakLine: true } }, { text: a[1], options: { color: HEX.ink, fontSize: 14 } }],
      { x: 8.2, y, w: 4.5, h: 1.15, margin: 0, isTextBox: true, valign: "top" }); });
s.addText(`Spain's ${D.spain.share} rests on ${D.spain.gross} gross and falls to ${D.spain.share_2011} for Jan–Nov 2011: check invoices before any policy change.`,
  { x: 7.6, y: 5.75, w: 5.1, h: 0.75, fontSize: 13, italic: true, color: HEX.ink2, margin: 0, isTextBox: true, valign: "top" });
source(s, "Gold mart_credit_drivers; reports/pipeline/top_credit_lines.csv.");
notes(s, `This is the main business insight. Of ${D.figs.credit_eur} in credits, only ${D.credit_type_shares.merch} are merchandise credits. ${D.credit_type_shares.manual} are manual adjustments and ${D.credit_type_shares.fees} are Amazon and bank fees, which are costs, not returns. So the manager should start with three things: the UK manual credit notes, the fee lines, and two bulk orders credited back within minutes, which alone are ${D.bulk_share} of all credits. Spain looks high, but on a small base, so that is an invoice check, not a trend.`);

// ---------- 10 AWS cloud ----------
s = pres.addSlide({ masterName: "RIQ_CONTENT" });
title(s, "Gold layer stored and verified in AWS S3 (Frankfurt)", `Cloud copy of build ${D.output_version}; the KPIs are recomputed from the files in S3`);
[["Create", "CloudFormation template builds a private bucket and a least-privilege upload policy"],
 ["Upload", "s3_sync.py writes 6 Gold Parquet files, a SHA-256 manifest and latest.json"],
 ["Verify", "Every file is downloaded again: hashes, encryption and KPIs must match the local build"]]
  .forEach((st, i) => { const y = 1.85 + i * 1.15; num(s, 0.6, y + 0.05, i + 1, HEX.navy);
    s.addText([{ text: st[0], options: { bold: true, color: HEX.navy, fontSize: 16, breakLine: true } }, { text: st[1], options: { color: HEX.ink, fontSize: 14 } }],
      { x: 1.2, y, w: 5.4, h: 1.05, margin: 0, isTextBox: true, valign: "top" }); });
panel(s, 7.0, 1.75, 5.7, 3.45, "governance panel");
s.addText("Security and governance", { x: 7.25, y: 1.88, w: 5.2, h: 0.42, fontSize: 16, bold: true, color: HEX.navy, margin: 0, isTextBox: true });
["All public access blocked", "AES-256 encryption at rest, HTTPS only", "Versioning; old versions expire after 30 days", "No customer data: customer table and key left out", "One immutable folder per build", "Stored in eu-central-1 (Frankfurt)"]
  .forEach((g, i) => { const y = 2.42 + i * 0.44; s.addShape(pres.shapes.OVAL, { x: 7.3, y: y + 0.12, w: 0.16, h: 0.16, fill: { color: HEX.blue }, line: { color: HEX.blue } });
    s.addText(g, { x: 7.6, y, w: 4.95, h: 0.4, fontSize: 14, color: HEX.ink, margin: 0, isTextBox: true, valign: "middle" }); });
s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x: 0.6, y: 5.45, w: 12.1, h: 1.05, rectRadius: 0.06, fill: { color: HEX.navy }, line: { color: HEX.navy }, objectName: "terminal" });
s.addText([{ text: "$ python3 cloud/s3_sync.py --bucket retailiq-datalake-… --region eu-central-1", options: { color: "C9DBEA", breakLine: true } },
           { text: `Verification PASSED: 6 objects, net EUR from S3 = ${D.figs.net_eur_full.replace("€", "")}`, options: { color: "7EE2A8", bold: true } }],
  { x: 0.85, y: 5.52, w: 11.6, h: 0.92, fontFace: "Courier New", fontSize: 15, margin: 0, isTextBox: true, valign: "middle", paraSpaceAfter: 4 });
source(s, "reports/cloud/s3_verification_aws_2026-12-17.json; cloud/retailiq_s3_bucket.yaml; cloud/s3_sync.py.");
notes(s, `To make the result usable beyond my laptop, the verified Gold layer is also stored in the cloud. A CloudFormation template creates a private S3 bucket in Frankfurt: no public access, encrypted, versioned, HTTPS only. My upload script writes the six Gold files with a fingerprint each, downloads them again and recomputes the KPIs from the cloud copy. They match the local build to the cent, and no customer data goes to the cloud. The same principle as everywhere in this project: don't trust a copy until you have checked it.`);

// ---------- 11 Demo ----------
s = pres.addSlide({ masterName: "RIQ_CONTENT" });
title(s, "Live demo: the same answer, interactively", "dashboard/RetailIQ_Dashboard.html: one offline file built from the Gold mart, no server needed");
const shW = 7.4, shH = shW * 768 / 1366;
s.addImage({ path: SHOT, x: 0.6, y: 1.75, w: shW, h: shH, altText: "Screenshot of the RetailIQ dashboard with all markets selected", objectName: "dashboard screenshot" });
s.addShape(pres.shapes.RECTANGLE, { x: 0.6, y: 1.75, w: shW, h: shH, fill: { type: "none" }, line: { color: HEX.line, width: 1 } });
[["All markets", `Cards match slide 2: €${n0(D.totals.net)} net`],
 ["Rank outside the UK", "Ireland, then the Netherlands"], ["Spain, then Jan–Nov 2011", `Credit share ${D.spain.share} → ${D.spain.share_2011}`],
 ["Credits table", "Fees and manual vs merchandise credits"]]
  .forEach((d, i) => { const y = 1.85 + i * 1.0; num(s, 8.4, y + 0.05, i + 1, HEX.blue);
    s.addText([{ text: d[0], options: { bold: true, color: HEX.navy, fontSize: 16, breakLine: true } }, { text: d[1], options: { color: HEX.ink, fontSize: 14 } }],
      { x: 9.0, y, w: 3.7, h: 0.9, margin: 0, isTextBox: true, valign: "top" }); });
s.addText(`Fallback: screenshots in reports/qa/screenshots · ${D.browser_scenarios} browser checks match the independent SQL`, { x: 0.6, y: 6.1, w: 12.1, h: 0.4, fontSize: 13, color: HEX.ink2, italic: true, margin: 0, isTextBox: true });
source(s, "reports/qa/browser_qa.json; reports/qa/screenshots.");
notes(s, `DEMO (fixed allowance 1:45). Open RetailIQ_Dashboard.html. One: with all markets, point at the five cards; net value matches slide two. Two: tick 'Rank markets outside the UK only'; Ireland and the Netherlands come first. Three: choose Spain, show the 15.94 percent credit share, then click 'Jan–Nov 2011' and show it fall to 11.42. Four: scroll to 'Where to investigate credits' and show that fees and manual credits are as large as merchandise credits for the UK. Press Reset. If the browser fails, show the screenshots in reports/qa/screenshots.`, 105);

// ---------- 12 Performance ----------
s = pres.addSlide({ masterName: "RIQ_CONTENT" });
title(s, "At 1M rows one machine is enough; Spark pays to coordinate", `Same Gold Parquet input and query, identical results, median of ${D.bench.repeats} runs`);
s.addChart(pres.charts.BAR, [{ name: "Median seconds", labels: ["DuckDB (SQL on Parquet)", "Pandas", D.bench.spark_name], values: [D.bench.duckdb, D.bench.pandas, D.bench.spark].map(v => +v.toFixed(2)) }], {
  x: 0.6, y: 1.75, w: 6.6, h: 3.4, barDir: "bar", chartColors: [HEX.blue], ...AX, catAxisLabelFontSize: 13, dataLabelFontSize: 13, showValue: true, dataLabelPosition: "outEnd",
  dataLabelFormatCode: '0.00" s"', valAxisHidden: true, valGridLine: { style: "none" }, catAxisOrientation: "maxMin", barGapWidthPct: 50,
  showTitle: true, title: "Query time, seconds (lower is faster)", titleFontFace: "+mn-lt", titleFontSize: 13, titleColor: HEX.ink });
s.addText(`Spark also needs ${D.bench.spark_start.toFixed(1)} s to start. Build machine: ${D.bench.cpus} vCPU, ${D.bench.mem} GB RAM; ${D.bench.spark_name} = two threads in one JVM, not a cluster.`,
  { x: 0.6, y: 5.35, w: 6.6, h: 0.95, fontSize: 13, color: HEX.ink2, margin: 0, isTextBox: true, valign: "top" });
box(s, 7.5, 1.85, 5.2, 1.75, "What the Spark plan shows", "Reads 4 of 15 fact columns (column pruning)\nSmall tables broadcast: joins need no shuffle\n3 shuffles: distinct count, totals and sort", { hs: 16, bs: 14 });
box(s, 7.5, 3.85, 5.2, 1.35, "Verdict", "No universal winner. Spark pays off on a cluster (HDFS + YARN) when data outgrow one machine.", { hs: 16, bs: 14, fill: "EAF2FC" });
source(s, "reports/benchmark/benchmark_summary.csv, benchmark_environment.json, spark_plan_final_after_aqe.txt.");
notes(s, `Is this Big Data? By volume, honestly no: a million rows fits on one machine. So I measured it. The same query took ${D.bench.duckdb.toFixed(2)} seconds in DuckDB, ${D.bench.pandas.toFixed(2)} in Pandas and ${D.bench.spark.toFixed(2)} in Spark, plus ${D.bench.spark_start.toFixed(1)} seconds for Spark to start. Spark's plan reads only the columns it needs and broadcasts the small tables, but still shuffles data three times. Spark pays off on a cluster, when data outgrow one machine. Choosing the right tool for the size is part of the result.`);

// ---------- 13 Decision ----------
s = pres.addSlide({ masterName: "RIQ_DARK" });
s.addText("Decision, limits and next steps", { x: 0.6, y: 0.45, w: 12.1, h: 0.8, fontFace: "Cambria", fontSize: 34, bold: true, color: HEX.white, margin: 0, isTextBox: true });
[["Decide now", `Review UK manual credits (${D.uk_manual}), fees (${D.uk_fees}) and the two bulk reversals first.\nThen assess Ireland and the Netherlands.`],
 ["Limits", "Booked value is not profit or cash; credits are not verified returns.\nTwo years, one retailer.\n23% of lines lack a customer ID."],
 ["Next data", "Margin and shipping cost by market.\nReason codes for manual credits.\nReturns data and current sales."]]
  .forEach((c, i) => { const x = 0.6 + i * 4.1;
    s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x, y: 1.55, w: 3.9, h: 3.4, rectRadius: 0.08, fill: { color: "1B3A57" }, line: { color: "1B3A57" }, objectName: "col " + c[0] });
    s.addText([{ text: c[0], options: { bold: true, fontSize: 22, color: i === 0 ? "FFB38A" : HEX.white, breakLine: true } }, { text: c[1], options: { fontSize: 17, color: "DCE8F2" } }],
      { x: x + 0.25, y: 1.75, w: 3.4, h: 3.05, margin: 0, isTextBox: true, valign: "top", paraSpaceAfter: 8 }); });
s.addText("Thank you. Questions?", { x: 0.6, y: 5.35, w: 8, h: 0.6, fontFace: "Cambria", fontSize: 26, bold: true, color: HEX.white, margin: 0, isTextBox: true });
s.addText(`Net ${D.figs.net_eur} · UK ${D.uk_share} · credit share ${D.figs.credit_share} · github.com/Manaf7775/RetailIQ-BigData-BI`, { x: 0.6, y: 6.05, w: 11.5, h: 0.4, fontSize: 14, color: HEX.mist, margin: 0, isTextBox: true });
notes(s, `To bring it together. The question was where value is made and where to investigate credits. The answer: the UK drives the business, November is the peak, and half of the money given back is fees and manual corrections, so that is where to look first. You can trust these numbers because every row is accounted for, the duplicates were removed precisely, and every figure was recomputed independently, locally and in the cloud. The limits: booked value, not profit, for two years of one shop. Thank you; I'm happy to take questions.`);

// ---------- Backup slides ----------
// B1 before/after
s = pres.addSlide({ masterName: "RIQ_BACKUP" });
title(s, "Before and after the overlap and adjustment review", "Original baseline (16 Dec 2026) against the final verified build");
const ba = [["Measure", "Original baseline", "Final build"], ...D.before_after];
s.addTable(ba.map((r, i) => r.map((c, j) => ({ text: c, options: { bold: i === 0 || j === 0, color: i === 0 ? HEX.white : HEX.ink, fill: { color: i === 0 ? HEX.navy : (i % 2 ? HEX.white : HEX.panel) },
  align: j === 0 ? "left" : "right", fontSize: 12 } }))), { x: 0.6, y: 1.65, w: 12.1, colW: [3.0, 4.55, 4.55], rowH: 0.35, border: { type: "solid", pt: 0.5, color: HEX.grid }, fontFace: "Calibri", valign: "middle" });
s.addText("Changes: December 2010 (−€447,664 duplicate copies) and August 2011 (−€12,623 bad-debt write-off). Market ranking and the November pattern are unchanged; recommendations now prioritise non-merchandise credits.",
  { x: 0.6, y: 6.3, w: 12.1, h: 0.5, fontSize: 12.5, color: HEX.ink2, margin: 0, isTextBox: true });
s.addNotes("Use if asked what changed. The baseline was reproduced exactly before any change, so the difference is due only to the two decisions: removing paired cross-sheet copies and quarantining all six bad-debt adjustment lines.");

// B2 FX and quality
s = pres.addSlide({ masterName: "RIQ_BACKUP" });
title(s, "FX matching and validation rules", "Rule failures are counted per rule; one line can fail more than one");
s.addTable([["Rule", "Failures", "Treatment"], ["negative_unit_price", "5", "Quarantine"], ["bad_debt_adjustment (prefix A / code B)", "6", "Quarantine (all six)"],
  ["missing invoice, stock code, country, price", "0", "Quarantine if present"], ["invalid timestamp or quantity", "0", "Quarantine if present"], ["no FX within 7 days", "0", "Quarantine if present"]]
  .map((r, i) => r.map((c, j) => ({ text: c, options: { bold: i === 0, color: i === 0 ? HEX.white : HEX.ink, fill: { color: i === 0 ? HEX.navy : (i % 2 ? HEX.white : HEX.panel) }, fontSize: 12.5, align: j === 1 ? "right" : "left" } }))),
  { x: 0.6, y: 1.7, w: 6.3, colW: [3.4, 1.0, 1.9], rowH: 0.45, border: { type: "solid", pt: 0.5, color: HEX.grid }, fontFace: "Calibri", valign: "middle" });
s.addText([
  { text: "Kept on purpose", options: { bold: true, color: HEX.navy, breakLine: true } },
  { text: "Credit notes with negative quantity, zero-price lines, missing customer IDs (key 0), service codes (flagged by line type) and repeated lines inside one invoice.", options: { breakLine: true } },
  { text: "FX timing caveat", options: { bold: true, color: HEX.navy, breakLine: true } },
  { text: `${n0(D.fx.before_pub)} same-day matches are for invoices timed before the 14:15 CET (13:15 UK) publication, so the rate was published later that day. This is a retrospective reporting convention; workbook times are assumed to be UK local time.` }],
  { x: 7.2, y: 1.7, w: 5.5, h: 4.5, fontSize: 13.5, color: HEX.ink, margin: 0, isTextBox: true, valign: "top", paraSpaceAfter: 6 });
s.addNotes("Use if asked about quality rules or why some anomalies were kept. Negative quantities are valid credits; negative prices only occur on bad-debt write-offs.");

// B3 storage options
s = pres.addSlide({ masterName: "RIQ_BACKUP" });
title(s, "Storage and platform options for this workload", "Only infrastructure that solves a demonstrated problem was built");
s.addTable([["Option", "Status", "Helps when", "Cost for RetailIQ"],
  ["Local Parquet + DuckDB", "Deployed", "Columnar scans, pruning, compression on one machine", "No ACID, no concurrent writers"],
  ["Lakehouse table (Delta / Iceberg)", "Proposed", "Concurrent writes, time travel, incremental merges", "Extra format and tooling; not needed for one batch"],
  ["Document NoSQL", "Not needed", "Evolving product attributes, key lookups", "Weaker joins; consistency and sharding choices"],
  ["Cloud object storage (AWS S3)", "Deployed, verified", "Shared durable copy, IAM, versioning, audit", "Small storage cost; budget alert recommended"],
  ["Spark cluster (HDFS / YARN)", "Measured locally only", "Data far beyond one machine's memory", "Startup and shuffle overhead at 1M rows"]]
  .map((r, i) => r.map(c => ({ text: c, options: { bold: i === 0, color: i === 0 ? HEX.white : HEX.ink, fill: { color: i === 0 ? HEX.navy : (i % 2 ? HEX.white : HEX.panel) }, fontSize: 12.5 } }))),
  { x: 0.6, y: 1.7, w: 12.1, colW: [3.0, 1.9, 3.8, 3.4], rowH: 0.62, border: { type: "solid", pt: 0.5, color: HEX.grid }, fontFace: "Calibri", valign: "middle" });
s.addNotes("Use if asked why no lakehouse or NoSQL. The core question is answerable with descriptive BI on one machine plus a verified cloud copy in S3; each other option is listed with the problem it would solve.");

// B4 Power BI + reproducibility
s = pres.addSlide({ masterName: "RIQ_BACKUP" });
title(s, "Reproducibility, tests, cloud and Power BI status", "What was verified, and what still needs a Windows PC");
box(s, 0.6, 1.75, 5.95, 3.6, "Verified in this build", `35 pytest tests pass (30 pipeline + 5 S3 emulator tests)\nGold copied to AWS S3 (eu-central-1); KPIs from the cloud copy equal the local build\nTwo clean builds and a repeat run: identical tables and output version\nIndependent SQL check vs Gold: max €0.00 difference\n${D.browser_scenarios} real-browser dashboard checks pass at laptop and projector sizes\nNotebook runs top to bottom from a fresh kernel`, { bs: 15 });
box(s, 6.75, 1.75, 5.95, 3.6, "Not yet verified", "Windows PowerShell run (scripts written, run on Linux only)\nPower BI report: M queries, DAX and expected test values supplied; no .pbix tested yet\nBenchmark on the student's own laptop\nSpeaking time: estimated, not rehearsed", { bs: 15, dashed: true });
s.addNotes("Use if asked how I know the results are right, or about Power BI. Be precise: the Power BI kit is a handoff with expected values, not a tested report.");

// B5 Spark plan detail
s = pres.addSlide({ masterName: "RIQ_BACKUP" });
title(s, "Spark physical plan, read bottom-up", `${D.bench.spark_name}, ${D.bench.partitions} input partitions, ${D.bench.shuffle} shuffle partitions configured, adaptive execution on`);
const plan = [["Scan parquet", "fact: 4 of 15 columns; dims: 2 columns each"], ["BroadcastExchange + BroadcastHashJoin", "small date and country tables copied to every task"],
  ["HashAggregate (partial)", "per partition, keyed by month, country, invoice"], ["Exchange hashpartitioning", "shuffle 1: group rows for the distinct invoice count"],
  ["HashAggregate (merge + partial count)", "combine partial sums"], ["Exchange hashpartitioning", "shuffle 2: by month and country"],
  ["HashAggregate (final)", "gross, credit, net, distinct invoices"], ["Exchange rangepartitioning + Sort", "shuffle 3: global order by month, country"]];
plan.forEach((p, i) => { const y = 1.75 + i * 0.6; num(s, 0.6, y + 0.04, i + 1, i % 2 ? HEX.blue : HEX.navy);
  s.addText([{ text: p[0] + "  ", options: { bold: true, color: HEX.navy } }, { text: p[1], options: { color: HEX.ink } }], { x: 1.15, y, w: 11.5, h: 0.5, fontSize: 14, margin: 0, isTextBox: true, valign: "middle" }); });
s.addNotes("Use if asked to explain the execution plan, lazy evaluation or shuffle. Nothing runs until toPandas() triggers the job; AQE then coalesces the small shuffle partitions.");

(async () => {
  await pres.writeFile({ fileName: OUT });
  const { applyTheme } = require(path.join(SKILL, "scripts/apply_theme.js"));
  await applyTheme(OUT, THEME);
  console.log("Deck written:", OUT);
})();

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
  s.addText(label, { x, y: y + 0.9, w, h: opts.lh || 0.7, fontSize: 14, color: HEX.ink2, margin: 0, isTextBox: true, valign: "top" });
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
  s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x: 0.8, y: 0.45, w: LOGO_W * 1.3 + 0.4, h: LOGO_H * 1.3 + 0.3, rectRadius: 0.08, fill: { color: HEX.white }, line: { color: HEX.white }, objectName: "logo panel" });
  s.addImage({ path: LOGO, x: 1.0, y: 0.6, w: LOGO_W * 1.3, h: LOGO_H * 1.3, altText: "SRH University logo", objectName: "SRH logo" });
}
s.addText("RetailIQ", { x: 0.8, y: 1.6, w: 11.5, h: 1.0, fontFace: "Cambria", fontSize: 54, bold: true, color: HEX.white, margin: 0, isTextBox: true });
s.addText("Where net booked value is made, and where credits should be investigated", { x: 0.8, y: 2.6, w: 11.5, h: 1.1, fontFace: "Cambria", fontSize: 30, color: HEX.white, margin: 0, isTextBox: true, valign: "top" });
s.addText("UK online retailer · 1 Dec 2009 – 9 Dec 2011 · invoice lines converted to EUR with ECB daily reference rates",
  { x: 0.8, y: 3.85, w: 11.5, h: 0.5, fontSize: 18, color: HEX.mist, margin: 0, isTextBox: true });
s.addText([{ text: "Manaf Abbas", options: { bold: true, breakLine: true } }, { text: "SRH University · Big Data and Business Intelligence (BST-CS4BD-08)" }],
  { x: 0.8, y: 5.1, w: 9, h: 0.9, fontSize: 18, color: HEX.white, margin: 0, isTextBox: true });
s.addText("Figures from verified build " + D.output_version + " (independent SQL check passed)", { x: 0.8, y: 6.55, w: 9, h: 0.35, fontSize: 12, color: HEX.mist, margin: 0, isTextBox: true });
notes(s, `Good morning. I'm Manaf Abbas. RetailIQ answers one management question: which markets and months make the most net booked value for a UK online retailer, and where should a commercial manager look first when investigating credits. Everything I show today comes from one verified build of the pipeline, and I'll show you how I checked it.`);

// ---------- 2 Answer first ----------
s = pres.addSlide({ masterName: "RIQ_CONTENT" });
title(s, `UK makes ${D.uk_share} of net value; half of credits are not returns`,
  "Commercial manager's question: which markets and months drive net booked value, and where to investigate credits?");
panel(s, 0.6, 1.85, 3.85, 2.55, "tile net"); panel(s, 4.74, 1.85, 3.85, 2.55, "tile uk"); panel(s, 8.88, 1.85, 3.82, 2.55, "tile credit");
stat(s, 0.85, 2.0, 3.4, D.figs.net_eur, `Net booked value in EUR: gross ${D.figs.gross_eur} less credits ${D.figs.credit_eur}`, { lh: 1.0 });
stat(s, 4.99, 2.0, 3.4, D.uk_share, `of net value comes from the United Kingdom (${D.uk_net}); Ireland and the Netherlands follow`, { lh: 1.0 });
stat(s, 9.13, 2.0, 3.35, D.figs.credit_share, `credit share; ${D.credit_type_shares.nonmerch} of credit value is manual, fee and other non-merchandise lines`, { color: HEX.orangeText, lh: 1.0 });
s.addText([
  { text: "Recommendation  ", options: { bold: true, color: HEX.navy } },
  { text: `Investigate UK manual credits (${D.uk_manual}) and marketplace and bank fees (${D.uk_fees}) before product returns. ` +
          `Review Ireland and the Netherlands as the next markets once margin and shipping costs are known. ` +
          `Treat Spain's ${D.spain.share} credit share as an invoice-level check on a small base, not a trend.`, options: { color: HEX.ink } }],
  { x: 0.6, y: 4.7, w: 12.1, h: 1.3, fontSize: 16, margin: 0, isTextBox: true, valign: "top" });
s.addText("Scope: descriptive and diagnostic. Booked value is not profit or cash; credits are not verified returns.", { x: 0.6, y: 6.15, w: 12.1, h: 0.35, fontSize: 13, color: HEX.ink2, italic: true, margin: 0, isTextBox: true });
source(s, "Gold build " + D.output_version + "; reports/checks/independent_check.json; mart_credit_drivers.");
notes(s, `Here is the answer first. Over the two years, net booked value is ${D.figs.net_eur}: ${D.figs.gross_eur} of positive invoice lines less ${D.figs.credit_eur} of credits. The UK accounts for ${D.uk_share} of it, so overall performance is essentially UK performance. Credits are ${D.figs.credit_share} of gross value, and the important finding is what they consist of: only about half are merchandise credits. The rest are manual adjustments and marketplace or bank fees. So my recommendation is to start the credit investigation with UK manual credits and fee lines, look at Ireland and the Netherlands as the next markets, but only with cost data, and to treat Spain's high share as a small-base check. These are booked values, not profit, and credits are not verified returns.`);

// ---------- 3 Sources ----------
s = pres.addSlide({ masterName: "RIQ_CONTENT" });
title(s, "Two independent sources put every market on one euro basis", "Transaction lines are in GBP; ECB reference rates convert them so markets and months compare in EUR");
box(s, 0.6, 1.8, 5.2, 2.35, "UCI Online Retail II (D. Chen, CC BY 4.0)",
  `${n0(D.rows.raw)} invoice lines in two worksheets (${n0(D.rows.sheet1)} + ${n0(D.rows.sheet2)})\nXLSX in a ZIP · GBP unit prices · 43 country labels\nGrain: one invoice line; worksheet + row = physical source key`, { bs: 14 });
box(s, 7.5, 1.8, 5.2, 2.35, "ECB EXR.D.GBP.EUR.SP00.A",
  `${D.fx.obs} daily observations, ${D.fx.valid} with a value\nREST API CSV · pounds per one euro\n6 TARGET holidays have no value and are rejected`, { bs: 14 });
s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x: 5.95, y: 2.45, w: 1.4, h: 1.05, rectRadius: 0.08, fill: { color: HEX.navy }, line: { color: HEX.navy } });
s.addText([{ text: "EUR =", options: { breakLine: true } }, { text: "GBP ÷ rate" }], { x: 5.95, y: 2.45, w: 1.4, h: 1.05, fontSize: 14, bold: true, color: HEX.white, align: "center", valign: "middle", margin: 0, isTextBox: true });
s.addText([
  { text: "Join rule: ", options: { bold: true } }, { text: `latest valid rate dated on or before the invoice date, at most 7 days earlier; never a future rate. All ${n0(D.rows.accepted)} retained lines matched (max lag ${D.fx.max_lag} days).`, options: { breakLine: true } },
  { text: "What EUR adds: ", options: { bold: true } }, { text: "one currency for comparing markets and months for a euro-based reader, while GBP is kept to separate rate effects from trading.", options: { breakLine: true } },
  { text: "Rate check: ", options: { bold: true } }, { text: `November 2011 vs 2010 net is ${D.nov.eur_change} in EUR and ${D.nov.gbp_change} in GBP, so that change reflects trading, not the exchange rate.` }],
  { x: 0.6, y: 4.4, w: 12.1, h: 1.6, fontSize: 15, color: HEX.ink, margin: 0, isTextBox: true, valign: "top", paraSpaceAfter: 6 });
s.addText("Five Vs, measured: volume 1.07M lines / 45.6 MB workbook · velocity frozen batch + daily rates · variety XLSX + API CSV · veracity duplicates, holidays, missing IDs · value a market and credit decision",
  { x: 0.6, y: 6.12, w: 12.1, h: 0.45, fontSize: 12, color: HEX.ink2, margin: 0, isTextBox: true });
source(s, "archive.ics.uci.edu/dataset/502; data.ecb.europa.eu EXR.D.GBP.EUR.SP00.A; reports/pipeline/source_manifest.json (SHA-256).");
notes(s, `The UCI workbook holds just over a million invoice lines, priced in pounds. The ECB series is pounds per one euro, so I divide, not multiply. Each line takes the latest rate on or before its invoice date, at most seven days back, so weekends and holidays are covered and no future rate is used. Euros put every market on one basis, and I keep pounds alongside: November 2011 against 2010 is up 2.4 percent in euros and 2.7 in pounds, so that change is trading, not currency.`);

// ---------- 4 Architecture ----------
s = pres.addSlide({ masterName: "RIQ_CONTENT" });
title(s, "A file-based medallion pipeline with an independent SQL check", "One command, python run_pipeline.py, rebuilds every layer from read-only Bronze files");
const ay = 1.95, ah = 2.05;
box(s, 0.6, ay, 2.75, ah, "Bronze (raw)", "UCI ZIP + ECB CSV\nSHA-256 pinned; never modified\nRead straight from the ZIP", { hs: 16, bs: 13 });
box(s, 3.75, ay, 2.75, ah, "Silver (validated)", "Typed lines + source sheet/row\nFX as-of join, EUR values\nQuarantine and overlap exclusions with reasons", { hs: 16, bs: 13 });
box(s, 6.9, ay, 2.75, ah, "Gold (model)", "Star schema: 1 fact, 4 dimensions\n2 marts: market-month, credit drivers\nParquet, DuckDB SQL", { hs: 16, bs: 13 });
box(s, 10.05, ay, 2.65, ah, "Serve", "Offline HTML dashboard\nExecuted notebook\nPower BI kit (not yet validated)", { hs: 16, bs: 13 });
arrow(s, 3.38, ay + ah / 2, 3.72, ay + ah / 2); arrow(s, 6.53, ay + ah / 2, 6.87, ay + ah / 2); arrow(s, 9.68, ay + ah / 2, 10.02, ay + ah / 2);
box(s, 3.75, 4.35, 5.9, 1.25, "Verification (ran in this build)", `DuckDB recomputes FX and all KPIs from Silver without reading Gold · ${D.tests.tests || 30} pytest checks · 2 clean builds identical · ${D.browser_scenarios} browser checks`, { fill: "E8F1FC", line: "E8F1FC", hs: 14, bs: 13 });
box(s, 0.6, 4.35, 2.75, 1.25, "Proposed: table format", "Delta/Iceberg for ACID, time travel, concurrent writers", { dashed: true, hs: 13, bs: 12 });
box(s, 10.05, 4.35, 2.65, 1.25, "Proposed: scheduled cloud run", "Object storage + IAM + budget alert", { dashed: true, hs: 13, bs: 12 });
s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x: 0.6, y: 5.9, w: 0.5, h: 0.28, rectRadius: 0.05, fill: { color: HEX.panel }, line: { color: HEX.panel } });
s.addText("Built and run in this project", { x: 1.2, y: 5.85, w: 3.2, h: 0.38, fontSize: 12, color: HEX.ink2, margin: 0, isTextBox: true, valign: "middle" });
s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x: 4.4, y: 5.9, w: 0.5, h: 0.28, rectRadius: 0.05, fill: { color: HEX.white }, line: { color: HEX.muted, dashType: "dash", width: 1.25 } });
s.addText("Proposed extension, not deployed", { x: 5.0, y: 5.85, w: 3.5, h: 0.38, fontSize: 12, color: HEX.ink2, margin: 0, isTextBox: true, valign: "middle" });
source(s, "src/retailiq/*.py; sql/independent_check.sql; reports/tests/verify_runs.json.");
notes(s, `This is a local medallion design on Parquet. Bronze keeps the source files untouched and pinned by hash. Silver types every field, keeps sheet and row for lineage, joins the rate and sets aside rejected and duplicate rows with reasons. Gold is a star schema with two marts. A run only replaces the previous outputs after every check passes. DuckDB then recomputes all KPIs from Silver without reading Gold, and every surface is compared with that. The dashed boxes are extensions, not deployed.`);

// ---------- 5 Reconciliation ----------
s = pres.addSlide({ masterName: "RIQ_CONTENT" });
title(s, "Every source row is accounted for exactly once", "Mutually exclusive categories; a failing check stops the run before outputs are replaced");
const ey = 1.95;
const eq = [[n0(D.rows.raw), "source rows", HEX.navy], ["=", "", HEX.ink2], [n0(D.rows.accepted), "accepted lines", HEX.blue], ["+", "", HEX.ink2],
            [n0(D.rows.overlap), "duplicate copies (sheet overlap)", HEX.orangeText], ["+", "", HEX.ink2], [String(D.rows.quarantined), "bad-debt adjustments quarantined", HEX.orangeText]];
let ex = 0.6; const ew = [2.6, 0.45, 2.6, 0.45, 2.6, 0.45, 2.6];
eq.forEach((e, i) => { const w = ew[i];
  if (e[1]) { panel(s, ex, ey, w, 1.75, "eq" + i); }
  s.addText(e[0], { x: ex, y: ey + 0.15, w, h: 0.8, fontFace: "Cambria", fontSize: e[1] ? 30 : 34, bold: true, color: e[2], align: "center", valign: "middle", margin: 0, isTextBox: true });
  if (e[1]) s.addText(e[1], { x: ex + 0.1, y: ey + 0.98, w: w - 0.2, h: 0.65, fontSize: 13, color: HEX.ink2, align: "center", margin: 0, isTextBox: true, valign: "top" });
  ex += w + 0.08; });
box(s, 0.6, 4.0, 5.95, 1.65, "FX integration",
  `${n0(D.fx.same_day)} lines matched a same-day rate\n${n0(D.fx.earlier)} matched an earlier rate (weekends, holidays; max ${D.fx.max_lag} days)\n${D.fx.unmatched} unmatched · 0 future rates · DuckDB ASOF JOIN agrees on every line`, { bs: 14 });
box(s, 6.75, 4.0, 5.95, 1.65, "Model integrity",
  `0 duplicate keys and 0 orphan facts in all four dimensions\nJoining all dimensions keeps ${n0(D.rows.accepted)} rows: no inflation\nIndependent SQL vs Gold: max difference €0.00 in each of ${D.model.mart_market_month} market-months`, { bs: 14 });
s.addText("Excluded rows stay auditable: each overlap copy is stored with a link to its retained twin (data/quarantine/overlap_excluded.parquet); quarantined rows keep sheet, row and every failed rule.", { x: 0.6, y: 5.85, w: 12.1, h: 0.6, fontSize: 13.5, color: HEX.ink2, margin: 0, isTextBox: true, valign: "top" });
source(s, "reports/pipeline/results.json (row_accounting, integrity); reports/checks/independent_check.json.");
notes(s, `This is the reconciliation. ${n0(D.rows.raw)} physical rows go into exactly one of three categories: ${n0(D.rows.accepted)} accepted, ${n0(D.rows.overlap)} duplicate copies from the worksheet overlap, and ${D.rows.quarantined} bad-debt adjustments in quarantine. Each excluded row keeps its sheet, row and reason. The FX join matched everything, and DuckDB's own as-of join picks the same rate date for every line. In the model there are no duplicate keys, no orphan facts, and joining all four dimensions keeps the row count, so nothing is double counted. Rule failures are counted per rule, because one line can fail two rules.`);

// ---------- 6 Overlap ----------
s = pres.addSlide({ masterName: "RIQ_CONTENT" });
title(s, `Only exact cross-sheet copies are removed: ${eurK(D.overlap.value_eur)} off net value`, "Both worksheets contain 1–9 December 2010; the evidence shows the rows are copies, not new bookings");
s.addText([
  { text: "Evidence", options: { bold: true, color: HEX.navy, fontSize: 16, breakLine: true } },
  { text: `${n0(D.overlap.rows)} rows in each sheet for 1–9 Dec 2010`, options: { bullet: true, breakLine: true } },
  { text: "Identical on all 8 original fields, compared with original cell types and nulls as equal", options: { bullet: true, breakLine: true } },
  { text: `Same multiplicity for every line; all ${n0(D.overlap.invoices)} invoices identical`, options: { bullet: true, breakLine: true } },
  { text: `${D.overlap.repeats} legitimate repeats inside an invoice appear in both sheets and are kept`, options: { bullet: true, breakLine: true } },
  { text: `${D.overlap.norm_only} matches depend on trimming or type changes`, options: { bullet: true, breakLine: true } },
  { text: "Policy", options: { bold: true, color: HEX.navy, fontSize: 16, breakLine: true } },
  { text: "Keep the 'Year 2010-2011' copy; exclude each paired copy and link it to its retained twin. No date range is deleted and no fixed amount subtracted.", options: { bullet: true } }],
  { x: 0.6, y: 1.8, w: 6.1, h: 4.6, fontSize: 14, color: HEX.ink, margin: 0, isTextBox: true, valign: "top", paraSpaceAfter: 5 });
const distinctExtra = D.scenarios[0][1] - D.overlap.value_eur - D.scenarios[2][1];
s.addChart(pres.charts.BAR, [{ name: "EUR k removed", labels: ["Overlap copies (adopted)", "Bad-debt write-off (adopted)", "Legitimate repeats (DISTINCT, rejected)"],
  values: [D.overlap.value_eur, D.bad_debt_positive_eur, distinctExtra].map(v => Math.round(v / 1e3)) }], {
  x: 7.0, y: 1.8, w: 5.7, h: 3.4, barDir: "bar", chartColors: [HEX.orange], ...AX, showValue: true, dataLabelPosition: "outEnd", dataLabelFormatCode: '"−€"#,##0"k"',
  valAxisMinVal: 0, valAxisMaxVal: 500, valAxisLabelFormatCode: '"€"#,##0"k"', catAxisOrientation: "maxMin", barGapWidthPct: 70,
  showTitle: true, title: "What each treatment removes from net value (EUR thousands)", titleFontFace: "+mn-lt", titleFontSize: 13, titleColor: HEX.ink });
s.addText(`Net value: original baseline ${eurM(D.scenarios[0][1])} → adopted ${eurM(D.scenarios[1][1])}. A blanket DISTINCT would have removed ${n0(D.distinct_extra_removed)} more lines that are legitimate repeats. The positive bad-debt write-off is quarantined with its five negative twins.`,
  { x: 7.0, y: 5.3, w: 5.7, h: 1.2, fontSize: 13, color: HEX.ink2, margin: 0, isTextBox: true, valign: "top" });
source(s, "src/retailiq/overlap.py; data/quarantine/overlap_excluded.parquet; reports/pipeline/scenario_comparison.csv. Baseline figure is the original run, shown for comparison.");
notes(s, `The biggest correction concerns the overlap. Both worksheets cover the first nine days of December 2010. I compared the two sheets on all eight original fields, keeping the original cell types and treating empty cells as equal, and I numbered repeated lines so that two identical lines on one invoice are matched one to one, not collapsed. Every one of the ${n0(D.overlap.rows)} rows has a twin in the other sheet with the same multiplicity, all ${n0(D.overlap.invoices)} invoices are identical, and no match depends on normalisation. So these are copies. I keep the later sheet, exclude each paired copy and store a link to the row it duplicates. A blanket DISTINCT would have been wrong: it removes legitimate repeated lines too. The adopted policy lowers net value by about ${eurK(D.overlap.value_eur)}, almost all of it in December 2010, which falls from €1.33M to €0.89M.`);

// ---------- 7 Star schema + KPIs ----------
s = pres.addSlide({ masterName: "RIQ_CONTENT" });
title(s, "One invoice line per fact row; five KPIs from one contract", "Grain is declared first, so every total can be traced to source rows");
const fx0 = 2.35, fy0 = 3.15;
box(s, fx0, fy0, 2.6, 1.25, "fact_invoice_line", `${n0(D.model.fact_invoice_line)} rows\ngrain: sheet + row`, { fill: HEX.navy, hc: HEX.white, bc: HEX.white, hs: 14, bs: 12 });
const dims = [["dim_date", `${n0(D.model.dim_date)} days; partial-month flag`, 0.6, 1.8], ["dim_country", `${D.model.dim_country} labels; display names`, 3.15, 1.8],
              ["dim_product", `${n0(D.model.dim_product)} codes; line type`, 0.6, 4.8], ["dim_customer", `${n0(D.model.dim_customer)} incl. unknown key 0`, 3.15, 4.8]];
dims.forEach(d => box(s, d[2], d[3], 2.3, 0.95, d[0], d[1], { hs: 13, bs: 11.5 }));
arrow(s, 1.75, 2.75, 2.6, 3.15); arrow(s, 4.3, 2.75, 4.0, 3.15); arrow(s, 1.75, 4.8, 2.6, 4.4); arrow(s, 4.3, 4.8, 4.0, 4.4);
s.addText("Many-to-one joins; hashed surrogate keys stay the same across refreshes", { x: 0.6, y: 5.9, w: 5.0, h: 0.6, fontSize: 12, color: HEX.ink2, margin: 0, isTextBox: true });
const kpiRows = [["KPI", "Definition", "Value"],
  ["Net booked value", "Gross − credits (sum of all line values)", D.figs.net_eur],
  ["Gross positive value", "Sum of positive line values", D.figs.gross_eur],
  ["Credit value", "Magnitude of negative line values", D.figs.credit_eur],
  ["Positive invoices", "Distinct invoices with a positive line", D.figs.positive_invoices],
  ["Credit share", "Credits ÷ gross (ratio of sums; blank if gross = 0)", D.figs.credit_share]];
s.addTable(kpiRows.map((r, i) => r.map((c, j) => ({ text: c, options: { bold: i === 0 || j === 0, color: i === 0 ? HEX.white : HEX.ink,
  fill: { color: i === 0 ? HEX.navy : (i % 2 ? HEX.white : HEX.panel) }, align: j === 2 ? "right" : "left", fontSize: 13 } }))),
  { x: 6.1, y: 1.85, w: 6.6, colW: [1.95, 3.45, 1.2], rowH: 0.52, border: { type: "solid", pt: 0.5, color: HEX.grid }, fontFace: "Calibri", valign: "middle" });
s.addText(`Marts: market-month (${D.model.mart_market_month} rows) and credit drivers (${D.model.mart_credit_drivers} rows). No invoice spans two market-months, so summed invoice counts equal distinct counts; tests check this in several filter contexts.`,
  { x: 6.1, y: 5.2, w: 6.6, h: 1.0, fontSize: 13, color: HEX.ink2, margin: 0, isTextBox: true, valign: "top" });
source(s, "src/retailiq/model.py, kpi.py; tests/test_build.py.");
notes(s, `The star schema has one fact row per retained source invoice line. The line, not the invoice, is the grain, because one invoice has many lines. It joins many-to-one to date, country, product and customer. Missing customer IDs map to an unknown member, key zero, so their value is kept. Surrogate keys are hashes of the natural key, so a stock code keeps the same key after a refresh. The five KPIs come from one definition in the code, and the dashboard, independent SQL and Power BI measures all implement the same formulas. Net is gross minus credits, and the credit share is a ratio of sums, never an average of percentages.`);

// ---------- 8 Markets ----------
s = pres.addSlide({ masterName: "RIQ_CONTENT" });
title(s, "Outside the UK, Ireland and the Netherlands lead", "Net booked value by market, Dec 2009 – Dec 2011 (UK shown separately so the others are readable)");
panel(s, 0.6, 1.85, 3.3, 4.55, "uk tile");
stat(s, 0.85, 2.05, 2.9, D.uk_share, `United Kingdom share of net value (${D.uk_net})`, { size: 44, lh: 0.9 });
s.addText(`Credit share: UK ${D.figs.uk_credit_share}, Ireland ${pct(D.markets[0][2])}, Netherlands ${pct(D.markets[1][2])}.\nRanking unchanged by the overlap fix.`,
  { x: 0.85, y: 3.55, w: 2.9, h: 2.0, fontSize: 14, color: HEX.ink, margin: 0, isTextBox: true, valign: "top" });
s.addChart(pres.charts.BAR, [{ name: "Net EUR k", labels: D.markets.map(m => m[0]), values: D.markets.map(m => Math.round(m[1] / 1e3)) }], {
  x: 4.2, y: 1.8, w: 8.5, h: 4.65, barDir: "bar", chartColors: [HEX.blue], ...AX, showValue: true, dataLabelPosition: "outEnd", dataLabelFormatCode: '"€"#,##0"k"',
  valAxisMinVal: 0, valAxisLabelFormatCode: '"€"#,##0"k"', catAxisOrientation: "maxMin", barGapWidthPct: 60,
  showTitle: true, title: "Net booked value, markets outside the UK (EUR thousands)", titleFontFace: "+mn-lt", titleFontSize: 13, titleColor: HEX.ink });
source(s, "Gold mart_market_month; reports/pipeline/country_summary.csv. EIRE is the source label for Ireland.");
notes(s, `By market, the UK dominates with ${D.uk_share} of net value, so I show it separately. Among the other markets, Ireland and the Netherlands lead at roughly seven hundred and six hundred and forty thousand euros, followed by Germany and France. The Netherlands is interesting because its credit share is only about one percent. The ranking did not change after the overlap correction. These are bookings, so before calling any of them an opportunity we would need margin, shipping cost and current demand.`);

// ---------- 9 Months ----------
s = pres.addSlide({ masterName: "RIQ_CONTENT" });
title(s, "November is the strongest complete month in both years", "Net booked value per complete month, EUR M; December 2011 (9 days) excluded from this comparison");
s.addChart(pres.charts.BAR, [{ name: "Net EUR M", labels: D.months.map(m => { const [y, mo] = m[0].split("-"); return ["Jan","Feb","Mar","Apr","May","Jun","Jul","Aug","Sep","Oct","Nov","Dec"][+mo - 1] + " " + y.slice(2); }),
  values: D.months.map(m => +(m[1] / 1e6).toFixed(3)) }], {
  x: 0.6, y: 1.75, w: 8.6, h: 4.75, barDir: "col", chartColors: [HEX.blue], ...AX, showValue: false, valAxisMinVal: 0, valAxisLabelFormatCode: '"€"0.0"M"',
  catAxisLabelRotate: 270, catAxisLabelFontSize: 10, barGapWidthPct: 45 });
box(s, 9.5, 1.85, 3.2, 1.35, "November", `2010: ${D.nov.eur_2010} · 2011: ${D.nov.eur_2011}\nEUR ${D.nov.eur_change}, GBP ${D.nov.gbp_change}`, { bs: 13.5 });
box(s, 9.5, 3.35, 3.2, 1.45, "December 2010 corrected", "€0.89M after removing sheet-overlap copies (was €1.33M in the original baseline)", { bs: 13.5 });
box(s, 9.5, 4.95, 3.2, 1.45, "December 2011", `${D.dec2011} in 9 days, credit share ${D.dec2011_share}: not comparable with full months`, { bs: 13.5 });
source(s, "Gold mart_market_month (complete months); GBP from the same mart. Two Novembers do not prove a seasonal law.");
notes(s, `Over time, value builds from September and peaks in November in both years, ${D.nov.eur_2010} and ${D.nov.eur_2011}. With only two years I describe this as a pattern to plan around, not a proven seasonal effect. Two corrections matter here: December 2010 was inflated by the duplicated rows and is now 0.89 million euros, and December 2011 has only nine days, so I exclude it from full-month comparisons; its high credit share comes from a single large reversal.`);

// ---------- 10 Credits ----------
s = pres.addSlide({ masterName: "RIQ_CONTENT" });
title(s, "Investigate manual and fee credits before product returns", `Credit value by line type, all markets (total ${D.figs.credit_eur})`);
s.addChart(pres.charts.BAR, [{ name: "Credit EUR k", labels: D.credit_types.map(c => c[0]), values: D.credit_types.map(c => Math.round(c[1] / 1e3)) }], {
  x: 0.6, y: 1.75, w: 5.6, h: 3.6, barDir: "bar", chartColors: [HEX.orange], ...AX, showValue: true, dataLabelPosition: "outEnd", dataLabelFormatCode: '"€"#,##0"k"',
  valAxisMinVal: 0, valAxisMaxVal: 1000, valAxisLabelFormatCode: '"€"#,##0"k"', catAxisOrientation: "maxMin", barGapWidthPct: 55 });
s.addText(`Merchandise credits are ${D.credit_type_shares.merch} of credit value; manual adjustments ${D.credit_type_shares.manual} and marketplace or bank fees ${D.credit_type_shares.fees}.`,
  { x: 0.6, y: 5.45, w: 5.6, h: 0.9, fontSize: 13, color: HEX.ink2, margin: 0, isTextBox: true, valign: "top" });
const inv = [[`UK manual credits: ${D.uk_manual}`, "Large one-line 'Manual' credit notes; ask finance for the reason behind each"],
             [`UK marketplace and bank fees: ${D.uk_fees}`, "AMAZONFEE and BANK CHARGES are costs booked as credits, not returns"],
             [`Two bulk orders reversed within minutes: ${D.bulk_reversals}`, `80,995 and 74,215 units, ${D.bulk_share} of all credits; they explain December 2011's ${D.dec2011_share}`],
             [`Spain: ${D.spain.share} on ${D.spain.gross} gross`, `Falls to ${D.spain.share_2011} for Jan–Nov 2011; check invoice by invoice before any policy change`]];
inv.forEach((r, i) => { const y = 1.85 + i * 1.12; num(s, 6.6, y + 0.05, i + 1, HEX.orangeText);
  s.addText([{ text: r[0], options: { bold: true, color: HEX.navy, breakLine: true } }, { text: r[1], options: { color: HEX.ink } }],
    { x: 7.2, y, w: 5.5, h: 1.0, fontSize: 14, margin: 0, isTextBox: true, valign: "top" }); });
source(s, "Gold mart_credit_drivers; reports/pipeline/top_credit_lines.csv. High shares in Singapore, Hong Kong and Norway come mainly from fee and manual lines on small bases.");
notes(s, `This is the credit answer. Of ${D.figs.credit_eur} in credits, only ${D.credit_type_shares.merch} are merchandise credits. Manual adjustments are ${D.credit_type_shares.manual} and marketplace or bank fees ${D.credit_type_shares.fees}. So the investigation order I recommend is: first, the UK manual credit notes, which are large single lines; second, the Amazon fees and bank charges, which are costs, not returns; third, two bulk orders of eighty thousand and seventy-four thousand units that were credited back within minutes and alone make up ${D.bulk_share} of credits; and only then Spain, whose ${D.spain.share} rests on a small gross base and falls to ${D.spain.share_2011} in 2011.`);

// ---------- 11 Demo ----------
s = pres.addSlide({ masterName: "RIQ_CONTENT" });
title(s, "Live demo: the same answer, interactively", "dashboard/RetailIQ_Dashboard.html · one offline file built from the Gold mart, no server or network");
s.addImage({ path: SHOT, x: 0.6, y: 1.75, w: 7.2, h: 4.05, altText: "Screenshot of the RetailIQ dashboard with all markets selected", objectName: "dashboard screenshot" });
s.addShape(pres.shapes.RECTANGLE, { x: 0.6, y: 1.75, w: 7.2, h: 4.05, fill: { type: "none" }, line: { color: HEX.line, width: 0.75 } });
const steps = [["All markets", `Cards match slide 2: €${n0(D.totals.net)} net`], ["Rank outside the UK", "Ireland, then the Netherlands"],
               ["Spain, then Jan–Nov 2011", `${D.spain.share} → ${D.spain.share_2011} credit share`], ["Credits table", "Fees and manual vs merchandise credits"],
               ["Complete months only, Reset", "Partial December removed; full view restored"]];
steps.forEach((st, i) => { const y = 1.8 + i * 0.82; num(s, 8.15, y + 0.03, i + 1);
  s.addText([{ text: st[0], options: { bold: true, color: HEX.navy, breakLine: true } }, { text: st[1], options: { color: HEX.ink2 } }],
    { x: 8.72, y, w: 4.0, h: 0.78, fontSize: 14, margin: 0, isTextBox: true, valign: "top" }); });
s.addText(`Fallback: screenshots in reports/qa/screenshots. Tested in a Chromium browser: ${D.browser_scenarios} scenarios match the independent SQL, no console errors, no network requests.`,
  { x: 0.6, y: 5.95, w: 12.1, h: 0.6, fontSize: 13, color: HEX.ink2, margin: 0, isTextBox: true });
source(s, "reports/qa/browser_qa.json; reports/qa/screenshots.");
notes(s, `DEMO (fixed allowance 1:45). Open RetailIQ_Dashboard.html from the RetailIQ dashboard folder. One: with all markets, point at the five cards and the coverage line; the net value matches slide two. Two: tick 'Rank markets outside the UK only'; Ireland and the Netherlands come first. Three: choose Spain; show the 15.94 percent credit share with its euro amount, then click 'Jan–Nov 2011' and show it fall to 11.42. Four: scroll to 'Where to investigate credits' and show that fees, manual and other credits are as large as merchandise credits for the UK. Five: tick 'Complete months only', then press Reset. If the browser fails, show the screenshots in reports/qa/screenshots in the same order.`, 105);

// ---------- 12 Performance ----------
s = pres.addSlide({ masterName: "RIQ_CONTENT" });
title(s, "At 1M rows one machine is enough; Spark pays to coordinate", `Same Gold Parquet input, same market-month query, results identical across engines (median of ${D.bench.repeats} runs)`);
s.addChart(pres.charts.BAR, [{ name: "Median seconds", labels: ["DuckDB (SQL on Parquet)", "Pandas (read + merge + group)", D.bench.spark_name + " (Parquet)"],
  values: [D.bench.duckdb, D.bench.pandas, D.bench.spark].map(v => +v.toFixed(2)) }], {
  x: 0.6, y: 1.8, w: 6.4, h: 3.2, barDir: "bar", chartColors: [HEX.blue], ...AX, showValue: true, dataLabelPosition: "outEnd", dataLabelFormatCode: '0.00" s"',
  valAxisMinVal: 0, valAxisLabelFormatCode: '0.0" s"', catAxisOrientation: "maxMin", barGapWidthPct: 60,
  showTitle: true, title: "End-to-end query time, seconds (lower is faster)", titleFontFace: "+mn-lt", titleFontSize: 13, titleColor: HEX.ink });
s.addText(`Spark also needs ${D.bench.spark_start.toFixed(1)} s to start its session. Machine: ${D.bench.cpus} vCPU ${D.bench.cpu.replace(/\(R\)/g, "")}, ${D.bench.mem} GB RAM; DuckDB ${D.bench.duckdb_version}, pandas ${D.bench.pandas_version}, Spark ${D.bench.spark_version}; 1 warm-up, then ${D.bench.repeats} timed runs; Spark plan rebuilt each run, no caching.`,
  { x: 0.6, y: 5.1, w: 6.4, h: 1.3, fontSize: 12.5, color: HEX.ink2, margin: 0, isTextBox: true, valign: "top" });
s.addText([
  { text: "What the Spark plan shows", options: { bold: true, color: HEX.navy, fontSize: 16, breakLine: true } },
  { text: "Reads only 4 fact columns (column pruning in Parquet)", options: { bullet: true, breakLine: true } },
  { text: "Broadcasts the small date and country tables: joins need no shuffle", options: { bullet: true, breakLine: true } },
  { text: "Three shuffle exchanges: for the distinct invoice count, the market-month totals and the sort", options: { bullet: true, breakLine: true } },
  { text: "Partial then final aggregation, like MapReduce combine and reduce; AQE coalesces partitions", options: { bullet: true, breakLine: true } },
  { text: `local[2] is two threads in one JVM, not a cluster. On HDFS with YARN, tasks read blocks on many nodes and shuffles cross the network, which pays off only at far larger volumes.`, options: { bullet: true } }],
  { x: 7.35, y: 1.8, w: 5.35, h: 4.65, fontSize: 14, color: HEX.ink, margin: 0, isTextBox: true, valign: "top", paraSpaceAfter: 6 });
source(s, "reports/benchmark/benchmark_summary.csv, benchmark_environment.json, spark_plan_final_after_aqe.txt. Measured on the build machine, not the student PC.");
notes(s, `Same Parquet input, same query, one warm-up and five timed runs, identical results from all three engines. DuckDB took ${D.bench.duckdb.toFixed(2)} seconds, Pandas ${D.bench.pandas.toFixed(2)} and Spark ${D.bench.spark.toFixed(2)}, plus ${D.bench.spark_start.toFixed(1)} seconds to start. The plan shows why: Spark prunes columns and broadcasts the small tables, but still needs three shuffles. This is local parallelism, not a cluster. At a million rows one machine is enough; there is no universal winner.`);

// ---------- 13 Decision ----------
s = pres.addSlide({ masterName: "RIQ_DARK" });
s.addText("Decision, uncertainty and the next data needed", { x: 0.6, y: 0.4, w: 12.1, h: 0.8, fontFace: "Cambria", fontSize: 32, bold: true, color: HEX.white, margin: 0, isTextBox: true });
const cols = [["Decision", `Owner: commercial manager.\nMetric: credit EUR by line type and market.\nAction now: review UK manual credits (${D.uk_manual}), fees (${D.uk_fees}) and the two bulk reversals.\nNext: assess Ireland and the Netherlands.`],
              ["Uncertainty", "Booked value is not profit or cash; credits are not verified returns.\nTwo years, one retailer, frozen extract.\n23% of lines lack a customer ID.\nECB daily rate is a reporting convention."],
              ["Next data needed", "Margin and shipping cost by market.\nReason codes for manual credits; fee contracts.\nVerified returns data.\nCurrent sales to test whether patterns still hold."]];
cols.forEach((c, i) => { const x = 0.6 + i * 4.1;
  s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x, y: 1.55, w: 3.9, h: 4.35, rectRadius: 0.08, fill: { color: "1B3A57" }, line: { color: "1B3A57" } });
  s.addText([{ text: c[0], options: { bold: true, fontSize: 22, color: HEX.white, breakLine: true } }, { text: c[1], options: { fontSize: 17, color: "DCE8F2" } }],
    { x: x + 0.25, y: 1.75, w: 3.4, h: 4.0, margin: 0, isTextBox: true, valign: "top", paraSpaceAfter: 8 }); });
s.addText(`Net ${D.figs.net_eur} · UK ${D.uk_share} · credit share ${D.figs.credit_share} · build ${D.output_version}`, { x: 0.6, y: 6.45, w: 12.1, h: 0.4, fontSize: 13, color: HEX.mist, margin: 0, isTextBox: true });
notes(s, `To close. The decision this supports is narrow and practical: the commercial manager should first review the UK manual credits, the fee lines and the two bulk reversals, because that is where most credit value sits, and then assess Ireland and the Netherlands. The uncertainty is clear: these are booked values over two years for one retailer, not profit or verified returns, and almost a quarter of lines have no customer ID. To go further I would need margins and shipping costs, reasons for manual credits, returns data and current sales. Thank you; I'm happy to take questions.`);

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
  ["Cloud object storage + compute", "Proposed sketch", "Scheduled runs, shared access, IAM, audit", "Spend and governance; budget alerts required"],
  ["Spark cluster (HDFS / YARN)", "Measured locally only", "Data far beyond one machine's memory", "Startup and shuffle overhead at 1M rows"]]
  .map((r, i) => r.map(c => ({ text: c, options: { bold: i === 0, color: i === 0 ? HEX.white : HEX.ink, fill: { color: i === 0 ? HEX.navy : (i % 2 ? HEX.white : HEX.panel) }, fontSize: 12.5 } }))),
  { x: 0.6, y: 1.7, w: 12.1, colW: [3.0, 1.9, 3.8, 3.4], rowH: 0.62, border: { type: "solid", pt: 0.5, color: HEX.grid }, fontFace: "Calibri", valign: "middle" });
s.addNotes("Use if asked why no lakehouse, NoSQL or cloud. The core question is answerable with descriptive BI on one machine; each option is listed with the problem it would solve.");

// B4 Power BI + reproducibility
s = pres.addSlide({ masterName: "RIQ_BACKUP" });
title(s, "Reproducibility, tests and Power BI status", "What was verified in this build, and what still needs a Windows PC");
box(s, 0.6, 1.75, 5.95, 3.6, "Verified in this build", `${D.tests.tests || 30} pytest tests pass (unit fixtures + build checks)\nTwo clean builds and a repeat run: identical tables and output version\nFailure paths: missing or changed Bronze file, wrong currency direction, previous outputs kept\nIndependent SQL check vs Gold: max €0.00 difference\n${D.browser_scenarios} real-browser dashboard checks pass at laptop and projector sizes\nNotebook runs top to bottom from a fresh kernel`, { bs: 15 });
box(s, 6.75, 1.75, 5.95, 3.6, "Not yet verified", "Windows PowerShell run (scripts written, run on Linux only)\nPower BI report: M queries, DAX and expected test values supplied; no .pbix built because Power BI Desktop was unavailable\nBenchmark on the student's own laptop\nSpeaking time: estimated, not rehearsed", { bs: 15, dashed: true });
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

"""Build the offline RetailIQ dashboard from the final Gold mart.

Output: dashboard/RetailIQ_Dashboard.html (single file, no network, no libraries).
"""
from __future__ import annotations

import json
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "dashboard" / "RetailIQ_Dashboard.html"

FIELDS = ["month", "country", "display_name", "is_specific_market", "month_is_complete", "lines",
          "gross_eur", "credit_eur", "net_eur", "positive_invoices", "credit_invoices",
          "credit_merchandise_eur", "credit_non_merchandise_eur", "gross_gbp", "credit_gbp", "net_gbp"]


def payload() -> tuple[list[dict], dict]:
    mm = pd.read_parquet(ROOT / "data/gold/mart_market_month.parquet")[FIELDS]
    res = json.loads((ROOT / "reports/pipeline/results.json").read_text(encoding="utf-8"))
    dd = pd.read_parquet(ROOT / "data/gold/dim_date.parquet")
    months = sorted(dd["month"].unique())
    partial = sorted(dd.loc[~dd["month_is_complete"], "month"].unique())
    rows = []
    for r in mm.itertuples(index=False):
        d = r._asdict()
        for k in ["gross_eur", "credit_eur", "net_eur", "credit_merchandise_eur", "credit_non_merchandise_eur",
                  "gross_gbp", "credit_gbp", "net_gbp"]:
            d[k] = round(float(d[k]), 6)
        for k in ["lines", "positive_invoices", "credit_invoices"]:
            d[k] = int(d[k])
        d["is_specific_market"] = bool(d["is_specific_market"])
        d["month_is_complete"] = bool(d["month_is_complete"])
        rows.append(d)
    first = pd.Timestamp(res["coverage"]["first_invoice"]).strftime("%d %b %Y")
    last = pd.Timestamp(res["coverage"]["last_invoice"]).strftime("%d %b %Y")
    meta = {
        "months": months,
        "partial_months": partial,
        "coverage": f"{first} – {last}",
        "generated_utc": res["generated_utc"],
        "output_version": res["output_version"][:12],
        "run_id": res["run_id"],
        "accepted_lines": res["row_accounting"]["accepted"],
        "overlap_excluded": res["row_accounting"]["overlap_excluded"],
        "quarantined": res["row_accounting"]["quarantined"],
        "invoices_span_groups": res["integrity"]["invoices_in_multiple_market_months"],
        "small_market_gross_eur": 10000,
    }
    return rows, meta


TEMPLATE = r"""<!doctype html>
<html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>RetailIQ | Net booked value and credit exposure</title>
<style>
:root{--surface:#ffffff;--page:#f4f6f8;--line:#e3e7ec;--grid:#e9edf1;--ink:#17222d;--ink2:#4f5d6b;--ink3:#6b7785;
--net:#257de0;--credit:#f47230;--muted:#c3cbd3;--warn-bg:#fff6e0;--warn:#8a5a00;--focus:#0e3d7e}
*{box-sizing:border-box}
body{margin:0;background:var(--page);color:var(--ink);font:14px/1.45 "Segoe UI",system-ui,-apple-system,Arial,sans-serif}
header{background:#10283e;color:#fff;padding:16px 28px;display:flex;justify-content:space-between;gap:24px;flex-wrap:wrap;align-items:flex-end}
header h1{margin:0;font-size:22px;font-weight:700;letter-spacing:-.2px}
header p{margin:4px 0 0;color:#c9dbea;font-size:13.5px;max-width:760px}
.meta{font-size:12.5px;color:#c9dbea;text-align:right;line-height:1.6}
.meta b{color:#fff;font-weight:600}
main{max-width:1600px;margin:0 auto;padding:14px 28px 28px}
.controls{display:flex;flex-wrap:wrap;gap:12px 14px;align-items:flex-end;background:var(--surface);border:1px solid var(--line);border-radius:10px;padding:12px 14px}
.controls label{display:flex;flex-direction:column;gap:4px;font-size:12px;font-weight:600;color:var(--ink2)}
select,button{font:inherit;font-size:13.5px;border:1px solid #b9c3cd;border-radius:7px;padding:7px 10px;background:#fff;color:var(--ink);min-height:36px}
button{cursor:pointer;background:#fff}
button.primary{background:#164f7a;color:#fff;border-color:#164f7a}
.check{flex-direction:row!important;align-items:center;gap:8px!important;font-size:13px!important;color:var(--ink)!important;min-height:36px}
.check input{width:18px;height:18px}
:focus-visible{outline:3px solid var(--focus);outline-offset:2px}
.scope{margin:10px 2px 0;font-size:13px;color:var(--ink2)}
.scope b{color:var(--ink)}
.notice{margin:10px 0 0;padding:8px 12px;border-radius:8px;background:var(--warn-bg);color:var(--warn);font-size:13px;display:none}
.cards{display:grid;grid-template-columns:repeat(5,minmax(0,1fr));gap:12px;margin-top:12px}
.card{background:var(--surface);border:1px solid var(--line);border-radius:10px;padding:12px 14px;min-width:0}
.card h2{margin:0;font-size:12px;letter-spacing:.3px;text-transform:uppercase;color:var(--ink2);font-weight:700}
.card .v{display:block;font-size:26px;font-weight:700;margin:6px 0 2px;letter-spacing:-.5px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.card .d{font-size:12px;color:var(--ink3)}
.grid{display:grid;grid-template-columns:minmax(0,1.6fr) minmax(0,1fr);gap:12px;margin-top:12px}
.panel{background:var(--surface);border:1px solid var(--line);border-radius:10px;padding:12px 14px;min-width:0}
.panel h3{margin:0;font-size:15px}
.panel .sub{margin:2px 0 8px;font-size:12.5px;color:var(--ink2)}
.legend{display:flex;gap:16px;font-size:12.5px;color:var(--ink2);margin:0 0 4px;flex-wrap:wrap}
.legend span{display:inline-flex;align-items:center;gap:6px}
.sw{width:12px;height:12px;border-radius:2px;display:inline-block}
svg{display:block;width:100%;height:auto}
svg text{font-family:inherit}
.bar:hover,.bar:focus{opacity:.8}
table{width:100%;border-collapse:collapse;font-size:13px}
th,td{padding:6px 8px;border-bottom:1px solid var(--grid);text-align:right;white-space:nowrap}
th:first-child,td:first-child{text-align:left}
th{font-size:12px;color:var(--ink2);font-weight:700;position:sticky;top:0;background:#fff}
th button{border:0;padding:0;min-height:0;font:inherit;color:inherit;background:none;cursor:pointer}
.tablewrap{max-height:330px;overflow:auto}
.flag{display:inline-block;font-size:11px;padding:1px 6px;border-radius:9px;background:#eef1f4;color:#45525f;margin-left:6px}
.na{color:var(--ink3)}
.defs{display:grid;grid-template-columns:repeat(5,minmax(0,1fr));gap:12px;margin-top:12px}
.def{background:var(--surface);border:1px solid var(--line);border-radius:10px;padding:10px 12px;font-size:12.5px;color:var(--ink2)}
.def b{display:block;color:var(--ink);font-size:13px;margin-bottom:2px}
.compare{font-size:13px;color:var(--ink2);margin-top:8px;padding-top:8px;border-top:1px solid var(--grid)}
.compare b{color:var(--ink)}
details{margin-top:8px}summary{cursor:pointer;font-size:13px;color:#164f7a;font-weight:600}
footer{margin-top:14px;font-size:12px;color:var(--ink3);line-height:1.6}
#tip{position:fixed;pointer-events:none;background:#fff;border:1px solid #cfd6dd;border-radius:8px;box-shadow:0 4px 14px rgba(0,0,0,.12);padding:8px 10px;font-size:12.5px;display:none;z-index:9;max-width:300px}
#tip .t{font-weight:700;margin-bottom:4px}
#tip .r{display:flex;justify-content:space-between;gap:14px}
#tip .r b{font-weight:700}
@media (max-width:1100px){.cards,.defs{grid-template-columns:repeat(2,minmax(0,1fr))}.grid{grid-template-columns:1fr}}
</style></head>
<body>
<header>
 <div><h1>RetailIQ · Where is net booked value made, and where should credits be investigated?</h1>
 <p>Commercial manager view. Invoice lines from a UK online retailer converted to EUR with ECB daily reference rates. Booked value is not profit, cash received or verified returns.</p></div>
 <div class="meta"><div>Data coverage: <b id="coverage"></b></div><div>Generated: <b id="generated"></b> · build <b id="build"></b></div></div>
</header>
<main>
<section class="controls" aria-label="Filters">
 <label>Market<select id="market"></select></label>
 <label>From month<select id="start"></select></label>
 <label>To month<select id="end"></select></label>
 <label class="check"><input type="checkbox" id="complete"> Complete months only</label>
 <button id="preset2011" type="button">Jan–Nov 2011</button>
 <button id="reset" type="button" class="primary">Reset</button>
</section>
<div class="scope" id="scope"></div>
<div class="notice" id="notice" role="status"></div>
<section class="cards" aria-label="Key figures">
 <div class="card"><h2>Net booked value</h2><span class="v" id="k_net"></span><span class="d" id="k_net_d">Gross less credits</span></div>
 <div class="card"><h2>Gross positive value</h2><span class="v" id="k_gross"></span><span class="d" id="k_gross_d">Sum of positive lines</span></div>
 <div class="card"><h2>Credit value</h2><span class="v" id="k_credit" style="color:#b4501d"></span><span class="d" id="k_credit_d"></span></div>
 <div class="card"><h2>Positive invoices</h2><span class="v" id="k_inv"></span><span class="d" id="k_inv_d">Distinct invoices with a positive line</span></div>
 <div class="card"><h2>Credit share</h2><span class="v" id="k_share"></span><span class="d" id="k_share_d">Credits ÷ gross</span></div>
</section>
<div class="grid">
 <section class="panel" aria-labelledby="trend_h">
  <h3 id="trend_h">Monthly net booked value and credits</h3>
  <p class="sub" id="trend_sub">EUR per month. Credits drawn below the axis. Hatched = partial month; ✕ = no invoice lines recorded (not zero).</p>
  <div class="legend"><span><i class="sw" style="background:var(--net)"></i>Net booked value</span><span><i class="sw" style="background:var(--credit)"></i>Credit value</span><span><i class="sw" style="background:repeating-linear-gradient(45deg,#257de0 0 3px,#fff 3px 6px)"></i>Partial month</span></div>
  <svg id="trend" viewBox="0 0 900 330" role="img" aria-label="Monthly net booked value and credit columns"></svg>
  <div class="compare" id="compare"></div>
  <details><summary>Show monthly table</summary><div class="tablewrap"><table><thead><tr><th>Month</th><th>Net EUR</th><th>Gross EUR</th><th>Credit EUR</th><th>Credit share</th><th>Positive invoices</th><th>Net GBP</th></tr></thead><tbody id="monthtable"></tbody></table></div></details>
 </section>
 <section class="panel" aria-labelledby="mk_h">
  <h3 id="mk_h">Markets ranked by net booked value</h3>
  <p class="sub" id="mk_sub">Top 10 markets in the selected period. Selected market highlighted.</p>
  <label class="check" style="min-height:28px;font-weight:400"><input type="checkbox" id="exuk"> Rank markets outside the UK only</label>
  <svg id="markets" viewBox="0 0 560 330" role="img" aria-label="Market ranking bar chart"></svg>
 </section>
</div>
<section class="panel" style="margin-top:12px" aria-labelledby="cr_h">
 <h3 id="cr_h">Where to investigate credits</h3>
 <p class="sub">Credit amount and share for each market in the selected period. Sorted by credit amount; click a heading to re-sort. Shares on a gross base under €10,000 are flagged as unstable.</p>
 <div class="tablewrap"><table><thead><tr>
  <th><button data-sort="name">Market</button></th><th><button data-sort="credit_eur">Credit EUR ▾</button></th><th><button data-sort="share">Credit share</button></th>
  <th><button data-sort="credit_merchandise_eur">Merchandise credits</button></th><th><button data-sort="credit_non_merchandise_eur">Fees, manual &amp; other</button></th>
  <th><button data-sort="gross_eur">Gross EUR</button></th><th><button data-sort="net_eur">Net EUR</button></th><th><button data-sort="positive_invoices">Positive invoices</button></th><th><button data-sort="credit_invoices">Credit invoices</button></th></tr></thead>
  <tbody id="credittable"></tbody></table></div>
</section>
<section class="defs" aria-label="KPI definitions">
 <div class="def"><b>Net booked value</b>Gross positive value − credit value. Sum of all retained line values in EUR (GBP ÷ ECB GBP-per-EUR rate).</div>
 <div class="def"><b>Gross positive value</b>Sum of line values above zero, in EUR.</div>
 <div class="def"><b>Credit value</b>Magnitude of all negative line values (credit notes, fees, manual adjustments). Not the same as verified returns.</div>
 <div class="def"><b>Positive invoices</b>Distinct invoices with at least one positive line. Each invoice falls in one market-month (checked: <span id="spans"></span> exceptions), so totals are distinct counts.</div>
 <div class="def"><b>Credit share</b>Total credits ÷ total gross for the selection (ratio of sums, never an average of ratios). Blank when gross is zero.</div>
</section>
<footer id="footer"></footer>
</main>
<div id="tip" role="tooltip"></div>
<script>
const DATA=__DATA__;
const META=__META__;
const $=id=>document.getElementById(id);
const NS='http://www.w3.org/2000/svg';
const eur0=new Intl.NumberFormat('en-IE',{style:'currency',currency:'EUR',maximumFractionDigits:0});
const gbp0=new Intl.NumberFormat('en-GB',{style:'currency',currency:'GBP',maximumFractionDigits:0});
const int0=new Intl.NumberFormat('en-IE',{maximumFractionDigits:0});
const MONTHS=META.months, PARTIAL=new Set(META.partial_months);
const monthLabel=m=>{const [y,mo]=m.split('-');return ['Jan','Feb','Mar','Apr','May','Jun','Jul','Aug','Sep','Oct','Nov','Dec'][+mo-1]+' '+y};
const trim=x=>x.replace(/\.0$/,'');
const compact=v=>{const a=Math.abs(v);return (v<0?'−':'')+(a>=1e6?'€'+trim((a/1e6).toFixed(a>=1e7?0:1))+'M':a>=1e4?'€'+(a/1e3).toFixed(0)+'k':a>=1e3?'€'+trim((a/1e3).toFixed(1))+'k':'€'+a.toFixed(0))};
const pct=(c,g)=>g>0?(100*c/g).toFixed(2)+'%':'—';
const NUM=['lines','gross_eur','credit_eur','net_eur','positive_invoices','credit_invoices','credit_merchandise_eur','credit_non_merchandise_eur','gross_gbp','credit_gbp','net_gbp'];
function total(rows){const o={n:rows.length};NUM.forEach(k=>o[k]=0);rows.forEach(r=>NUM.forEach(k=>o[k]+=r[k]));return o}
function el(tag,attrs,text){const e=document.createElementNS(NS,tag);for(const [k,v] of Object.entries(attrs))e.setAttribute(k,v);if(text!==undefined)e.textContent=text;return e}
function opt(sel,value,label){const o=document.createElement('option');o.value=value;o.textContent=label;sel.append(o)}
// --- controls
const byCountry=new Map();DATA.forEach(r=>{const c=byCountry.get(r.country)||{net:0,name:r.display_name};c.net+=r.net_eur;byCountry.set(r.country,c)});
opt($('market'),'ALL','All markets');[...byCountry].sort((a,b)=>b[1].net-a[1].net).forEach(([c,v])=>opt($('market'),c,v.name));
MONTHS.forEach(m=>{const l=monthLabel(m)+(PARTIAL.has(m)?' (partial)':'');opt($('start'),m,l);opt($('end'),m,l)});
$('coverage').textContent=META.coverage+' (Dec 2011 partial)';
$('generated').textContent=META.generated_utc.replace('T',' ').replace('+00:00',' UTC');
$('build').textContent=META.output_version;
$('spans').textContent=META.invoices_span_groups;
$('footer').textContent='Sources: UCI Online Retail II (D. Chen, CC BY 4.0) and ECB series EXR.D.GBP.EUR.SP00.A (GBP per EUR; latest rate on or before the invoice date, max 7 days). '+
 'Built from the Gold market-month mart: '+int0.format(META.accepted_lines)+' retained invoice lines; '+int0.format(META.overlap_excluded)+' duplicate copies from the workbook sheet overlap (1–9 Dec 2010) and '+META.quarantined+
 ' bad-debt adjustment lines are excluded and kept for audit. Offline historical snapshot, not a live feed. Customer identifiers are not shown.';
let sortKey='credit_eur',sortDir=-1;
function defaults(){$('exuk').checked=false;$('market').value='ALL';$('start').value=MONTHS[0];$('end').value=MONTHS[MONTHS.length-1];$('complete').checked=false}
function state(){let s=$('start').value,e=$('end').value;if(s>e){[s,e]=[e,s];$('start').value=s;$('end').value=e}
 const months=MONTHS.filter(m=>m>=s&&m<=e&&!($('complete').checked&&PARTIAL.has(m)));return {market:$('market').value,months,set:new Set(months)}}
// --- tooltip
const tip=$('tip');
function showTip(evt,title,rows){tip.replaceChildren();const t=document.createElement('div');t.className='t';t.textContent=title;tip.append(t);
 rows.forEach(([k,v])=>{const r=document.createElement('div');r.className='r';const a=document.createElement('span');a.textContent=k;const b=document.createElement('b');b.textContent=v;r.append(a,b);tip.append(r)});
 tip.style.display='block';let x,y;if(evt.clientX!==undefined&&evt.clientX!==0){x=evt.clientX;y=evt.clientY}else{const bb=evt.target.getBoundingClientRect();x=bb.left+bb.width/2;y=bb.top}
 const w=tip.offsetWidth,h=tip.offsetHeight;tip.style.left=Math.min(window.innerWidth-w-8,Math.max(8,x+12))+'px';tip.style.top=Math.max(8,y-h-10)+'px'}
function hideTip(){tip.style.display='none'}
function hover(node,title,rows){node.setAttribute('tabindex','0');node.classList.add('bar');node.addEventListener('pointermove',e=>showTip(e,title,rows));node.addEventListener('focus',e=>showTip(e,title,rows));node.addEventListener('pointerleave',hideTip);node.addEventListener('blur',hideTip)}
// --- render
function update(){
 const st=state();
 const scoped=DATA.filter(r=>st.set.has(r.month));
 const rows=scoped.filter(r=>st.market==='ALL'||r.country===st.market);
 const a=total(rows);
 const mname=st.market==='ALL'?'All markets':$('market').selectedOptions[0].textContent;
 const nPartial=st.months.filter(m=>PARTIAL.has(m)).length;
 $('scope').innerHTML='';const s1=document.createElement('span');s1.textContent='Showing ';const s2=document.createElement('b');s2.textContent=mname;const s3=document.createElement('span');
 s3.textContent=' · '+(st.months.length?monthLabel(st.months[0])+' – '+monthLabel(st.months[st.months.length-1]):'no months')+' · '+st.months.length+' month'+(st.months.length===1?'':'s')+(nPartial?' (includes Dec 2011, 9 days only)':'');$('scope').append(s1,s2,s3);
 const empty=rows.length===0;
 $('notice').style.display=empty||nPartial?'block':'none';
 $('notice').textContent=empty?'No invoice lines for '+mname+' in the selected months. Figures show “—”, not zero.':'The selection includes December 2011, which covers only 1–9 December. Tick “Complete months only” for full-month comparisons.';
 $('k_net').textContent=empty?'—':eur0.format(a.net_eur);
 $('k_gross').textContent=empty?'—':eur0.format(a.gross_eur);
 $('k_credit').textContent=empty?'—':eur0.format(a.credit_eur);
 $('k_credit_d').textContent=empty?'No lines':'Merchandise '+compact(a.credit_merchandise_eur)+' · fees/manual/other '+compact(a.credit_non_merchandise_eur);
 $('k_inv').textContent=empty?'—':int0.format(a.positive_invoices);
 $('k_share').textContent=empty?'—':pct(a.credit_eur,a.gross_eur);
 $('k_share_d').textContent=empty?'Not applicable: no lines':(a.gross_eur>0?eur0.format(a.credit_eur)+' of '+eur0.format(a.gross_eur)+' gross':'Blank: gross is zero');
 drawTrend(st,rows);drawMarkets(st,scoped);drawCredit(scoped);monthTable(st,rows);compare(st,rows);
}
function byMonth(rows){const m=new Map();rows.forEach(r=>{const v=m.get(r.month)||[];v.push(r);m.set(r.month,v)});return m}
function niceMax(v){if(v<=0)return 1;const p=Math.pow(10,Math.floor(Math.log10(v)));for(const k of [1,1.5,2,2.5,3,4,5,6,8,10]){if(k*p>=v)return k*p}return 10*p}
function drawTrend(st,rows){
 const svg=$('trend');svg.replaceChildren();
 const defs=el('defs',{});const pat=el('pattern',{id:'hatch',width:6,height:6,patternUnits:'userSpaceOnUse',patternTransform:'rotate(45)'});pat.append(el('rect',{width:6,height:6,fill:'#ffffff'}),el('rect',{width:3,height:6,fill:'#257de0'}));
 const patc=el('pattern',{id:'hatchc',width:6,height:6,patternUnits:'userSpaceOnUse',patternTransform:'rotate(45)'});patc.append(el('rect',{width:6,height:6,fill:'#ffffff'}),el('rect',{width:3,height:6,fill:'#f47230'}));defs.append(pat,patc);svg.append(defs);
 const W=900,H=330,L=64,R=12,T=14,B=46;const bm=byMonth(rows);const ms=st.months;
 const vals=ms.map(m=>bm.has(m)?total(bm.get(m)):null);
 const hi=niceMax(Math.max(0,...vals.filter(Boolean).map(v=>Math.max(v.net_eur,0))));
 const lo=-niceMax(Math.max(0,...vals.filter(Boolean).map(v=>v.credit_eur)))*1;
 const loAdj=Math.min(lo,-hi*0.12);
 const y=v=>T+(hi-v)*(H-T-B)/(hi-loAdj);
 const band=(W-L-R)/Math.max(1,ms.length);const bw=Math.min(24,band*0.62);
 const ticks=[loAdj,0,hi/2,hi];
 ticks.forEach(v=>{svg.append(el('line',{x1:L,x2:W-R,y1:y(v),y2:y(v),stroke:v===0?'#9aa6b2':'#e9edf1','stroke-width':1}));svg.append(el('text',{x:L-8,y:y(v)+4,'text-anchor':'end','font-size':12,fill:'#4f5d6b'},compact(v)))});
 if(!ms.length){svg.append(el('text',{x:W/2,y:H/2,'text-anchor':'middle','font-size':14,fill:'#4f5d6b'},'No months selected'));return}
 const every=Math.max(1,Math.ceil(ms.length/12));
 ms.forEach((m,i)=>{const cx=L+band*i+band/2;const v=vals[i];const part=PARTIAL.has(m);
  if(i%every===0||i===ms.length-1)svg.append(el('text',{x:cx,y:H-B+18,'text-anchor':'middle','font-size':12,fill:'#4f5d6b'},monthLabel(m).replace(' 20',' ’')));
  const hit=el('rect',{x:cx-band/2,y:T,width:band,height:H-T-B,fill:'transparent'});
  if(!v){svg.append(el('text',{x:cx,y:y(0)-4,'text-anchor':'middle','font-size':12,fill:'#8592a0'},'✕'));
   hover(hit,monthLabel(m),[['Status','No invoice lines recorded']]);svg.append(hit);return}
  const net=v.net_eur;const top=y(Math.max(net,0)),bot=y(Math.min(net,0));
  svg.append(el('path',{d:roundedBar(cx-bw/2,top,bw,Math.max(1,bot-top),net>=0),fill:part?'url(#hatch)':'#257de0'}));
  if(v.credit_eur>0){const ct=y(0)+2,cb=y(-v.credit_eur);svg.append(el('path',{d:roundedBar(cx-bw/2,ct,bw,Math.max(1,cb-ct),false),fill:part?'url(#hatchc)':'#f47230'}))}
  hover(hit,monthLabel(m)+(part?' (partial: 1–9 Dec)':''),[['Net booked',eur0.format(net)],['Gross',eur0.format(v.gross_eur)],['Credits',eur0.format(v.credit_eur)+' ('+pct(v.credit_eur,v.gross_eur)+')'],['Positive invoices',int0.format(v.positive_invoices)],['Net in GBP',gbp0.format(v.net_gbp)]]);svg.append(hit)});
 // label the peak complete month
 let best=-1,bi=-1;vals.forEach((v,i)=>{if(v&&!PARTIAL.has(ms[i])&&v.net_eur>best){best=v.net_eur;bi=i}});
 if(bi>=0){const cx=L+band*bi+band/2;svg.append(el('text',{x:Math.min(W-R-40,Math.max(L+40,cx)),y:y(best)-6,'text-anchor':'middle','font-size':12,'font-weight':700,fill:'#17222d'},compact(best)))}
}
function roundedBar(x,y,w,h,up){const r=Math.min(4,h,w/2);if(up)return `M${x},${y+h}V${y+r}Q${x},${y} ${x+r},${y}H${x+w-r}Q${x+w},${y} ${x+w},${y+r}V${y+h}Z`;return `M${x},${y}V${y+h-r}Q${x},${y+h} ${x+r},${y+h}H${x+w-r}Q${x+w},${y+h} ${x+w},${y+h-r}V${y}Z`}
function groupCountry(rows){const m=new Map();rows.forEach(r=>{const v=m.get(r.country)||[];v.push(r);m.set(r.country,v)});return [...m].map(([c,v])=>({country:c,name:v[0].display_name,...total(v)}))}
function drawMarkets(st,scoped){
 const svg=$('markets');svg.replaceChildren();const W=560,H=330,L=150,R=86,T=6;
 let g=groupCountry(scoped).filter(d=>!$('exuk').checked||d.country!=='United Kingdom').sort((a,b)=>b.net_eur-a.net_eur);
 let top=g.slice(0,10);const sel=st.market;let rank=g.findIndex(d=>d.country===sel);
 if(sel!=='ALL'&&rank>=10)top=[...g.slice(0,9),g[rank]];
 $('mk_sub').textContent=sel==='ALL'?'Top 10 of '+g.length+' markets'+($('exuk').checked?' outside the UK':'')+' in the selected period.':(rank<0?mname()+($('exuk').checked&&sel==='United Kingdom'?' is excluded from this ranking.':' has no invoice lines in this period.'):mname()+' ranks #'+(rank+1)+' of '+g.length+' markets in the selected period.');
 if(!top.length){svg.append(el('text',{x:W/2,y:H/2,'text-anchor':'middle','font-size':14,fill:'#4f5d6b'},'No data'));return}
 const max=Math.max(1,...top.map(d=>Math.abs(d.net_eur)));const rowH=(H-T)/10;const bh=Math.min(20,rowH*0.62);
 const x=v=>L+Math.abs(v)*(W-L-R)/max;
 top.forEach((d,i)=>{const yy=T+rowH*i+rowH/2;const hl=sel==='ALL'||d.country===sel;const r=g.indexOf(d)+1;
  svg.append(el('text',{x:L-8,y:yy+4,'text-anchor':'end','font-size':12.5,fill:hl?'#17222d':'#6b7785','font-weight':d.country===sel?700:400},(r>10?'#'+r+' ':'')+d.name));
  svg.append(el('path',{d:hbar(L,yy-bh/2,Math.max(1,x(d.net_eur)-L),bh),fill:d.net_eur<0?'#f47230':(hl?'#257de0':'#c3cbd3')}));
  svg.append(el('text',{x:x(d.net_eur)+6,y:yy+4,'font-size':12.5,fill:'#17222d'},compact(d.net_eur)));
  const hit=el('rect',{x:0,y:T+rowH*i,width:W,height:rowH,fill:'transparent'});
  hover(hit,d.name+' (#'+r+')',[['Net booked',eur0.format(d.net_eur)],['Share of net in view',(100*d.net_eur/g.reduce((s,x)=>s+x.net_eur,0)).toFixed(1)+'%'],['Credits',eur0.format(d.credit_eur)+' ('+pct(d.credit_eur,d.gross_eur)+')'],['Positive invoices',int0.format(d.positive_invoices)]]);svg.append(hit)});
}
function mname(){return $('market').selectedOptions[0].textContent}
function hbar(x,y,w,h){const r=Math.min(4,w,h/2);return `M${x},${y}H${x+w-r}Q${x+w},${y} ${x+w},${y+r}V${y+h-r}Q${x+w},${y+h} ${x+w-r},${y+h}H${x}Z`}
function drawCredit(scoped){
 const tb=$('credittable');tb.replaceChildren();const sel=$('market').value;
 let g=groupCountry(scoped).map(d=>({...d,share:d.gross_eur>0?d.credit_eur/d.gross_eur:null}));
 g.sort((a,b)=>{const va=a[sortKey],vb=b[sortKey];if(sortKey==='name')return sortDir*String(va).localeCompare(String(vb));return sortDir*((va??-1)-(vb??-1))});
 g.forEach(d=>{const tr=document.createElement('tr');if(d.country===sel)tr.style.background='#eef5fd';
  const cells=[d.name,eur0.format(d.credit_eur),d.share===null?'—':(100*d.share).toFixed(2)+'%',eur0.format(d.credit_merchandise_eur),eur0.format(d.credit_non_merchandise_eur),eur0.format(d.gross_eur),eur0.format(d.net_eur),int0.format(d.positive_invoices),int0.format(d.credit_invoices)];
  cells.forEach((c,i)=>{const td=document.createElement('td');td.textContent=c;if(i===2&&d.gross_eur<META.small_market_gross_eur&&d.share!==null){const f=document.createElement('span');f.className='flag';f.textContent='small base';td.append(f)}tr.append(td)});tb.append(tr)});
 if(!g.length){const tr=document.createElement('tr');const td=document.createElement('td');td.colSpan=9;td.className='na';td.textContent='No invoice lines in the selected months.';tr.append(td);tb.append(tr)}
}
function monthTable(st,rows){const tb=$('monthtable');tb.replaceChildren();const bm=byMonth(rows);
 st.months.forEach(m=>{const tr=document.createElement('tr');const v=bm.has(m)?total(bm.get(m)):null;
  const cells=v?[monthLabel(m)+(PARTIAL.has(m)?' (partial)':''),eur0.format(v.net_eur),eur0.format(v.gross_eur),eur0.format(v.credit_eur),pct(v.credit_eur,v.gross_eur),int0.format(v.positive_invoices),gbp0.format(v.net_gbp)]:[monthLabel(m),'no records','','','','',''];
  cells.forEach(c=>{const td=document.createElement('td');td.textContent=c;if(!v)td.className='na';tr.append(td)});tb.append(tr)})}
function compare(st,rows){const box=$('compare');box.replaceChildren();
 const complete=st.months.filter(m=>!PARTIAL.has(m));if(!complete.length){box.textContent='Same-month comparison: no complete month selected.';return}
 const m1=complete[complete.length-1];const [y,mo]=m1.split('-');const m0=(+y-1)+'-'+mo;
 const all=DATA.filter(r=>st.market==='ALL'||r.country===st.market);const a1=total(all.filter(r=>r.month===m1)),a0=total(all.filter(r=>r.month===m0));
 if(!a0.n||!a1.n||a0.net_eur<=0||a0.net_gbp<=0){box.textContent='Same-month comparison for '+monthLabel(m1)+': no comparable month a year earlier for this selection.';return}
 const ce=a1.net_eur/a0.net_eur-1,cg=a1.net_gbp/a0.net_gbp-1;const fmt=v=>(v>=0?'+':'−')+Math.abs(100*v).toFixed(1)+'%';
 const b=document.createElement('b');b.textContent=monthLabel(m1)+' vs '+monthLabel(m0)+': ';box.append(b,document.createTextNode('net EUR '+fmt(ce)+', underlying net GBP '+fmt(cg)+'. The '+Math.abs(100*(ce-cg)).toFixed(1)+' percentage-point gap is the exchange-rate effect, not trading performance.'))}
['market','start','end','complete','exuk'].forEach(id=>$(id).addEventListener('change',update));
$('reset').addEventListener('click',()=>{defaults();update()});
$('preset2011').addEventListener('click',()=>{$('start').value='2011-01';$('end').value='2011-11';update()});
document.querySelectorAll('th button').forEach(b=>b.addEventListener('click',()=>{const k=b.dataset.sort;if(sortKey===k)sortDir=-sortDir;else{sortKey=k;sortDir=k==='name'?1:-1}
 document.querySelectorAll('th button').forEach(x=>x.textContent=x.textContent.replace(/ [▾▴]$/,''));b.textContent+=sortDir<0?' ▾':' ▴';update()}));
window.addEventListener('scroll',hideTip,{passive:true});
defaults();update();
</script></body></html>"""


def main() -> Path:
    rows, meta = payload()
    html = TEMPLATE.replace("__DATA__", json.dumps(rows, separators=(",", ":"))).replace("__META__", json.dumps(meta))
    OUT.write_text(html, encoding="utf-8")
    print(f"Dashboard written: {OUT.relative_to(ROOT)} ({len(rows)} market-month rows, {OUT.stat().st_size/1024:.0f} KB)")
    return OUT


if __name__ == "__main__":
    main()

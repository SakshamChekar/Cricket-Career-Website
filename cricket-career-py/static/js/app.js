// Thin client: all game rules live in Python (cricket/). This file draws screens and calls the API.
const $ = s => document.querySelector(s);
const esc = s => String(s).replace(/[&<>"]/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]));
const fmt = n => "₹" + Math.round(n).toLocaleString("en-IN");
const num = n => Math.round(n).toLocaleString("en-IN");
const pct = (v, mx) => Math.round(Math.min(1, Math.max(0, v / mx)) * 100);
const reduce = matchMedia("(prefers-reduced-motion: reduce)").matches;
let C, slot = 0, P = null, M = null, B = null, tab = "home", lastTab = "", msg = "", raf = 0, mpos = .5, pend = false, xi = "balanced", pick = "field", fsel = "ALL", rsel = "ALL";
const last = {};
try { const t = localStorage.getItem("cc_theme"); if (t) document.documentElement.dataset.theme = t; } catch (e) {}

async function api(path, body = {}) {
  const get = path === "config" || path === "slots";
  try {
    const r = await fetch("/api/" + path, { method: get ? "GET" : "POST", headers: { "Content-Type": "application/json" }, body: get ? undefined : JSON.stringify({ slot, ...body }) });
    const j = await r.json();
    if (!j.ok && j.error) { msg = j.error; return j; }
    if (j.p) { P = j.p; M = j.m || null; }
    if (j.msg) msg = j.msg;
    return j;
  } catch (e) { msg = "Cannot reach the server. Is app.py still running?"; return { ok: false }; }
}
function countUp() {   // numbers glide from their previous value, so nothing jumps back to zero
  document.querySelectorAll("[data-k]").forEach(el => {
    const k = el.dataset.k, to = +el.dataset.v, from = last[k] ?? to, f = el.dataset.f === "cash" ? fmt : num;
    last[k] = to;
    if (reduce || from === to) { el.textContent = f(to); return; }
    const t0 = performance.now();
    (function s(t) { const q = Math.min(1, (t - t0) / 600); el.textContent = f(from + (to - from) * (1 - Math.pow(1 - q, 3))); if (q < 1) requestAnimationFrame(s); })(t0);
  });
}
const cnt = (k, v, f = "") => `<span data-k="${k}" data-v="${v}" data-f="${f}">${f === "cash" ? fmt(v) : num(v)}</span>`;
function confetti() {
  if (reduce) return;
  let fx = $("#fx"); if (!fx) { fx = document.createElement("div"); fx.id = "fx"; document.body.appendChild(fx); }
  const col = ["#c8962e", "#1f4fa3", "#b3271f", "#1f4e79", "#fff"];
  for (let i = 0; i < 60; i++) { const e = document.createElement("i"); e.style.cssText = `left:${Math.random() * 100}%;background:${col[i % 5]};animation-delay:${Math.random() * .6}s;animation-duration:${1.6 + Math.random() * 1.4}s`; fx.appendChild(e); }
  setTimeout(() => fx.replaceChildren(), 3500);
}
function pop(text, out) { const d = document.createElement("div"); d.className = "pop" + (out ? " out" : ""); d.textContent = text; document.body.appendChild(d); setTimeout(() => d.remove(), 1200); }
function theme() { const d = document.documentElement, dark = d.dataset.theme === "dark" || (!d.dataset.theme && matchMedia("(prefers-color-scheme: dark)").matches); d.dataset.theme = dark ? "light" : "dark"; try { localStorage.setItem("cc_theme", d.dataset.theme); } catch (e) {} }

/* ---------- menu + create ---------- */
async function menu() {
  cancelAnimationFrame(raf); P = null; M = null; B = null; lastTab = "";
  const s = await (await fetch("/api/slots")).json();
  $("#app").innerHTML = `<div class="hero"><h1>Cricket Career</h1><p style="max-width:56ch;font-size:17px">Start as an unknown teenager. Win selection, sign contracts, chase the Orange Cap, build your following, and retire a legend.</p></div><div class="main anim">` +
    s.map((x, i) => `<div class="card slot"><div><h3>Slot ${i + 1}</h3><span class="mute">${x && x.damaged ? "⚠ Damaged save (the file is kept as a backup if you start a new career here)" : x ? esc(x.name) + " · " + x.level + " · " + x.m + " matches" + (x.retired ? " · retired" : "") : "Empty"}</span></div><div class="row">${x && !x.damaged ? `<button class="pri" data-load="${i}">Continue</button><button data-del="${i}">Delete</button>` : `<button class="pri" data-new="${i}">New career</button>`}</div></div>`).join("") + `<div class="row" style="margin-top:14px"><button id="th">Light / dark</button></div></div>`;
  $("#th").onclick = theme;
  document.querySelectorAll("[data-load]").forEach(b => b.onclick = async () => { slot = +b.dataset.load; await api("load"); tab = "home"; P.retired ? hub() : M ? matchView() : hub(); });
  document.querySelectorAll("[data-new]").forEach(b => b.onclick = () => { slot = +b.dataset.new; create(); });
  document.querySelectorAll("[data-del]").forEach(b => b.onclick = async () => { if (b.dataset.c) { slot = +b.dataset.del; await api("delete"); menu(); } else { b.dataset.c = 1; b.textContent = "Confirm delete"; } });
}
function create() {
  $("#app").innerHTML = `<div class="hero h2"><h2>Create your cricketer</h2></div><div class="card" style="max-width:540px">
<label for="fn">First name</label><input id="fn" maxlength="20" value="Arjun"><label for="ln">Last name</label><input id="ln" maxlength="20" value="Patil">
<label for="ag">Age</label><select id="ag"><option>16</option><option>17</option><option selected>18</option><option>19</option></select>
<label for="na">Your country (locked for the whole career: your leagues and national team come from it)</label><select id="na">${C.NATIONS.map(n => `<option>${n}</option>`).join("")}</select>
<label for="df">Difficulty (opposition, selection, earnings and training speed)</label><select id="df"><option value="normal">Normal</option><option value="hard">Hard</option><option value="legend">Legend (very hard)</option></select>
<label for="ro">Role</label><select id="ro">${C.ROLES.map(r => `<option>${r}</option>`).join("")}</select>
<label for="bh">Batting hand</label><select id="bh"><option>Right</option><option>Left</option></select>
<label for="bs">Bowling style</label><select id="bs"><option>Fast</option><option>Medium</option><option>Off-spin</option><option>Leg-spin</option></select>
<div class="row" style="margin-top:16px"><button class="pri" id="go">Start career</button><button id="bk">Back</button></div></div>`;
  $("#bk").onclick = menu;
  $("#go").onclick = async () => { await api("new", { first: $("#fn").value, last: $("#ln").value, age: +$("#ag").value, role: $("#ro").value, bh: $("#bh").value, bs: $("#bs").value, nation: $("#na").value, difficulty: $("#df").value }); tab = "home"; lastTab = ""; hub(); };
}

/* ---------- hub ---------- */
const TABS = [["home", "🏠", "Career home"], ["season", "📅", "Season"], ["train", "🏋️", "Training"], ["skills", "⭐", "Skills"], ["shop", "🛒", "Shop"], ["money", "💰", "Money"], ["net", "📱", "Internet"], ["board", "🏆", "Leaderboards"], ["awards", "🎖️", "Awards"], ["stats", "📊", "Statistics"]];
const tbl = (head, rows, mark) => `<table class="tbl"><tr>${head.map(h => `<th>${h}</th>`).join("")}</tr>${rows.map((r, i) => `<tr class="${r.me ? "me" : ""} ${mark && mark(i) ? "q" : ""}">${r.c.map(c => `<td>${c}</td>`).join("")}</tr>`).join("")}</table>`;

async function hub() {
  cancelAnimationFrame(raf);
  if (P.retired) return retiredView();
  if (tab === "board" || tab === "net") { const j = await api("board"); if (j.ok) B = j; }
  const p = P, s = p.season, anim = tab !== lastTab, y = scrollY; lastTab = tab;
  let h = `<div class="top"><div><h2>${esc(p.first + " " + p.last)}${p.captain ? " (C)" : ""}</h2><span class="mute">${p.age} yrs · ${p.role} · ${esc(p.nation)} · ${esc(s.my || "No team yet")}</span><br><span class="mute">${esc(s.name)} (${s.fmt}) · ${esc(p.date_txt)} · ${p.diff}</span></div><div class="stats"><span class="chip"><small>Cash</small><b>${cnt("cash", p.cash, "cash")}</b></span>${p.debt > 0 ? `<span class="chip" style="border-color:var(--red)"><small>Debt</small><b>${fmt(p.debt)}</b></span>` : ""}<span class="chip"><small>Followers</small><b>${cnt("fol", p.fol)}</b></span><span class="chip"><small>World rank</small><b>#${p.rank}</b></span><span class="chip"><small>Energy</small><b>${Math.round(p.en)}%</b></span></div><div class="row"><button id="th">Light / dark</button><button id="mn">Save slots</button></div></div><nav class="side">${TABS.map(t => `<button class="${tab === t[0] ? "on" : ""}" data-t="${t[0]}"><span>${t[1]}</span>${t[2]}</button>`).join("")}</nav><div class="main ${anim ? "anim" : ""}">`;
  if (msg) h += `<div class="card ok" role="status" aria-live="polite" style="margin-bottom:14px">${esc(msg)}</div>`;
  if (tab === "home") h += homeTab(p, s);
  if (tab === "season") h += seasonTab(p, s);
  if (tab === "train") h += trainTab(p);
  if (tab === "skills") h += skillsTab(p);
  if (tab === "shop") h += shopTab(p);
  if (tab === "money") h += moneyTab(p);
  if (tab === "net" && B) h += netTab(p);
  if (tab === "board" && B) h += boardTab(p);
  if (tab === "awards") h += awardsTab(p);
  if (tab === "stats") h += statsTab(p);
  $("#app").innerHTML = h + "</div>"; msg = "";
  countUp(); if (!anim) scrollTo(0, y);
  document.querySelectorAll("[data-t]").forEach(b => b.onclick = () => { tab = b.dataset.t; hub(); });
  $("#mn").onclick = menu; $("#th").onclick = theme;
  const on = (sel, fn) => document.querySelectorAll(sel).forEach(b => b.onclick = fn);
  const act = (path, body, after) => async () => { const j = await api(path, body); if (j.ok && after) after(); hub(); };
  on("[data-tr]", e => act("train", { key: e.currentTarget.dataset.tr })());
  on("[data-life]", e => act("lifestyle", { idx: +e.currentTarget.dataset.life })());
  on("[data-asset]", e => act("asset", { id: e.currentTarget.dataset.asset })());
  on("[data-sell]", e => act("asset", { id: e.currentTarget.dataset.sell, sell: true })());
  on("[data-st]", e => { const [k, l] = e.currentTarget.dataset.st.split(":"); return act("staff", { key: k, level: +l })(); });
  on("[data-don]", e => act("donate", { tier: +e.currentTarget.dataset.don })());
  on("[data-sk]", e => act("skill", { id: e.currentTarget.dataset.sk })());
  on("[data-buy]", e => act("buy", { key: e.currentTarget.dataset.buy })());
  on("[data-offer]", e => act("offer", { idx: +e.currentTarget.dataset.offer, yrs: +$("#yrs" + e.currentTarget.dataset.offer).value }, confetti)());
  on("[data-neg]", e => act("negotiate", { idx: +e.currentTarget.dataset.neg })());
  on("[data-tf]", e => act("transfer", { idx: +e.currentTarget.dataset.tf })());
  on("[data-cap]", e => act("captain", { accept: e.currentTarget.dataset.cap === "1" }, e.currentTarget.dataset.cap === "1" ? confetti : null)());
  on("[data-toss]", e => act("toss", { call: e.currentTarget.dataset.toss })());
  on("[data-pick]", e => { pick = e.currentTarget.dataset.pick; hub(); });
  on("[data-xi]", e => { xi = e.currentTarget.dataset.xi; hub(); });
  on("[data-coach]", e => act("coach", { name: e.currentTarget.dataset.coach || null })());
  on("[data-acad]", e => act("academy", { name: e.currentTarget.dataset.acad || null })());
  on("[data-fs]", e => { fsel = e.currentTarget.dataset.fs; hub(); });
  if ($("#meet")) $("#meet").onclick = act("selectors");
  on("[data-ev]", e => act("event", { choice: +e.currentTarget.dataset.ev })());
  on("[data-sp]", e => act("sponsor", { name: e.currentTarget.dataset.sp })());
  const start = auto => async () => { await api("match/start", { auto, choice: pick, xi }); M ? matchView() : hub(); };
  if ($("#pm")) $("#pm").onclick = start(false);
  if ($("#qs")) $("#qs").onclick = start(true);
  if ($("#rs")) $("#rs").onclick = act("rest");
  if ($("#sit")) $("#sit").onclick = act("sit");
  if ($("#phy")) $("#phy").onclick = act("physio");
  if ($("#ns")) $("#ns").onclick = act("season/next");
  if ($("#askcap")) $("#askcap").onclick = act("captain/ask");
  if ($("#post")) $("#post").onclick = act("post");
  if ($("#battle")) $("#battle").onclick = act("battle");
  on("[data-rs]", e => { rsel = e.currentTarget.dataset.rs; hub(); });
  if ($("#ret")) $("#ret").onclick = async () => { if ($("#ret").dataset.c) { await api("retire"); hub(); } else { $("#ret").dataset.c = 1; $("#ret").textContent = "Confirm retirement"; } };
}

function homeTab(p, s) {
  const nx = Math.min(6, (p.promo || p.lv) + 1), fx = p.fixture, rest = `Recharge (+${p.rest_gain} energy, ${fmt(p.rest_cost)})`;
  const restBtn = `<button id="rs" ${p.cash < p.rest_cost ? "disabled" : ""}>${rest}</button>`;
  let h = "";
  if (s.cap_offer) h += `<div class="card" style="margin-bottom:14px"><h3>Captaincy offer</h3><p>${esc(s.my)} want you as captain. You would call the toss and pick the XI, but four defeats in a row can cost you the armband.</p><div class="row"><button class="pri" data-cap="1">Accept</button><button data-cap="0">Decline</button></div></div>`;
  if (p.en <= 0) h += `<div class="banner"><b>Exhausted:</b> with 0 energy you cannot play. Any match you start is skipped and the team plays without you. Recharge (${fmt(p.rest_cost)}) first.</div>`;
  if (p.inj > 0) h += `<div class="banner"><b>Injured:</b> out for ${p.inj} more match(es). <span class="row" style="margin-top:8px">${p.fixture ? '<button id="sit">Sit out this round</button>' : ""}<button id="phy" ${p.cash < p.physio_cost ? "disabled" : ""}>Physio (${fmt(p.physio_cost)})</button></span></div>`;
  if (p.event_obj) h += `<div class="card" style="margin-bottom:14px"><h3>Something happened</h3><p>${esc(p.event_obj.t)}</p><div class="row">${p.event_obj.c.map((c, i) => `<button data-ev="${i}">${esc(c[0])}</button>`).join("")}</div></div>`;
  if (s.tw && s.tw.length) h += `<div class="card" style="margin-bottom:14px"><h3>Transfer window open</h3><p class="mute">Move to another team now. ${p.ct && p.ct.left > 0 ? `Leaving costs your release clause of <b>${fmt(p.ct.clause)}</b>${p.cash < p.ct.clause ? " (you cannot afford it yet)" : ""}.` : "Your contract is over, so it is free."}</p>${s.tw.map((o, i) => `<div class="offer"><div><b>${esc(o.team)}</b><br><small class="mute">Strength ${o.str} · ${fmt(o.fee)} per match · selection ${o.sel >= 0 ? "+" : ""}${Math.round(o.sel * 100)}%</small></div><button data-tf="${i}" ${p.ct && p.ct.left > 0 && p.cash < p.ct.clause ? "disabled" : ""}>Transfer</button></div>`).join("")}</div>`;
  if (s.ph === "offers") {
    h += `<div class="card" style="margin-bottom:14px"><h3>${s.kind === "franchise" ? esc(s.name) + ": auction, bids for you" : "Contract offers"}</h3><p class="mute">Stronger teams pay more but pick you less. Longer deals pay a little more per match but lock the fee and carry a release clause. Negotiating can start a bidding war, but teams have a salary cap and can walk away.</p>${s.offers.map((o, i) => `<div class="offer"><div><b>${esc(o.team)}</b> ${o.ret ? '<span class="tag">Retention offer</span>' : ""}<br><small class="mute">Strength ${o.str} · ${fmt(o.fee)} per match · cap space ${fmt(o.space)} · selection ${o.sel >= 0 ? "+" : ""}${Math.round(o.sel * 100)}%</small></div><div class="row"><select id="yrs${i}" style="width:auto"><option value="1">1 season</option><option value="2">2 seasons</option><option value="3">3 seasons</option></select><button data-neg="${i}" ${o.rounds >= 3 ? "disabled" : ""}>Negotiate</button><button class="pri" data-offer="${i}">Sign</button></div></div>`).join("")}</div>`;
  } else if (s.ph === "done") {
    h += `<div class="card" style="margin-bottom:14px"><div class="trophy">🏆</div><h3>${esc(s.name)} complete</h3><p>${!s.champ ? "The series was drawn." : s.champ === s.my ? (s.series ? "Your side won the series!" : "Your team won the title!") : (s.series ? "Series won by " : "Champions: ") + esc(s.champ)}. Check Awards and Leaderboards, then move on. Time passes until the next competition starts.</p><div class="row"><button class="pri" id="ns">Start next competition</button>${p.can_retire ? '<button id="ret">Retire</button>' : ""}</div></div>`;
  } else if (fx) {
    let pre = "";
    if (p.captain) {
      pre = `<div class="stat"><span>Team (XI)</span><span class="row">${["balanced", "batting", "bowling"].map(x => `<button class="${xi === x ? "pri" : ""}" data-xi="${x}">${x}</button>`).join("")}</span></div>` +
        (p.toss ? `<div class="stat"><span>Toss</span><b>${p.toss.won ? "You won it" : "You lost it"}</b></div>` + (p.toss.won ? `<div class="stat"><span>Choose</span><span class="row"><button class="${pick === "bat" ? "pri" : ""}" data-pick="bat">Bat first</button><button class="${pick === "field" ? "pri" : ""}" data-pick="field">Chase</button></span></div>` : "")
          : `<div class="stat"><span>Call the toss</span><span class="row"><button data-toss="heads">Heads</button><button data-toss="tails">Tails</button></span></div>`);
    }
    h += `<div class="card" style="margin-bottom:14px"><h3>Next: ${esc(fx.label)} · ${fx.fmt}</h3><p class="mute">${esc(s.my)} vs ${esc(fx.opp)} · ${esc(s.name)}. ${C.FORMATS[fx.fmt].multi ? "A multi-day match: bat for as long as you can. Draws are possible." : "Limited overs. Losses happen, so prepare."}</p>${pre}<p class="mute" style="margin:6px 0 0">${standing(s)}</p><div class="mute" style="margin-top:8px">Energy ${Math.round(p.en)}%</div><div class="bar"><i style="width:${p.en}%"></i></div><div class="row" style="margin-top:12px"><button class="pri" id="pm" ${p.inj > 0 ? "disabled" : ""}>${p.en <= 0 ? "Skip match (exhausted)" : "Play key moments"}</button><button id="qs" ${p.inj > 0 ? "disabled" : ""}>Quick sim</button>${restBtn}</div></div>`;
  } else {
    h += `<div class="card" style="margin-bottom:14px"><h3>Your team is out</h3><p class="mute">The playoffs continue without you.</p><div class="row">${restBtn}</div></div>`;
  }
  if (p.can_retire && s.ph !== "done") h += `<div class="card" style="margin-bottom:14px"><h3>Retirement</h3><p class="mute">You are ${p.age}. You may retire at any time from age ${C.RETIRE_AGE}, and you retire automatically at ${C.FORCED_RETIRE_AGE}. Retiring brings a testimonial match, a place in the Hall of Fame if your legacy is big enough, and ends your career.</p><button id="ret">Retire</button></div>`;
  const cap1 = t => t[0].toUpperCase() + t.slice(1);
  if (s.obj && s.obj.length) h += `<div class="grid" style="margin-bottom:14px"><div class="card"><h3>Season objectives</h3><p class="mute">Meet them during this competition for instant cash and reputation.</p>${s.obj.map(o => `<div class="stat"><span>${o.d ? "✅" : "🎯"} ${esc(cap1(o.label))}<br><small class="mute">${o.d ? "Done" : o.cur + " / " + o.n} · ${fmt(o.cash)} + ${o.rep} reputation</small></span></div><div class="bar"><i style="width:${pct(o.cur, o.n)}%"></i></div>`).join("")}</div>` +
    `<div class="card"><h3>Almost there</h3><p class="mute">The achievements you are closest to.</p>${p.milestones.map(m => `<div class="stat"><span>${esc(m.name)}<br><small class="mute">${num(m.cur)} / ${num(m.target)}${m.reward ? " · " + fmt(m.reward) : ""}</small></span></div><div class="bar"><i style="width:${pct(m.cur, m.target)}%"></i></div>`).join("") || '<p class="mute">You have unlocked them all.</p>'}</div></div>`;
  const fm = p.form.length ? (p.form.reduce((x, y) => x + y, 0) / p.form.length).toFixed(1) : "–";
  const ct = p.ct, r = s.rival;
  h += `<div class="grid"><div class="card"><div class="mute">Overall rating</div><div class="big">${cnt("ovr", p.ovr)}</div><div class="stat"><span>Level</span><b>${C.LEVELS[p.lv]}</b></div><div class="stat"><span>Reputation</span><b>${Math.round(p.rep)}</b></div><div class="stat"><span>Recent form</span><b>${fm}</b></div><div class="stat"><span>Selection chance</span><b>${p.sel}%</b></div>${p.titles.length ? `<div style="margin-top:8px">${p.titles.map(t => `<span class="tag">${esc(t)}</span> `).join("")}</div>` : ""}</div>
<div class="card"><h3>Contract</h3>${ct ? `<div class="stat"><span>Team</span><b>${esc(ct.team)}</b></div><div class="stat"><span>Fee per match</span><b>${fmt(ct.fee)}</b></div><div class="stat"><span>Seasons left</span><b>${ct.left > 0 ? ct.left + " of " + ct.yrs : "Contract ended"}</b></div><div class="stat"><span>Release clause</span><b>${ct.left > 0 && ct.clause ? fmt(ct.clause) : "none"}</b></div>` : '<p class="mute">No contract yet.</p>'}${!p.captain && !s.cap_offer && p.lv >= 2 ? `<button id="askcap" style="margin-top:8px" ${p.cap_block ? "disabled" : ""}>Ask for the captaincy</button>${p.cap_block ? `<p class="mute" style="margin:4px 0 0">${esc(p.cap_block)}</p>` : ""}` : ""}</div>
<div class="card"><h3>Selection politics</h3><p class="mute">The selectors ${esc(C.SEL_PREFS[s.pref])}.</p><div class="stat"><span>Rival for your place</span><b>${esc(r.name)} (${Math.round(r.ovr)})</b></div><div class="stat"><span>You</span><b>${p.ovr}</b></div><p class="mute">${r.ovr > p.ovr ? "Your rival is ahead of you, which lowers your selection chance." : "You are ahead of your rival."}</p><button id="meet" ${p.meet > 0 || p.cash < p.meet_cost ? "disabled" : ""}>${p.meet > 0 ? `Selectors impressed (${p.meet} matches)` : `Meet selectors (${fmt(p.meet_cost)})`}</button></div>
<div class="card"><h3>${p.lv < 6 ? "Path to " + C.LEVELS[nx] : "Legend status"}</h3>${p.promo ? `<p class="pos">Promotion earned. You move up at the end of this competition.</p>` : p.lv < 6 ? `<div class="stat"><span>Reputation ${Math.round(p.rep)} / ${C.REP_NEEDED[nx]}</span></div><div class="bar"><i style="width:${pct(p.rep, C.REP_NEEDED[nx])}%"></i></div><div class="stat"><span>Rating ${p.ovr} / ${C.OVR_NEEDED[nx] + p.req}</span></div><div class="bar"><i style="width:${pct(p.ovr, C.OVR_NEEDED[nx] + p.req)}%"></i></div><p class="mute">Promotion needs both, and happens when the competition ends.</p>` : "<p>You have reached the top.</p>"}${p.lv >= 5 ? '<p class="mute">Your year mixes the franchise league with T20, ODI and Test cricket for your country.</p>' : ""}</div>
<div class="card log"><h3>Career log</h3>${p.log.slice(0, 7).map(l => `<p>${esc(l)}</p>`).join("")}</div></div>`;
  return h;
}
function standing(s) {
  if (s.series) { const w = s.mine.filter(x => x.w === "W").length, l = s.mine.filter(x => x.w === "L").length; return `Series: you ${w}, them ${l}, ${s.series - s.mine.length} to play.`; }
  if (s.ph !== "league") return "";
  const i = s.table.findIndex(r => r[0] === s.my), left = s.rounds_n - s.r, q = s.final_only ? 2 : 4, ord = n => n + (["th", "st", "nd", "rd"][(n % 100 > 10 && n % 100 < 14) ? 0 : n % 10 < 4 ? n % 10 : 0]);
  const gap = s.table[i][4] - s.table[q - 1][4];
  return `Standing: ${ord(i + 1)} with ${s.table[i][4]} pts, ${left} round${left === 1 ? "" : "s"} left. ${i < q ? `Inside the playoff places by ${gap} pts.` : `${-gap} pts behind the playoff places.`}`;
}
function seasonTab(p, s) {
  const mine = s.mine.slice(-8).reverse(), lab = { W: ["Won", "pos"], L: ["Lost", "w"], D: ["Drawn", "mute"] };
  return `<div class="grid"><div class="card"><h3>${esc(s.name)} · ${s.fmt}</h3><p class="mute">Started ${esc(s.start)}. ${s.series ? `A bilateral series of ${s.series} match${s.series > 1 ? "es" : ""}; the side with more wins takes it.` : `${s.rounds_n} rounds, matches about 4 days apart. ${s.shape === "event" ? "A world event: " : ""}${s.final_only ? "The top two meet in the final." : "Top four reach the playoffs."}`}</p>${tbl(["Team", "P", "W", "D", "L", "Pts"], s.table.map(r => ({ me: r[0] === s.my, c: [esc(r[0]), r[1], r[2], r[1] - r[2] - r[3], r[3], r[4]] })), i => i < (s.final_only ? 2 : 4))}</div>
<div class="card"><h3>Your results</h3>${mine.length ? mine.map(x => { const l = lab[x.w === true ? "W" : x.w === false ? "L" : x.w] || lab.L; return `<div class="stat"><span>${esc(x.l)} vs ${esc(x.opp)}</span><b class="${l[1]}">${l[0]}</b></div>`; }).join("") : '<p class="mute">No matches yet.</p>'}</div>
<div class="card"><h3>Calendar</h3><p class="mute">Your year: every format has its season. Dates are approximate.</p>${p.calendar.map(c => `<div class="stat"><span>${esc(c.name)}<br><small class="mute">${c.fmt} · ${c.shape === "series" ? "series" : c.shape === "event" ? "world event" : "league"}</small></span><b>${esc(c.date)}</b></div>`).join("")}</div>
${s.po ? `<div class="card"><h3>Playoffs</h3>${s.po.semi.map(x => `<div class="stat"><span>Semi-final</span><b>${esc(x[0])} vs ${esc(x[1])}</b></div>`).join("")}${s.po.fin ? `<div class="stat"><span>Final</span><b>${esc(s.po.fin[0])} vs ${esc(s.po.fin[1])}</b></div>` : ""}${s.champ ? `<p class="f">Champions: ${esc(s.champ)}</p>` : ""}</div>` : ""}</div>`;
}
function trainTab(p) {
  const co = C.COACHES, ac = C.ACADEMIES;
  return `<div class="grid"><div class="card"><h3>Training</h3><p class="mute">Each session costs 20 energy, one day and <b>${fmt(p.train_cost)}</b>. Tired players perform worse, and at 0 energy you cannot play at all.</p><div class="mute">Energy ${Math.round(p.en)}%</div><div class="bar"><i style="width:${p.en}%"></i></div><button class="pri" id="rs" ${p.cash < p.rest_cost ? "disabled" : ""}>Recharge (+${p.rest_gain} energy, ${fmt(p.rest_cost)})</button></div><div class="card">${C.TRAINING.map(([n, k]) => { const c = co.find(x => x[0] === p.coach); return `<div class="stat"><span>${n}<br><small class="mute">${C.ATTR_NAMES[k]} ${Math.round(p.a[k])}${c && c[1].includes(k) ? " · coach boost" : ""}</small></span><button data-tr="${k}" ${p.en < 20 || p.cash < p.train_cost ? "disabled" : ""}>Train (${fmt(p.train_cost)})</button></div>`; }).join("")}</div>
<div class="card"><h3>Personal coach</h3><p class="mute">Faster training in their focus. Paid per match played.</p>${co.map(c => `<div class="tier"><span>${c[0]}<br><small class="mute">${c[1].map(k => C.ATTR_NAMES[k]).join(", ")} · ×${c[2]} · ${fmt(p.coach_fees[c[0]])}/match · rep ${c[4]}</small></span>${p.coach === c[0] ? `<button data-coach="">Leave</button>` : `<button class="pri" data-coach="${c[0]}" ${p.rep < c[4] ? "disabled" : ""}>Hire</button>`}</div>`).join("")}</div>
<div class="card"><h3>Academy</h3><p class="mute">Focus skills improve after every match you play. Paid per match.</p>${ac.map(a => `<div class="tier"><span>${a[0]}<br><small class="mute">${a[1].map(k => C.ATTR_NAMES[k]).join(", ")} · ${fmt(p.acad_fees[a[0]])}/match · rep ${a[4]}</small></span>${p.acad === a[0] ? `<button data-acad="">Leave</button>` : `<button class="pri" data-acad="${a[0]}" ${p.rep < a[4] ? "disabled" : ""}>Join</button>`}</div>`).join("")}</div></div>`;
}
function moneyTab(p) {
  const m = p.money, b = m.bills, f = m.fin, l = m.last, row = (a, v, c = "") => `<div class="stat"><span>${a}</span><b class="${c}">${v}</b></div>`;
  const cooling = p.don_next && p.date < p.don_next;
  return `<div class="grid"><div class="card"><h3>Your finances</h3>${row("Cash", fmt(p.cash))}${p.debt > 0 ? row("Debt (2% interest a month)", fmt(p.debt), "w") : ""}${row("Tax on match and sponsor pay", Math.round(m.tax_rate * 100) + "%")}${row("Your agent's cut", Math.round(m.agent * 100) + "%")}${row("Bills every 30 days", fmt(b.total))}
<h3 style="margin-top:12px">This year (${f.yr})</h3>${row("Gross earnings", fmt(f.gross))}${row("Tax", "-" + fmt(f.tax))}${row("Agent", "-" + fmt(f.agent))}${row("Bills paid", "-" + fmt(f.bills))}${l ? `<h3 style="margin-top:12px">Last year (${l.yr})</h3>${row("Gross earnings", fmt(l.gross))}${row("Tax and agent", "-" + fmt(l.tax + l.agent))}${row("Bills paid", "-" + fmt(l.bills))}` : ""}${p.debt > 0 ? '<p class="w">While you owe money you cannot sign sponsors or buy cars and property. New earnings repay debt first.</p>' : ""}</div>
<div class="card"><h3>Monthly bills</h3>${row("Lifestyle (" + esc(C.LIFESTYLES[p.life][0]) + ")", fmt(b.life))}${row("Car and property upkeep", fmt(b.upkeep))}${row("Support team salaries", fmt(b.staff))}${row("Debt interest", fmt(b.interest))}${row("Total", fmt(b.total), "f2")}<p class="mute">Bills fall due every 30 days of game time. If you cannot pay, the rest becomes debt.</p></div>
<div class="card"><h3>Lifestyle</h3><p class="mute">A bigger lifestyle costs more every month but brings more fans, better sponsor deals and better rest.</p>${C.LIFESTYLES.map((x, i) => `<div class="tier"><span><b>${esc(x[0])}</b> ${p.life === i ? '<span class="tag">Current</span>' : ""}<br><small class="mute">${fmt(m.life_costs[i])}/month · followers +${Math.round(x[2] * 100)}% · sponsors +${Math.round(x[3] * 100)}% · +${x[4]} energy on recharge</small></span>${p.life === i ? "" : `<button class="pri" data-life="${i}">Choose</button>`}</div>`).join("")}</div>
<div class="card"><h3>Cars and property</h3><p class="mute">Prestige (now <b>${m.prestige}</b>) lifts followers and sponsor pay and adds to your legacy. Everything has monthly upkeep, and resells for about 55%.</p>${C.ASSETS.map(a => { const own = p.assets.includes(a[0]); return `<div class="tier"><span><b>${esc(a[1])}</b> <span class="tag">${a[2]}</span><br><small class="mute">${fmt(a[3])} · upkeep ${fmt(a[4])}/month · prestige +${a[5]}</small></span>${own ? `<button data-sell="${a[0]}">Sell (${fmt(Math.round(a[3] * .55))})</button>` : `<button class="pri" data-asset="${a[0]}" ${p.cash < a[3] || p.debt > 0 ? "disabled" : ""}>Buy</button>`}</div>`; }).join("")}</div>
<div class="card"><h3>Support team</h3><p class="mute">Hire up to level ${C.STAFF_MAX} each. Salaries are paid every month.</p>${C.STAFF.map(s => { const lv = (p.staff || {})[s[0]] || 0; return `<div class="tier"><span><b>${esc(s[1])}</b><br><small class="mute">${esc(s[2])} · ${fmt(m.next_salary[s[0]])}/month per level${lv ? " · now " + fmt(m.salaries[s[0]]) : ""}</small></span><span class="row">${[0, 1, 2, 3].map(n => `<button class="${lv === n ? "pri" : ""}" data-st="${s[0]}:${n}">${n === 0 ? "None" : n}</button>`).join("")}</span></div>`; }).join("")}</div>
<div class="card"><h3>Charity</h3><p class="mute">Donate to earn reputation and goodwill. One donation every 60 days. Three donations unlock Philanthropist.</p>${C.DONATIONS.map((d, i) => `<div class="tier"><span><b>${["Small", "Generous", "Landmark"][i]} donation</b><br><small class="mute">reputation +${d[1]} · followers +${Math.round(d[2] * 100)}%</small></span><button class="pri" data-don="${i}" ${cooling || p.cash < m.donation_costs[i] ? "disabled" : ""}>${fmt(m.donation_costs[i])}</button></div>`).join("")}${cooling ? `<p class="mute">Next donation on ${esc(p.don_next)}.</p>` : ""}</div></div>`;
}
function skillsTab(p) {
  const groups = [...new Set(C.SKILLS.map(s => s[2]))];
  return `<div class="card" style="margin-bottom:14px"><h3>Unique skills</h3><p class="mute">Buy skill levels with money to give your player a signature edge. Each level costs more, and higher levels also need reputation (12 per level you already have). Skills carry over for your whole career.</p></div><div class="grid">` +
    groups.map(g => `<div class="card"><h3>${esc(g)}</h3>${C.SKILLS.filter(s => s[2] === g).map(s => { const lv = (p.sk || {})[s[0]] || 0, max = lv >= C.SKILL_MAX, need = 12 * lv; return `<div class="tier"><span><b>${esc(s[1])}</b> <span class="tag">${lv}/${C.SKILL_MAX}</span><br><small class="mute">${esc(s[3])}${!max && p.rep < need ? ` · needs reputation ${need}` : ""}</small></span>${max ? '<span class="f2">Max</span>' : `<button class="pri" data-sk="${s[0]}" ${p.cash < p.skill_costs[s[0]] || p.rep < need ? "disabled" : ""}>${fmt(p.skill_costs[s[0]])}</button>`}</div>`; }).join("")}</div>`).join("") + "</div>";
}
function shopTab(p) {
  const hm = p.hl > 0 ? `${C.HOMES[p.home][0]} · ${p.hl} matches left` : "Shared room (free)";
  return `<div class="grid"><div class="card"><h3>🏠 Home (rent)</h3><p class="mute">Current: <b>${hm}</b>. A rented home lasts ${C.HOME_MATCHES} matches you play, then you move out. Better homes give more energy per recharge.</p>${C.HOMES.slice(1).map((x, i) => `<div class="tier"><span>${x[0]}<br><small class="mute">+${x[2]} energy per recharge</small></span><button class="pri" data-buy="home:${i + 1}" ${p.cash < Math.round(x[1] * p.pm) ? "disabled" : ""}>${fmt(Math.round(x[1] * p.pm))}</button></div>`).join("")}</div>` +
    C.GEAR.map(g => { const k = p.gear[g[0]], cur = k.left > 0 ? `${g[3][k.t - 1]} · ${k.left} matches left` : "None"; return `<div class="card"><h3>${g[1]}</h3><p class="mute">Current: <b>${cur}</b>. Kit wears out after the matches shown, then you buy again.</p>${g[2].map((t, i) => `<div class="tier"><span>${g[3][i]}<br><small class="mute">+${t[1]} skill · ${t[2]} matches</small></span><button class="pri" data-buy="${g[0]}:${i}" ${p.cash < Math.round(t[0] * p.pm) ? "disabled" : ""}>${fmt(Math.round(t[0] * p.pm))}</button></div>`).join("")}</div>`; }).join("") + "</div>";
}
function netTab(p) {
  const arrow = d => d > 0 ? `<span class="pos">▲ ${num(d)}</span>` : d < 0 ? `<span class="w">▼ ${num(Math.abs(d))}</span>` : "–";
  const sr = B.social, me = sr.findIndex(r => r[2]), top = sr.slice(0, 8), rows = me >= 8 ? top.concat([sr[me]]) : top;
  return `<div class="grid"><div class="card"><div class="mute">Followers</div><div class="big">${cnt("fol", p.fol)}</div><p class="mute">You are <b>#${me + 1}</b> of ${sr.length} cricketers online. Followers grow with big performances and reputation, and fade if you stay silent for a month.</p><div class="row"><button class="pri" id="post" ${p.en < 5 ? "disabled" : ""}>Post (5 energy)</button><button id="battle" ${p.en < 10 || (p.batt && p.date < p.batt) ? "disabled" : ""}>Trending battle (10 energy)</button></div><p class="mute" style="margin-top:8px">A battle pits you against a bigger name. Win for followers and cash, lose and you shed some. One per week.${p.batt && p.date < p.batt ? ` Next battle: ${esc(p.batt_txt)}.` : ""}</p></div>
<div class="card"><h3>Social media rankings</h3>${tbl(["#", "Player", "Followers", "Change"], rows.map(r => ({ me: r[2], c: [sr.indexOf(r) + 1, esc(r[0]), num(r[1]), arrow(r[3])] })))}</div>
<div class="card"><h3>Sponsorships</h3>${p.debt > 0 ? '<p class="w">You owe money, so sponsors will not sign you. Clear your debt first.</p>' : ""}<p class="mute">Up to 3 deals per competition. Sponsors want reputation and followers (100 per reputation point).</p>${p.spons.map(s => `<div class="stat"><span>${esc(s.name)}</span><b class="pos">${fmt(s.pm)}/match</b></div>`).join("")}${C.SPONSORS.filter(x => !p.spons.some(s => s.name === x[0])).map(x => `<div class="offer"><div><b>${x[0]}</b><br><small class="mute">${fmt(x[3])}/match, paid per match played · reputation ${x[1]}, ${num(x[1] * 100)} followers</small></div><button data-sp="${x[0]}" ${p.rep < x[1] || p.fol < x[1] * 100 || p.spons.length >= 3 || p.debt > 0 ? "disabled" : ""}>Sign</button></div>`).join("")}</div>
<div class="card news"><h3>News feed</h3>${p.news.length ? p.news.slice(0, 10).map(n => `<p>${esc(n)}</p>`).join("") : '<p class="mute">Play a match to make the headlines.</p>'}</div></div>`;
}
function boardTab(p) {
  const arrow = d => d > .4 ? `<span class="pos">▲ ${d}</span>` : d < -.4 ? `<span class="w">▼ ${Math.abs(d)}</span>` : "–";
  const rk = rsel === "ALL" ? B.rank : B.fmt_rank[rsel], chips = ["ALL", "T20", "ODI", "Test"].map(f => `<button class="${rsel === f ? "pri" : ""}" data-rs="${f}">${f === "ALL" ? "Overall" : f}</button>`).join("");
  const mi = rk.findIndex(r => r[2]), rows = mi >= 15 ? rk.slice(0, 15).concat([rk[mi]]) : rk.slice(0, 15);
  return `<div class="grid"><div class="card"><h3>🟠 Orange Cap race (runs)</h3>${tbl(["Player", "Team", "Runs"], B.runs.map(r => ({ me: r[3], c: [esc(r[0]), esc(r[1]), r[2]] })))}</div>
<div class="card"><h3>🟣 Purple Cap race (wickets)</h3>${tbl(["Player", "Team", "Wkts"], B.wk.map(r => ({ me: r[3], c: [esc(r[0]), esc(r[1]), r[2]] })))}</div>
<div class="card"><h3>World player rankings</h3><div class="row" style="margin-bottom:8px">${chips}</div>${tbl(["#", "Player", "Rating", "Change"], rows.map(r => ({ me: r[2], c: [rk.indexOf(r) + 1, esc(r[0]), r[1], arrow(r[3])] })))}<p class="mute">Other players improve, decline, age and retire as time passes. Format ratings reflect your results in that format.</p></div>
<div class="card"><h3>All-time table (legacy points)</h3>${tbl(["#", "Player", "Points", "This year"], B.hall.map((r, i) => ({ me: r[2], c: [i + 1, esc(r[0]), num(r[1]), r[3] > 0 ? `<span class="pos">▲ ${num(r[3])}</span>` : r[3] < 0 ? `<span class="w">▼ ${num(Math.abs(r[3]))}</span>` : "–"] })))}<p class="mute">New stars climb as they win, and old legends fade as their records are overtaken. Overtake everyone (3,000 points or more) to be the Greatest Cricketer in the World.</p></div></div>`;
}
function awardsTab(p) {
  const wa = p.wa;
  return `<div class="grid"><div class="card"><div class="trophy">🏆</div><div class="big">${cnt("tro", p.trophies)}</div><div class="mute">Titles won · legacy ${p.legacy} · Player of the Match ${p.st.pom}</div><h3 style="margin-top:12px">Your awards</h3>${p.awards.length ? p.awards.slice().reverse().map(x => `<p class="f" style="margin:4px 0">${esc(x)}</p>`).join("") : '<p class="mute">Win the Orange Cap, Purple Cap, a title or a World Cricket Award to fill this shelf.</p>'}</div>
<div class="card"><h3>Titles you hold</h3>${p.titles.length ? p.titles.map(t => `<p class="f" style="margin:4px 0">${esc(t)}</p>`).join("") : '<p class="mute">Climb the rankings and the all-time table to earn titles such as World Number One and Greatest Cricketer in the World.</p>'}</div>
<div class="card"><h3>World Cricket Awards ${wa ? wa.year : ""}</h3>${wa ? Object.entries(wa.res).map(([k, v]) => `<div class="stat"><span>${esc(k)}</span><b class="${v.me ? "f" : ""}">${v.me ? "YOU" : esc(v.name)}</b></div>`).join("") : '<p class="mute">The awards are held at the end of each calendar year: Batsman, Bowler, All-rounder, Test, ODI and T20 Batsman, Emerging Player, Social Star and Cricketer of the Year.</p>'}</div>
<div class="card"><h3>Achievements (${C.ACH_NAMES.filter(a => p.ach.includes(a)).length} of ${C.ACH_NAMES.length})</h3><p class="mute">Each pays a cash reward the first time you unlock it.</p>${C.ACH_NAMES.map(a => `<div class="stat" style="${p.ach.includes(a) ? "" : "opacity:.45"}"><span>${p.ach.includes(a) ? "🏅" : "🔒"} ${esc(a)}${C.ACH_REWARDS[a] ? ` <small class="mute">· ${fmt(C.ACH_REWARDS[a])}</small>` : ""}</span></div>`).join("")}</div>
<div class="card"><h3>History</h3>${p.hist.length ? tbl(["Year", "Competition", "Pos", "Runs", "Wkts"], p.hist.slice(-12).map(x => ({ c: [x.yr, esc(x.name) + "<br><small class='mute'>" + esc(x.team || "-") + "</small>", x.pos || "-", x.runs, x.wk] }))) : '<p class="mute">Finish a competition to build your history.</p>'}</div>
<div class="card"><h3>Career ladder</h3>${C.LEVELS.map((l, i) => `<div class="lad ${i === p.lv ? "on" : i < p.lv ? "done" : ""}"><b>${l}</b> <span class="mute">· rep ${C.REP_NEEDED[i]}, rating ${C.OVR_NEEDED[i]}</span></div>`).join("")}</div></div>`;
}
function statsTab(p) {
  const s = fsel === "ALL" ? p.st : p.fst[fsel], avg = s.inn - s.no ? (s.runs / (s.inn - s.no)).toFixed(1) : "–", sr = s.balls ? (s.runs / s.balls * 100).toFixed(1) : "–";
  const chips = ["ALL", "T10", "T20", "ODI", "FC", "Test"].map(f => `<button class="${fsel === f ? "pri" : ""}" data-fs="${f}">${f === "ALL" ? "All formats" : f}</button>`).join("");
  return `<div class="row" style="margin-bottom:12px">${chips}</div><div class="grid"><div class="card"><h3>Batting (${fsel === "ALL" ? "all" : fsel})</h3>${[["Matches", s.m], ["Innings", s.inn], ["Runs", s.runs], ["Average", avg], ["Strike rate", sr], ["Highest score", s.hs], ["Fifties / hundreds", s.f50 + " / " + s.f100], ["Fours / sixes", s.x4 + " / " + s.x6]].map(r => `<div class="stat"><span>${r[0]}</span><b>${r[1]}</b></div>`).join("")}</div>
<div class="card"><h3>Results and awards</h3><div class="stat"><span>Won / lost / drawn</span><b>${s.won} / ${s.lost || 0} / ${s.draw || 0}</b></div><div class="stat"><span>Wickets</span><b>${s.wk}</b></div><div class="stat"><span>Player of the Match</span><b>${s.pom}</b></div><h3 style="margin-top:14px">Achievements</h3>${p.ach.length ? p.ach.map(x => `<p class="f" style="margin:4px 0">${esc(x)}</p>`).join("") : '<p class="mute">None yet.</p>'}</div>
<div class="card"><h3>Attributes</h3>${Object.keys(C.ATTR_NAMES).map(k => `<div class="stat"><span>${C.ATTR_NAMES[k]}</span><b>${Math.round(p.a[k])}</b></div>`).join("")}</div>
<div class="card"><h3>Records</h3>${["T10", "T20", "ODI", "FC", "Test"].map(f => `<div class="stat"><span>Highest score, ${f}</span><b>${p.fst[f].hs}</b></div>`).join("")}<div class="stat"><span>Best season (runs)</span><b>${Math.max(0, ...p.hist.map(x => x.runs))}</b></div><div class="stat"><span>Followers (best)</span><b>${num(p.fol)}</b></div></div></div>`;
}
function retiredView() {
  const p = P, s = p.st;
  $("#app").innerHTML = `<div class="hero"><h1>${esc(p.first + " " + p.last)}</h1><p style="font-size:18px">Retired at ${p.age}. Legacy points: <b>${p.legacy}</b> · ${p.titles.length ? p.titles.map(esc).join(" · ") : "No titles"}</p></div><div class="main anim"><div class="grid"><div class="card"><div class="trophy">🏆</div><h3>Career summary</h3><div class="stat"><span>Matches</span><b>${s.m}</b></div><div class="stat"><span>Runs</span><b>${s.runs}</b></div><div class="stat"><span>Wickets</span><b>${s.wk}</b></div><div class="stat"><span>Titles</span><b>${p.trophies}</b></div><div class="stat"><span>Awards</span><b>${p.awards.length}</b></div><div class="stat"><span>Followers</span><b>${num(p.fol)}</b></div><div class="stat"><span>Savings</span><b>${fmt(p.cash)}</b></div></div><div class="card"><h3>Awards</h3>${p.awards.map(x => `<p class="f" style="margin:4px 0">${esc(x)}</p>`).join("") || '<p class="mute">None.</p>'}</div></div><div class="row" style="margin-top:14px"><button class="pri" id="mn">Back to save slots</button></div></div>`;
  confetti(); $("#mn").onclick = menu;
}

/* ---------- match ---------- */
function scoreCard(c) {
  if (!c) return "";
  const side = (t, lbl) => `<div><h3>${esc(t.team)} ${t.total}${t.wk !== null && t.wk !== undefined ? "/" + t.wk : ""}</h3>${t.bat.map(b => `<div class="stat"><span>${esc(b[0])}</span><b>${b[1]}${b[2] !== "" ? " (" + b[2] + ")" : ""}</b></div>`).join("")}<p class="mute" style="margin:6px 0 2px">Bowling for the other side</p>${t.bowl.map(b => `<div class="stat"><span>${esc(b[0])}</span><b>${b[1]} wkts</b></div>`).join("")}</div>`;
  return `<div class="card" style="margin-top:14px"><h3>Scorecard</h3><div class="grid">${side(c.my)}${side(c.opp)}</div></div>`;
}
function matchView() {
  cancelAnimationFrame(raf); lastTab = "";
  const m = M, b = m.b, r = m.res, p = P;
  const line = l => { const k = l[0]; return `<p>${k === "W" && l[1] === "|" ? '<span class="w">' : k === "F" && l[1] === "|" ? '<span class="f">' : "<span>"}${esc(l[1] === "|" ? l.slice(2) : l)}</span></p>`; };
  let h = `<div class="top"><div><h2>${esc(m.label)}</h2><span class="mute">${esc(p.first + " " + p.last)} · ${esc(p.season.my)} vs ${esc(m.opp)}</span></div><span class="chip"><small>Phase</small><b>${r ? "Over" : esc(m.phase)}</b></span></div><div class="main"><div class="grid"><div class="card"><div class="mute">${m.fmt} · ${m.mode === "innings" ? "Your innings" : m.target === null ? "Setting a target" : "Chasing " + m.target}</div><div class="score">${m.score}/${m.wk}</div><div class="mute">${m.mode === "innings" ? m.pb + " balls faced" : Math.floor(m.balls / 6) + "." + (m.balls % 6) + " overs" + (m.target === null ? "" : " · need " + Math.max(0, m.target - m.score) + " off " + (m.nb - m.balls))}</div><div class="stat"><span>You</span><b>${m.pr}${m.out ? "" : "*"} (${m.pb})</b></div></div>`;
  if (!r) h += `<div class="card"><h3>${b.who ? esc(b.who) + " · " : ""}${b.pace ? "Pace, " + b.sp + " km/h" : "Spin"}</h3><p class="mute">Delivery: ${b.ln}. Tap a shot when the ball is in the green zone (keys 1 to 4).</p><div class="pitch"><div class="zone"></div><div class="ball" id="bl"></div></div><div class="shots">${C.SHOTS.map((s, i) => `<button class="pri" data-s="${i}">${i + 1}. ${s}</button>`).join("")}</div><div class="row" style="margin-top:12px"><button id="sm">Sim rest of innings</button></div></div></div>`;
  else h += `<div class="card"><h3>${r.result === "W" ? "Match won" : r.result === "D" ? "Match drawn" : "Match lost"}</h3>${m.opp_score !== null ? `<p class="mute">${m.mode === "innings" ? "Team totals" : "Opposition made"} ${m.opp_score}${m.mode === "innings" ? " vs " + m.score : " against your " + m.score}</p>` : ""}<div class="big">${r.rt}</div><div class="mute">Match rating out of 10</div>${r.pom ? '<p class="f">Player of the Match!</p>' : ""}<div class="stat"><span>Runs</span><b>${r.pr} (${r.pb})</b></div><div class="stat"><span>Reputation</span><b>${r.rg >= 0 ? "+" : ""}${r.rg}</b></div><div class="stat"><span>Pay before deductions</span><b>${fmt(r.gross)}</b></div><div class="stat"><span>Tax</span><b>-${fmt(r.tax)}</b></div><div class="stat"><span>Your agent</span><b>-${fmt(r.agent)}</b></div>${r.debt_paid ? `<div class="stat"><span>Debt repaid</span><b>-${fmt(r.debt_paid)}</b></div>` : ""}<div class="stat"><span>You keep</span><b class="f2">${fmt(r.ern)}</b></div>${r.pbest ? `<p class="f">${esc(r.pbest)}</p>` : ""}${(r.obj || []).map(o => `<p class="pos">${esc(o)}</p>`).join("")}<div class="stat"><span>New followers</span><b>+${r.fol}</b></div>${(r.ach || []).map(a => `<p class="f">Achievement: ${esc(a)}</p>`).join("")}${r.wk ? `<div class="stat"><span>Wickets</span><b>${r.wk}</b></div>` : ""}${r.inj ? `<p class="w">Injured: out for ${r.inj} match(es).</p>` : ""}${r.worn.length ? `<p class="w">Worn out: ${esc(r.worn.join(", "))}. Buy again in the shop.</p>` : ""}${r.up ? `<p class="f">${esc(r.up)}</p>` : ""}<div class="row" style="margin-top:12px">${P.fixture && !P.captain && P.inj === 0 && P.en > 0 && !P.retired ? '<button class="pri" id="nm">Play next match</button>' : ""}<button class="${P.fixture && !P.captain ? "" : "pri"}" id="bk">Back to career</button></div></div></div>`;
  h += `<div class="card log" style="margin-top:14px"><h3>Commentary</h3>${m.log.slice(0, 6).map(line).join("")}</div></div>`;
  $("#app").innerHTML = h;
  if (pend) {
    pend = false; const l = m.log[0] || "";
    if (l.startsWith("W|")) pop("OUT!", true); else if (/SIX/.test(l)) { pop("SIX!"); confetti(); } else if (/FOUR/.test(l)) pop("FOUR!");
    if (r && r.result === "W") confetti();
  }
  if (r) {
    $("#bk").onclick = async () => { await api("match/end"); M = null; tab = "home"; hub(); };
    if ($("#nm")) $("#nm").onclick = async () => { await api("match/end"); M = null; tab = "home"; await api("match/start", { auto: false, choice: "field", xi: "balanced" }); M ? matchView() : hub(); };
    return;
  }
  let busy = false;
  const hit = async s => { if (busy) return; busy = true; cancelAnimationFrame(raf); pend = true; await api("match/play", { shot: s, pos: mpos }); M ? matchView() : hub(); };
  document.querySelectorAll("[data-s]").forEach(x => x.onclick = () => hit(+x.dataset.s));
  $("#sm").onclick = async () => { pend = true; await api("match/sim"); matchView(); };
  const bl = $("#bl"), t0 = performance.now(), sp = 1100 - Math.min(500, b.sp * 2.5);
  (function lp(t) { mpos = .5 + .5 * Math.sin((t - t0) / sp * Math.PI); bl.style.left = mpos * 100 + "%"; raf = requestAnimationFrame(lp); })(t0);
}
addEventListener("keydown", e => { const h = document.querySelector("[data-s='0']"); if (h && e.key.length === 1 && "1234".includes(e.key)) h.parentNode.children[+e.key - 1].click(); });
(async () => { C = await (await fetch("/api/config")).json(); menu(); })();

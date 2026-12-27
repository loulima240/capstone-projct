// The Players page. Streamlit calls the function at the end with the data of one player (player_page.py).
// render() draws the page inside `root`; on.player(name) and on.page(name) say what the user chose.

const esc = (t) => String(t).replace(/[&<>"']/g, (c) => `&#${c.charCodeAt(0)};`);
const nice = (t) => t.replaceAll("_", " ");
const cap = (t) => t[0].toUpperCase() + t.slice(1);
const month = (m) => new Date(m + "-15").toLocaleString("en", { month: "short" });

// The heat of 20 x 20 squares of half a metre: smoothed, then coloured from the court's blue to the ball's yellow.
function heat(canvas, squares) {
  const N = 20, S = 160, sigma = 1.15;
  const kernel = [-3, -2, -1, 0, 1, 2, 3].map((d) => Math.exp(-(d * d) / (2 * sigma * sigma)));
  const at = (g, x, y) => (x < 0 || y < 0 || x >= N || y >= N ? 0 : g[y * N + x]);
  const pass = (g, dx, dy) => g.map((_, i) => kernel.reduce((sum, k, j) =>
    sum + k * at(g, (i % N) + dx * (j - 3), Math.floor(i / N) + dy * (j - 3)), 0));
  const smooth = pass(pass(squares, 1, 0), 0, 1);
  const top = Math.max(...smooth) || 1;
  const stops = [[0, 26, 99, 220, 0], [.18, 40, 130, 240, .35], [.42, 60, 205, 235, .8], [.7, 220, 255, 60, .95], [1, 255, 255, 235, 1]];
  canvas.width = canvas.height = S;
  const ctx = canvas.getContext("2d"), image = ctx.createImageData(S, S);
  for (let py = 0; py < S; py++) for (let px = 0; px < S; px++) {
    const x = (px / S) * N - .5, y = (py / S) * N - .5, x0 = Math.floor(x), y0 = Math.floor(y), fx = x - x0, fy = y - y0;
    const v = ((at(smooth, x0, y0) * (1 - fx) + at(smooth, x0 + 1, y0) * fx) * (1 - fy)
      + (at(smooth, x0, y0 + 1) * (1 - fx) + at(smooth, x0 + 1, y0 + 1) * fx) * fy) / top;
    const i = Math.max(1, stops.findIndex((s) => s[0] >= v)), a = stops[i - 1], b = stops[i], t = (v - a[0]) / (b[0] - a[0]);
    for (let c = 0; c < 4; c++) image.data[(py * S + px) * 4 + c] = (a[c + 1] + (b[c + 1] - a[c + 1]) * t) * (c === 3 ? 255 : 1);
  }
  ctx.putImageData(image, 0, 0);
}

// One half of the court from above, net at the top, with the share of shots in each of the nine zones.
function half(counts) {
  const total = counts.reduce((a, b) => a + b, 0) || 1, best = Math.max(...counts);
  const label = counts.map((n, i) => {
    const x = [90, 250, 410][i % 3], y = [130, 281, 420][Math.floor(i / 3)], small = Math.floor(i / 3) === 1;
    return `<text x="${x}" y="${y}" font-size="${n === best ? 46 : small ? 24 : 32}">${Math.round((n / total) * 100)}%</text>`;
  }).join("");
  return `<svg viewBox="0 0 500 500" aria-hidden="true"><g fill="none" stroke="#fff">
    <path stroke-width="4" d="M0 347H500M250 0V347"/><path stroke-width="1.5" stroke-dasharray="3 9" opacity=".65" d="M167 0V500M333 0V500M0 247H500M0 297H500"/></g>
    <g fill="#fff" stroke="#07142e" stroke-width="7" paint-order="stroke" stroke-linejoin="round" text-anchor="middle" font-weight="800" style="font-stretch:115%;letter-spacing:-.03em">${label}</g></svg>`;
}

function season(svg, months) {
  const W = svg.clientWidth, H = svg.clientHeight, values = months.map((m) => m.points_won_pct);
  const lo = Math.min(50, ...values) - 1.5, hi = Math.max(55, ...values) + 5;
  const X = (i) => 24 + (i * (W - 48)) / Math.max(1, months.length - 1), Y = (v) => (1 - (v - lo) / (hi - lo)) * (H - 40);
  const line = months.map((m, i) => `${i ? "L" : "M"}${X(i)} ${Y(m.points_won_pct)}`).join("");
  const last = values.length - 1, top = values.indexOf(Math.max(...values));
  const best = X(last) - X(top) < 130 && top !== last ? last : top;  // no room for two numbers side by side
  svg.innerHTML = `<path d="${line}L${X(last)} ${Y(50)}L${X(0)} ${Y(50)}Z" fill="#1456c4" opacity=".55"/>
    <path d="M0 ${Y(50)}H${W}" stroke="#b9c8ea" stroke-dasharray="3 7"/><text x="${W}" y="${Y(50) - 9}" text-anchor="end">Half the points</text>
    <path d="${line}" fill="none" stroke="#dcff3c" stroke-width="5" stroke-linejoin="round"/>
    ${months.map((m, i) => `<circle cx="${X(i)}" cy="${Y(m.points_won_pct)}" r="${i === best || i === last ? 9 : 5}" fill="#dcff3c"/>
      ${i === best || i === last ? `<text class="hi" x="${X(i)}" y="${Y(m.points_won_pct) - 20}" text-anchor="${i === last ? "end" : i ? "middle" : "start"}">${m.points_won_pct.toFixed(1)}%</text>` : ""}
      ${W > 560 || i % 2 === last % 2 ? `<text x="${X(i)}" y="${H - 8}" text-anchor="middle">${month(m.month)}</text>` : ""}`).join("")}`;
}

function render(root, data, on) {
  const d = data.player, name = esc(d.name), o = d.overall;
  const worst = Math.max(1, ...d.shots.map((s) => Math.max(s.error_pct, s.all_players_error_pct))) * 1.08;
  const best = d.best_partner, others = d.partners.filter((p) => !best || p.partner !== best.partner);
  const { strong, weak } = d;
  const mean = (rows) => rows.reduce((a, m) => a + m.points_won_pct, 0) / rows.length, mid = Math.floor(d.months.length / 2);
  const change = mid ? mean(d.months.slice(mid)) - mean(d.months.slice(0, mid)) : 0;
  const weakest = d.shots.find((s) => s.shot_type === weak), worse = weakest && weakest.error_vs_average > 1;
  const PAGES = ["Home", "Players", "Matches", "Coach", "Results", "Profile"];

  root.innerHTML = `<div class="pb">
  <section class="hero">
    <div class="in bar"><div class="logo"><i></i>PadelBuddy</div>
      <nav>${PAGES.map((p) => `<button data-page="${p}" ${p === "Players" ? 'aria-current="page"' : ""}>${p}</button>`).join("")}</nav>
      <button class="lime" data-page="Coach">Ask the coach</button></div>
    <div class="who"><p>Plays mostly on the ${esc(d.side)}. The bright areas are where the ${d.shots.reduce((a, s) => a + s.shots, 0).toLocaleString("en")} recorded shots were hit.</p>
      <label class="pick"><select id="pb-player" aria-label="Player">${data.names.map((n) => `<option ${n === d.name ? "selected" : ""}>${esc(n)}</option>`).join("")}</select></label></div>
    <h1 class="name">${name}</h1>
    <div class="scene"><div class="court">
      <div class="floor"><svg viewBox="0 0 500 1000" fill="none" stroke="#fff" stroke-width="5"><path d="M0 153H500M0 847H500M250 153V847"/></svg>
        <canvas style="top:50%;height:50%"></canvas></div>
      <div class="wall t"></div><div class="wall s" style="left:0;top:-150px;transform:rotateZ(90deg) rotateX(-90deg)"></div>
      <div class="wall s" style="left:500px;top:-150px;transform:rotateZ(90deg) rotateX(-90deg)"></div>
      <div class="wall s" style="left:0;top:650px;transform:rotateZ(90deg) rotateX(-90deg)"></div>
      <div class="wall s" style="left:500px;top:650px;transform:rotateZ(90deg) rotateX(-90deg)"></div>
      <div class="net"></div><div class="wall b"></div></div></div>
    <div class="view seg" role="group" aria-label="Shots on the court">${[["all", "All shots"], ["winners", "Winners"], ["errors", "Errors"]].map(([k, t], i) => `<button data-heat="${k}" aria-pressed="${!i}">${t}</button>`).join("")}</div>
    <div class="stats"><div class="in">
      <div class="y"><div><b>${o.won_points_pct.toFixed(1)}%</b><span>points won</span></div></div>
      <div><div><b>${o.won_games}</b><span>of ${o.games} matches won</span></div></div>
      ${d.ball_kmh ? `<div><div><b>${d.ball_kmh}</b><span>km/h average ball</span></div></div>` : ""}
      <div><div><b>${Math.round(d.metres_per_minute)}</b><span>m per minute of rally</span></div></div></div></div>
  </section>

  <section class="shots"><div class="in">
    <h2>${strong ? `The ${nice(strong)} beats the average.` : "No shot stands out yet."}${weak ? `<br>The ${nice(weak)} ${worse ? "needs work" : "is next to improve"}.` : ""}</h2>
    <div class="two"><div class="above"><div class="flat"><canvas></canvas><div class="zones"></div></div><p class="cap"></p></div>
      <div><div class="head"><span>Choose a shot to see where it is hit</span><span>Shots that end in an error</span></div>
      ${d.shots.map((s) => `<button class="row" data-shot="${esc(s.shot_type)}" aria-pressed="false"><span><strong>${esc(cap(nice(s.shot_type)))}</strong><small>${s.shots.toLocaleString("en")} shots, ${s.winner_pct}% winners</small></span>
        ${s.all_players_error_pct ? `<span class="track"><i style="width:${(s.error_pct / worst) * 100}%"></i><u style="left:${(s.all_players_error_pct / worst) * 100}%"></u></span><em>${s.error_pct.toFixed(1)}%</em>` : `<small class="none">No errors recorded for any player</small>`}</button>`).join("")}
      <p class="cap" style="padding-inline:18px;margin-top:18px">The upright line is the average of all players. A bar that stops before it means fewer errors than the others.</p></div></div>
  </div></section>

  <section class="season"><div class="in"><h2>${change > 1 ? "Winning more points in the second half of the season." : change < -1 ? "Winning fewer points in the second half of the season." : "A steady season."}</h2>
    <svg role="img" aria-label="Points won, month by month"></svg>
    <div class="games">${d.last_games.map((g) => `<div class="game ${g.won ? "won" : ""}"><span>${g.won ? "Won" : "Lost"}, ${new Date(g.date + "T12:00").toLocaleString("en", { day: "numeric", month: "short" })}</span><b>${esc(g.score)}</b><span>with ${g.partners.map(esc).join(" and ")} against ${g.opponents.map(esc).join(" and ")}</span></div>`).join("")}</div></div></section>

  <section class="mates"><div class="in"><h2>${best ? "The best partner so far." : "No regular partner yet."}</h2>
    ${best ? `<div class="big duo">${name}<span>+</span>${esc(best.partner)}</div><p class="p">Together they won ${best.won_points_pct.toFixed(1)}% of the points and ${best.won_games} of ${best.games} matches. Only partners with at least ${d.min_games} matches count.</p>` : ""}
    <div class="bars">${others.slice(0, 4).map((p) => `<div><b>${esc(p.partner)}</b><i style="width:${p.won_points_pct}%"></i><span>${p.won_points_pct.toFixed(1)}% in ${p.games} ${p.games === 1 ? "match" : "matches"}</span></div>`).join("")}</div></div></section>

  <section class="ask"><svg viewBox="0 0 400 400" aria-hidden="true"><defs><radialGradient id="b" cx=".36" cy=".3" r=".8"><stop offset="0" stop-color="#f2ff9a"/><stop offset=".5" stop-color="#dcff3c"/><stop offset="1" stop-color="#8fb414"/></radialGradient><clipPath id="c"><circle cx="200" cy="200" r="180"/></clipPath></defs><circle cx="200" cy="200" r="180" fill="url(#b)"/><g clip-path="url(#c)" fill="none" stroke="#fff" stroke-width="15"><circle cx="-10" cy="130" r="170"/><circle cx="410" cy="270" r="170"/></g></svg>
    <div class="in"><h2>What should<br>${name} practise next?</h2><button class="lime" data-page="Coach">Ask the coach</button></div></section></div>`;

  const $ = (q) => root.querySelector(q), all = (q) => [...root.querySelectorAll(q)];
  const press = (group, el) => all(group).forEach((b) => b.setAttribute("aria-pressed", b === el));

  // the court in 3D: buttons change the heat, dragging turns it
  const court = $(".court"), stage = $(".hero");
  const fit = () => court.style.setProperty("--k", Math.min(1.05, Math.max(.5, stage.clientWidth / 1480)));
  heat($(".floor canvas"), d.court.all.squares);
  all("[data-heat]").forEach((b) => b.onclick = () => { press("[data-heat]", b); heat($(".floor canvas"), d.court[b.dataset.heat].squares); });
  let from = null, turn = -24, tilt = 60;
  court.onpointerdown = (e) => { from = [e.clientX - turn * 3, e.clientY + tilt * 4]; court.setPointerCapture(e.pointerId); court.classList.add("drag"); };
  court.onpointermove = (e) => { if (!from) return; turn = (e.clientX - from[0]) / 3; tilt = Math.max(0, Math.min(76, (from[1] - e.clientY) / 4));
    court.style.setProperty("--rz", turn + "deg"); court.style.setProperty("--rx", tilt + "deg"); };
  court.onpointerup = court.onpointercancel = () => { from = null; court.classList.remove("drag"); };

  // the court from above follows the shot chosen in the list
  const show = (key) => {
    if (!d.court[key]) key = "all";  // a shot with no recorded position
    heat($(".flat canvas"), d.court[key].squares); $(".zones").innerHTML = half(d.court[key].zones);
    const c = d.court[key].zones, total = c.reduce((a, b) => a + b, 0) || 1, back = Math.round((c[6] + c[7] + c[8]) / total * 100), net = Math.round((c[0] + c[1] + c[2]) / total * 100);
    $(".above .cap").innerHTML = `<b>${key === "all" ? "All shots" : esc(cap(nice(key)))}.</b> ${back}% from the back of the court and ${net}% at the net. The net is at the top.`;
    press("[data-shot]", all("[data-shot]").find((b) => b.dataset.shot === key));
  };
  all("[data-shot]").forEach((b) => b.onclick = () => show(b.getAttribute("aria-pressed") === "true" ? "all" : b.dataset.shot));
  show(weak || "all");

  $("#pb-player").onchange = (e) => on.player(e.target.value);
  all("[data-page]").forEach((b) => b.onclick = () => on.page(b.dataset.page));
  const watch = new ResizeObserver(() => { fit(); season($(".season svg"), d.months); });
  watch.observe($(".pb"));
  return () => watch.disconnect();
}

export default function ({ data, parentElement, setStateValue, setTriggerValue }) {
  // the letters come from Google Fonts: asked for once, in the page's head
  if (!document.getElementById("pb-font")) {
    const link = Object.assign(document.createElement("link"), { id: "pb-font", rel: "stylesheet",
      href: "https://fonts.googleapis.com/css2?family=Archivo:wdth,wght@100..125,400..900&display=swap" });
    document.head.append(link);
  }
  let root = parentElement.querySelector(".root");
  if (!root) { root = Object.assign(document.createElement("div"), { className: "root" }); parentElement.append(root); }
  return render(root, data, { player: (name) => setStateValue("name", name), page: (name) => setTriggerValue("page", name) });
}

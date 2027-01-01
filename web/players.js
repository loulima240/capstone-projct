// The Players page. It draws the dictionary that player_page.py makes for one player.

// What we say about each style of styles.py.
const STYLE = {
  net: ["Likes to play at the net.", "More volleys and fewer groundstrokes than the average player."],
  balanced: ["Does a bit of everything.", "A mix of the net and the back of the court, close to the average player."],
  back: ["Builds the point from the back.", "More groundstrokes and fewer volleys than the average player."],
};

// One half of the court from above, with the net at the top and the share of shots in each of the nine
// zones.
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

// How the player plays, with the share of each kind of shot next to the average player.
function styled(s) {
  const [title, text] = STYLE[s.style], most = Math.max(...s.shots.map((k) => Math.max(k.pct, k.all_players_pct))) * 1.08;
  return `<div class="two playing" data-in><div><h2>${title}</h2>
      <p class="cap">${text} We compared the shots of the ${s.players_compared} players, and ${s.players_with_this_style} have this style. No style is better than another.</p>
      <h3>Who plays most like this</h3><div class="chips">${s.similar.map((p) => `<button data-like="${esc(p.player)}">${called(p.player)}</button>`).join("")}</div></div>
    <div><div class="head"><span>Kind of shot</span><span>Share of the shots, without serves</span></div>
      ${s.shots.map((k) => `<div class="row"><strong>${esc(cap(k.kind))}</strong><span class="track"><i style="width:${(k.pct / most) * 100}%"></i><u style="left:${(k.all_players_pct / most) * 100}%"></u></span><em>${k.pct.toFixed(1)}%</em></div>`).join("")}
      <p class="cap" style="padding-inline:18px;margin-top:18px">The upright line is the average of all players.</p></div></div>`;
}

// One ball for each of the last matches with the partner, full if they won it. All the matches are in the text,
// because a pair can have more than twenty.
function sideBySide(partners, together = {}) {
  if (!partners.length) return "";
  return `<div class="pairs2"><p><span>Matches won</span><span>Last 5 together</span><span>Points won</span></p>${partners.map((p) => {
    const last = together[p.partner] || [];
    return `<div><b>${called(p.partner)}<small>Won ${p.won_games} of ${p.games}</small></b><span role="img" aria-label="Last matches together, the newest at the end: ${last.map((won) => won ? "won" : "lost").join(", ")}">${last.map((won) => `<i class="${won ? "full" : ""}"></i>`).join("")}</span><em>${p.won_points_pct.toFixed(1)}%</em></div>`;
  }).join("")}<p class="says"><span><i class="full"></i>Won</span><span><i></i>Lost</span><span>The newest match is on the right.</span></p></div>`;
}

function season(svg, months) {
  const W = svg.clientWidth, H = svg.clientHeight, values = months.map((m) => m.points_won_pct);
  const lo = Math.min(50, ...values) - 1.5, hi = Math.max(55, ...values) + 5;
  const X = (i) => 24 + (i * (W - 48)) / Math.max(1, months.length - 1), Y = (v) => (1 - (v - lo) / (hi - lo)) * (H - 40);
  const line = months.map((m, i) => `${i ? "L" : "M"}${X(i)} ${Y(m.points_won_pct)}`).join("");
  const last = values.length - 1, top = values.indexOf(Math.max(...values));
  const seen = X(last) - X(top) < 130 ? [top] : [top, last];  // there is no space for two numbers side by side
  svg.innerHTML = `<path d="${line}L${X(last)} ${Y(50)}L${X(0)} ${Y(50)}Z" fill="#1456c4" opacity=".55"/>
    <path d="M0 ${Y(50)}H${W}" stroke="#b9c8ea" stroke-dasharray="3 7"/><text x="${W}" y="${Y(50) + (values[last] < 50 ? -9 : 21)}" text-anchor="end">Half the points</text>
    <path d="${line}" fill="none" stroke="#dcff3c" stroke-width="5" stroke-linejoin="round"/>
    ${months.map((m, i) => `<circle cx="${X(i)}" cy="${Y(m.points_won_pct)}" r="${seen.includes(i) ? 9 : 5}" fill="#dcff3c"/>
      ${seen.includes(i) ? `<text class="hi" x="${X(i)}" y="${Y(m.points_won_pct) - 20}" text-anchor="${i === last ? "end" : i ? "middle" : "start"}">${m.points_won_pct.toFixed(1)}%</text>` : ""}
      ${W > 560 || i % 2 === last % 2 ? `<text x="${X(i)}" y="${H - 8}" text-anchor="middle">${month(m.month)}</text>` : ""}`).join("")}`;
}

function render(root, data, on) {
  fromTop(root, data.player?.name);
  if (!data.player) {
    root.innerHTML = noMatches("Players", "Your court<br>is ready", "Your first recorded match fills this page with your shots, your season and your partners. See what is coming on the page of another player.", picker("pb-player", "Choose a player"));
    root.querySelector("#pb-player").onclick = () => findPlayer(root, on.player, { title: "Choose a player", players: data.names });
    return emptyCourt(root);
  }
  const d = data.player, name = called(d.name), o = d.overall;
  const worst = Math.max(1, ...d.shots.map((s) => Math.max(s.error_pct, s.all_players_error_pct))) * 1.08;
  const best = d.best_partner, others = d.partners.filter((p) => !best || p.partner !== best.partner);
  const { strong, weak } = d;
  const change = d.change, moved = change ? change.points_after - change.points_before : 0;
  const weakest = d.shots.find((s) => s.shot_type === weak), worse = weakest && weakest.error_vs_average > 1;
  const intro = `Plays mostly on the ${esc(d.side)}. The bright areas are where the ${d.shots.reduce((a, s) => a + s.shots, 0).toLocaleString("en")} recorded shots were hit.`;

  root.innerHTML = `<div class="pb">
  <section class="hero player">
    ${menu("Players")}
    <div class="front">${data.newcomer ? newcomer(`This is the page of ${name}. Yours comes to life with your first recorded match.`) : ""}<p class="about" ${data.newcomer ? "hidden" : ""}>${intro}</p><h1>${name.replace(" ", " <br>")}</h1>
      <div class="go">${picker("pb-player", "Another player")}<a class="next" download="PadelBuddy ${name}.pdf" href="data:application/pdf;base64,${data.report}">Download report</a></div></div>
    ${court3d('<div class="half"><canvas></canvas><div class="dots"></div></div>')}
    <div class="bands"></div>
    <div class="view seg" role="group" aria-label="Shots on the court">${[["all", "All shots"], ["winners", "Winners"], ["errors", "Errors"]].map(([k, t], i) => `<button data-heat="${k}" aria-pressed="${!i}">${t}</button>`).join("")}</div>
    <div class="stats"><div class="in">
      <div class="y"><div><b>${o.won_points_pct.toFixed(1)}%</b><span>points won</span></div></div>
      <div><div><b>${o.won_games}</b><span>of ${o.games} matches won</span></div></div>
      ${d.ball_kmh ? `<div><div><b>${d.ball_kmh}</b><span>km/h average ball speed</span></div></div>` : ""}
      ${d.rank ? `<div><div><b>#${d.rank.place}</b><span>of ${d.rank.of} players by points won</span></div></div>` : ""}
      <div><div><b>${Math.round(d.metres_per_minute)}</b><span>metres run per minute of play</span></div></div></div></div>
  </section>

  <section class="shots"><div class="in">
    <h2 data-in>${strong ? `The ${nice(strong)} beats the average.` : "Every shot has room to grow."}${weak ? `<br>The ${nice(weak)} ${worse ? "is the one to work on" : "is next to improve"}.` : ""}</h2>
    <div class="two" data-in><div class="above"><div class="flat"><canvas></canvas><div class="zones"></div></div><p class="cap"></p></div>
      <div><div class="head"><span>Choose a shot to see where it is hit</span><span>Shots that end in an error</span></div>
      ${d.shots.map((s) => `<button class="row" data-shot="${esc(s.shot_type)}" aria-pressed="false"><span><strong>${esc(cap(nice(s.shot_type)))}</strong><small>${s.shots.toLocaleString("en")} shots, ${s.winner_pct}% ${s.shot_type === "serve" ? "aces" : "winners"}</small></span>
        ${s.all_players_error_pct ? `<span class="track"><i style="width:${(s.error_pct / worst) * 100}%"></i><u style="left:${(s.all_players_error_pct / worst) * 100}%"></u></span><em>${s.error_pct.toFixed(1)}%</em>` : `<small class="none">No errors recorded for any player</small>`}</button>`).join("")}
      <p class="cap" style="padding-inline:18px;margin-top:18px">The upright line is the average of all players. A bar that stops before it means fewer errors than the others.</p></div></div>
    ${d.style ? styled(d.style) : ""}
  </div></section>

  <section class="season"><div class="in" data-in><h2>${moved > 1 ? "Already improving, with more points won in the second half of the season." : moved < -1 ? "The first half of the season was the stronger one." : "A steady season."}</h2>
    <div class="${change ? "year" : ""}"><svg role="img" aria-label="Points won, month by month"></svg>
    ${change ? `<div class="why"><div><b>${moved >= 0 ? "+" : "−"}${Math.abs(moved).toFixed(1)}</b><span>points in every hundred, from the first half of the season to the second</span></div>
      <div>${[["Fewer errors", change.better], ["More errors", change.worse]].filter(([, s]) => s).map(([t, s]) => `<p><strong>${t} on the ${esc(nice(s.shot_type))}</strong> from ${s.before.toFixed(1)}% to ${s.after.toFixed(1)}%</p>`).join("")}</div></div>` : ""}</div>
    <h3>Last ${d.last_games.length} matches: ${d.last_games.filter((g) => g.won).length} won, ${d.last_games.filter((g) => !g.won).length} lost</h3>
    <div class="games">${d.last_games.map((g) => `<button class="game ${g.won ? "won" : ""}" data-match="${esc(g.match)}"><span>${g.won ? "Won" : "Lost"}, ${new Date(g.date + "T12:00").toLocaleString("en", { day: "numeric", month: "short" })}</span><b>${esc(g.score)}</b><span>with ${g.partners.map(called).join(" and ")} against ${g.opponents.map(called).join(" and ")}</span></button>`).join("")}</div></div></section>

  <section class="mates"><div class="in" data-in><h2>${best ? "The best partner so far." : "The place of best partner is open."}</h2>
    ${best ? `<div class="big duo">${name}<br><span>+</span> ${called(best.partner)}</div><p class="p">Together they won ${best.won_points_pct.toFixed(1)}% of the points and ${best.won_games} of ${best.games} matches. Partners count from ${d.min_games} matches together.</p>` : `<p class="lead-in">A partner counts from ${d.min_games} matches together.</p>`}
    ${sideBySide([...(best ? [best] : []), ...others.slice(0, 4)], d.together)}</div></section>

  ${data.mine ? `<section class="ask"><svg viewBox="0 0 400 400" aria-hidden="true"><defs><radialGradient id="b" cx=".36" cy=".3" r=".8"><stop offset="0" stop-color="#f2ff9a"/><stop offset=".5" stop-color="#dcff3c"/><stop offset="1" stop-color="#8fb414"/></radialGradient><clipPath id="c"><circle cx="200" cy="200" r="180"/></clipPath></defs><circle cx="200" cy="200" r="180" fill="url(#b)"/><g clip-path="url(#c)" fill="none" stroke="#fff" stroke-width="15"><circle cx="-10" cy="130" r="170"/><circle cx="410" cy="270" r="170"/></g></svg>
    <div class="in"><h2>What should<br>you practise next?</h2><button class="lime" data-page="Coach">Ask the coach</button></div></section>` : ""}${footer()}</div>`;

  const $ = (q) => root.querySelector(q), all = (q) => [...root.querySelectorAll(q)];
  const press = (group, el) => all(group).forEach((b) => b.setAttribute("aria-pressed", b === el));

  // The 3D court. The buttons choose between the heat map of all shots and one dot for each winner or
  // error.
  const fit = turnable($(".hero"));
  heat($(".half canvas"), d.court.all.squares);
  let real = null, open = "all";  // the court of court.js, when it is ready
  const inside = (v, most) => Math.min(most, Math.max(-most, v));
  const onReal = () => {
    real.quiet();
    real.heat(open === "all" ? $(".half canvas") : null);
    real.dots((d.dots[open] || []).map(([x, y]) => [inside(x, 4.8), Math.min(9.8, Math.max(.3, y)), open === "errors" ? "white" : "ball"]));
  };
  const leave = onCourt($(".hero"), { wide: { turn: -24, tilt: 34, away: 37, x: .2, y: -.01 }, phone: { turn: -20, tilt: 48, away: 76, x: 0, y: -.055 } }, (c) => { real = c; onReal(); });
  const paint = (key) => {
    press("[data-heat]", all("[data-heat]").find((b) => b.dataset.heat === key));
    $(".half canvas").style.opacity = key === "all" ? 1 : 0;
    $(".dots").innerHTML = (d.dots[key] || []).map(([x, y]) => `<i style="left:${Math.min(98, Math.max(2, x * 10 + 50))}%;top:${Math.min(98, Math.max(2, y * 10))}%"></i>`).join("");
    if (data.newcomer) {  // the text about the dots takes the place of the notice, which comes back with All shots
      $(".newcomer").hidden = key !== "all";
      $(".about").hidden = key === "all";
    }
    $(".about").textContent = key === "all" ? intro
      : `Each dot is where the player stood to hit one of the ${d.dots[key].length} ${key} of the last ${d.last_games.length} matches. The percentages say how many shots from each area were ${key}, over the season.`;
    open = key;
    if (real) onReal();
    // the share of the balls hit in each third of the court that were a winner or an error
    const part = (zones, i) => zones[i * 3] + zones[i * 3 + 1] + zones[i * 3 + 2];
    $(".bands").innerHTML = key === "all" ? "" : ["At the net", "In between", "At the back"].map((name, i) => {
      const balls = part(d.court.all.zones, i);
      return `<div><b>${balls ? (part(d.court[key].zones, i) / balls * 100).toFixed(1) : "0.0"}%</b><span>${name}</span></div>`;
    }).join("");
  };
  all("[data-heat]").forEach((b) => b.onclick = () => paint(b.dataset.heat));

  // the court from above follows the shot chosen in the list
  const show = (key) => {
    if (!d.court[key]) key = "all";  // a shot with no recorded position
    heat($(".flat canvas"), d.court[key].squares); $(".zones").innerHTML = half(d.court[key].zones);
    const c = d.court[key].zones, total = c.reduce((a, b) => a + b, 0) || 1, back = Math.round((c[6] + c[7] + c[8]) / total * 100), net = Math.round((c[0] + c[1] + c[2]) / total * 100);
    $(".above .cap").innerHTML = `<b>${key === "all" ? "All shots" : esc(cap(nice(key)))}.</b> ${back}% from the back of the court and ${net}% at the net. The net is at the top.`;
    press("[data-shot]", all("[data-shot]").find((b) => b.dataset.shot === key));
  };
  // On a phone the court is above the list, so choosing a shot goes up to it.
  all("[data-shot]").forEach((b) => b.onclick = () => {
    const chosen = b.getAttribute("aria-pressed") === "true" ? "all" : b.dataset.shot;
    show(chosen);
    if (chosen !== "all" && matchMedia("(max-width:1000px)").matches) $(".above").scrollIntoView({ behavior: matchMedia("(prefers-reduced-motion: reduce)").matches ? "auto" : "smooth" });
  });
  show(weak || "all");

  all("[data-match]").forEach((b) => b.onclick = () => on.match(b.dataset.match));
  all("[data-like]").forEach((b) => b.onclick = () => on.player(b.dataset.like));
  $("#pb-player").onclick = () => findPlayer(root, on.player, { players: data.names, chosen: d.name });
  const watch = new ResizeObserver(() => { fit(); season($(".season svg"), d.months); });
  watch.observe($(".pb"));
  return () => { watch.disconnect(); leave(); };
}


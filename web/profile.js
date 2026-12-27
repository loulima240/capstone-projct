// The Profile page: the user's player on a card, and what the app keeps for them.
function render(root, data, on) {
  const m = data.me, s = m && m.stats, played = m ? m.won + m.lost : 0;
  const facts = s ? [[`${s.overall.won_points_pct.toFixed(1)}%`, "points won"], [`${s.overall.won_games}/${s.overall.games}`, "matches won"],
    [Math.round(s.metres_per_minute), "m per rally minute"], [`${Math.round(s.net_pct)}%`, "time at the net"]] : m ? [[m.won, "won"], [m.lost, "lost"]] : [];
  const above = s && s.rank ? [`#${s.rank.place}`, `of ${s.rank.of} by points won`] : m ? ["New", "not enough matches yet"] : ["?", "choose your player"];
  root.innerHTML = `<div class="pb profile">
  <section class="you">${menu("Profile")}<div class="in youin">
    <div><h1>Your padel,<br>on one card</h1><p>Say which player you are. Players, Matches, Coach and Results then open on you.</p>
      <label class="pick inkp"><select id="pb-me" aria-label="Which player are you?"><option value="">${m ? "Nobody" : "Choose your player"}</option>${data.names.map((n) => `<option ${m && n === m.name ? "selected" : ""}>${esc(n)}</option>`).join("")}</select></label></div>
    <div class="holder"><div class="card"><div class="face">
      <svg viewBox="0 0 400 560" aria-hidden="true" fill="none" stroke="#fff" stroke-opacity=".2" stroke-width="3"><path d="M40 -20V580M360 -20V580M40 130H360M200 130V430M40 430H360"/></svg>
      <div class="r"><b>${above[0]}</b><span>${above[1]}</span></div><i class="pball"></i>
      <strong class="${m && m.name.length > 4 ? "long" : ""}">${m ? esc(m.name) : "P"}</strong><em>${s ? `${cap(s.side)} side` : m ? "Results from photos" : ""}</em>
      <dl>${facts.map(([v, t]) => `<div><dt>${v}</dt><dd>${t}</dd></div>`).join("")}</dl></div></div></div></div></section>
  ${m ? `<section class="mine"><button data-page="Coach"><h2>Goals</h2>${m.goals.map((g) => `<p>${esc(g.goal)}</p>`).join("") || "<p>None yet. Ask the coach what to practise.</p>"}<em>Open the coach</em></button>
    <button data-page="Results"><h2>${played ? `${m.won}–${m.lost}` : "Results"}</h2><p>${played ? "won and lost in the results saved from photos" : "Save your first match from a photo."}</p><em>Open your results</em></button>
    ${s ? `<button data-player="${esc(m.name)}"><h2>Shots</h2><p>${s.strong ? `Strongest: ${esc(nice(s.strong))}.` : ""} ${s.weak ? `Next to improve: ${esc(nice(s.weak))}.` : ""}</p><em>Open your page</em></button>` : ""}</section>` : ""}
  ${s ? `<section class="people"><div class="in"><h2>The people you play with most.</h2>
    ${s.partners.map((p) => `<button data-player="${esc(p.partner)}"><strong>${esc(p.partner)}</strong><span>${p.games} ${p.games === 1 ? "match" : "matches"} together, ${p.won_games} won</span><b>${p.won_points_pct.toFixed(1)}%<small> of the points</small></b></button>`).join("")}</div></section>` : ""}</div>`;
  const card = root.querySelector(".card"), holder = root.querySelector(".holder");
  holder.onpointermove = (e) => {
    const r = holder.getBoundingClientRect();
    card.style.transform = `rotateY(${((e.clientX - r.left) / r.width - .5) * 26}deg) rotateX(${(.5 - (e.clientY - r.top) / r.height) * 18}deg)`;
  };
  holder.onpointerleave = () => { card.style.transform = ""; };
  root.querySelector("#pb-me").onchange = (e) => on.act({ me: e.target.value });
  root.querySelectorAll("[data-player]").forEach((b) => b.onclick = () => on.player(b.dataset.player));
}

// The Profile page, with the user's player on a card and what the app saves for them.
function render(root, data, on) {
  const m = data.me, s = m && m.stats, played = m ? m.won + m.lost : 0;
  const facts = s ? [[`${s.overall.won_points_pct.toFixed(1)}%`, "points won"], [`${s.overall.won_games}/${s.overall.games}`, "matches won"],
    [Math.round(s.metres_per_minute), "metres run per minute"], [`${Math.round(s.net_pct)}%`, "time at the net"]] : m ? [[m.won, "won"], [m.lost, "lost"]] : [["–", "points won"], ["–", "matches won"], ["–", "metres run per minute"], ["–", "time at the net"]];
  const above = s && s.rank ? [`#${s.rank.place}`, `of ${s.rank.of} players by points won`] : s ? [`${s.overall.games}/${s.min_games}`, "matches to get your place"] : m ? ["New", "ready to start"] : ["?", "choose your player"];
  root.innerHTML = `<div class="pb profile">
  <section class="you">${menu("Profile")}<div class="in youin">
    <div><h1>Your padel,<br>on one card</h1><p>${!data.account ? "Say which player you are. Players, Matches, Coach and Results then open on you." : s ? "This player is yours, and your account always opens on it. In the Club, only you write in this name." : "Were your matches recorded? Say which player you are, and this card fills with your numbers. You can only choose once."}</p>
      <div class="go">${data.names.length ? picker("pb-me", data.account ? "Find me in the matches" : m ? "Change player" : "Choose your player") : ""}${data.account ? `<button class="next" data-page="Points">Your points: ${Math.max(0, data.points)}</button>` : '<button class="next" data-page="Welcome">Create an account</button>'}</div>
      ${data.account ? `<p class="signed">Signed in as ${esc(data.email)}. ${s ? "" : '<button class="plainb" id="pb-rename" aria-expanded="false" aria-controls="pb-naming">Change my name</button> '}<button class="plainb" id="pb-leave">Sign out</button> ${data.deleting ? "" : '<button class="plainb" id="pb-delete">Delete my account</button>'}</p>
      ${s ? "" : `<form id="pb-naming" hidden><label for="pb-name">Your name</label><div><input id="pb-name" value="${esc(m.name)}" minlength="3" maxlength="40" autocomplete="name" required><button class="dark">Save</button></div><small>Your card, your games, your friends and your points stay with you.</small></form>`}
      ${data.deleting ? `<div class="sure" role="alert"><strong>Delete your account? This cannot be undone.</strong><p>Your email, ${s ? "" : "your goals, "}your card, your games, your messages and your friends in the Club are deleted, with your points, your game plans and your conversations with the coach. Results saved from photos stay: delete them first in Results.</p><button id="pb-really">Yes, delete</button><button id="pb-keep">No, keep it</button></div>` : ""}` : ""}${data.problem ? `<p class="toast" role="alert">${esc(data.problem)}</p>` : ""}</div>
    <div class="holder"><div class="card look-${esc(data.look)}"><div class="face">
      <svg viewBox="0 0 400 560" aria-hidden="true" fill="none" stroke="#fff" stroke-opacity=".2" stroke-width="3"><path d="M40 -20V580M360 -20V580M40 130H360M200 130V430M40 430H360"/></svg>
      <div class="r"><b>${above[0]}</b><span>${above[1]}</span></div><i class="pball"></i>
      <strong class="long">${m ? called(m.name) : "Your name"}</strong><em>${s ? `${cap(s.side)} side` : played ? "Results from photos" : m ? "Ready for the first match" : "Your side of the court"}</em>
      <dl>${facts.map(([v, t]) => `<div><dt>${v}</dt><dd>${t}</dd></div>`).join("")}</dl></div></div></div></div></section>
  ${m ? `<section class="mine" data-in><button data-page="Coach"><h2>Goals</h2>${m.goals.map((g) => `<p>${esc(g.goal)}</p>`).join("") || "<p>Your first goal starts here. Ask the coach what to practise.</p>"}<em>Open the coach</em></button>
    <button data-page="Results"><h2>${played ? `${m.won}–${m.lost}` : "Results"}</h2><p>${played ? "won and lost in the results saved from photos" : "Save your first match from a photo."}</p><em>Open your results</em></button>
    ${s ? `<button data-player="${esc(m.name)}"><h2>Shots</h2><p>${s.strong ? `Strongest: ${esc(nice(s.strong))}.` : ""} ${s.weak ? `Next to improve: ${esc(nice(s.weak))}.` : ""}</p><em>Open your page</em></button>` : `<button data-page="Club"><h2>Club</h2><p>Say when you can play, take a seat in a game and find your four.</p><em>Open the club</em></button>`}</section>` : ""}
  ${s ? `<section class="people"><div class="in" data-in><h2>The people you play with most.</h2>
    ${s.partners.map((p) => `<button data-player="${esc(p.partner)}"><strong>${called(p.partner)}</strong><span>${p.games} ${p.games === 1 ? "match" : "matches"} together, ${p.won_games} won</span><b>${p.won_points_pct.toFixed(1)}%<small> of the points</small></b></button>`).join("")}</div></section>` : ""}${footer()}</div>`;
  const card = root.querySelector(".card"), holder = root.querySelector(".holder");
  holder.onpointermove = (e) => {
    const r = holder.getBoundingClientRect();
    card.style.setProperty("--shine", `${(e.clientX - r.left) / r.width * 100}%`);
    card.style.transform = `rotateY(${((e.clientX - r.left) / r.width - .5) * 26}deg) rotateX(${(.5 - (e.clientY - r.top) / r.height) * 18}deg)`;
  };
  holder.onpointerleave = () => { card.style.transform = ""; };
  root.querySelector("#pb-me")?.addEventListener("click", () => findPlayer(root, (me) => on.act({ me }), { title: "Which player are you?", players: data.names, chosen: m ? m.name : null, more: m && !data.account ? [["", "Nobody"]] : [] }));
  const naming = root.querySelector("#pb-naming"), rename = root.querySelector("#pb-rename");
  if (rename) {
    rename.onclick = () => { naming.hidden = !naming.hidden; rename.setAttribute("aria-expanded", !naming.hidden); if (!naming.hidden) { naming.querySelector("input").select(); naming.scrollIntoView({ block: "nearest" }); } };
    naming.onsubmit = (e) => { e.preventDefault(); on.act({ name: naming.querySelector("input").value }); };
  }
  root.querySelector("#pb-leave")?.addEventListener("click", () => on.act({ leave: true }));
  for (const [id, action] of [["delete", { delete: true }], ["keep", { delete: false }], ["really", { really: true }]]) {
    root.querySelector(`#pb-${id}`)?.addEventListener("click", () => on.act(action));
  }
  root.querySelectorAll("[data-player]").forEach((b) => b.onclick = () => on.player(b.dataset.player));
}

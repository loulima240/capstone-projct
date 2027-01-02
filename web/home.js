// The Home page, in parts. The top needs no data, what there is to do needs an account, and the season
// needs the games.

// The rallies at the top of the page are only to show the game. Each shot is [figure, shot, x, z] in
// metres.
const SHOW = [
  { winner: true, shots: [[0, "serve", 1.6, 7.6], [2, "backhand", -2.6, -8.2], [1, "forehand_volley", -1.8, 2.8], [3, "forehand", 2.8, -8.6], [0, "forehand_lob", 2.4, 8.4], [2, "overhead", -2.2, -4.4], [1, "backhand", -3.4, 8.2], [3, "backhand_volley", 2.2, -2.6], [0, "forehand", 3.2, 8.8], [2, "forehand_lob", -2.8, -7.6], [0, "smash", 1.6, 3.8]] },
  { winner: true, shots: [[3, "serve", 2.4, -7.6], [1, "forehand", -2.8, 8.2], [3, "backhand_volley", 1.8, -2.6], [0, "backhand_lob", 3, 8.6], [2, "backhand", -3, -8.4], [0, "forehand_volley", 2, 2.4], [3, "backhand_lob", 3.2, -8.8], [1, "overhead", -1.4, 4.2], [2, "forehand", -2, -8], [1, "backhand_volley", -2.4, 1.8]] },
];

// The tours are under the top of the page. If the person hides them, this button at the top shows them again.
const toursHidden = () => { try { return !!localStorage.getItem(mine(HIDDEN)); } catch { return false; } };
const showTours = () => `<button class="next" data-show ${toursHidden() ? "" : "hidden"}>Show the tours</button>`;

const topPart = (me, maybe) => me ? `<section class="hero home mine1 ${maybe ? "asking" : ""}">${menu("Home")}
  <div class="front"><h1>Hello,<br>${called(me).split(" ")[0]}</h1>
    ${maybe ? `<p><b>Are you ${called(maybe)}?</b> This player has recorded matches. If it is you, they become yours, and your goals stay with you.</p>
    <div class="go"><button class="lime" data-yes="1">Yes, that is me</button><button class="next" data-yes="">No, I am new here</button></div>`
      : `<div class="go"><button class="next" data-page="About">How PadelBuddy works</button><button class="next" data-page="Points">Your points</button>${showTours()}</div>`}</div>
  ${court3d('</div><div class="ball"><i></i></div><div>')}</section>` : `<section class="hero home">${menu("Home")}
  <div class="front"><h1>See how<br>you play</h1>
    <p>Where you hit the ball, what to work on and who you win with.</p>
    <div class="go"><button class="lime" data-find>${LENS}Find your name</button><button class="next" data-page="Matches">Watch the rallies</button>${showTours()}</div></div>
  ${court3d('</div><div class="ball"><i></i></div><div>')}</section>`;

const toursPart = () => {
  const done = toured().length, all = Object.keys(TOURS).length;
  const title = done === all ? "You know your way around." : done ? `Good start, ${done} of ${all} done.` : "New here? Start with one of these.";
  return `<section class="tours" aria-label="Short tours" ${toursHidden() ? "hidden" : ""}><div class="in">
    <header><h2>${title}</h2><button class="plainb" data-hide>Hide the tours</button></header>
    <div class="fives">${tourList()}</div></div></section>`;
};

const ARROW = '<svg viewBox="0 0 34 34" fill="none" stroke="currentColor" stroke-width="4" aria-hidden="true"><path d="M7 27 26 8M11 7h16v16"/></svg>';

// What there is to do, with the next game, what to practise and the last match. A new player sees the
// first steps.
const when = (date) => new Date(`${date}T12:00`).toLocaleDateString("en-GB", { weekday: "short", day: "numeric", month: "short" }).replace(",", "");
function todayPart({ game, practice, last, results }) {
  const seats = game && (game.seats_left ? `${game.seats_left} ${game.seats_left === 1 ? "seat" : "seats"} left` : "All four are in");
  const { goal, shot } = practice, worse = shot && shot.error_pct > shot.all_players_error_pct;
  const box = (small, title, text, go, to) => `<button ${to}><span>${small}</span><h2>${title}</h2><p>${text}</p><em>${go}</em></button>`;
  return `<section class="todo" aria-label="What there is to do" data-in>
    ${!game ? box("Your next game", "Ready when you are", "Open a game, and the others take the seats.", "Open a game", 'data-page="Club"')
      : box(game.mine ? "Your next game" : "Looking for players", `${when(game.day)}, ${esc(game.time)}`, `${esc(game.place)}. ${seats}.`, game.mine ? "See the game" : "Take a seat", 'data-page="Club"')}
    ${shot ? box("To practise", cap(esc(nice(shot.name))), `${worse ? "" : "Already level with the average or better, and your next one to improve. "}${shot.error_pct.toFixed(1)}% end in an error, and the ${worse ? "next step is the average," : "average is"} ${shot.all_players_error_pct.toFixed(1)}%.${goal ? ` Your goal: ${esc(goal)}` : ""}`, "Ask the coach", 'data-page="Coach"')
      : goal ? box("Your goal", "Keep at it", esc(goal), "Open the coach", 'data-page="Coach"')
      : box("To practise", "Set your first goal", "Tell the coach what you want to do better, and it keeps it for you.", "Open the coach", 'data-page="Coach"')}
    ${last ? box("Your last match", `${last.won ? "Won" : "Lost"} ${last.score.map((s) => `${s[last.team - 1]}-${s[2 - last.team]}`).join(" ")}`, `${when(last.date)}, against ${esc(last.against)}.`, "Watch the rallies", `data-match="${esc(last.id)}"`)
      : box("Your matches", results ? `${results} ${results === 1 ? "result" : "results"} saved` : "Save your first result", results ? "Add the next one from a photo of the score." : "Take a photo of the score sheet. It is read for you.", "Open the results", 'data-page="Results"')}</section>`;
}

// One picture for each page of the site. The heat map and the score are from the newest match.
const pictures = (m) => ({
  Players: `<canvas id="pb-heat"></canvas>`,
  Matches: `<div class="mini">${[0, 1].map((t) => `<div class="team ${m.winner === t + 1 ? "won" : ""}"><b>${m.teams[t].split(" & ").map(esc).join("<br>")}</b>${(m.sets.length ? m.sets : [m.points]).map((s) => `<i class="${s[t] > s[1 - t] ? "high" : ""}">${s[t]}</i>`).join("")}</div>`).join("")}</div>`,
  Coach: `<div class="mini said"><p class="me">What should I practise?</p><p class="wait"><i></i><i></i><i></i></p></div>`,
  Results: `<svg viewBox="0 0 420 270" aria-hidden="true"><g transform="rotate(-5 210 135)"><rect x="70" y="46" width="280" height="260" fill="#fff"/><g font-family="Archivo,sans-serif" font-weight="800" fill="#07142e" font-size="22"><text x="96" y="92">Final</text><text x="324" y="92" text-anchor="end">7-5 6-4</text><text x="96" y="166">Semi-final</text><text x="324" y="166" text-anchor="end">6-3 6-2</text></g><path d="M96 112h120M96 186h90" stroke="#1456c4" stroke-width="8" stroke-linecap="round" opacity=".3"/><path d="M96 134H324M96 208H324" stroke="#07142e" stroke-width="2"/></g></svg>`,
});
const WHAT = [
  ["Players", "Where a player hits each shot, what they do well and what to practise."],
  ["Matches", "The score, what separated the two teams and the match again, point by point."],
  ["Coach", "Ask about a player or a pair, and keep training goals."],
  ["Results", "Turn a photo of a score sheet into saved results."],
];

const seasonPart = (d) => `<section class="lines"><div class="in" data-in><h2>The season on one court.</h2>
    <div class="plan">${[["players", "players"], ["matches", "matches"], ["points", "points played"], ["shots", "shots recorded"]]
      .map(([key, name]) => `<div><b data-count="${d.totals[key]}">${d.totals[key].toLocaleString("en")}</b><span>${name}</span></div>`).join("")}</div></div></section>
  <section class="top"><div class="in" data-in><h2>Who leads the season?</h2>
    <div class="chips" role="group" aria-label="Order by">${d.metrics.map((m, i) => `<button data-metric="${i}" aria-pressed="${!i}">${esc(m.title)}</button>`).join("")}</div>
    <div class="table"></div><p class="note">Players with at least ${d.min_games} matches. Choose one to open their page.</p></div></section>
  <section class="what"><div class="in"><h2>What you can see here.</h2>
    <div class="tiles">${WHAT.map(([page, text]) => `<button class="tile ${page.toLowerCase()}" data-page="${page}" data-in><span class="art">${pictures(d.newest)[page]}</span><strong>${page}${ARROW}</strong><span class="txt">${text}</span></button>`).join("")}</div></div></section>${footer()}`;

// The numbers of the season count up when they are first seen.
function countUp(root) {
  if (calm) return;
  const watch = new IntersectionObserver((seen) => seen.filter((e) => e.isIntersecting).forEach(({ target }) => {
    watch.unobserve(target);
    const end = +target.dataset.count, from = performance.now();
    const step = (now) => { const k = Math.min(1, (now - from) / 1300); target.textContent = Math.round(end * (1 - (1 - k) ** 4)).toLocaleString("en"); if (k < 1) requestAnimationFrame(step); };
    requestAnimationFrame(step);
  }));
  root.querySelectorAll("[data-count]").forEach((b) => watch.observe(b));
}

function render(root, data, on) {
  root.innerHTML = `<div class="pb">${data.part === "top" ? topPart(data.me, data.maybe) + toursPart() : data.part === "today" ? todayPart(data) : seasonPart(data)}</div>`;
  if (data.part === "top") {
    root.querySelectorAll("[data-yes]").forEach((b) => b.onclick = () => on.act({ yes: !!b.dataset.yes }));
    const tours = root.querySelector(".tours"), show = root.querySelector("[data-show]");
    const hide = (hidden) => {
      tours.hidden = hidden;
      if (show) show.hidden = !hidden;
      try { if (hidden) localStorage.setItem(mine(HIDDEN), "yes"); else localStorage.removeItem(mine(HIDDEN)); } catch { /* no storage */ }
    };
    root.querySelector("[data-hide]").onclick = () => { hide(true); show?.focus(); };
    if (show) show.onclick = () => { hide(false); tours.scrollIntoView({ behavior: calm ? "auto" : "smooth", block: "center" }); tours.querySelector("button[data-tour]").focus({ preventScroll: true }); };
    const hero = root.querySelector(".hero"), watch = new ResizeObserver(turnable(hero));
    watch.observe(root);
    const leave = onCourt(hero, { wide: { turn: 34, tilt: 27, away: 36, x: .2, y: .01 }, phone: { turn: 32, tilt: 38, away: 60, x: 0, y: -.15 } }, (c) => c.play(SHOW));
    return () => { watch.disconnect(); leave(); };
  }
  if (data.part === "today") {
    root.querySelectorAll("[data-match]").forEach((b) => b.onclick = () => on.match(b.dataset.match));
    return;
  }
  const chips = [...root.querySelectorAll("[data-metric]")];
  const show = (i) => {
    const m = data.metrics[i];
    chips.forEach((b, j) => b.setAttribute("aria-pressed", i === j));
    root.querySelector(".table").innerHTML = m.rows.map((r, place) => `<button class="lead" data-player="${esc(r.player)}"><i>#${place + 1}</i>
      <b>${called(r.player)}<small>${r.games} matches</small></b><b>${r.value}${m.unit}</b></button>`).join("");
    root.querySelectorAll(".lead").forEach((b, place) => {
      b.onclick = () => on.player(b.dataset.player);
      if (!calm) b.animate([{ opacity: 0, transform: "translateX(-24px)" }, {}], { duration: 420, delay: place * 35, easing: "cubic-bezier(.16,1,.3,1)", fill: "backwards" });
    });
  };
  chips.forEach((b, i) => b.onclick = () => show(i));
  show(0);
  heat(root.querySelector("#pb-heat"), data.newest.squares);
  countUp(root);
}

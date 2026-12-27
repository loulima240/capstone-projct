// The Home page, in two parts: the top needs no data, the season needs the games.

const topPart = () => `<section class="hero home">${menu("Home")}
  <h1 class="name">See how<br>you play</h1>
  <div class="who"><p>Where you hit the ball, what goes wrong and who you win with.</p></div>
  ${court3d('</div><div class="ball"><i></i></div><div>')}</section>`;

const ARROW = '<svg viewBox="0 0 34 34" fill="none" stroke="currentColor" stroke-width="4" aria-hidden="true"><path d="M7 27 26 8M11 7h16v16"/></svg>';
const WHAT = [
  ["Players", "Where a player hits each shot, what they do well and what to practise"],
  ["Matches", "Who won, what separated the two teams and what each player did"],
  ["Coach", "Ask about a player or a pair, and keep training goals"],
  ["Results", "Turn a photo of a score sheet into saved results"],
];

const seasonPart = (d) => `<section class="lines"><div class="in"><h2>The season on one court.</h2>
    <div class="plan">${[["players", "players"], ["matches", "matches"], ["points", "points played"], ["shots", "shots recorded"]]
      .map(([key, name]) => `<div><b>${d.totals[key].toLocaleString("en")}</b><span>${name}</span></div>`).join("")}</div></div></section>
  <section class="top"><div class="in"><h2>Who leads the season?</h2>
    <div class="chips" role="group" aria-label="Order by">${d.metrics.map((m, i) => `<button data-metric="${i}" aria-pressed="${!i}">${esc(m.title)}</button>`).join("")}</div>
    <div class="table"></div><p class="note">Players with at least ${d.min_games} matches. Choose one to open their page.</p></div></section>
  <section class="what"><div class="in"><h2 style="margin-bottom:48px">What you can see here.</h2>
    ${WHAT.map(([page, text]) => `<button data-page="${page}"><strong>${page}</strong><span>${text}</span>${ARROW}</button>`).join("")}</div></section>`;

function render(root, data, on) {
  root.innerHTML = `<div class="pb">${data.part === "top" ? topPart() : seasonPart(data)}</div>`;
  if (data.part === "top") {
    const fit = turnable(root.querySelector(".hero"));
    const watch = new ResizeObserver(fit);
    watch.observe(root);
    return () => watch.disconnect();
  }
  const chips = [...root.querySelectorAll("[data-metric]")];
  const show = (i) => {
    const m = data.metrics[i];
    chips.forEach((b, j) => b.setAttribute("aria-pressed", i === j));
    root.querySelector(".table").innerHTML = m.rows.map((r, place) => `<button class="lead" data-player="${esc(r.player)}"><i>#${place + 1}</i>
      <b>${called(r.player)}<small>${r.games} matches</small></b><b>${r.value}${m.unit}</b></button>`).join("");
    root.querySelectorAll("[data-player]").forEach((b) => b.onclick = () => on.player(b.dataset.player));
  };
  chips.forEach((b, i) => b.onclick = () => show(i));
  show(0);
}

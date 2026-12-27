// The Matches page: draws the dictionary that match_page.py makes for one match, and the list of matches.
const day = (date, year) => new Date(date + "T12:00").toLocaleString("en", { day: "numeric", month: "long", ...(year && { year: "numeric" }) });
const result = (m) => m.sets.length ? m.sets.map((s) => s.join("-")).join(" ") : `${m.points.join("-")} points`;

function render(root, data, on) {
  const m = data.match, name = (team) => esc(m.teams[team]);
  const won = m.winner === 2 ? 1 : 0, lost = 1 - won, tie = !m.winner;  // 0 is team 1
  const sets = m.sets.length ? m.sets : [m.points];
  const total = (what) => [1, 2].map((team) => m.players.filter((p) => p.team === team).reduce((sum, p) => sum + p[what], 0));
  const errors = total("errors"), winners = total("winners"), shots = total("shots"), played = shots[0] + shots[1];
  const say = (n, one, many) => `${Math.abs(n)} ${n < 0 ? "fewer" : "more"} ${Math.abs(n) === 1 ? one : many}`;
  const e = errors[won] - errors[lost], w = winners[won] - winners[lost];
  const parts = [w && `hit ${say(w, "winner", "winners")}`, e && `made ${say(e, "error", "errors")}`].filter(Boolean);
  const title = parts.length ? `${name(won)} ${parts.join(" and ")}.` : "The same errors and the same winners.";
  const here = data.list.findIndex((g) => g.id === m.id), newer = data.list[here - 1], older = data.list[here + 1];

  root.innerHTML = `<div class="pb">
  <section class="hero match">${menu("Matches")}
    ${court3d('<div class="dots"></div>')}
    <div class="board">
      <p>${day(m.date, true)} at ${esc(m.time)}${m.place ? `. ${esc(m.place)}` : ""}${tie ? ". A tie" : ""}</p>
      ${[0, 1].map((t) => `<div class="team ${t === won && !tie ? "won" : ""}"><b>${name(t)}</b>${sets.map((s) => `<i class="${s[t] > s[1 - t] ? "high" : ""}">${s[t]}</i>`).join("")}</div>`).join("")}
      <div class="finds"><label class="pick"><select id="pb-of" aria-label="Matches of"><option value="">All players</option>${data.names.map((n) => `<option ${n === data.of ? "selected" : ""}>${esc(n)}</option>`).join("")}</select></label>
        <button class="next" data-match="${newer ? esc(newer.id) : ""}" ${newer ? "" : "disabled"}>Newer</button><button class="next" data-match="${older ? esc(older.id) : ""}" ${older ? "" : "disabled"}>Older</button></div>
    </div>
    <div class="view seg" role="group" aria-label="Shots on the court">${[["errors", "Errors"], ["winners", "Winners"]].map(([k, t], i) => `<button data-dots="${k}" aria-pressed="${!i}">${t}</button>`).join("")}</div>
    <p class="key"><span><i class="a"></i>${name(0)}, near side</span><span><i class="b"></i>${name(1)}, far side</span></p>
    <div class="stats"><div class="in">
      <div class="y"><div><b>${m.points[0]}–${m.points[1]}</b><span>points</span></div></div>
      ${[[m.minutes, "minutes"], [m.rallies, "rallies"], [played, "shots"]].filter(([n]) => n).map(([n, t]) => `<div><div><b>${n}</b><span>${t}</span></div></div>`).join("")}</div></div>
  </section>

  ${played ? `<section class="apart"><div class="in"><h2>${title}</h2>
    ${!tie && m.points[won] < m.points[lost] ? `<p class="lead-in">They won the match with fewer points, ${m.points[won]} to ${m.points[lost]}. Padel is won by sets.</p>` : ""}
    <div class="chips" role="group" aria-label="Compare">${["errors", "winners", "shots"].map((t, i) => `<button data-compare="${t}" aria-pressed="${!i}">${cap(t)}</button>`).join("")}</div>
    <div class="wings"></div></div></section>` : `<section class="apart"><div class="in"><h2>No shots recorded for this match, so there is only the result.</h2></div></section>`}

  <section class="four">${m.players.map((p) => `<button class="${p.team === 1 ? "one" : "two2"}" data-player="${esc(p.name)}"><strong>${esc(p.name)}</strong>
    <span>${[[p.winners, "winners"], [p.errors, "errors"], [p.shots, "shots"], [(p.metres / 1000).toFixed(1), "km run"]].map(([v, t]) => `<span><b>${v}</b>${t}</span>`).join("")}</span><em>Open the player's page</em></button>`).join("")}</section>

  <section class="more"><div class="in"><h2>${data.of ? `Matches of ${esc(data.of)}.` : "All the matches."}</h2><div class="list"></div><button class="dark">Show more</button></div></section></div>`;

  const $ = (q) => root.querySelector(q), all = (q) => [...root.querySelectorAll(q)];
  const press = (group, el) => all(group).forEach((b) => b.setAttribute("aria-pressed", b === el));
  const fit = turnable($(".hero"), 28, 56);
  const dots = (key) => {
    press("[data-dots]", all("[data-dots]").find((b) => b.dataset.dots === key));
    // each player's position is measured facing the net, so the far team is turned around
    $(".dots").innerHTML = m.dots[key].map(([team, x, y]) => {
      const near = team === 1, px = Math.min(98, Math.max(2, 50 + (near ? x : -x) * 10)), py = Math.min(99, Math.max(1, 50 + (near ? y : -y) * 5));
      return `<i class="${near ? "a" : "b"}" style="left:${px}%;top:${py}%"></i>`;
    }).join("");
  };
  all("[data-dots]").forEach((b) => b.onclick = () => dots(b.dataset.dots));
  dots("errors");

  const wings = (what) => {
    press("[data-compare]", all("[data-compare]").find((b) => b.dataset.compare === what));
    const rows = m.types.map((t) => [t.shot_type, ...t[what]]).filter((r) => r[1] + r[2]).sort((a, b) => b[1] + b[2] - a[1] - a[2]);
    const top = Math.max(1, ...rows.flatMap((r) => r.slice(1)));
    $(".wings").innerHTML = `<div class="wing headw"><b>${name(0)}</b><span></span><b>${name(1)}</b></div>` + rows.map(([t, a, b]) =>
      `<div class="wing"><i><b>${a}</b><u style="width:${a / top * 82}%"></u></i><span>${esc(cap(nice(t)))}</span><i><u style="width:${b / top * 82}%"></u><b>${b}</b></i></div>`).join("");
  };
  all("[data-compare]").forEach((b) => b.onclick = () => wings(b.dataset.compare));
  if (played) wings("errors");

  let shown = 0;
  const more = () => {
    $(".list").insertAdjacentHTML("beforeend", data.list.slice(shown, shown + 10).map((g) => `<button data-match="${esc(g.id)}" ${g.id === m.id ? 'aria-current="true"' : ""}>
      <span>${day(g.date)}</span><strong class="${g.winner === 1 ? "w" : ""}">${esc(g.teams[0])}</strong><em>${result(g)}</em><strong class="${g.winner === 2 ? "w" : ""}">${esc(g.teams[1])}</strong></button>`).join(""));
    shown += 10;
    $(".dark").hidden = shown >= data.list.length;
    all("[data-match]").forEach((b) => b.onclick = () => on.match(b.dataset.match));
  };
  $(".dark").onclick = more;
  more();
  all("[data-player]").forEach((b) => b.onclick = () => on.player(b.dataset.player));
  $("#pb-of").onchange = (ev) => on.only(ev.target.value);
  const watch = new ResizeObserver(fit);
  watch.observe(root);
  return () => watch.disconnect();
}

// The Matches page. It draws the dictionary that match_page.py makes for one match, and the list of
// matches.
const day = (date, year) => new Date(date + "T12:00").toLocaleString("en", { day: "numeric", month: "long", ...(year && { year: "numeric" }) });
const result = (m) => m.sets.length ? m.sets.map((s) => s.join("-")).join(" ") : `${m.points.join("-")} points`;

// The report that the AI writes (match_report.py), or the button to ask for it. Under each finding are the
// numbers it used, which Python took from the match and not from the AI.
const PARTS = { strengths: "What worked", errors: "Where points were lost", practise: "What to practise" };
function matchReport({ writing, text, problem }) {
  const finding = (f) => `<li><p>${esc(f.text)}</p><small>${f.numbers.map(([name, value]) => `<span>${esc(name)} <b>${esc(value)}</b></span>`).join("")}</small></li>`;
  const left = text && (text.removed ? ` ${text.removed} ${text.removed === 1 ? "sentence was" : "sentences were"} left out, because the check found a problem.` : "");
  return `<section class="written"><div class="in"><h2>${text ? "The match in words." : "Want the match in words?"}</h2>
    ${text ? `<div class="parts">${Object.entries(PARTS).filter(([part]) => text[part].length).map(([part, title]) => `<div><h3>${title}</h3><ul>${text[part].map(finding).join("")}</ul></div>`).join("")}</div>
      <p class="note">Written by an AI, which can make mistakes. The app compared every number with the match before showing it.${left}</p>`
    : `<p class="lead-in">An AI writes a short report from the numbers of this match, and the app checks each number before you see it.</p>
      ${problem ? `<p class="lead-in" role="alert"><b>${esc(problem)}</b></p>` : ""}
      ${writing ? '<p class="lead-in" role="status"><b>Writing the report. This takes a few seconds.</b></p>' : '<button class="dark" data-write>Write the report</button>'}`}</div></section>`;
}

function render(root, data, on) {
  fromTop(root, data.match?.id);
  if (!data.match) {
    root.innerHTML = noMatches("Matches", "You are<br>up next", "Your first recorded match opens here, with the result and what made the difference. While you get ready, explore the matches of the other players.",
      `<button class="lime" id="pb-all">See all the matches</button><div class="finds">${picker("pb-of", "Choose a player")}</div>`);
    root.querySelector("#pb-all").onclick = () => on.only("");
    root.querySelector("#pb-of").onclick = () => findPlayer(root, on.only, { title: "Matches of", players: data.names });
    return emptyCourt(root);
  }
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
    <div class="board">${data.newcomer ? newcomer("These are the matches of the other players. Yours join them with your first recorded match.") : ""}
      <p>${day(m.date, true)} at ${esc(m.time)}${m.place ? `. ${esc(m.place)}` : ""}${tie ? ". A tie" : ""}</p>
      ${[0, 1].map((t) => `<div class="team ${t === won && !tie ? "won" : ""}"><b>${m.teams[t].split(" & ").map(esc).join("<br>")}</b>${sets.map((s) => `<i class="${s[t] > s[1 - t] ? "high" : ""}">${s[t]}</i>`).join("")}</div>`).join("")}
      <div class="finds">${picker("pb-of", data.of ? `Matches of ${called(data.of)}` : "All players")}
        <button class="next" data-match="${newer ? esc(newer.id) : ""}" ${newer ? "" : "disabled"}>Newer</button><button class="next" data-match="${older ? esc(older.id) : ""}" ${older ? "" : "disabled"}>Older</button>${picker("pb-which", "Choose a match")}</div>
    </div>
    <div class="view seg" role="group" aria-label="On the court">${[...(m.replay.length ? [["replay", "Rallies"]] : []), ["errors", "Errors"], ["winners", "Winners"]].map(([k, t], i) => `<button data-dots="${k}" aria-pressed="${!i}">${t}</button>`).join("")}</div>
    <div class="told" hidden><p aria-live="polite"></p><button class="next" data-step="-1">Previous</button><button class="next" data-step="1">Next point</button><select class="next" aria-label="Go to another game"></select></div>
    <p class="key" aria-live="polite"></p>
    <div class="stats"><div class="in">
      <div class="y"><div><b>${m.points[0]}–${m.points[1]}</b><span>points</span></div></div>
      ${[[m.minutes, "minutes"], [m.rallies, "rallies"], [played, "shots"]].filter(([n]) => n).map(([n, t]) => `<div><div><b>${n}</b><span>${t}</span></div></div>`).join("")}</div></div>
  </section>

  ${played ? `<section class="apart"><div class="in" data-in><h2>${title}</h2>
    ${!tie && m.points[won] < m.points[lost] ? `<p class="lead-in">They won the match with fewer points, ${m.points[won]} to ${m.points[lost]}. Padel is won by sets.</p>` : ""}
    <div class="chips" role="group" aria-label="Compare">${["errors", "winners", "shots"].map((t, i) => `<button data-compare="${t}" aria-pressed="${!i}">${cap(t)}</button>`).join("")}</div>
    <div class="wings"></div></div></section>` : `<section class="apart"><div class="in"><h2>The result is in. This match was saved without its shots.</h2></div></section>`}
  ${played && data.ai ? matchReport(data.report) : ""}

  <section class="four" data-in>${m.players.map((p) => `<button class="${p.team - 1 === won ? "one" : "two2"}" data-player="${esc(p.name)}"><strong>${called(p.name).replace(" ", "<br>")}</strong>
    <span>${[[p.winners, "winners"], [p.errors, "errors"], [p.shots, "shots"], [(p.metres / 1000).toFixed(1), "km run"]].map(([v, t]) => `<span><b>${v}</b>${t}</span>`).join("")}</span><em>Open the player's page</em></button>`).join("")}</section>

  <section class="more"><div class="in"><h2>${data.of ? `Matches of ${called(data.of)}.` : "All the matches."}</h2><div class="list"></div><button class="dark">Show more</button></div></section>${footer()}</div>`;

  const $ = (q) => root.querySelector(q), all = (q) => [...root.querySelectorAll(q)];
  const press = (group, el) => all(group).forEach((b) => b.setAttribute("aria-pressed", b === el));
  const fit = turnable($(".hero"), 28, 56);
  let real = null, open = "errors";  // the court of court.js, when it is ready
  const mirror = ([team, x, y]) => team === 1 ? [x, y] : [-x, -y];  // the position of each player is measured facing the net
  const inside = (v, most) => Math.min(most, Math.max(-most, v));
  const people4 = m.players.map((p) => p.name);
  // the first point of each game, to go straight to it
  const gameOf = (r) => r.score && `Set ${r.score.set}, games ${r.score.games}`;
  const games = m.replay.flatMap((r, i) => gameOf(r) && (!i || gameOf(r) !== gameOf(m.replay[i - 1])) ? [i] : []);
  const longest = m.replay.reduce((best, r, i) => r.shots.length > m.replay[best].shots.length ? i : best, 0);
  let now = 0;
  const tellRally = (what, i) => {
    const r = m.replay[i], [who, type] = r.shots.at(-1), at = r.score, server = called(people4[r.shots[0][0]]);
    now = i;
    $(".told select").value = games.findLast((g) => g <= i) ?? "";
    $(".told p").innerHTML = `<b>${at ? `Set ${at.set}, games ${at.games}, ${at.points}` : `Point ${r.number}`}</b>${what === "end" ? `${r.winner ? "Winner" : "Error"} by ${called(people4[who])}, ${esc(nice(type))}`
      : `${at ? `${server} serves from the ${at.side}. ` : ""}Point ${r.number} of ${m.rallies || m.replay.length}.`}<small>The ball is drawn between the places where it was hit.</small>`;
  };
  const onReal = () => {
    const replay = open === "replay";
    $(".told").hidden = !replay;
    $(".key").hidden = replay;
    real.dots(replay ? [] : m.dots[open].map(([team, x, y]) => { const [px, pz] = mirror([team, x, y]); return [inside(px, 4.8), inside(pz, 9.8), team - 1 === won ? "ball" : "white"]; }));
    if (!replay) return real.quiet();
    real.play(m.replay.map((r) => ({ ...r, shots: r.shots.map(([who, type, x, y]) => [who, type, ...mirror([who < 2 ? 1 : 2, x, y])]) })), { names: people4.map((p) => people[p] || p), tell: tellRally, yellow: won });
  };
  const dots = (key) => {
    press("[data-dots]", all("[data-dots]").find((b) => b.dataset.dots === key));
    open = key;
    if (real) onReal();
    if (key === "replay") return;
    // the winners are yellow, as in the result at the top
    $(".key").innerHTML = [0, 1].map((t) => { const n = (key === "errors" ? errors : winners)[t]; return `<span><i class="${t === won ? "a" : "b"}"></i><span><b>${n} ${n === 1 ? key.slice(0, -1) : key}</b> by ${name(t)}</span></span>`; }).join("");
    // we turn the far team around
    $(".dots").innerHTML = m.dots[key].map(([team, x, y]) => {
      const near = team === 1, px = Math.min(98, Math.max(2, 50 + (near ? x : -x) * 10)), py = Math.min(99, Math.max(1, 50 + (near ? y : -y) * 5));
      return `<i class="${team - 1 === won ? "a" : "b"}" style="left:${px}%;top:${py}%"></i>`;
    }).join("");
  };
  all("[data-dots]").forEach((b) => b.onclick = () => dots(b.dataset.dots));
  dots("errors");
  // on a phone the court is in the space between the buttons and the words of the point
  const hero = $(".hero").getBoundingClientRect(), space = $(".finds").getBoundingClientRect().bottom - hero.top + 160;
  const leave = onCourt($(".hero"), { wide: { turn: 30, tilt: 33, away: 39, x: .235, y: .0 }, phone: { turn: 24, tilt: 42, away: 88, x: 0, y: space / hero.height - .5 } }, (c) => {
    real = c;
    real.heat(null);
    $("[data-dots=replay]")?.removeAttribute("hidden");
    dots(m.replay.length ? "replay" : "errors");
  });
  if ($("[data-dots=replay]")) $("[data-dots=replay]").hidden = true;  // only the court of court.js can play them
  all("[data-step]").forEach((b) => b.onclick = () => real.step(+b.dataset.step));
  $(".told select").innerHTML = games.map((i) => `<option value="${i}">${gameOf(m.replay[i])}</option>`).join("") + '<option value="longest">The longest rally</option>';
  $(".told select").onchange = (e) => real.step((e.target.value === "longest" ? longest : +e.target.value) - now);

  const wings = (what) => {
    press("[data-compare]", all("[data-compare]").find((b) => b.dataset.compare === what));
    const rows = m.types.map((t) => [t.shot_type, ...t[what]]).filter((r) => r[1] + r[2]).sort((a, b) => b[1] + b[2] - a[1] - a[2]);
    const top = Math.max(1, ...rows.flatMap((r) => r.slice(1)));
    $(".wings").innerHTML = `<div class="wing headw"><b>${name(0)}</b><span></span><b>${name(1)}</b></div>` + rows.map(([t, a, b]) =>
      `<div class="wing"><i><b>${a}</b><u style="width:${a / top * 82}%"></u></i><span>${esc(cap(nice(t)))}${t === "serve" && what === "winners" ? " (aces)" : ""}</span><i><u style="width:${b / top * 82}%"></u><b>${b}</b></i></div>`).join("");
  };
  all("[data-compare]").forEach((b) => b.onclick = () => wings(b.dataset.compare));
  if (played) wings("errors");
  if ($("[data-write]")) $("[data-write]").onclick = (e) => { e.target.disabled = true; on.act({ do: "report" }); };

  let shown = 0;
  const more = () => {
    $(".list").insertAdjacentHTML("beforeend", data.list.slice(shown, shown + 10).map((g) => `<button data-match="${esc(g.id)}" ${g.id === m.id ? 'aria-current="true"' : ""}>
      <span>${day(g.date)}</span><strong class="${g.winner === 1 ? "w" : ""}">${esc(g.teams[0])}</strong><em>${result(g)}</em><strong class="${g.winner === 2 ? "w" : ""}">${esc(g.teams[1])}</strong></button>`).join(""));
    shown += 10;
    $(".more .dark").hidden = shown >= data.list.length;
    all("[data-match]").forEach((b) => b.onclick = () => on.match(b.dataset.match));
  };
  $(".more .dark").onclick = more;
  more();
  all("[data-player]").forEach((b) => b.onclick = () => on.player(b.dataset.player));
  $("#pb-of").onclick = () => findPlayer(root, on.only, { title: "Matches of", players: data.names, chosen: data.of || "", more: [["", "All players"]] });
  $("#pb-which").onclick = () => finder(root, on.match, { title: "Name or month", chosen: m.id, none: "No match with that name or month.", wide: "wide",
    rows: data.list.map((g) => [esc(`${day(g.date, true)}: ${g.teams.join(" against ")}, ${result(g)}`), g.id]) });
  const watch = new ResizeObserver(fit);
  watch.observe(root);
  return () => { watch.disconnect(); leave(); };
}

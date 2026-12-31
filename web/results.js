// The Results page, with a photo, what was read from it, and the results saved so far.

// Returns a file as {name, url}. A big photo is made smaller first, because it is faster and Claude reads
// it just as well. Claude doesn't take every type of photo, so the others (JFIF, BMP, AVIF) become a JPG.
const CLAUDE_READS = /\.(png|jpe?g|webp|gif|pdf)$/i;
async function load(file) {
  const url = await new Promise((done) => { const r = new FileReader(); r.onload = () => done(r.result); r.readAsDataURL(file); });
  const image = await createImageBitmap(file).catch(() => null);  // null if it is not a photo, like a PDF
  const scale = image ? Math.min(1, 2000 / Math.max(image.width, image.height)) : 1;
  if (!image || (scale === 1 && CLAUDE_READS.test(file.name))) return { name: file.name, url };
  const canvas = Object.assign(document.createElement("canvas"), { width: image.width * scale, height: image.height * scale });
  canvas.getContext("2d").drawImage(image, 0, 0, canvas.width, canvas.height);
  return { name: "photo.jpg", url: canvas.toDataURL("image/jpeg", .9) };
}

// The example before there is a photo, with a sheet and what the page saves from it. The names are invented.
const example = (url) => `<figure class="example"><div class="paper"><img src="${esc(url)}" alt="Example: a photo of a club tournament sheet, filled in by hand with the names and the scores"></div>
  <figcaption><span>Example: what you save for Sofia</span>
    <div><b>6-4 3-6 10-7</b><small>Won the semi-final with Pedro</small></div><div><b>7-5 6-4</b><small>Won the final with Pedro</small></div></figcaption></figure>`;
const STEPS = ["<b>Take a photo</b> of the score sheet.", "<b>Check</b> the names and scores the AI read.", "<b>Save it</b> for every player on the sheet."];

const cut = (text) => text.length > 300 ? text.slice(0, 300) + "…" : text;
const yours = (r, data) => r.player === data.owner || data.visit.includes(r.id);  // Python checks this again
const shortDay = (date) => new Date(date + "T12:00").toLocaleString("en", { day: "numeric", month: "short", year: "numeric" });
const field = (id, name, label, value, more = "") => `<label ${more}>${label}<input id="${id}" name="${name}" value="${esc(value || "")}" ${name === "date" ? 'type="date"' : ""}></label>`;

// The tournaments and the leagues. The tables and the draw come ready from events.py.
const KINDS = { tournament: ["Tournaments", "Tournament"], league: ["Leagues", "League"], match: ["Matches", "Normal matches"] };
const CUP = '<svg class="cup" viewBox="0 0 48 48" fill="none" stroke="currentColor" stroke-width="3.4" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M14 6h20v13a10 10 0 0 1-20 0zM14 10H6c0 8 3 12 9 13M34 10h8c0 8-3 12-9 13M24 29v8M15 42h18M19 42c0-3 2-5 5-5s5 2 5 5"/></svg>';
const LADDER = '<svg class="cup" viewBox="0 0 48 48" fill="none" stroke="currentColor" stroke-width="3.4" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M5 42V28h12v14M17 42V10h14v32M31 42V21h12v21M3 42h42"/></svg>';
const many = (n, one, more = one + "s") => `${n} ${n === 1 ? one : more}`;
const plus = (n) => n > 0 ? `+${n}` : String(n).replace("-", "−");
const pair = (names, mine) => names.map((n) => `<span ${mine(n) ? 'class="me1"' : ""}>${esc(n)}</span>`).join("");
const days = (e) => e.from === e.to ? shortDay(e.from) : `${shortDay(e.from)} to ${shortDay(e.to)}`;
const eventName = (e) => esc(e.name || KINDS[e.kind][1]);

// A match as a scoreboard, with the pair that won in bold.
const board = (m, mine, more = "") => `<div class="tally">${m.pairs.map((names, i) => `<div ${m.winner === i ? 'class="w"' : ""}><p>${pair(names, mine)}</p>${m.sets.map((s) => `<b ${s[i] > s[1 - i] ? 'class="up1"' : ""}>${s[i]}</b>`).join("")}${m.winner === i ? '<em class="out1">Won</em>' : ""}</div>`).join("")}${more}</div>`;
const eventCard = (e, me) => `<button class="event" data-open="${e.ids.join()}">${e.kind === "league" ? LADDER : CUP}<small>${days(e)}</small><strong>${eventName(e)}</strong>
  <span>${e.champions ? `Won by ${e.champions.names.map(esc).join(" and ")}` : many(e.players.length, "player")}</span><em>${many(e.matches, "match", "matches")}${me ? ", you played" : ""}</em></button>`;
const standings = (g, mine) => `<div class="wide"><table><thead><tr><th>#</th><th>${g.table[0].names.length > 1 ? "Pair" : "Player"}</th><th><abbr title="Played">P</abbr></th><th><abbr title="Won">W</abbr></th><th><abbr title="Lost">L</abbr></th><th>Sets</th><th>Games</th></tr></thead>
  <tbody>${g.table.map((r, i) => `<tr><td><i>${i + 1}</i></td><th scope="row">${pair(r.names, mine)}</th><td>${r.played}</td><td>${r.won}</td><td>${r.lost}</td><td>${plus(r.sets_won - r.sets_lost)}</td><td>${plus(r.games)}</td></tr>`).join("")}</tbody></table></div>`;

function eventPage(e, mine) {
  const c = e.champions, rounds = e.knockout.columns;
  const named = e.groups.some((g) => g.name);
  return `<button class="plainb" data-open="">All ${KINDS[e.kind][0].toLowerCase()}</button>
  <header class="trophy">${e.kind === "league" ? LADDER : CUP}<div><small>${KINDS[e.kind][1]}, ${days(e)}</small><h2>${eventName(e)}</h2><p>${many(e.players.length, "player")}, ${many(e.matches, "match", "matches")}</p></div>
    ${c ? `<div class="champ"><small>${e.kind === "league" ? "Won the final" : "Champions"}</small><strong>${pair(c.names, mine)}</strong><p><b>${c.won}</b> of ${many(c.played, "saved match", "saved matches")} won</p><p><b>${c.sets_won}-${c.sets_lost}</b> in sets</p></div>` : ""}</header>
  ${e.groups.length ? `<h3>${named ? "Groups" : e.kind === "league" ? "Table" : "Results"}</h3><div class="groups ${e.groups.length > 1 ? "pair2" : ""}">${e.groups.map((g) => `<section>${g.name || named ? `<h4>${g.name ? esc(g.name) : "Other matches"}</h4>` : ""}${standings(g, mine)}
    <details ${named ? "" : "open"}><summary>${many(g.matches.length, "match", "matches")}</summary><div class="tallies">${g.matches.map((m) => board(m, mine, `<small>${[m.round !== g.name && m.round && cap(m.round), shortDay(m.date)].filter(Boolean).map(esc).join(", ")}</small>`)).join("")}</div></details></section>`).join("")}</div>
    <p class="rule">In order of matches won, then sets, then games, from the matches saved here. A super tie-break counts as one game.</p>` : ""}
  ${rounds.length ? `<h3>${rounds.length > 1 ? "Knockout draw" : "Knockout"}</h3><div class="wide" tabindex="0" role="region" aria-label="Knockout draw"><div class="tree ${e.knockout.joined ? "joined" : ""}">${rounds.map((r) => `<section><h4>${r.name}</h4><div class="round">${r.matches.map((m) => `<div class="place ${m ? "" : "empty"}">${m ? board(m, mine) : ""}</div>`).join("")}</div></section>`).join("")}</div></div>` : ""}
  ${e.third.length ? `<h3>Third place</h3><div class="tallies">${e.third.map((m) => board(m, mine)).join("")}</div>` : ""}`;
}

// The matches that were read, together by round, so that a sheet looks like a sheet.
function checkList(p, all4) {
  const rounds = [...new Set(p.matches.map((r) => r.round))];
  return rounds.map((round) => `<h3 class="roundof">${esc(round ? cap(round) : rounds.length > 1 ? "Other matches" : "Matches")}</h3><div class="edit">${p.matches.map((r, i) => r.round !== round ? "" : `<fieldset data-row="${i}"><legend class="out1">Match ${i + 1}</legend>
      <div class="stack2">${field(`pb-w${i}`, "partner", all4 ? "First pair" : "With", r.partner)}${field(`pb-a${i}`, "opponents", all4 ? "Second pair" : "Against", r.opponents)}</div>${field(`pb-s${i}`, "score", all4 ? "Score, first pair first" : "Score, their games first", r.score, 'class="sc"')}
      <output></output><label class="tick"><input type="checkbox" id="pb-t${i}" checked>Save this match</label></fieldset>`).join("")}</div>`).join("");
}

function render(root, data, on) {
  const p = data.photo, good = p && p.kind !== "not results" && p.matches, act = (what, more) => on.act({ do: what, ...more });
  const all4 = data.name === "*", known = [...data.new_players, ...data.players];  // everyone on the photo, or one player
  const e = data.event, tab = e ? e.kind : data.tab, events = data.events.filter((one) => one.kind === tab);
  const printed = new Set(data.saved.map((r) => r.name || r.player));  // the names of the chosen player on the sheets
  const mine = (name) => printed.has(name), played = (one) => data.me && (one.players.includes(data.me) || one.players.includes(fullName(data.me)));
  const wins = data.saved.filter((r) => r.won).length;
  const problems = data.problems.length ? `<ul class="problems" role="alert">${data.problems.map((t) => `<li>${esc(cap(t))}</li>`).join("")}</ul>` : "";
  const picture = !data.file ? "" : data.file.url.startsWith("data:image") ? `<img src="${esc(data.file.url)}" alt="The photo you chose">` : `<div class="pdf">${esc(data.file.name)}</div>`;

  root.innerHTML = `<div class="pb results">
  <section class="drop">${menu("Results")}
    <div class="in dropin"><div><h1>${good ? esc(p.event || "Your results") : p ? "Let's try<br>another photo" : "Save scores<br>from a photo"}</h1>
      ${data.busy ? '<p role="status">Reading the names and the scores. This takes a few seconds.</p>' : good ? `<p>Check what was read before you save. Nothing is saved until you say so.</p><button class="next" data-again>Use another photo</button>`
        : `${p ? "<p>We found no padel results in this one. A photo of a score sheet, a scoreboard or a draw works best.</p>" : `<p>Every match you save makes your history grow.</p><ol class="how">${STEPS.map((t) => `<li><span>${t}</span></li>`).join("")}</ol>`}
      <label class="lime up">Choose a photo or PDF<input id="pb-file" type="file" accept=".png,.jpg,.jpeg,.webp,.gif,.jfif,.bmp,.avif,.pdf"></label>
      <p class="mind">Scoreboards and tournament draws work too, even from matches you did not play in.</p>
      <p class="mind paste">Or copy a photo and paste it here with Ctrl+V.</p>
      <p class="mind">The file is sent to Anthropic, the AI that reads it, and we do not keep it. What you save can be seen by everyone. By choosing a file, you confirm that you may share the names on it. <button class="plainb" data-page="Privacy">Privacy</button> <button class="plainb" data-page="Terms">Terms</button></p>`}
      ${p && p.problems.length ? `<ul class="problems">${p.problems.map((t) => `<li>${esc(cap(t))}</li>`).join("")}</ul>` : ""}
      ${p && p.order ? `<div class="order" role="alert"><b>This file has a text that gives orders to the AI.</b><q>${esc(cut(p.order))}</q>
        Nothing saved was deleted or changed. If you did not know about this text, do not trust the file${good ? ", and check every score before you save" : ""}.</div>` : ""}${good ? "" : problems}</div>
    ${data.cartoon ? outCard(data.cartoon, "out-photo", "That photo is out.", "We found no padel results in it. Show us a score sheet, a scoreboard or a tournament draw.")
      : !data.file ? example(data.example) : `<div class="paper ${data.busy ? "reading" : ""}">${picture}</div>`}</div></section>

  ${good && p.names.length ? `<section class="checkit"><div class="in"><h2>Whose results do you want to save?</h2>
    <div class="chips" role="group" aria-label="Whose results"><button data-name="*" aria-pressed="${all4}">Everyone on it</button>${p.names.map((n) => `<button data-name="${esc(n)}" aria-pressed="${n === data.name}">${esc(n)}</button>`).join("")}</div>
    ${p.matches.length ? `<fieldset class="chips kinds"><legend>What is it?</legend>${Object.entries(KINDS).map(([k, [, one]]) => `<label><input type="radio" name="kind" id="pb-k-${k}" value="${k}" ${k === p.type ? "checked" : ""}><span>${one}</span></label>`).join("")}</fieldset>
    <div class="when">${field("pb-event", "event", "Name of the event or club", p.event)}${field("pb-date", "date", "Date played", p.date)}
      ${all4 ? "" : `<label>Save to<select id="pb-code"><option value="">A new player, by name</option>${options(known, known.find((code) => (people[code] || code) === data.name))}</select></label>
      ${field("pb-new", "new", "The player's name, to find these results next time", data.name, 'class="new"')}`}</div>
    ${checkList(p, all4)}
    ${problems}<button class="dark save"></button>` : ""}</div></section>` : ""}

  <section class="kept"><div class="in">${data.note ? `<p class="done" role="status">${esc(data.note)}</p>` : ""}
    ${!data.saved_names.length ? `<h2>Your history starts here.</h2><p class="lead-in">Choose a photo of a score sheet at the top of the page. Your results appear here after you save them.</p>` : `
    <div class="seg tabs" role="group" aria-label="Saved results">${Object.entries(KINDS).map(([k, [name]]) => `<button data-tab="${k}" aria-pressed="${k === tab}">${name} <small>${k === "match" ? data.matches : data.events.filter((one) => one.kind === k).length}</small></button>`).join("")}</div>
    ${e ? eventPage(e, mine) : tab === "match" ? "" : `<h2>${KINDS[tab][0]}</h2>${events.length ? `<div class="events">${events.map((one) => eventCard(one, played(one))).join("")}</div>` : `<p class="lead-in">Your first ${tab} goes here. Choose a photo of its sheet at the top of the page.</p>`}`}
    ${!e && tab !== "match" ? "" : `<${e ? "h3" : "h2"} class="whose">${data.who ? `${wins} won, ${data.saved.length - wins} lost.` : data.choices.length ? "Whose results?" : "Your next match goes here."}</${e ? "h3" : "h2"}>
    <p class="lead-in">${!data.choices.length ? "Choose a photo of the score at the top of the page." : `These results have the score only, no shot statistics.${data.saved.every((r) => yours(r, data)) ? "" : ` You can correct or delete only what you save in this visit. ${called(data.who)}, signed in, always can.`}`}</p>
    ${data.choices.length ? picker("pb-who", data.who ? called(data.who) : "Choose a player") : ""}`}`}
    ${tab === "match" && !e && !data.who && data.recent.length ? `<h3>The latest matches</h3><div class="tallies">${data.recent.map((m) => board(m, mine, `<small>${shortDay(m.date)}</small>`)).join("")}</div>` : ""}
    <div class="cards">${(e || tab === "match" ? data.saved : []).map((r) => data.editing === r.id ? `<form class="card1 change">${[["score", "Score"], ["partner", "With"], ["opponents", "Against"], ["event", "Event"], ["round", "Round"], ["date", "Date"], ["player", "Saved to"]].map(([k, t]) => field(`pb-e-${k}`, k, t, k === "player" ? people[r[k]] || r[k] : r[k])).join("")}
      <output></output><small>${r.player === data.owner ? "The other players of this match get the correction too." : "The other players you saved this match for get the correction too."}</small>${problems}<button>Save changes</button><button type="button" data-edit="">Cancel</button></form>`
    : `<article class="card1 ${r.won ? "won" : ""}"><span>${r.won ? "Won" : "Lost"}, ${shortDay(r.date)}</span><b>${esc(r.score)}</b>
      <p>${[r.event, r.type !== "match" && r.round && r.round.toLowerCase()].filter(Boolean).map(esc).join(", ")}</p><p>With ${esc(r.partner)} against ${esc(r.opponents)}</p>
      ${data.deleting === r.id ? `<div class="sure"><strong>Delete this result? This cannot be undone.</strong><button data-really="1">Yes, delete</button><button data-really="">No, keep it</button></div>`
        : yours(r, data) ? `<button data-edit="${r.id}">Correct</button><button data-del="${r.id}">Delete</button>` : ""}</article>`).join("")}</div></div></section>${footer()}</div>`;

  const $ = (q) => root.querySelector(q), all = (q) => [...root.querySelectorAll(q)];
  const read = async (file) => { if (file) act("read", { file: await load(file) }); };
  if ($("#pb-file")) $("#pb-file").onchange = (e) => read(e.target.files[0]);
  // A copied photo can be pasted anywhere on the page, but not while the user is writing in a box.
  const paste = (e) => { if ($("#pb-file") && !e.composedPath()[0].matches?.("textarea,input:not([type=file])")) read(e.clipboardData.files[0]); };
  document.addEventListener("paste", paste);
  const stop = () => document.removeEventListener("paste", paste);  // common.js calls it before it draws again
  if ($("[data-again]")) $("[data-again]").onclick = () => act("again");
  all("[data-name]").forEach((b) => b.onclick = () => act("name", { name: b.dataset.name }));
  all("[data-edit]").forEach((b) => b.onclick = () => act("edit", { id: +b.dataset.edit || null }));
  all("[data-del]").forEach((b) => b.onclick = () => act("delete", { id: +b.dataset.del }));
  all("[data-really]").forEach((b) => b.onclick = () => act("answer", { yes: !!b.dataset.really }));
  // After saving, or when a tournament opens, the page goes to it, because it can be far from the button.
  const goThere = (what, more) => { window.pbGo = true; act(what, more); };
  if (window.pbGo && $(".tabs")) ($(".done") || $(".tabs")).scrollIntoView({ block: "start" });
  window.pbGo = false;
  all("[data-tab]").forEach((b) => b.onclick = () => act("tab", { tab: b.dataset.tab }));
  all("[data-open]").forEach((b) => b.onclick = () => goThere("open", { ids: b.dataset.open.split(",").filter(Boolean).map(Number) }));
  if ($("#pb-who")) $("#pb-who").onclick = () => findPlayer(root, (who) => act("who", { who }), { title: "Whose results", players: data.choices, chosen: data.who });

  const verdict = (box, score) => {
    const { problem, won } = judge(score);
    box.querySelector("output").textContent = problem || (all4 && !box.classList.contains("change") ? `${won ? "First" : "Second"} pair won` : won ? "Won" : "Lost");
    box.classList.toggle("bad", !!problem);
    if (all4 && !box.classList.contains("change")) box.dataset.won = problem ? "" : won ? 1 : 2;  // the pair in bold
    return !problem;
  };
  const values = (box) => Object.fromEntries([...box.querySelectorAll("input[name]")].map((i) => [i.name, i.value.trim()]));

  const change = $(".change");
  if (change) {
    const check = () => verdict(change, change.elements.score.value);
    change.oninput = check;
    check();
    change.onsubmit = (e) => { e.preventDefault(); if (check()) act("correct", { fields: values(change) }); };
  }

  if (!$(".save")) return stop;
  // We keep what the user typed when the page is drawn again or another page is open.
  const form = $(".checkit"), inputs = [...form.querySelectorAll("input[id],select[id]")], key = JSON.stringify([p.event, p.matches, data.name]);
  const ticks = (i) => i.type === "checkbox" || i.type === "radio";
  if (window.pbDraft?.key === key) inputs.forEach((i) => { const kept = window.pbDraft[i.id]; if (kept !== undefined) i[ticks(i) ? "checked" : "value"] = kept; });
  let ready = [];
  const check = () => {
    window.pbDraft = { key, ...Object.fromEntries(inputs.map((i) => [i.id, ticks(i) ? i.checked : i.value])) };
    form.classList.toggle("normal", $("[name=kind]:checked").value === "match");  // normal matches have no rounds
    if (!all4) $(".new").hidden = !!$("#pb-code").value;
    ready = all("[data-row]").filter((box) => verdict(box, values(box).score) && box.querySelector("[type=checkbox]").checked)
      .map((box) => ({ round: p.matches[box.dataset.row].round, ...values(box) }));
    $(".save").textContent = ready.length === 1 ? "Save 1 match" : `Save ${ready.length} matches`;
    $(".save").disabled = !ready.length;
  };
  form.oninput = check;
  check();
  $(".save").onclick = () => {
    const sheet = { type: $("[name=kind]:checked").value, event: $("#pb-event").value, date: $("#pb-date").value, rows: ready };
    goThere("save", all4 ? sheet : { ...sheet, player: $("#pb-code").value || $("#pb-new").value, is_new: !$("#pb-code").value });
  };
  return stop;
}

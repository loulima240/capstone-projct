// The Results page, with a photo, what was read from it, and the results saved so far.

// The rules of schemas.py, only to show a problem while the user types. Python checks again before
// saving.
const setWinner = ([a, b]) => {
  const high = Math.max(a, b), low = Math.min(a, b);
  const finished = (high === 6 && high - low >= 2) || (high === 7 && (low === 5 || low === 6)) || (high === 10 && low <= 8) || (high > 10 && high - low === 2);
  return finished ? (a > b ? 1 : 2) : 0;
};
function judge(score) {
  if (!/^\d+-\d+(\s+\d+-\d+)*$/.test(score.trim())) return { problem: "Write the score like 6-4 3-6 10-8" };
  const sets = score.trim().split(/\s+/).map((s) => s.split("-").map(Number)), wrong = sets.findIndex((s) => !setWinner(s));
  if (wrong >= 0) return { problem: `Set ${wrong + 1} (${sets[wrong].join("-")}) is not a finished padel set` };
  if (sets.length < 2 || sets.length > 3) return { problem: "A match has two or three sets" };
  const mine = sets.filter((s) => setWinner(s) === 1).length;
  return Math.max(mine, sets.length - mine) < 2 ? { problem: "Nobody won two sets" } : { won: mine >= 2 };
}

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

function render(root, data, on) {
  const p = data.photo, good = p && p.kind !== "not results" && p.matches, act = (what, more) => on.act({ do: what, ...more });
  const all4 = data.name === "*", known = [...data.new_players, ...data.players];  // everyone on the photo, or one player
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
    ${p.matches.length ? `<div class="when">${field("pb-date", "date", "Date played", p.date)}
      ${all4 ? "" : `<label>Save to<select id="pb-code"><option value="">A new player, by name</option>${options(known, known.find((code) => (people[code] || code) === data.name))}</select></label>
      ${field("pb-new", "new", "The player's name, to find these results next time", data.name, 'class="new"')}`}</div>
    <div class="edit">${p.matches.map((r, i) => `<fieldset data-row="${i}"><legend>${esc(r.round || `Match ${i + 1}`)}</legend>
      ${field(`pb-w${i}`, "partner", all4 ? "First pair" : "With", r.partner)}${field(`pb-a${i}`, "opponents", all4 ? "Second pair" : "Against", r.opponents)}${field(`pb-s${i}`, "score", all4 ? "Score, first pair first" : "Score, their games first", r.score, 'class="sc"')}
      <output></output><label class="tick"><input type="checkbox" id="pb-t${i}" checked>Save this match</label></fieldset>`).join("")}</div>
    ${problems}<button class="dark save"></button>` : ""}</div></section>` : ""}

  <section class="kept"><div class="in">${data.note ? `<p class="done" role="status">${esc(data.note)}</p>` : ""}
    <h2>${!data.saved_names.length ? "Your history starts here." : data.who ? `${wins} won, ${data.saved.length - wins} lost.` : data.me && !data.saved_names.includes(data.me) ? "Your first result goes here." : "Whose results?"}</h2>
    <p class="lead-in">${data.saved_names.length && (data.who || !data.me) ? `These results have the score only, no shot statistics.${data.saved.every((r) => yours(r, data)) ? "" : ` You can correct or delete only what you save in this visit. ${called(data.who)}, signed in, always can.`}` : "Choose a photo of a score sheet at the top of the page. Your results appear here after you save them."}</p>
    ${data.saved_names.length ? picker("pb-who", data.who ? called(data.who) : "Choose a player") : ""}
    <div class="cards">${data.saved.map((r) => data.editing === r.id ? `<form class="card1 change">${[["score", "Score"], ["partner", "With"], ["opponents", "Against"], ["event", "Event"], ["round", "Round"], ["date", "Date"], ["player", "Saved to"]].map(([k, t]) => field(`pb-e-${k}`, k, t, k === "player" ? people[r[k]] || r[k] : r[k])).join("")}
      <output></output><small>${r.player === data.owner ? "The other players of this match get the correction too." : "The other players you saved this match for get the correction too."}</small>${problems}<button>Save changes</button><button type="button" data-edit="">Cancel</button></form>`
    : `<article class="card1 ${r.won ? "won" : ""}"><span>${r.won ? "Won" : "Lost"}, ${shortDay(r.date)}</span><b>${esc(r.score)}</b>
      <p>${[r.event, r.round && r.round.toLowerCase()].filter(Boolean).map(esc).join(", ")}</p><p>With ${esc(r.partner)} against ${esc(r.opponents)}</p>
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
  if ($("#pb-who")) $("#pb-who").onclick = () => findPlayer(root, (who) => act("who", { who }), { title: "Whose results", players: data.saved_names, chosen: data.who });

  const verdict = (box, score) => {
    const { problem, won } = judge(score);
    box.querySelector("output").textContent = problem || (all4 && !box.classList.contains("change") ? `${won ? "First" : "Second"} pair won` : won ? "Won" : "Lost");
    box.classList.toggle("bad", !!problem);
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
  if (window.pbDraft?.key === key) inputs.forEach((i) => { const kept = window.pbDraft[i.id]; if (kept !== undefined) i[i.type === "checkbox" ? "checked" : "value"] = kept; });
  let ready = [];
  const check = () => {
    window.pbDraft = { key, ...Object.fromEntries(inputs.map((i) => [i.id, i.type === "checkbox" ? i.checked : i.value])) };
    if (!all4) $(".new").hidden = !!$("#pb-code").value;
    ready = all("[data-row]").filter((box) => verdict(box, values(box).score) && box.querySelector("[type=checkbox]").checked)
      .map((box) => ({ round: p.matches[box.dataset.row].round, ...values(box) }));
    $(".save").textContent = ready.length === 1 ? "Save 1 match" : `Save ${ready.length} matches`;
    $(".save").disabled = !ready.length;
  };
  form.oninput = check;
  check();
  $(".save").onclick = () => all4 ? act("save", { date: $("#pb-date").value, rows: ready }) : act("save", { player: $("#pb-code").value || $("#pb-new").value, is_new: !$("#pb-code").value, date: $("#pb-date").value, rows: ready });
  return stop;
}

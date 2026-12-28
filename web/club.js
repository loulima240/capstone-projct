// The Club page: the open games as courts with four seats, the player's week, who to play with and the chat.
// Every few seconds it asks Python for news, to bring what the others did.

const WEEK = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"], PARTS = ["morning", "afternoon", "evening"];
const HOURS = { morning: "10:00", afternoon: "16:00", evening: "19:30" };
const MOODS = { friendly: "Friendly", competitive: "Competitive", training: "Training" };
const SIDES = { left: "Left side", right: "Right side", both: "Both sides" };
// where each seat is on a court lying down, in % (each pair faces the net): 0 and 1 against 2 and 3
const SEATS = [["left", 24, 27], ["right", 24, 73], ["left", 76, 73], ["right", 76, 27]];

const fullName = (player) => people[player] || player;
const face = (player) => {
  const words = fullName(player).split(" "), tone = [...fullName(player)].reduce((sum, c) => sum + c.charCodeAt(0), 0) % 4;
  return `<i class="who t${tone}" aria-hidden="true">${esc(words[0][0] + (words.length > 1 ? words.at(-1)[0] : ""))}</i>`;
};
const dayOf = (game) => new Date(`${game.day}T12:00`);
const dayName = (game, today) => game.day === today ? "Today" : dayOf(game).toLocaleDateString("en-GB", { weekday: "short", day: "numeric", month: "short" }).replace(",", "");
const clock = (at) => new Date(at).toLocaleString("en-GB", { weekday: "short", hour: "2-digit", minute: "2-digit" });

const LINES = '<svg viewBox="0 0 1000 500" fill="none" stroke="#fff" stroke-width="5" preserveAspectRatio="none" aria-hidden="true"><path d="M153 0V500M847 0V500M153 250H847"/><path d="M500 -10V510" stroke="#dcff3c" stroke-width="7"/></svg>';
function seat(game, me, i) {
  const [side, x, y] = SEATS[i], player = game?.seats[i], at = `style="left:${x}%;top:${y}%"`;
  if (player) return `<div class="seat" ${at}>${face(player)}<b>${called(player).split(" ")[0]}</b></div>`;
  const inside = me && game?.seats.includes(me.player);
  return `<button class="seat free" ${at} ${game ? `data-seat="${game.id} ${i}"` : "data-open"} ${inside ? "disabled" : ""} aria-label="Take the ${side} seat"><i class="who">+</i><b>${side}</b></button>`;
}
const plan = (game, me) => `<div class="lying">${LINES}${SEATS.map((_, i) => seat(game, me, i)).join("")}</div>`;

function gameCard(game, me, today) {
  const left = game.seats.filter((p) => !p).length, mine = me && game.seats.indexOf(me.player), host = me && game.host === me.player;
  const pairOf = (pair) => [...pair].sort().join(), now = [game.seats.slice(0, 2), game.seats.slice(2)].map(pairOf);
  const even = !game.even ? "" : game.even.every((pair) => now.includes(pairOf(pair))) ? "No other pairs would be more even, by points won this season."
    : `For more even pairs, by points won this season: ${game.even.map((pair) => pair.map((p) => called(p).split(" ")[0]).join(" and ")).join(" against ")}.`;
  return `<article class="match1 ${left ? "" : "full"}"><header><h3>${dayName(game, today)}<br>${esc(game.time)}</h3><p><b>${esc(game.place)}</b>${MOODS[game.mood]}, by ${called(game.host)}</p></header>
    ${plan(game, me)}
    <footer><strong>${left ? `${left} ${left === 1 ? "seat" : "seats"} left` : "Game on"}</strong>
      ${game.note ? `<p>${esc(game.note)}</p>` : ""}${even ? `<p>${even}</p>` : ""}
      <div class="does">${mine >= 0 && me ? `<button class="next" data-room="${game.id}">Open the chat</button>` : ""}
      ${host ? `<button class="plainb" data-cancel="${game.id}">Cancel the game</button>` : mine >= 0 && me ? `<button class="plainb" data-leave="${game.id} ${mine}">Leave</button>` : ""}</div></footer></article>`;
}

const weekGrid = (card, others) => `<div class="week" role="group" aria-label="When you can play"><span></span>${WEEK.map((d) => `<b>${d}</b>`).join("")}
  ${PARTS.map((part) => `<b>${cap(part)}</b>${WEEK.map((d) => {
    const slot = `${d} ${part}`, n = others[slot];
    return `<button data-slot="${slot}" aria-pressed="${card.free.includes(slot)}" aria-label="${slot}, ${n} others free"><i>${n || ""}</i></button>`;
  }).join("")}`).join("")}</div>`;
const chips = (name, choices, chosen) => `<div class="chips" role="group" aria-label="${name}">${Object.entries(choices).map(([key, text]) => `<button type="button" data-${name}="${key}" aria-pressed="${key === chosen}">${text}</button>`).join("")}</div>`;

const mate = (s) => {
  const why = [`Free ${s.shared.slice(0, 3).join(", ")}${s.shared.length > 3 ? ` and ${s.shared.length - 3} more` : ""}`];
  if (s.together) why.push(`${s.together} ${s.together === 1 ? "match" : "matches"} together`);
  if (s.gap !== null && s.gap < 3) why.push("very close level");
  return `<article>${face(s.player)}<div><h3>${called(s.player)}</h3><p>${SIDES[s.side]}, ${MOODS[s.mood].toLowerCase()}${s.level ? `, ${s.level}% of points won` : ""}</p>
    ${s.about ? `<q>${esc(s.about)}</q>` : ""}<p class="whyso">${why.map(esc).join(", ")}.</p></div><button class="lime" data-invite="${esc(s.player)}">Plan a game</button></article>`;
};

// A window over the page with a form in it. `then` receives what was written.
function formWindow(root, title, fields, button, then) {
  const box = Object.assign(document.createElement("dialog"), { className: "finder sheet2" });
  box.innerHTML = `<form method="dialog"><h2>${title}</h2>${fields}<div class="does"><button class="lime">${button}</button><button type="button" class="shut">Close</button></div></form>`;
  root.querySelector(".pb").append(box);
  box.querySelector(".shut").onclick = () => box.close();
  box.querySelector("form").onsubmit = (e) => { e.preventDefault(); const written = Object.fromEntries(new FormData(e.target)); box.close(); then(written); };
  box.onclose = () => box.remove();
  box.showModal();
  return box;
}

const newcomer = (root, on) => formWindow(root, "Welcome to the club", '<label>Your name<input name="name" required minlength="3" maxlength="40" autocomplete="name"></label>',
  "Enter", ({ name }) => on.act({ do: "enter", new: true, name }));

// Opening a game. With `other`, a suggested player: at a time that suits both.
function openForm(root, data, on, me, other) {
  const [name, part] = (other?.shared[0] || "").split(" "), day = new Date(`${data.today}T12:00`);
  if (other) while (WEEK[(day.getDay() + 6) % 7] !== name) day.setDate(day.getDate() + 1);
  const choice = (field, choices, chosen) => `<div class="chips">${Object.entries(choices).map(([key, text]) => `<label><input type="radio" name="${field}" value="${key}" ${key === chosen ? "checked" : ""}><span>${text}</span></label>`).join("")}</div>`;
  formWindow(root, other ? `A game with ${called(other.player)}` : "Open a game", `<div class="pairs"><label>Day<input type="date" name="day" required min="${data.today}" value="${day.toLocaleDateString("en-CA")}"></label>
    <label>Time<input type="time" name="time" required value="${HOURS[part] || "19:30"}"></label></div>
    <label>Where<input name="place" required minlength="2" maxlength="60" autocomplete="off" placeholder="The name of the club"></label>
    <label>Anything else<input name="note" maxlength="140" autocomplete="off" placeholder="Court booked, 90 minutes" value="${other ? esc(`${fullName(other.player)}, are you in?`) : ""}"></label>
    ${choice("mood", MOODS, me.mood)}${choice("seat", { 0: "I play on the left", 1: "I play on the right" }, me.side === "right" ? "1" : "0")}`,
  "Open the game", (written) => on.act({ do: "open", ...written, seat: +written.seat }));
}

// Asks for news while the page is on the screen, but never with a click or a form waiting.
function listen(root, on) {
  const timer = setInterval(() => { if (!document.hidden && !root.querySelector(".going, dialog[open], .sheet:not([hidden])")) on.news(); }, 5000);
  return () => clearInterval(timer);
}

function render(root, data, on) {
  const same = JSON.stringify([data.me, data.games, data.suggestions, data.free, data.messages, data.names, data.problem]);
  const wait = root.querySelector("dialog[open], .sheet:not([hidden])");
  // nothing new, or the user is filling in a form or using the menu: leave the page as it is
  if (root.querySelector(".pb") && (same === root.seen || wait)) {
    root.querySelector(".pb").classList.remove("going", "leaving");
    root.querySelectorAll("[data-in]").forEach((b) => b.removeAttribute("data-in"));  // it came up already
    return listen(root, on);
  }
  const first = !root.seen ? "data-in" : "", me = data.me && { ...data.me, ...root.edits }, today = data.today;
  if (data.me && Object.entries(root.edits || {}).every(([key, value]) => JSON.stringify(value) === JSON.stringify(data.me[key]))) root.edits = null;  // saved
  const typed = root.querySelector("#pb-say"), about = root.querySelector("#pb-about");
  const kept = { say: typed?.value || "", about: about?.value, here: [typed, about].find((e) => e && e.matches(":focus"))?.id };
  root.seen = same;

  const mine = me ? data.games.filter((g) => g.seats.includes(me.player)) : [];
  const next = mine[0] || data.games.find((g) => g.seats.includes(null));

  root.innerHTML = `<div class="pb club">${data.problem ? `<p class="toast" role="alert">${esc(data.problem)}</p>` : ""}
  <section class="you clubtop">${menu("Club")}<div class="in youin"><div><h1>Find<br>your four</h1>
      <p>Open a game, take a seat and sort out the rest in the chat.</p>
      <div class="go"><button class="dark" data-open>Open a game</button>${me ? `<button class="next" data-enter>${called(me.player)}</button>` : `<button class="next" data-enter>Say who you are</button>`}</div></div>
    <div class="nextup">${plan(next, me)}<p>${next ? `<b>${mine[0] ? "Your next game" : "Next with a free seat"}</b>${dayName(next, today)}, ${esc(next.time)}, ${esc(next.place)}` : "<b>No open games yet</b>Take a seat to open the first one."}</p></div></div></section>
  <section class="opens"><div class="in" ${first}><h2>Open games.</h2>
    ${data.games.length ? `<div class="courts">${data.games.map((g) => gameCard(g, me, today)).join("")}</div>` : `<p class="lead-in">Nobody has opened a game. Choose a day and a place, and the others take the seats.</p><button class="dark" data-open>Open the first game</button>`}</div></section>
  <section class="yours"><div class="in" ${first}><div><h2>When can you play?</h2>
      ${me ? `<p class="lead-in">Choose the times that usually suit you. The numbers say how many others are free.</p>${weekGrid(me, data.free)}` : `<p class="lead-in">Say who you are, and choose the times that suit you.</p><button class="lime" data-enter>Say who you are</button>`}</div>
    ${me ? `<div class="card2"><h3>Your side</h3>${chips("side", { left: "Left", right: "Right", both: "Both" }, me.side)}<h3>You want a game that is</h3>${chips("mood", MOODS, me.mood)}
      <h3><label for="pb-about">About you</label></h3><form id="pb-aboutform"><input id="pb-about" maxlength="140" autocomplete="off" placeholder="I play after work, near the river" value="${esc(me.about)}"><button class="next">Save</button></form></div>` : ""}</div></section>
  ${me ? `<section class="mates2"><div class="in" ${first}><h2>Good games for you.</h2>
    ${data.suggestions.length ? `<p class="lead-in">Free when you are. First who plays the other side of the court.</p><div class="mlist">${data.suggestions.map(mate).join("")}</div>`
      : `<p class="lead-in">${me.free.length ? "Nobody else is free at your times yet. Open a game, and they can come to you." : "Choose your times above to see who is free with you."}</p>`}</div></section>` : ""}
  <section class="talks" id="pb-chat"><div class="in"><h2>Club chat.</h2><div class="box"><div class="rooms" role="group" aria-label="Chats"></div>
    <div class="talkbox"><div class="log" aria-live="polite" tabindex="0"></div>
      <form id="pb-sayform"><input id="pb-say" maxlength="400" autocomplete="off" aria-label="Your message"><button class="dark">Send</button></form>
      <small>There are no passwords here: anyone can write under any name. Do not share phone numbers or addresses.</small></div></div></div></section>${footer()}</div>`;

  const all = (q) => [...root.querySelectorAll(q)], q = (s) => root.querySelector(s), say = q("#pb-say");
  const enter = () => findPlayer(root, (name) => name === "+" ? newcomer(root, on) : on.act({ do: "enter", name }),
    { title: "Who are you?", players: data.names, chosen: me?.player, more: [["+", "I am new here"]] });
  const card = (change) => {  // the week and the choices are saved a moment after the last click
    root.edits = { ...root.edits, ...change };
    Object.assign(me, change);
    clearTimeout(root.saving);
    root.saving = setTimeout(() => on.act({ do: "card", side: me.side, mood: me.mood, about: me.about, free: me.free }), 900);
  };
  say.value = kept.say;
  if (me && kept.about !== undefined) q("#pb-about").value = kept.about;
  if (kept.here) q(`#${kept.here}`)?.focus({ preventScroll: true });
  // the chat of one room: 0 is everyone's
  const talk = (room) => {
    root.room = mine.some((g) => g.id === room) ? room : 0;
    const log = q(".talks .log"), said = data.messages.filter((m) => m.room === root.room);
    q(".rooms").innerHTML = [[0, "Everyone", ""], ...mine.map((g) => [g.id, `${dayName(g, today)}, ${g.time}`, g.place])].map(([id, name, place]) =>
      `<button data-room="${id}" aria-pressed="${id === root.room}">${esc(name)}<small>${esc(place)}</small></button>`).join("");
    log.innerHTML = said.map((m, i) => {
      const own = m.player === me?.player, again = i && said[i - 1].player === m.player;
      return `<div class="line ${own ? "own" : ""} ${again ? "again" : ""}">${own ? "" : face(m.player)}<div>${again ? "" : `<small>${own ? "You" : called(m.player)}, ${clock(m.at)}</small>`}<p>${esc(m.text)}</p></div>${own ? `<button class="plainb" data-unsay="${m.id}" aria-label="Delete: ${esc(m.text)}">Delete</button>` : ""}</div>`;
    }).join("") || `<p class="quiet">${root.room ? "Only the players of this game see this chat. Say who brings the balls." : "Nobody has written yet. Say hello."}</p>`;
    say.placeholder = root.room ? "Write to this game" : "Write to everyone";
    log.scrollTop = log.scrollHeight;
    all("[data-unsay]").forEach((b) => b.onclick = () => on.act({ do: "unsay", id: +b.dataset.unsay }));
    all("[data-room]").forEach((b) => b.onclick = () => {
      talk(+b.dataset.room);
      if (!b.closest(".rooms")) q("#pb-chat").scrollIntoView({ behavior: calm ? "auto" : "smooth" });
    });
  };
  talk(root.room || 0);

  all("[data-enter]").forEach((b) => b.onclick = () => enter());
  all("[data-open]").forEach((b) => b.onclick = () => me ? openForm(root, data, on, me) : enter());
  all("[data-invite]").forEach((b) => b.onclick = () => openForm(root, data, on, me, data.suggestions.find((s) => s.player === b.dataset.invite)));
  all("[data-seat]").forEach((b) => b.onclick = () => { const [id, n] = b.dataset.seat.split(" ").map(Number); me ? on.act({ do: "join", id, seat: n }) : enter(); });
  all("[data-leave]").forEach((b) => b.onclick = () => { const [id, n] = b.dataset.leave.split(" ").map(Number); on.act({ do: "leave", id, seat: n }); });
  all("[data-cancel]").forEach((b) => b.onclick = () => { if (b.dataset.sure) on.act({ do: "cancel", id: +b.dataset.cancel }); else { b.dataset.sure = 1; b.textContent = "Cancel it for everyone?"; } });
  all("[data-slot]").forEach((b) => b.onclick = () => {
    const slot = b.dataset.slot, has = me.free.includes(slot);
    b.setAttribute("aria-pressed", !has);
    card({ free: has ? me.free.filter((s) => s !== slot) : [...me.free, slot] });
  });
  for (const name of ["side", "mood"]) all(`.card2 [data-${name}]`).forEach((b) => b.onclick = () => {
    all(`.card2 [data-${name}]`).forEach((o) => o.setAttribute("aria-pressed", o === b));
    card({ [name]: b.dataset[name] });
  });
  if (me) q("#pb-aboutform").onsubmit = (e) => { e.preventDefault(); card({ about: q("#pb-about").value.trim() }); };
  q("#pb-sayform").onsubmit = (e) => {
    e.preventDefault();
    const text = say.value.trim();
    if (!text) return;
    if (!me) return enter();
    say.value = "";
    on.act({ do: "say", room: root.room, text });
  };
  return listen(root, on);
}

// The Club page, with the open games as courts with four seats, the games that ended and wait for a
// result, the player's week, who to play with, the chat and the friends (only with an account). Every few seconds it asks Python for news, to show what
// the others did.

const WEEK = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"], PARTS = ["morning", "afternoon", "evening"];
const HOURS = { morning: "10:00", afternoon: "16:00", evening: "19:30" };
const MOODS = { friendly: "Friendly", competitive: "Competitive", training: "Training" };
const SIDES = { left: "Left side", right: "Right side", both: "Both sides" };

const dayOf = (game) => new Date(`${game.day}T12:00`);
const dayName = (game, today) => game.day === today ? "Today" : dayOf(game).toLocaleDateString("en-GB", { weekday: "short", day: "numeric", month: "short" }).replace(",", "");
const clock = (at) => new Date(at).toLocaleString("en-GB", { weekday: "short", hour: "2-digit", minute: "2-digit" });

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

// A game that ended. Its four players write the result once, and then all of them see it, from their side.
const playedCard = (game, me, today) => `<article class="match1 ${game.score ? "" : "full"}"><header><h3>${dayName(game, today)}<br>${esc(game.time)}</h3><p><b>${esc(game.place)}</b>${MOODS[game.mood]}, by ${called(game.host)}</p></header>
    ${plan(game, me)}
    <footer><strong>${game.score ? esc(game.score) : "What was the score?"}</strong>
      <p>${game.score ? "Your games come first. It is in the history of all four of you." : "Write it once, and it goes to the history of all four of you."}</p>
      <div class="does">${game.score ? '<button class="next" data-page="Results">See it in Results</button>' : `<button class="lime" data-result="${game.id}">Write the result</button>`}</div></footer></article>`;

const weekGrid = (card, others) => `<div class="week" role="group" aria-label="When you can play"><span></span>${WEEK.map((d) => `<b>${d}</b>`).join("")}
  ${PARTS.map((part) => `<b>${cap(part)}</b>${WEEK.map((d) => {
    const slot = `${d} ${part}`, n = others[slot];
    return `<button data-slot="${slot}" aria-pressed="${card.free.includes(slot)}" aria-label="${slot}, ${n} others free"><i>${n || ""}</i></button>`;
  }).join("")}`).join("")}</div>`;
const chips = (name, choices, chosen) => `<div class="chips" role="group" aria-label="${name}">${Object.entries(choices).map(([key, text]) => `<button type="button" data-${name}="${key}" aria-pressed="${key === chosen}">${text}</button>`).join("")}</div>`;

const inWords = (card) => `${SIDES[card.side]}, ${MOODS[card.mood].toLowerCase()} games`;
const SHORT = 4;  // how many suggestions we show next to the week at first, the same as in style.css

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

// Opens a game. `other` is a suggested player, and then we use a time that suits both.
function openForm(root, data, on, me, other) {
  const [name, part] = (other?.shared[0] || "").split(" "), day = new Date(`${data.today}T12:00`);
  if (name) while (WEEK[(day.getDay() + 6) % 7] !== name) day.setDate(day.getDate() + 1);
  const choice = (field, choices, chosen) => `<div class="chips">${Object.entries(choices).map(([key, text]) => `<label><input type="radio" name="${field}" value="${key}" ${key === chosen ? "checked" : ""}><span>${text}</span></label>`).join("")}</div>`;
  formWindow(root, other ? `A game with ${called(other.player)}` : "Open a game", `<div class="pairs"><label>Day<input type="date" name="day" required min="${data.today}" value="${day.toLocaleDateString("en-CA")}"></label>
    <label>Time<input type="time" name="time" required value="${HOURS[part] || "19:30"}"></label></div>
    <label>Where<input name="place" required minlength="2" maxlength="60" autocomplete="off" placeholder="The name of the club"></label>
    <label>Anything else<input name="note" maxlength="140" autocomplete="off" placeholder="Court booked, 90 minutes" value="${other ? esc(`${fullName(other.player)}, are you in?`) : ""}"></label>
    ${choice("mood", MOODS, me.mood)}${choice("seat", { 0: "I play on the left", 1: "I play on the right" }, me.side === "right" ? "1" : "0")}`,
  "Open the game", (written) => on.act({ do: "open", ...written, seat: +written.seat }));
}

// Writes the result of a game that ended. The pairs may have changed on the court, so we ask for the partner.
function resultForm(root, on, me, game) {
  const others = game.seats.filter((p) => p !== me.player), pair = [[0, 1], [2, 3]].find((p) => p.includes(game.seats.indexOf(me.player)));
  const partner = pair.map((i) => game.seats[i]).find((p) => p !== me.player), first = (p) => called(p).split(" ")[0];
  const row = (side, name) => `<b data-pair="${side}"></b>${[1, 2, 3].map((n) => `<input name="${side}${n}" inputmode="numeric" pattern="[0-9]*" maxlength="2" autocomplete="off" aria-label="Set ${n}, ${name}" ${n < 3 ? "required" : ""}>`).join("")}`;
  const box = formWindow(root, "How did it go?", `<p class="lead-in">${esc(game.place)}, ${dayName(game)}, ${esc(game.time)}. You played with:</p>
    <div class="chips" role="group" aria-label="You played with">${others.map((p) => `<label><input type="radio" name="partner" value="${esc(p)}" ${p === partner ? "checked" : ""}><span>${called(p)}</span></label>`).join("")}</div>
    <div class="score"><i></i><i>Set 1</i><i>Set 2</i><i>Set 3</i>${row("a", "your games")}${row("b", "their games")}</div>
    <p class="wrong" role="alert"></p><p class="small">Leave set 3 empty if you did not play it. Everyone who opens the site can see saved results.</p>`, "Save for all four", () => {});
  const form = box.querySelector("form"), written = () => Object.fromEntries(new FormData(form));
  const pairs = () => {
    const chosen = written().partner;
    box.querySelector("[data-pair=a]").innerHTML = `You and ${first(chosen)}`;
    box.querySelector("[data-pair=b]").innerHTML = others.filter((p) => p !== chosen).map(first).join(" and ");
  };
  pairs();
  form.onchange = pairs;
  form.onsubmit = (e) => {  // the window stays open while the score is not right
    e.preventDefault();
    const w = written(), score = [1, 2, 3].filter((n) => w[`a${n}`] || w[`b${n}`]).map((n) => `${w[`a${n}`]}-${w[`b${n}`]}`).join(" ");
    const { problem } = judge(score);
    box.querySelector(".wrong").textContent = problem ? `${problem}.` : "";
    if (problem) return;
    box.close();
    on.act({ do: "result", id: game.id, partner: w.partner, score });
  };
}

// ---------------------------------------------------------------- friends

const ONWARDS = '<svg viewBox="0 0 20 20" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M4 10h12m-5-5 5 5-5 5"/></svg>';
function smallWindow(root, className, html) {
  const box = Object.assign(document.createElement("dialog"), { className, innerHTML: html });
  root.querySelector(".pb").append(box);
  box.onclick = (e) => { if (e.target === box) box.close(); };
  box.querySelectorAll(".shut, .cross").forEach((b) => b.onclick = () => box.close());
  box.onclose = () => box.remove();
  box.showModal();
  return box;
}

function inviteWindow(root, data) {
  const link = `${location.origin}/friend?code=${data.link}`, words = "Come and play padel with me! Join me on PadelBuddy:";
  const box = smallWindow(root, "finder invite", `<div class="two3"><div><h2>Invite a friend</h2>
    <p class="lead-in">Send your link to the people you play with. When they open it and join, you are friends here too.</p>
    <div class="copy"><input id="pb-link" readonly aria-label="Your link" value="${esc(link)}"><button class="lime">Copy</button></div>
    <div class="does"><a class="next" href="https://wa.me/?text=${encodeURIComponent(`${words} ${link}`)}" target="_blank" rel="noopener">Send by WhatsApp</a><button class="shut">Close</button></div>
    <small>Friends see when the other is online. The link works for a week, for anyone who has it, and you can remove a friend at any time.</small></div>
    <div><p class="sentby">What your friend gets</p><div class="sent">${words}<b>${esc(link)}</b></div></div></div>`);
  box.querySelector(".lime").onclick = async (e) => {
    const button = e.target;
    box.querySelector("#pb-link").select();
    try { await navigator.clipboard.writeText(link); button.textContent = "Copied"; } catch { button.textContent = "Press Ctrl+C"; }  // the link is selected
  };
}

function friendWindow(root, data, on, friend) {
  const box = smallWindow(root, "friend", `<button class="cross" aria-label="Close">${CROSS}</button>
    <header class="${friend.online ? "on" : ""}"><div class="at">${face(friend.player)}<u></u></div><div><h2>${called(friend.player)}</h2><p>${friend.online ? "Online now" : "Not online"}</p></div></header>
    <p class="info">${SIDES[friend.side]}, ${MOODS[friend.mood].toLowerCase()} games.${friend.shared.length ? ` You are both free ${friend.shared.slice(0, 3).join(", ")}.` : ""}</p>
    <div class="does"><button class="dark">Plan a game</button><button class="plainb">Remove friend</button></div>`);
  box.querySelector(".dark").onclick = () => { box.close(); openForm(root, data, on, data.me, friend); };
  box.querySelector(".plainb").onclick = (e) => {
    if (e.target.dataset.sure) { box.close(); on.act({ do: "unfriend", player: friend.player }); }
    else { e.target.dataset.sure = 1; e.target.textContent = `Remove ${fullName(friend.player).split(" ")[0]}?`; }
  };
}

// The bar at the side, or a row at the top on a phone. We draw it separately from the page, because who
// is online changes often and the rest of the page can stay the same.
function friendsBar(root, data, on) {
  const page = root.querySelector(".pb"), now = JSON.stringify([data.friends, data.link]);
  if (!data.me || (page.querySelector(".pals") && root.pals === now)) return;
  const before = page.querySelector(".pals"), [x, y] = [before?.scrollLeft || 0, before?.scrollTop || 0];
  const here = before?.contains(root.getRootNode().activeElement) && root.getRootNode().activeElement.dataset.pal;
  before?.remove();
  page.querySelector(".unfold")?.remove();
  root.pals = now;
  const online = data.friends.filter((f) => f.online).length, codes = data.friends.map((f) => f.player);
  const joined = root.friends ? codes.filter((code) => !root.friends.includes(code)) : [];  // since the last time
  root.friends = codes;
  page.classList.add("with");
  const main = root.getRootNode().host?.closest('[data-testid="stMain"]');  // the bar leaves room for what scrolls the page
  page.style.setProperty("--roll", `${main ? main.offsetWidth - main.clientWidth : 0}px`);
  page.classList.toggle("thin", !!root.thin);
  page.querySelector(".bar").insertAdjacentHTML("afterend", `<aside class="pals" aria-label="Your friends"><button class="fold" aria-label="Hide your friends">${ONWARDS}</button>
    <button class="pal add" data-add aria-label="Invite a friend" title="Invite a friend"><i class="who">+</i><span>Invite</span></button>
    ${data.friends.map((f) => `<button class="pal ${f.online ? "on" : ""} ${joined.includes(f.player) ? "new" : ""}" data-pal="${esc(f.player)}" title="${called(f.player)}" aria-label="${called(f.player)}, ${f.online ? "online" : "not online"}">${face(f.player)}<u></u><span>${called(f.player).split(" ")[0]}</span></button>`).join("")}</aside>
    <button class="unfold">${online ? `<i></i>${online} online` : "Friends"}</button>`);
  const bar = page.querySelector(".pals"), fold = (thin) => { root.thin = thin; page.classList.toggle("thin", thin); page.querySelector(thin ? ".unfold" : ".fold").focus(); };
  bar.scrollTo(x, y);
  page.querySelector(".fold").onclick = () => fold(true);
  page.querySelector(".unfold").onclick = () => fold(false);
  page.querySelectorAll("[data-add]").forEach((b) => b.onclick = () => inviteWindow(root, data));
  bar.querySelectorAll("[data-pal]").forEach((b) => {
    b.onclick = () => friendWindow(root, data, on, data.friends.find((f) => f.player === b.dataset.pal));
    if (b.dataset.pal === here) b.focus();
  });
  if (joined.length) {
    const note = Object.assign(document.createElement("p"), { className: "toast good", textContent: `You and ${joined.map(fullName).join(" and ")} are friends now.` });
    note.setAttribute("role", "status");
    page.append(note);
    setTimeout(() => note.remove(), 6000);
  }
}

// Asks for news while the page is on the screen, but not if a click or a form is waiting.
function listen(root, on) {
  const timer = setInterval(() => { if (!document.hidden && !root.querySelector(".going, dialog[open], .sheet:not([hidden]), .sub:not([hidden])")) on.news(); }, 5000);
  return () => clearInterval(timer);
}

function render(root, data, on) {
  const same = JSON.stringify([data.me, data.games, data.played, data.suggestions, data.free, data.messages, data.problem, !data.friends.length]);
  const wait = root.querySelector("dialog[open], .sheet:not([hidden]), .sub:not([hidden])");
  // If there is nothing new, or the user is filling in a form or using the menu, we leave the page as it
  // is.
  if (root.querySelector(".pb") && (same === root.seen || wait)) {
    root.querySelector(".pb").classList.remove("going", "leaving");
    root.querySelector(".mates2")?.classList.remove("looking");
    root.querySelectorAll("[data-in]").forEach((b) => b.removeAttribute("data-in"));  // already animated
    if (!wait) friendsBar(root, data, on);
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
      <div class="go"><button class="dark" data-open>Open a game</button>${me ? `<button class="next" data-page="Profile">${called(me.player)}</button>` : `<button class="next" data-enter>Join the club</button>`}</div></div>
    <div class="nextup">${plan(next, me)}<p>${next ? `<b>${mine[0] ? "Your next game" : "Next with a free seat"}</b>${dayName(next, today)}, ${esc(next.time)}, ${esc(next.place)}` : "<b>No open games yet</b>Take a seat to open the first one."}</p></div></div></section>
  ${data.played.length ? `<section class="opens ended"><div class="in" ${first}><h2>How did it go?</h2><div class="courts">${data.played.map((g) => playedCard(g, me, today)).join("")}</div></div></section>` : ""}
  ${me && !data.friends.length ? `<section class="ask bringin"><div class="in"><h2>Bring the people you play with.</h2><p class="lead-in">Send them a link. When they join, you see who is online and plan the next game together.</p><button class="lime" data-add>Invite a friend</button></div></section>` : ""}
  <section class="opens"><div class="in" ${first}><h2>Open games.</h2>
    ${data.games.length ? `<div class="courts">${data.games.map((g) => gameCard(g, me, today)).join("")}</div>` : `<p class="lead-in">Nobody has opened a game. Choose a day and a place, and the others take the seats.</p><button class="dark" data-open>Open the first game</button>`}</div></section>
  <section class="yours"><div class="in" ${first}><div><h2>When do you usually play?</h2>
      ${me ? `<p class="lead-in">Choose the times that usually suit you. The numbers say how many others are free.</p>${weekGrid(me, data.free)}` : `<p class="lead-in">With an account, you choose the times that suit you and see who else is free.</p><button class="lime" data-enter>Create your account</button>`}</div>
    ${me ? `<div class="mates2" aria-live="polite"><h2>Players free when you are.</h2>
      ${data.suggestions.length ? `<p class="lead-in">These players share your times. First who plays the other side of the court.</p><div class="mlist ${root.everyone ? "" : "short"}">${data.suggestions.map(mate).join("")}</div>
        ${data.suggestions.length > SHORT ? `<button class="plainb" data-everyone>${root.everyone ? "Show fewer" : `Show all ${data.suggestions.length}`}</button>` : ""}`
        : `<p class="lead-in">${me.free.length ? "Nobody else is free at your times yet. Open a game, and they can come to you." : "Choose your times to see who is free with you."}</p>`}</div>
    <details class="card2" ${root.tuning ? "open" : ""}><summary><b>About you</b><span>${inWords(me)}</span></summary>
      <h3>Your side</h3>${chips("side", { left: "Left", right: "Right", both: "Both" }, me.side)}<h3>You want a game that is</h3>${chips("mood", MOODS, me.mood)}
      <h3><label for="pb-about">What the others should know</label></h3><form id="pb-aboutform"><input id="pb-about" maxlength="140" autocomplete="off" placeholder="I play after work, near the river" value="${esc(me.about)}"><button class="next">Save</button></form></details>` : ""}</div></section>
  <section class="talks" id="pb-chat"><div class="in"><h2>Club chat.</h2><div class="box"><div class="rooms" role="group" aria-label="Chats"></div>
    <div class="talkbox"><div class="log" aria-live="polite" tabindex="0"></div>
      <form id="pb-sayform"><input id="pb-say" maxlength="400" autocomplete="off" aria-label="Your message"><button class="dark">Send</button></form>
      <small>${me ? "" : "You need an account to write. "}Everyone can read the club chat: do not share phone numbers or addresses.</small></div></div></div></section>${footer()}</div>`;

  const all = (q) => [...root.querySelectorAll(q)], q = (s) => root.querySelector(s), say = q("#pb-say");
  const enter = () => on.page("Welcome");  // people need an account to write here
  const card = (change) => {  // we save the week and the choices a moment after the last click
    q(".mates2").classList.add("looking");  // paler until the new suggestions arrive
    root.edits = { ...root.edits, ...change };
    Object.assign(me, change);
    clearTimeout(root.saving);
    root.saving = setTimeout(() => on.act({ do: "card", side: me.side, mood: me.mood, about: me.about, free: me.free }), 900);
  };
  say.value = kept.say;
  if (me && kept.about !== undefined) q("#pb-about").value = kept.about;
  if (kept.here) q(`#${kept.here}`)?.focus({ preventScroll: true });
  // the chat of one room, where 0 is the one for everyone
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
  friendsBar(root, data, on);

  all("[data-enter]").forEach((b) => b.onclick = () => enter());
  all("[data-open]").forEach((b) => b.onclick = () => me ? openForm(root, data, on, me) : enter());
  all("[data-invite]").forEach((b) => b.onclick = () => openForm(root, data, on, me, data.suggestions.find((s) => s.player === b.dataset.invite)));
  all("[data-seat]").forEach((b) => b.onclick = () => { const [id, n] = b.dataset.seat.split(" ").map(Number); me ? on.act({ do: "join", id, seat: n }) : enter(); });
  all("[data-result]").forEach((b) => b.onclick = () => resultForm(root, on, me, data.played.find((g) => g.id === +b.dataset.result)));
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
    q(".card2 summary span").textContent = inWords(me);
  });
  if (me) q(".card2").ontoggle = (e) => { root.tuning = e.target.open; };
  all("[data-everyone]").forEach((b) => b.onclick = () => {
    root.everyone = !root.everyone;
    q(".mlist").classList.toggle("short", !root.everyone);
    b.textContent = root.everyone ? "Show fewer" : `Show all ${data.suggestions.length}`;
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

// What all our pages share. Streamlit calls the function at the end of this file, and that function calls
// render(), which is in the file of each page, with the data from Python and what to do when the user
// chooses something.

const esc = (t) => String(t).replace(/[&<>"']/g, (c) => `&#${c.charCodeAt(0)};`);
let people = {};  // code -> name, from names.py
let signedIn = false;  // whether the visitor has an account open
let tourPoints = null;  // what a tour gives, or null for a visitor without an account
let who = null, toursDone = [];  // a code for the account, and the tours it saw to the end. help.js uses both
const called = (player) => esc(people[player] || player);  // a new player is saved by name, not by code
// The options of a list of players, from A to Z. It shows the names and returns the codes.
const options = (players, chosen) => players.map((p) => [called(p), p]).sort((a, b) => a[0].localeCompare(b[0]))
  .map(([name, p]) => `<option value="${esc(p)}" ${p === chosen ? "selected" : ""}>${name}</option>`).join("");
const nice = (t) => t.replaceAll("_", " ");
const cap = (t) => t[0].toUpperCase() + t.slice(1);
const month = (m) => new Date(m + "-15").toLocaleString("en", { month: "short" });
const PAGES = ["Home", "Players", "Matches", "Club", "Coach", "Results", "Profile"];
// At the top, these pages are behind a button with the name of the group, each with a few words about it.
const GROUPS = {
  Stats: { Players: "How each player plays", Matches: "Every match, shot by shot" },
  Play: { Club: "Find a game and a partner", Results: "Save the score from a photo" },
};
const ALL = [...PAGES, "Points", "About", "Privacy", "Terms"];  // the last four don't fit at the top, so they are in the phone menu and at the end

// A player as a circle with their initials, and a court on its side to put players on.
const fullName = (player) => people[player] || player;
const face = (player) => {
  const words = fullName(player).split(" "), tone = [...fullName(player)].reduce((sum, c) => sum + c.charCodeAt(0), 0) % 4;
  return `<i class="who t${tone}" aria-hidden="true">${esc(words[0][0] + (words.length > 1 ? words.at(-1)[0] : ""))}</i>`;
};
const LINES = '<svg viewBox="0 0 1000 500" fill="none" stroke="#fff" stroke-width="5" preserveAspectRatio="none" aria-hidden="true"><path d="M153 0V500M847 0V500M153 250H847"/><path d="M500 -10V510" stroke="#dcff3c" stroke-width="7"/></svg>';
// Where each seat is on that court, in %. Each pair faces the net, and seats 0 and 1 play against 2 and
// 3.
const SEATS = [["left", 24, 27], ["right", 24, 73], ["left", 76, 73], ["right", 76, 27]];

const LENS = '<svg viewBox="0 0 20 20" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round" aria-hidden="true"><circle cx="8.5" cy="8.5" r="6"/><path d="m13 13 5 5"/></svg>';
const links = (here, pages = PAGES) => pages.map((p) => `<button data-page="${p}" ${p === here ? 'aria-current="page"' : ""}>${p}</button>`).join("");
const PERSON = '<svg viewBox="0 0 20 20" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" aria-hidden="true"><circle cx="10" cy="6.5" r="3.7"/><path d="M3 17.5c.8-3.4 3.5-5 7-5s6.2 1.6 7 5"/></svg>';
const group = (name, here) => `<div class="group"><button data-group aria-expanded="false" ${here in GROUPS[name] ? 'class="within"' : ""}>${name}</button>
  <div class="sub" hidden>${Object.entries(GROUPS[name]).map(([p, about]) => `<button data-page="${p}" ${p === here ? 'aria-current="page"' : ""}>${p}<small>${about}</small></button>`).join("")}</div></div>`;
const report = '<button data-report>Report a problem</button>';  // opens the window of feedback.js

// The menu stays at the top while the page scrolls. It has Home, the two groups, Coach and the profile. On a phone the pages are behind the Menu button.
const menu = (here) => `<header class="bar"><button class="logo" data-page="Home"><i></i>PadelBuddy</button>
  <nav>${links(here, ["Home"])}${group("Stats", here)}${group("Play", here)}${links(here, ["Coach"])}</nav><button class="search" data-find aria-label="Find a player">${LENS}<span>Find a player</span></button>
  ${signedIn || here === "Welcome" || here === "Friend" ? "" : '<button class="lime join" data-page="Welcome">Join</button>'}
  <button class="myself" data-page="Profile" aria-label="Profile" title="Profile" ${here === "Profile" ? 'aria-current="page"' : ""}>${PERSON}</button>
  <button class="burger" aria-expanded="false">Menu</button>${helpButton(here)}<div class="sheet" hidden><nav>${links(here, ALL)}${report}</nav></div></header>`;

const footer = () => `<footer class="foot"><div class="in"><div class="logo"><i></i>PadelBuddy</div>
  <nav>${links("", ALL)}${report}</nav><p>A Data Science capstone project at NOVA IMS.</p></div></footer>`;

// A list of players to search by name. `more` adds choices that are not players, as [code, text].
function findPlayer(root, then, { title = "Find a player", players = Object.keys(people), chosen, more = [] } = {}) {
  const rows = [...more.map(([code, text]) => [esc(text), code]), ...players.map((p) => [called(p), p]).sort((a, b) => a[0].localeCompare(b[0]))];
  finder(root, then, { title, rows, chosen, none: "No player with that name." });
}
// The list with a search, where each row is [text, code].
function finder(root, then, { title, rows, chosen, none, wide = "" }) {
  const box = document.createElement("dialog");
  const plain = (t) => t.normalize("NFD").replace(/[\u0300-\u036f]/g, "").toLowerCase();  // ines finds Inês
  box.className = "finder";
  box.innerHTML = `<form method="dialog"><label>${LENS}<input id="pb-find" type="search" autocomplete="off" placeholder="${esc(title)}" aria-label="${esc(title)}"></label><button type="button" class="shut">Close</button></form><div class="found ${wide}"></div>`;
  root.querySelector(".pb").append(box);
  const input = box.querySelector("input"), found = box.querySelector(".found"), choose = (code) => { box.close(); if (code !== chosen) then(code); };  // the page would not be drawn again for what is already open
  const list = () => {
    const words = plain(input.value).split(/\s+/).filter(Boolean);
    const good = rows.filter(([name]) => words.every((w) => plain(name).split(" ").some((part) => part.startsWith(w))));
    found.innerHTML = good.map(([name, code]) => `<button value="${esc(code)}" ${code === chosen ? 'aria-current="true"' : ""}>${name}</button>`).join("") || `<p>${none}</p>`;
    found.querySelectorAll("button").forEach((b) => b.onclick = () => choose(b.value));
    return good;
  };
  input.oninput = list;
  box.querySelector("form").onsubmit = (e) => { e.preventDefault(); const good = list(); if (input.value.trim() && good.length) choose(good[0][1]); };
  box.querySelector(".shut").onclick = () => box.close();
  box.onclick = (e) => { if (e.target === box) box.close(); };
  box.onclose = () => box.remove();
  list();
  box.showModal();
}
// For someone without recorded matches, says whose numbers these are and what to do next.
const newcomer = (text) => `<p class="newcomer">${text} <button class="plainb" data-page="Profile">Find me in the matches</button> <button class="plainb" data-page="Club">Find a game</button></p>`;
// The whole page for them, before they choose another player to see. `choose` is the HTML of the buttons.
const noMatches = (here, title, text, choose) => `<div class="pb"><section class="hero soon">${menu(here)}
  <div class="front"><h1>${title}</h1><p>${text}</p><div class="go">${choose}</div>
    <p class="newcomer">Already played? <button class="plainb" data-page="Profile">Find me in the matches</button> <button class="plainb" data-page="Club">Find a game</button></p></div>
  ${court3d()}</section>${footer()}</div>`;
const emptyCourt = (root) => {
  const hero = root.querySelector(".hero"), watch = new ResizeObserver(turnable(hero));
  watch.observe(root);
  const leave = onCourt(hero, { wide: { turn: -24, tilt: 34, away: 37, x: .2, y: -.01 }, phone: { turn: -20, tilt: 44, away: 72, x: 0, y: -.2 } }, (c) => { c.quiet(); c.heat(null); });
  return () => { watch.disconnect(); leave(); };
};
const picker = (id, text) => `<button class="pick" id="${id}">${text}</button>`;

// Another player or another match opens at the top of the page, so that its name is the first thing seen.
function fromTop(root, shown) {
  if (root.shown !== shown) root.getRootNode().host?.closest('[data-testid="stMain"]')?.scrollTo(0, 0);
  root.shown = shown;
}

// Each block with data-in moves up a little the first time it is seen, and the bars inside it grow.
function reveal(root) {
  if (matchMedia("(prefers-reduced-motion: reduce)").matches) return () => {};
  const watch = new IntersectionObserver((seen) => seen.filter((e) => e.isIntersecting).forEach(({ target }) => {
    watch.unobserve(target);
    const slow = { duration: 800, easing: "cubic-bezier(.16,1,.3,1)", fill: "backwards" };
    target.animate([{ opacity: 0, transform: "translateY(36px)" }, {}], slow);
    target.querySelectorAll(".track i,.wing u,.chart u").forEach((bar, i) => bar.animate([{ transform: "scaleX(0)" }, {}], { ...slow, delay: 80 + i * 45 }));
  }), { rootMargin: "0px 0px -8% 0px" });
  root.querySelectorAll("[data-in]").forEach((block) => watch.observe(block));
  return () => watch.disconnect();
}

// The court in 3D, with a floor of 10 x 20 metres (50 pixels per metre), the net and the glass walls.
const court3d = (onFloor = "") => {
  const side = (x, y) => `<div class="wall s" style="left:${x}px;top:${y}px;transform:rotateZ(90deg) rotateX(-90deg)"></div>`;
  return `<div class="scene"><div class="court"><div class="floor">
    <svg viewBox="0 0 500 1000" fill="none" stroke="#fff" stroke-width="5"><path d="M0 153H500M0 847H500M250 153V847"/></svg>${onFloor}</div>
    <div class="wall t"></div>${side(0, -150)}${side(500, -150)}${side(0, 650)}${side(500, 650)}<div class="net"></div><div class="wall b"></div></div></div>`;
};

// The heat map, with 20 x 20 squares of half a metre. We smooth it and colour it from the blue of the
// court to the yellow of the ball.
function heat(canvas, squares) {
  const N = 20, S = 160, sigma = 1.15;
  const kernel = [-3, -2, -1, 0, 1, 2, 3].map((d) => Math.exp(-(d * d) / (2 * sigma * sigma)));
  const at = (g, x, y) => (x < 0 || y < 0 || x >= N || y >= N ? 0 : g[y * N + x]);
  const pass = (g, dx, dy) => g.map((_, i) => kernel.reduce((sum, k, j) =>
    sum + k * at(g, (i % N) + dx * (j - 3), Math.floor(i / N) + dy * (j - 3)), 0));
  const smooth = pass(pass(squares, 1, 0), 0, 1);
  const top = Math.max(...smooth) || 1;
  const stops = [[0, 26, 99, 220, 0], [.18, 40, 130, 240, .35], [.42, 60, 205, 235, .8], [.7, 220, 255, 60, .95], [1, 255, 255, 235, 1]];
  canvas.width = canvas.height = S;
  const ctx = canvas.getContext("2d"), image = ctx.createImageData(S, S);
  for (let py = 0; py < S; py++) for (let px = 0; px < S; px++) {
    const x = (px / S) * N - .5, y = (py / S) * N - .5, x0 = Math.floor(x), y0 = Math.floor(y), fx = x - x0, fy = y - y0;
    const v = ((at(smooth, x0, y0) * (1 - fx) + at(smooth, x0 + 1, y0) * fx) * (1 - fy)
      + (at(smooth, x0, y0 + 1) * (1 - fx) + at(smooth, x0 + 1, y0 + 1) * fx) * fy) / top;
    const i = Math.max(1, stops.findIndex((s) => s[0] >= v)), a = stops[i - 1], b = stops[i], t = (v - a[0]) / (b[0] - a[0]);
    for (let c = 0; c < 4; c++) image.data[(py * S + px) * 4 + c] = (a[c + 1] + (b[c + 1] - a[c + 1]) * t) * (c === 3 ? 255 : 1);
  }
  ctx.putImageData(image, 0, 0);
}

// Fits the court to the window, and dragging turns it.
function turnable(root, turn = -24, tilt = 60) {
  const court = root.querySelector(".court");
  let from = null;
  const place = () => { court.style.setProperty("--rz", turn + "deg"); court.style.setProperty("--rx", tilt + "deg"); };
  place();
  court.onpointerdown = (e) => { from = [e.clientX - turn * 3, e.clientY + tilt * 4]; court.setPointerCapture(e.pointerId); court.classList.add("drag"); };
  court.onpointermove = (e) => {
    if (!from) return;
    turn = (e.clientX - from[0]) / 3;
    tilt = Math.max(0, Math.min(76, (from[1] - e.clientY) / 4));
    place();
  };
  court.onpointerup = court.onpointercancel = () => { from = null; court.classList.remove("drag"); };
  return () => court.style.setProperty("--k", Math.min(1.05, Math.max(.5, root.clientWidth / 1480)));
}

// A small window in the corner with the points that the person just won, for some seconds. It opens the Points page.
// If a tour is open it goes inside its box, because a <dialog> covers everything else, and to the other corner if
// the text of the tour is there.
function wonNote(parent, { change, why, balance }, on) {
  const box = parent.querySelector("dialog[open]"), text = box?.querySelector(".helpbox")?.getBoundingClientRect();
  const note = Object.assign(document.createElement("div"), { className: "pb won" });
  note.setAttribute("role", "status");
  note.innerHTML = `<button><b>${change > 0 ? "+" : "−"}${Math.abs(change)}</b><span><strong>${esc(why)}</strong>You have ${balance} ${balance === 1 ? "point" : "points"}</span></button>`;
  parent.querySelectorAll(".won").forEach((old) => old.remove());
  (box || parent).append(note);
  const place = note.getBoundingClientRect();
  if (text && text.right > place.left && text.bottom > place.top) note.classList.add(innerWidth > 700 ? "left" : "above");
  note.firstChild.onclick = () => { note.remove(); box?.close(); on.page("Points"); };
  setTimeout(() => note.remove(), 7000);
}

// The browser keeps the token of the person who signed in, and gives it back on the next visit. We use
// localStorage because Streamlit Cloud doesn't let our cookies through. If Python sends a token, it is a
// new one, and if it is empty we delete the old one.
function remember({ token, account }, back) {
  if (token) localStorage.setItem("padelbuddy", token);
  else if (token === "") localStorage.removeItem("padelbuddy");
  else if (!account && localStorage.getItem("padelbuddy")) { back(localStorage.getItem("padelbuddy")); return true; }
}

export default function ({ data, parentElement, setTriggerValue }) {
  // the fonts come from Google Fonts, and we only ask for them once, in the head of the page
  if (!document.getElementById("pb-font")) document.head.append(Object.assign(document.createElement("link"), {
    id: "pb-font", rel: "stylesheet",
    href: "https://fonts.googleapis.com/css2?family=Archivo:wdth,wght@100..125,400..900&display=swap" }));
  let root = parentElement.querySelector(".root");
  if (!root) { root = Object.assign(document.createElement("div"), { className: "root" }); parentElement.append(root); }
  // What the user chose is sent to Python, and a line moves at the top until the page is drawn again.
  const tell = (what) => (value) => {
    const page = root.querySelector(".pb");
    page.classList.add("going");
    if (what === "page" || (what === "player" && !root.querySelector("#pb-player"))) page.classList.add("leaving");
    setTriggerValue(what, value);
  };
  const on = { player: tell("player"), page: tell("page"), match: tell("match"), only: tell("only"), act: tell("act"), news: () => setTriggerValue("news", true), toured: (pages) => setTriggerValue("toured", pages) };
  people = data.people;
  signedIn = data.account;
  tourPoints = data.tour;
  [who, toursDone] = [data.who, data.toured || []];
  // Streamlit only calls what we return when the page closes, and not when it draws the page again. So we stop here
  // what the last drawing left running, or it could stop the 3D court of this one.
  root.stop?.();
  const stop = render(root, data, on), rest = reveal(root);
  if (remember(data, (token) => setTriggerValue("back", token))) root.querySelector(".pb").classList.add("leaving");
  const invited = data.account && localStorage.getItem("padelbuddy-friend");
  if (invited) { localStorage.removeItem("padelbuddy-friend"); setTriggerValue("friend", invited); }  // back from Google: friend.js
  if (!invited) countTours(on);  // the tours seen before signing in
  if (data.won && data.won.at !== root.won) { root.won = data.won.at; wonNote(parentElement, data.won, on); }
  root.querySelectorAll("[data-page]").forEach((b) => b.onclick = () => on.page(b.dataset.page));
  root.querySelectorAll("[data-tour]").forEach((b) => b.onclick = () => { chooseTour(b.dataset.tour); on.page(b.dataset.tour); });
  root.querySelectorAll("[data-report]").forEach((b) => b.onclick = () => {
    root.querySelector(".burger[aria-expanded=true]")?.click();  // the menu of the phone would hide the page
    document.dispatchEvent(new Event("pb-report"));
  });
  root.querySelectorAll("[data-find]").forEach((b) => b.onclick = () => findPlayer(root, on.player));
  const bar = root.querySelector(".bar"), burger = root.querySelector(".burger"), sheet = root.querySelector(".sheet");
  if (!bar) return root.stop = () => { stop?.(); rest(); };
  burger.onclick = () => { sheet.hidden = !sheet.hidden; burger.textContent = sheet.hidden ? "Menu" : "Close"; burger.setAttribute("aria-expanded", !sheet.hidden); bar.classList.toggle("open", !sheet.hidden); };
  const groups = [...root.querySelectorAll("[data-group]")];
  const unfold = (chosen) => groups.forEach((b) => { const open = b === chosen && b.nextElementSibling.hidden; b.nextElementSibling.hidden = !open; b.setAttribute("aria-expanded", open); });
  groups.forEach((b) => b.onclick = () => unfold(b));
  const outside = (e) => { if (!e.composedPath().some((part) => part.classList?.contains("group"))) unfold(); };
  const escape = (e) => { const open = groups.find((b) => !b.nextElementSibling.hidden); if (e.key === "Escape" && open) { unfold(); open.focus(); } };
  document.addEventListener("click", outside);
  document.addEventListener("keydown", escape);
  const scroller = parentElement.host?.closest('[data-testid="stMain"]') || document.scrollingElement;
  // the bar becomes dark before any words go under it, and on a phone they start right below it
  const start = matchMedia("(max-width:1000px)").matches ? 4 : 40;
  const scrolled = () => bar.classList.toggle("on", scroller.scrollTop > start);
  const slash = (e) => { if (e.key === "/" && !/INPUT|SELECT|TEXTAREA/.test(e.composedPath()[0].tagName)) { e.preventDefault(); findPlayer(root, on.player); } };
  scroller.addEventListener("scroll", scrolled, { passive: true });
  document.addEventListener("keydown", slash);
  scrolled();
  const quit = help(root, parentElement, scroller, on);
  return root.stop = () => { stop?.(); rest(); quit(); scroller.removeEventListener("scroll", scrolled); document.removeEventListener("keydown", slash); document.removeEventListener("click", outside); document.removeEventListener("keydown", escape); };
}

// The rules of schemas.py, only to show a problem while the user types a score, in Results and Club. Python checks
// again before saving.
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

// The warning with the cartoon, used in Coach and Results.
const outCard = (cartoon, kind, title, text) => `<figure class="out ${kind}"><img src="${cartoon}" alt="Two padel players point at a third, who shrugs with a racket in the hand"><figcaption><q>It was him!</q><b>${title}</b><p>${esc(text)}</p></figcaption></figure>`;

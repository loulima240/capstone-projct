// What the drawn pages share. Streamlit calls the function at the end of this file, which calls render(),
// written in the page's own file, with the data from Python and what to do when the user chooses something.

const esc = (t) => String(t).replace(/[&<>"']/g, (c) => `&#${c.charCodeAt(0)};`);
let people = {};  // code: name, from names.py
let signedIn = false;  // whether the visitor has an account open
const called = (player) => esc(people[player] || player);  // a new player is saved by name, not by code
// the choices of a list of players, from A to Z: it shows the names and answers with the codes
const options = (players, chosen) => players.map((p) => [called(p), p]).sort((a, b) => a[0].localeCompare(b[0]))
  .map(([name, p]) => `<option value="${esc(p)}" ${p === chosen ? "selected" : ""}>${name}</option>`).join("");
const nice = (t) => t.replaceAll("_", " ");
const cap = (t) => t[0].toUpperCase() + t.slice(1);
const month = (m) => new Date(m + "-15").toLocaleString("en", { month: "short" });
const PAGES = ["Home", "Players", "Matches", "Club", "Coach", "Results", "Profile"];
const ALL = [...PAGES, "About", "Privacy", "Feedback"];  // no room for the last three at the top: they are in the phone menu and at the end

const LENS = '<svg viewBox="0 0 20 20" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round" aria-hidden="true"><circle cx="8.5" cy="8.5" r="6"/><path d="m13 13 5 5"/></svg>';
const links = (here, pages = PAGES) => pages.map((p) => `<button data-page="${p}" ${p === here ? 'aria-current="page"' : ""}>${p === "Feedback" ? "Report a problem" : p}</button>`).join("");

// The menu stays at the top while the page scrolls. On a phone the pages are behind the Menu button.
const menu = (here) => `<header class="bar"><button class="logo" data-page="Home"><i></i>PadelBuddy</button>
  <nav>${links(here)}</nav><button class="search" data-find aria-label="Find a player">${LENS}<span>Find a player</span></button>
  ${signedIn || here === "Welcome" ? "" : '<button class="lime join" data-page="Welcome">Join</button>'}
  <button class="burger" aria-expanded="false">Menu</button>${helpButton(here)}<div class="sheet" hidden><nav>${links(here, ALL)}</nav></div></header>`;

const footer = () => `<footer class="foot"><div class="in"><div class="logo"><i></i>PadelBuddy</div>
  <nav>${links("", ALL)}</nav><p>A Data Science capstone project at NOVA IMS.</p></div></footer>`;

// A list of players to search by name. `more` adds choices that are not players, as [code, text].
function findPlayer(root, then, { title = "Find a player", players = Object.keys(people), chosen, more = [] } = {}) {
  const box = document.createElement("dialog"), rows = [...more.map(([code, text]) => [esc(text), code]), ...players.map((p) => [called(p), p]).sort((a, b) => a[0].localeCompare(b[0]))];
  const plain = (t) => t.normalize("NFD").replace(/[\u0300-\u036f]/g, "").toLowerCase();  // ines finds Inês
  box.className = "finder";
  box.innerHTML = `<form method="dialog"><label>${LENS}<input id="pb-find" type="search" autocomplete="off" placeholder="${esc(title)}" aria-label="${esc(title)}"></label><button type="button" class="shut">Close</button></form><div class="found"></div>`;
  root.querySelector(".pb").append(box);
  const input = box.querySelector("input"), found = box.querySelector(".found"), choose = (code) => { box.close(); then(code); };
  const list = () => {
    const words = plain(input.value).split(/\s+/).filter(Boolean);
    const good = rows.filter(([name]) => words.every((w) => plain(name).split(" ").some((part) => part.startsWith(w))));
    found.innerHTML = good.map(([name, code]) => `<button value="${esc(code)}" ${code === chosen ? 'aria-current="true"' : ""}>${name}</button>`).join("") || "<p>No player with that name.</p>";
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
// The visitor's own Claude key: Python tests it and keeps it only during this visit.
const keyLine = ({ own, problem }) => `<span class="ownkey">${own ? "Using your Claude key" : ""} <button type="button" data-key="${own ? "" : "ask"}">${own ? "Stop using it" : "Use your own Claude key"}</button>${problem ? `<b role="alert">${esc(problem)}</b>` : ""}</span>`;
function keyWindow(root, then) {
  const button = root.querySelector("[data-key]");
  if (!button) return;
  button.onclick = () => {
    if (!button.dataset.key) return then("");
    const box = Object.assign(document.createElement("dialog"), { className: "finder sheet2" });
    box.innerHTML = `<form method="dialog"><h2>Use your own Claude key</h2><p>The coach and the photo reader work the same, and the cost goes to your Anthropic account.</p>
      <label>Claude API key<input name="key" type="password" autocomplete="off" required placeholder="sk-ant-..."></label>
      <p>We keep it only while this page is open, and never save it. You can delete it at Anthropic when you finish.</p>
      <div class="does"><button class="lime">Use this key</button><button type="button" class="shut">Close</button></div></form>`;
    root.querySelector(".pb").append(box);
    box.querySelector(".shut").onclick = () => box.close();
    box.querySelector("form").onsubmit = (e) => { e.preventDefault(); const { value } = e.target.elements.key; box.close(); then(value); };
    box.onclose = () => box.remove();
    box.showModal();
  };
}
// For who has no recorded matches: whose numbers these are, and what to do next.
const newcomer = (text) => `<p class="newcomer">You have no recorded matches yet. ${text} <button class="plainb" data-page="Profile">Find me in the matches</button> <button class="plainb" data-page="Club">Find a game</button></p>`;
const picker = (id, text) => `<button class="pick" id="${id}">${text}</button>`;

// Each block with data-in comes up a little the first time it is seen, and the bars inside it grow.
function reveal(root) {
  if (matchMedia("(prefers-reduced-motion: reduce)").matches) return () => {};
  const watch = new IntersectionObserver((seen) => seen.filter((e) => e.isIntersecting).forEach(({ target }) => {
    watch.unobserve(target);
    const slow = { duration: 800, easing: "cubic-bezier(.16,1,.3,1)", fill: "backwards" };
    target.animate([{ opacity: 0, transform: "translateY(36px)" }, {}], slow);
    target.querySelectorAll(".track i,.wing u,.bars i,.chart u").forEach((bar, i) => bar.animate([{ transform: "scaleX(0)" }, {}], { ...slow, delay: 80 + i * 45 }));
  }), { rootMargin: "0px 0px -8% 0px" });
  root.querySelectorAll("[data-in]").forEach((block) => watch.observe(block));
  return () => watch.disconnect();
}

// The court in 3D: a floor of 10 x 20 metres (50 pixels a metre), the net and the glass walls.
const court3d = (onFloor = "") => {
  const side = (x, y) => `<div class="wall s" style="left:${x}px;top:${y}px;transform:rotateZ(90deg) rotateX(-90deg)"></div>`;
  return `<div class="scene"><div class="court"><div class="floor">
    <svg viewBox="0 0 500 1000" fill="none" stroke="#fff" stroke-width="5"><path d="M0 153H500M0 847H500M250 153V847"/></svg>${onFloor}</div>
    <div class="wall t"></div>${side(0, -150)}${side(500, -150)}${side(0, 650)}${side(500, 650)}<div class="net"></div><div class="wall b"></div></div></div>`;
};

// The heat of 20 x 20 squares of half a metre: smoothed, then coloured from the court's blue to the ball's yellow.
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

// The browser keeps the token of who signed in, and gives it back on the next visit. Streamlit Cloud does not
// let our cookies through, so it is in localStorage. A token from Python is a new one; an empty one: forget it.
function remember({ token, account }, back) {
  if (token) localStorage.setItem("padelbuddy", token);
  else if (token === "") localStorage.removeItem("padelbuddy");
  else if (!account && localStorage.getItem("padelbuddy")) { back(localStorage.getItem("padelbuddy")); return true; }
}

export default function ({ data, parentElement, setTriggerValue }) {
  // the letters come from Google Fonts: asked for once, in the page's head
  if (!document.getElementById("pb-font")) document.head.append(Object.assign(document.createElement("link"), {
    id: "pb-font", rel: "stylesheet",
    href: "https://fonts.googleapis.com/css2?family=Archivo:wdth,wght@100..125,400..900&display=swap" }));
  let root = parentElement.querySelector(".root");
  if (!root) { root = Object.assign(document.createElement("div"), { className: "root" }); parentElement.append(root); }
  // what the user chose goes to Python; a line runs at the top until the page is drawn again
  const tell = (what) => (value) => {
    const page = root.querySelector(".pb");
    page.classList.add("going");
    if (what === "page" || (what === "player" && !root.querySelector("#pb-player"))) page.classList.add("leaving");
    setTriggerValue(what, value);
  };
  const on = { player: tell("player"), page: tell("page"), match: tell("match"), only: tell("only"), act: tell("act"), news: () => setTriggerValue("news", true) };
  people = data.people;
  signedIn = data.account;
  const stop = render(root, data, on), rest = reveal(root);
  if (remember(data, (token) => setTriggerValue("back", token))) root.querySelector(".pb").classList.add("leaving");
  root.querySelectorAll("[data-page]").forEach((b) => b.onclick = () => on.page(b.dataset.page));
  root.querySelectorAll("[data-find]").forEach((b) => b.onclick = () => findPlayer(root, on.player));
  const bar = root.querySelector(".bar"), burger = root.querySelector(".burger"), sheet = root.querySelector(".sheet");
  if (!bar) return () => { stop?.(); rest(); };
  burger.onclick = () => { sheet.hidden = !sheet.hidden; burger.textContent = sheet.hidden ? "Menu" : "Close"; burger.setAttribute("aria-expanded", !sheet.hidden); bar.classList.toggle("open", !sheet.hidden); };
  const scroller = parentElement.host?.closest('[data-testid="stMain"]') || document.scrollingElement;
  const scrolled = () => bar.classList.toggle("on", scroller.scrollTop > 40);
  const slash = (e) => { if (e.key === "/" && !/INPUT|SELECT|TEXTAREA/.test(e.composedPath()[0].tagName)) { e.preventDefault(); findPlayer(root, on.player); } };
  scroller.addEventListener("scroll", scrolled, { passive: true });
  document.addEventListener("keydown", slash);
  scrolled();
  const quit = help(root, parentElement, scroller);
  return () => { stop?.(); rest(); quit(); scroller.removeEventListener("scroll", scrolled); document.removeEventListener("keydown", slash); };
}


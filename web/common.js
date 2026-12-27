// What the drawn pages share. Streamlit calls the function at the end of this file, which calls render(),
// written in the page's own file, with the data from Python and what to do when the user chooses something.

const esc = (t) => String(t).replace(/[&<>"']/g, (c) => `&#${c.charCodeAt(0)};`);
let people = {};  // code: name, from names.py
const called = (player) => esc(people[player] || player);  // a new player is saved by name, not by code
// the choices of a list of players, from A to Z: it shows the names and answers with the codes
const options = (players, chosen) => players.map((p) => [called(p), p]).sort((a, b) => a[0].localeCompare(b[0]))
  .map(([name, p]) => `<option value="${esc(p)}" ${p === chosen ? "selected" : ""}>${name}</option>`).join("");
const nice = (t) => t.replaceAll("_", " ");
const cap = (t) => t[0].toUpperCase() + t.slice(1);
const month = (m) => new Date(m + "-15").toLocaleString("en", { month: "short" });
const PAGES = ["Home", "Players", "Matches", "Coach", "Results", "Profile"];

const menu = (here) => `<div class="in bar"><div class="logo"><i></i>PadelBuddy</div>
  <nav>${PAGES.map((p) => `<button data-page="${p}" ${p === here ? 'aria-current="page"' : ""}>${p}</button>`).join("")}</nav>
  <button class="lime" data-page="Coach">Ask the coach</button></div>`;

// On a phone the menu slides: bring the open page into view.
function showPage(root) {
  const open = root.querySelector("nav [aria-current]");
  if (open) open.parentElement.scrollLeft = open.offsetLeft - 60;
}

// The court in 3D: a floor of 10 x 20 metres (50 pixels a metre), the net and the glass walls.
const court3d = (onFloor = "") => {
  const side = (x, y) => `<div class="wall s" style="left:${x}px;top:${y}px;transform:rotateZ(90deg) rotateX(-90deg)"></div>`;
  return `<div class="scene"><div class="court"><div class="floor">
    <svg viewBox="0 0 500 1000" fill="none" stroke="#fff" stroke-width="5"><path d="M0 153H500M0 847H500M250 153V847"/></svg>${onFloor}</div>
    <div class="wall t"></div>${side(0, -150)}${side(500, -150)}${side(0, 650)}${side(500, 650)}<div class="net"></div><div class="wall b"></div></div></div>`;
};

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

export default function ({ data, parentElement, setTriggerValue }) {
  // the letters come from Google Fonts: asked for once, in the page's head
  if (!document.getElementById("pb-font")) document.head.append(Object.assign(document.createElement("link"), {
    id: "pb-font", rel: "stylesheet",
    href: "https://fonts.googleapis.com/css2?family=Archivo:wdth,wght@100..125,400..900&display=swap" }));
  let root = parentElement.querySelector(".root");
  if (!root) { root = Object.assign(document.createElement("div"), { className: "root" }); parentElement.append(root); }
  const on = { player: (name) => setTriggerValue("player", name), page: (name) => setTriggerValue("page", name),
    match: (code) => setTriggerValue("match", code), only: (name) => setTriggerValue("only", name),
    act: (action) => setTriggerValue("act", action) };
  people = data.people;
  const stop = render(root, data, on);
  root.querySelectorAll("[data-page]").forEach((b) => b.onclick = () => on.page(b.dataset.page));
  showPage(root);
  return stop;
}


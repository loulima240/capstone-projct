// The help, one component for every page. The ? in the menu makes the page darker and opens a box with
// questions. Each question scrolls to a part of the page, lights it up and shows a short answer. The
// questions are in help_questions.js. The box is a <dialog>, so the browser keeps the keyboard inside it,
// closes it with Esc and then goes back to the ?.
// The same box shows the tours of tours.js, which take someone new through one page, step by step. A tour
// opens by itself the first time that the person sees its page, and after that only if they choose it, in Home or
// in the ?.

const FIRST = "Home", SEEN = "pb-help-seen";  // it opens by itself on this page, only once for each account or browser
const CROSS = '<svg viewBox="0 0 20 20" fill="none" stroke="currentColor" stroke-width="2.6" stroke-linecap="round" aria-hidden="true"><path d="m4 4 12 12M16 4 4 16"/></svg>';
const helpButton = (here) => HELP[here] ? `<button class="helpb" data-help="${here}" aria-label="Help with this page" aria-haspopup="dialog">?</button>` : "";

// The browser remembers the tours that opened, the ones that were seen to the end, and if the person closed the
// list in Home. Each account has its own memory, because two people can use the same computer, and the tours that an
// account saw to the end also come from Python. The tour that was chosen waits in sessionStorage while its page opens. Without storage there are no tours.
const TOURED = "pb-tours-seen", OPENED = "pb-tours-opened", HIDDEN = "pb-tours-hidden", UNPAID = "pb-tours-points", CHOSEN = "pb-tour";
const mine = (key) => who ? `${key}-${who}` : key;  // where the browser keeps it for this account
const pagesIn = (key) => (localStorage.getItem(key) || "").split(" ").filter((page) => TOURS[page]);
const toured = (list = TOURED) => { try { return [...new Set([...pagesIn(mine(list)), ...toursDone])]; } catch { return Object.keys(TOURS); } };
const keepTour = (page, list = TOURED) => { try { localStorage.setItem(mine(list), [...new Set([...pagesIn(mine(list)), page])].join(" ")); } catch { /* no storage */ } };
// The tours that still have to give points. They wait here until the person has an account.
const unpaid = () => pagesIn(UNPAID);
function countTours(on) {
  if (!tourPoints) return;
  try {
    const pages = unpaid();
    localStorage.setItem(UNPAID, "");
    if (pages.length) on.toured(pages.join(" "));
  } catch { /* no storage */ }
}
function chooseTour(page) {
  try {
    sessionStorage.setItem(CHOSEN, page);
    localStorage.setItem(mine(SEEN), "yes");  // they know what to do now, so the help doesn't open by itself in Home
  } catch { /* the page opens without the tour */ }
}
// The tours as a list of buttons, for the help and for Home. The ones already seen have a tick.
const tourList = () => Object.entries(TOURS).map(([page, { goal, about }]) => `<button class="q" data-tour="${page}"><b>${goal}</b><span>${about}</span>${toured().includes(page) ? "<em>Done</em>" : tourPoints ? `<em>+${tourPoints} points</em>` : ""}</button>`).join("");

// A page can be drawn in two parts, like Home, so we look for the element in all of them.
function findPart(selectors) {
  const parts = [...document.querySelectorAll('[data-testid^="stBidiComponent"]')].map((e) => e.shadowRoot).filter(Boolean);
  for (const selector of selectors.split(",")) for (const part of parts) {
    const found = [...part.querySelectorAll(`.root ${selector}`)].find((e) => e.getClientRects().length);
    if (found) return found;
  }
  return null;
}

// In Players and Matches the steps are about a player or a match, and someone without recorded matches first has to
// choose one. Each page has the part that shows when it is open, and the button that opens one.
const NEEDS = { Players: [".shots .row", "#pb-player"], Matches: [".four button", "#pb-all"] };
const hasPage = (here) => !NEEDS[here] || !!findPart(NEEDS[here][0]);

// `how` is "welcome" to choose one of the tours, "tour" for the tour of this page, or nothing for the questions.
function openHelp(parent, here, scroller, on, how) {
  const tour = how === "tour" && TOURS[here], questions = tour ? tour.steps : HELP[here], box = document.createElement("dialog");
  let now = null, all = !!tour, shown = null, size = "";  // the question open, and what is lit up for it
  box.className = `pb helper ${how === "welcome" ? "choose" : ""}`;
  box.setAttribute("aria-labelledby", "pb-help-title");
  box.innerHTML = `<div class="spot" hidden></div><section class="helpbox"><h2 id="pb-help-title">${how === "welcome" ? "Welcome to PadelBuddy" : tour ? tour.goal : `Help: ${here}`}</h2>
    <div class="reply" role="status"></div><div class="asks"></div><button class="plainb tell" ${how ? "hidden" : ""}>Something wrong? Report a problem</button><button class="cross" aria-label="Close the help">${CROSS}</button></section>`;
  parent.append(box);
  const $ = (q) => box.querySelector(q), panel = $(".helpbox"), spot = $(".spot");

  const list = (last) => {
    now = null;
    box.classList.remove("open");
    $("h2").textContent = `Help: ${here}`;
    $(".reply").innerHTML = "";
    $(".asks").innerHTML = questions.map((q, i) => `<button class="q" data-q="${i}">${esc(q.ask)}</button>`).join("") + `${TOURS[here] ? '<button class="lime" data-guide>Show me, step by step</button>' : ""}<button class="${TOURS[here] ? "plainb" : "lime"}" data-all>See all the help</button>`;
    box.querySelectorAll("[data-q]").forEach((b) => b.onclick = () => { all = false; answer(+b.dataset.q); });
    $("[data-all]").onclick = () => { all = true; answer(0); };
    if (TOURS[here]) $("[data-guide]").onclick = () => {
      box.close();
      if (hasPage(here)) return openHelp(parent, here, scroller, on, "tour");
      chooseTour(here);  // the tour opens after they choose a player or a match
      findPart(NEEDS[here][1])?.click();
    };
    $(last === undefined ? "[data-q]" : `[data-q="${last}"]`).focus();
  };
  const go = (page) => { box.close(); chooseTour(page); on.page(page); };
  const welcome = () => {
    $(".reply").innerHTML = "<p>What do you want to do first? We show you how.</p>";
    $(".asks").innerHTML = `${tourList()}<button class="plainb" data-alone>Look around on my own</button>`;
    box.querySelectorAll("[data-tour]").forEach((b) => b.onclick = () => go(b.dataset.tour));
    $("[data-alone]").onclick = () => box.close();
    $("[data-tour]").focus();
  };
  // The last step of a tour, where the person does it, or goes to a tour they haven't seen.
  const finish = () => {
    keepTour(here);
    try { localStorage.setItem(UNPAID, [...new Set([...unpaid(), here])].join(" ")); } catch { /* no storage */ }
    countTours(on);
    const next = Object.keys(TOURS).find((page) => !toured().includes(page));
    $(".steps").innerHTML = `<button class="next" data-go="-1">Previous</button><button class="lime" data-do>${tour.button}</button>${next ? `<button class="plainb" data-next>Next: ${TOURS[next].goal.toLowerCase()}</button>` : ""}`;
    $("[data-do]").onclick = () => {
      const part = findPart(tour.press);
      box.close();
      part?.focus();
      if (part?.matches(":not(input)")) part.click();
    };
    if (next) $("[data-next]").onclick = () => go(next);
  };
  const answer = (i, pressed) => {
    const { ask, answer: text } = questions[i], end = i === questions.length - 1;
    now = i;
    box.classList.add("open");
    shown = null;  // to go to its place again
    $(".reply").innerHTML = `${all ? `<small>${i + 1} of ${questions.length}</small>` : ""}<h3>${esc(ask)}</h3><p>${esc(text)}</p>`;
    $(".asks").innerHTML = `<div class="steps">${all ? `<button class="next" data-go="-1" ${i ? "" : "disabled"}>Previous</button><button class="lime" data-go="1">${end ? "Finish" : "Next"}</button>` : ""}<button class="${all ? "plainb" : "lime"}" data-back>${tour ? "Skip for now" : "Back to the questions"}</button></div>`;
    $("[data-back]").onclick = () => tour ? box.close() : list(i);
    if (tour && end) finish();
    box.querySelectorAll("[data-go]").forEach((b) => b.onclick = () => end && b.dataset.go === "1" ? box.close() : answer(i + +b.dataset.go, b.dataset.go));
    // the keyboard stays on the button that was pressed, and a screen reader reads the answer, a role="status"
    ($(`[data-go="${pressed || 1}"]:not(:disabled)`) || $('[data-go="1"], [data-do]') || $("[data-back]")).focus();
  };

  // Scrolls to the part of the page, and puts the box where it does not cover it.
  const bring = (part) => {
    const r = part.getBoundingClientRect(), phone = matchMedia("(max-width:700px)").matches;
    const { offsetWidth: w, offsetHeight: h } = panel, side = 16, top = 90;  // the menu is above `top`
    // if that part is as wide as the page the box goes below it, and if not it goes next to it
    const beside = Math.max(r.left, innerWidth - r.right) > w + side * 2, room = innerHeight - side * 2 - h;
    const bottom = phone || (!beside && r.height < room - top) ? room : innerHeight - side;
    const want = r.height < bottom - top ? (top + bottom - r.height) / 2 : top;
    let still = false;  // parts that don't move when the page scrolls
    for (let e = part; e; e = e.parentElement) still ||= /sticky|fixed/.test(getComputedStyle(e).position);
    const most = scroller.scrollHeight - scroller.clientHeight;
    const by = still ? 0 : Math.min(most, Math.max(0, scroller.scrollTop + r.top - want)) - scroller.scrollTop;
    scroller.scrollBy({ top: by, behavior: calm ? "auto" : "smooth" });
    const covers = ([x, y]) => Math.max(0, Math.min(x + w, r.right) - Math.max(x, r.left)) * Math.max(0, Math.min(y + h, r.bottom - by) - Math.max(y, r.top - by));
    const right = innerWidth - w - side, low = innerHeight - h - side;
    const places = phone ? [[0, innerHeight - h], [0, 0]] : [[right, top], [right, low], [side, low], [side, top]];
    const [x, y] = places.reduce((best, place) => covers(place) < covers(best) ? place : best);
    panel.style.inset = `${y}px auto auto ${x}px`;
  };

  // While the box is open the light follows the page, because it can still be scrolling or be drawn
  // again.
  const follow = () => {
    if (!box.isConnected) return;
    const part = now === null ? null : findPart(questions[now].at), window_ = `${innerWidth} ${innerHeight}`;
    if (part && (part !== shown || size !== window_)) bring(part);
    if (!part) panel.style.inset = "";
    [shown, size] = [part, window_];
    spot.hidden = !part;
    box.classList.toggle("lit", !!part);
    if (part) {
      const r = part.getBoundingClientRect(), edge = 6, gap = 10;
      const x = Math.max(edge, r.left - gap), y = Math.max(edge, r.top - gap);
      Object.assign(spot.style, { left: `${x}px`, top: `${y}px`, width: `${Math.max(0, Math.min(innerWidth - edge, r.right + gap) - x)}px`,
        height: `${Math.max(0, Math.min(innerHeight - edge, r.bottom + gap) - y)}px` });
    }
    requestAnimationFrame(follow);
  };

  $(".cross").onclick = () => box.close();
  $(".tell").onclick = () => { box.close(); document.dispatchEvent(new Event("pb-report")); };
  box.onclick = (e) => { if (e.target === box || e.target === spot) box.close(); };
  box.onkeydown = (e) => e.stopPropagation();  // so that / doesn't open the list of players over the help
  box.onclose = () => box.remove();
  box.showModal();
  if (tour) answer(0); else if (how === "welcome") welcome(); else list();
  follow();
}

// Connects the ? to the box, and opens it by itself the first time somebody sees FIRST, or the tour
// of this page. Returns a function to stop it.
function help(root, parent, scroller, on) {
  const button = root.querySelector("[data-help]"), here = button?.dataset.help;
  if (!button) return () => {};
  button.onclick = () => {
    root.querySelector(".burger[aria-expanded=true]")?.click();  // the menu of the phone would hide the page
    openHelp(parent, here, scroller, on);
  };
  if (TOURS[here]) return waitForTour(root, parent, here, scroller, on);
  const timer = here === FIRST && setTimeout(() => {
    try {
      if (localStorage.getItem(mine(SEEN)) || parent.querySelector("dialog[open], .going, .sheet:not([hidden]), .sub:not([hidden])")) return;
      localStorage.setItem(mine(SEEN), "yes");
    } catch { return; }  // without storage it would open every time
    openHelp(parent, here, scroller, on, "welcome");
  }, 1200);
  return () => clearTimeout(timer);
}

// Opens the tour of the page when the page is still, if the person chose it or has never seen it. In Players and
// Matches it waits until there is a player or a match open. If the person already started to
// use the page, we don't interrupt, and a tour they have never seen opens in the next visit.
function waitForTour(root, parent, here, scroller, on) {
  if (hasPage(here)) root.onpointerdown = root.onkeydown = () => { root.started = true; };
  const timer = setTimeout(() => {
    try {
      const chosen = sessionStorage.getItem(CHOSEN) === here, first = !toured(OPENED).includes(here) && !root.started;
      if (!(chosen || first) || !hasPage(here)) return;
      if (parent.querySelector("dialog[open], .going, .leaving, .sheet:not([hidden]), .sub:not([hidden])")) return;
      if (chosen) sessionStorage.removeItem(CHOSEN);
      keepTour(here, OPENED);
    } catch { return; }
    openHelp(parent, here, scroller, on, "tour");
  }, 700);
  return () => clearTimeout(timer);
}

// The help, one component for every page. The ? of the menu darkens the page and opens a box with its questions.
// A question scrolls to the part of the page it is about, lights it up and shows a short answer. The questions
// are in help_questions.js. The box is a <dialog>: the browser keeps the keyboard inside it, closes it with
// Esc and goes back to the ? at the end.

const FIRST = "Home", SEEN = "pb-help-seen";  // where it opens by itself, only once in each browser
const CROSS = '<svg viewBox="0 0 20 20" fill="none" stroke="currentColor" stroke-width="2.6" stroke-linecap="round" aria-hidden="true"><path d="m4 4 12 12M16 4 4 16"/></svg>';
const helpButton = (here) => HELP[here] ? `<button class="helpb" data-help="${here}" aria-label="Help with this page" aria-haspopup="dialog">?</button>` : "";

// A page can be drawn in two parts, as Home is, and what the help talks about can be in any of them.
function findPart(selectors) {
  const parts = [...document.querySelectorAll('[data-testid^="stBidiComponent"]')].map((e) => e.shadowRoot).filter(Boolean);
  for (const selector of selectors.split(",")) for (const part of parts) {
    const found = [...part.querySelectorAll(`.root ${selector}`)].find((e) => e.getClientRects().length);
    if (found) return found;
  }
  return null;
}

function openHelp(parent, here, scroller, welcome) {
  const questions = HELP[here], box = document.createElement("dialog");
  let now = null, all = false, shown = null, size = "";  // the question open, and what is lit up for it
  box.className = "pb helper";
  box.setAttribute("aria-labelledby", "pb-help-title");
  box.innerHTML = `<div class="spot" hidden></div><section class="helpbox"><h2 id="pb-help-title">${welcome ? "Welcome to PadelBuddy" : `Help: ${here}`}</h2>
    <div class="reply" role="status"></div><div class="asks"></div><button class="plainb tell">Something wrong? Report a problem</button><button class="cross" aria-label="Close the help">${CROSS}</button></section>`;
  parent.append(box);
  const $ = (q) => box.querySelector(q), panel = $(".helpbox"), spot = $(".spot");

  const list = (last) => {
    now = null;
    box.classList.remove("open");
    $(".reply").innerHTML = welcome ? "<p>Choose a question, or see all the help. You can open it again with the ? at the top of each page.</p>" : "";
    $(".asks").innerHTML = questions.map((q, i) => `<button class="q" data-q="${i}">${esc(q.ask)}</button>`).join("") + '<button class="lime" data-all>See all the help</button>';
    box.querySelectorAll("[data-q]").forEach((b) => b.onclick = () => { all = false; answer(+b.dataset.q); });
    $("[data-all]").onclick = () => { all = true; answer(0); };
    $(last === undefined ? "[data-q]" : `[data-q="${last}"]`).focus();
  };
  const answer = (i, pressed) => {
    const { ask, answer: text } = questions[i], end = i === questions.length - 1;
    now = i;
    box.classList.add("open");
    shown = null;  // to go to its place again
    $(".reply").innerHTML = `${all ? `<small>${i + 1} of ${questions.length}</small>` : ""}<h3>${esc(ask)}</h3><p>${esc(text)}</p>`;
    $(".asks").innerHTML = `<div class="steps">${all ? `<button class="next" data-go="-1" ${i ? "" : "disabled"}>Previous</button><button class="lime" data-go="1">${end ? "Finish" : "Next"}</button>` : ""}<button class="${all ? "plainb" : "lime"}" data-back>Back to the questions</button></div>`;
    $("[data-back]").onclick = () => list(i);
    box.querySelectorAll("[data-go]").forEach((b) => b.onclick = () => end && b.dataset.go === "1" ? box.close() : answer(i + +b.dataset.go, b.dataset.go));
    // the keyboard stays on the button that was pressed, and a screen reader reads the answer, a role="status"
    ($(`[data-go="${pressed || 1}"]:not(:disabled)`) || $('[data-go="1"]') || $("[data-back]")).focus();
  };

  // Scrolls to the part of the page, and puts the box where it does not cover it.
  const bring = (part) => {
    const r = part.getBoundingClientRect(), phone = matchMedia("(max-width:700px)").matches;
    const { offsetWidth: w, offsetHeight: h } = panel, side = 16, top = 90;  // the menu is above `top`
    // the box goes below what is as wide as the page, and next to the rest
    const beside = Math.max(r.left, innerWidth - r.right) > w + side * 2, room = innerHeight - side * 2 - h;
    const bottom = phone || (!beside && r.height < room - top) ? room : innerHeight - side;
    const want = r.height < bottom - top ? (top + bottom - r.height) / 2 : top;
    let still = false;  // what stays in its place while the page scrolls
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

  // While the box is open the light follows the page, which can still be scrolling or be drawn again.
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
  // the menu already has this button, on every page
  $(".tell").onclick = () => { box.close(); parent.querySelector(".sheet [data-page=Feedback]").click(); };
  box.onclick = (e) => { if (e.target === box || e.target === spot) box.close(); };
  box.onkeydown = (e) => e.stopPropagation();  // the / of the page does not open the list of players over the help
  box.onclose = () => box.remove();
  box.showModal();
  list();
  follow();
}

// Joins the ? to the box, and opens it by itself the first time somebody sees FIRST. Gives back how to stop.
function help(root, parent, scroller) {
  const button = root.querySelector("[data-help]"), here = button?.dataset.help;
  if (!button) return () => {};
  button.onclick = () => {
    root.querySelector(".burger[aria-expanded=true]")?.click();  // the menu of the phone would hide the page
    openHelp(parent, here, scroller);
  };
  const timer = here === FIRST && setTimeout(() => {
    try {
      if (localStorage.getItem(SEEN) || parent.querySelector("dialog[open], .going, .sheet:not([hidden])")) return;
      localStorage.setItem(SEEN, "yes");
    } catch { return; }  // a browser that keeps nothing would open it every time
    openHelp(parent, here, scroller, true);
  }, 1200);
  return () => clearTimeout(timer);
}

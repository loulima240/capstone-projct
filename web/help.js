// The help, one component for every page. The ? in the menu makes the page darker and opens a box with
// questions. Each question scrolls to a part of the page, lights it up and shows a short answer. The
// questions are in help_questions.js. The box is a <dialog>, so the browser keeps the keyboard inside it,
// closes it with Esc and then goes back to the ?.

const FIRST = "Home", SEEN = "pb-help-seen";  // it opens by itself on this page, only once in each browser
const CROSS = '<svg viewBox="0 0 20 20" fill="none" stroke="currentColor" stroke-width="2.6" stroke-linecap="round" aria-hidden="true"><path d="m4 4 12 12M16 4 4 16"/></svg>';
const helpButton = (here) => HELP[here] ? `<button class="helpb" data-help="${here}" aria-label="Help with this page" aria-haspopup="dialog">?</button>` : "";

// A page can be drawn in two parts, like Home, so we look for the element in all of them.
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
  list();
  follow();
}

// Connects the ? to the box, and opens it by itself the first time somebody sees FIRST. Returns a
// function to stop it.
function help(root, parent, scroller) {
  const button = root.querySelector("[data-help]"), here = button?.dataset.help;
  if (!button) return () => {};
  button.onclick = () => {
    root.querySelector(".burger[aria-expanded=true]")?.click();  // the menu of the phone would hide the page
    openHelp(parent, here, scroller);
  };
  const timer = here === FIRST && setTimeout(() => {
    try {
      if (localStorage.getItem(SEEN) || parent.querySelector("dialog[open], .going, .sheet:not([hidden]), .sub:not([hidden])")) return;
      localStorage.setItem(SEEN, "yes");
    } catch { return; }  // without storage it would open every time
    openHelp(parent, here, scroller, true);
  }, 1200);
  return () => clearTimeout(timer);
}

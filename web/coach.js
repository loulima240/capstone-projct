// The Coach page, with the conversation, the goals, the game plans, the saved conversations and the questions
// that wait for Yes or No.

// The coach only uses a few things from Markdown, which are paragraphs, lists and bold.
const prose = (text) => text.split("\n").filter((line) => line.trim()).map((line) => {
  const item = /^\s*([-*•]|\d+\.)\s+/.test(line);
  const words = esc(line.replace(/^\s*(#+|[-*•])\s+/, "")).replace(/\*\*(.+?)\*\*/g, "<b>$1</b>");
  const number = /^\s*(?:[-*•]\s+)?\d+\.\s/.test(line) ? " num" : "";  // with its own number, it needs no dot
  return `<p ${item ? `class="item${number}"` : ""}>${words}</p>`;
}).join("");

const chart = (c) => {
  const top = Math.max(...c.bars.map((b) => b[1])) || 1;
  return `<div class="chart"><h4>${esc(c.title)}</h4>${c.bars.map(([name, value, strong]) => `<div class="${strong ? "hot" : ""}">
    <span>${esc(name)}</span><i><u style="width:${value / top * 100}%"></u></i><b>${value.toFixed(1)}%</b></div>`).join("")}</div>`;
};

// While the coach thinks, a racket keeps a ball in the air.
const RACKET = `<svg viewBox="0 0 108 80" aria-hidden="true"><g class="bat"><g transform="translate(34 55) rotate(8) scale(1 .74) rotate(-90)"><path d="M-5 47C-6 34-27 24-27-3-27-21-14-31 0-31S27-21 27-3C27 24 6 34 5 47z" fill="#1456c4" stroke="#07142e" stroke-width="5" stroke-linejoin="round"/>
  <path d="M0 40-10 25Q0 19 10 25z" fill="#fff" stroke="#07142e" stroke-width="3" stroke-linejoin="round"/><path d="M-6 -17h.01M6 -17h.01M-13 -7h.01M0 -7h.01M13 -7h.01M-13 3h.01M0 3h.01M13 3h.01M-6 13h.01M6 13h.01" stroke="#fff" stroke-width="4.5" stroke-linecap="round"/><path d="M0 47V69" stroke="#07142e" stroke-width="12" stroke-linecap="round"/><path d="m-4 57 8-5m-8 15 8-5" stroke="#dcff3c" stroke-width="3"/></g></g>
  <g class="ball"><circle cx="34" cy="42" r="10.5" fill="#dcff3c" stroke="#07142e" stroke-width="2.6"/><path d="M27 35c4.5 3 4.5 11 0 14M41 35c-4.5 3-4.5 11 0 14" fill="none" stroke="#07142e" stroke-width="2"/></g></svg>`;

// The message that replaces one that was too long or had an order to the AI. It never says who wrote the
// order.
const OUT = {
  long: ["That message went over the fence.", ""],
  order: ["That order is out.", "This message has a text that gives orders to the AI. If you pasted it, check where it came from. Nothing is deleted without your Yes."],
};

const message = (m, cartoon) => m.role === "user" ? `<div class="me">${esc(m.content)}</div>`
  : `<div class="it">${m.out ? outCard(cartoon, `out-${m.out}`, OUT[m.out][0], OUT[m.out][1] || m.content) : ""}${m.out === "long" ? "" : prose(m.content)}${(m.charts || []).map(chart).join("")}
    ${m.tools.length ? `<details><summary>What the coach looked at (${m.tools.length})</summary><ul>${m.tools.map((t) => `<li>${esc(t)}</li>`).join("")}</ul></details>` : ""}</div>`;

// The first line is the question, and the others, if there are any, are what will be deleted.
const question = (q) => {
  const [first, ...rows] = q.split("\n");
  return `<b>${esc(first)}</b>${rows.length ? `<ul tabindex="0" aria-label="What is deleted">${rows.map((r) => `<li>${esc(r)}</li>`).join("")}</ul>` : ""}`;
};

// A part at the side that opens and closes. We remember what the user chose, because the page is drawn
// again after each click. `short` is its name on a phone, where the three are side by side.
const parts = {};
const onDay = (day) => new Date(`${day}T12:00`).toLocaleDateString("en-GB", { weekday: "short", day: "numeric", month: "short" }).replace(",", "");
const part = (key, title, short, count, body) => `<details class="goals" data-part="${key}" ${(parts[key] ?? !matchMedia("(max-width:1000px)").matches) ? "open" : ""}><summary><span class="wide">${title}</span><span class="short">${short}</span>${count ? ` <small>${count}</small>` : ""}</summary><div class="inside">${body}</div></details>`;
const plan = (p, off) => `<div><details><summary>${onDay(p.day)}, against ${p.opponents.map(esc).join(" and ")}</summary><p>${esc(p.plan)}</p></details><button data-plan="${p.id}" ${off} aria-label="Delete the plan against ${p.opponents.map(esc).join(" and ")}">Delete</button></div>`;
const talk = (c, now, off) => `<div class="${c.id === now ? "now" : ""}"><button class="again" data-open="${esc(c.id)}" ${off || (c.id === now ? "disabled" : "")} ${c.id === now ? 'aria-current="true"' : ""}>${esc(c.title)}<small>${onDay(c.day)}</small></button><button data-forget="${esc(c.id)}" ${off} aria-label="Delete the conversation: ${esc(c.title)}">Delete</button></div>`;

// On a phone the buttons at the top hide while the user goes down the conversation, and come back as soon as
// the user goes up a little. An open list closes when they hide, or with a tap outside it.
function hideOnTheWayDown(root) {
  const page = root.getRootNode().host?.closest('[data-testid="stMain"]') || document.scrollingElement;
  const aside = root.querySelector("aside");
  // the iPhone lets the page go past both ends for a moment, and that does not count as going up or down
  const place = () => Math.max(0, Math.min(page.scrollTop, page.scrollHeight - page.clientHeight));
  const close = () => aside.querySelectorAll("[data-part][open]").forEach((d) => { d.open = false; });
  const show = (yes) => { aside.classList.toggle("away", !yes); if (!yes) close(); };
  let before = place(), height = page.scrollHeight;
  if (before > 40) show(false);
  const moved = () => {
    const now = place();
    // when the text changes size, as when the font arrives, the page moves and the user did nothing
    if (page.scrollHeight !== height) { height = page.scrollHeight; before = now; return; }
    if (now > 40 && Math.abs(now - before) < 8) return;
    show(now <= 40 || now < before);
    before = now;
  };
  page.addEventListener("scroll", moved, { passive: true });
  aside.onclick = (e) => { if (e.target === aside) close(); };  // the dark part around the list belongs to the aside
  return () => page.removeEventListener("scroll", moved);
}

// A thin line in a long conversation, where the summary ends and the messages the coach still has word for word begin.
const SUMMED = '<p class="summed">The coach remembers the main points up to here</p>';

function render(root, data, on) {
  const typed = root.querySelector("#pb-ask"), draft = typed ? typed.value : "", off = data.busy ? "disabled" : "";
  const able = data.newcomer ? "Ask me how any player plays and how to beat them. I can also save your goals and find you a game."
    : `Ask me what to practise, who to play with or how to beat someone. I can also save your goals${data.signed_in ? " and game plans" : ""}.`;
  const hello = { role: "assistant", tools: [], content: `Hello${data.me ? `, ${people[data.me] || data.me}` : ""}.\n\n${able}` };
  const fresh = !data.messages.length && !data.questions.length;
  root.innerHTML = `<div class="pb coach">${menu("Coach")}<section class="talk">
  <aside class="${fresh ? "" : "talking"}">
    <div class="side"><h1>Ask <br>the coach</h1>${fresh ? "" : `<button class="new" data-new ${off}><span class="wide">New conversation</span><span class="short">New chat</span></button>`}
      ${part("goals", data.me ? "Your goals" : "Training goals", "Goals", data.goals.length, data.goals.map((g) => `<div><p>${data.me ? "" : `<b>${called(g.player)}</b> `}${esc(g.goal)}</p><button data-drop="${g.id}" ${off} aria-label="Delete goal: ${esc(g.goal)}">Delete</button></div>`).join("")
        || `<p>Your first goal starts here. ${data.newcomer ? "Tell the coach what you want to do better, and ask it to save the goal." : "Ask what to practise, then ask the coach to save it."}</p>`)}
      ${data.signed_in ? part("plans", "Game plans", "Plans", data.plans.length, data.plans.map((p) => plan(p, off)).join("") || "<p>Ask how to beat someone, then ask the coach to save the plan for the day of the match.</p>")
        + part("chats", "Conversations", "Chats", data.chats.length, `<div class="saved">${data.chats.map((c) => talk(c, data.chat, off)).join("")}</div><p>${data.chats.length ? "Only you see your plans and conversations." : "Your conversations are saved here, and only you see them."}</p>`)
        : `<p class="keep">With an account, your goals, game plans and conversations stay here for the next time. <button data-page="Welcome">Create one</button></p>`}</div></aside>
  <main class="${fresh ? "fresh" : ""}"><div class="log" aria-live="polite">
    ${(fresh ? [hello] : data.messages).map((m, i) => (i && i === data.summed ? SUMMED : "") + message(m, data.cartoon)).join("")}
    ${fresh ? `<div class="starts">${data.hints.map((h) => `<button data-hint="${esc(h)}">${esc(h)}</button>`).join("")}</div>` : ""}
    ${data.busy ? `<div class="it think" role="status" aria-label="The coach is looking at the matches">${RACKET}</div>` : ""}
    ${data.questions.map((q, i) => `<div class="ask1">${question(q)}<p>This cannot be undone.</p><button data-yes="${i}">Yes, delete</button><button data-no="${i}">No, keep it</button></div>`).join("")}</div>
   <div class="write">
    <form><input id="pb-ask" autocomplete="off" aria-label="Your question" placeholder="Ask the coach"><button class="lime" aria-label="Send" title="Send" ${off}><svg viewBox="0 0 20 20" fill="none" stroke="currentColor" stroke-width="2.6" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M10 16.5v-13M4.5 9 10 3.5 15.5 9"/></svg></button></form>
    <small>${esc(data.notice)}</small></div></main></section></div>`;

  const all = (q) => [...root.querySelectorAll(q)], input = root.querySelector("#pb-ask"), log = root.querySelector(".log");
  const phone = matchMedia("(max-width:1000px)").matches;
  const ask = (text) => on.act({ do: "ask", text });
  input.value = draft;
  all("[data-hint]").forEach((b) => b.onclick = () => ask(b.dataset.hint));
  all("[data-drop]").forEach((b) => b.onclick = () => on.act({ do: "delete", id: +b.dataset.drop }));
  all("[data-plan]").forEach((b) => b.onclick = () => on.act({ do: "delete_plan", id: +b.dataset.plan }));
  all("[data-part]").forEach((d) => d.ontoggle = () => {
    parts[d.dataset.part] = d.open;
    if (d.open && phone) all("[data-part]").forEach((other) => { if (other !== d) other.open = false; });
  });
  all("[data-open]").forEach((b) => b.onclick = () => { input.value = ""; on.act({ do: "open", id: b.dataset.open }); });
  // the first click asks, and the second one deletes
  all("[data-forget]").forEach((b) => b.onclick = () => {
    if (b.dataset.sure) return on.act({ do: "forget", id: b.dataset.forget });
    b.dataset.sure = "yes";
    b.textContent = "Sure? Delete";
    b.removeAttribute("aria-label");
  });
  all("[data-yes]").forEach((b) => b.onclick = () => on.act({ do: "answer", question: data.questions[b.dataset.yes], yes: true }));
  all("[data-no]").forEach((b) => b.onclick = () => on.act({ do: "answer", question: data.questions[b.dataset.no], yes: false }));
  all("[data-new]").forEach((b) => b.onclick = () => { input.value = ""; on.act({ do: "new" }); });
  root.querySelector("form").onsubmit = (e) => {
    e.preventDefault();
    const text = input.value.trim();
    if (!text || data.busy) return;
    input.value = "";
    ask(text);
  };
  // We show the last question at the top, so that a long answer is read from the start. A Yes or No is at
  // the end.
  const last = all(".me,.out-long").pop();
  if (data.questions.length) root.querySelector(phone ? "main" : ".ask1").scrollIntoView({ block: "end" });
  else if (last && phone) last.scrollIntoView({ block: "start" });
  else if (last) log.scrollTop = last.offsetTop - log.offsetTop - 20;
  if (typed && !phone) input.focus({ preventScroll: true });
  return phone ? hideOnTheWayDown(root) : null;
}

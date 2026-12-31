// The Coach page, with the conversation, the goals, the game plans, the saved conversations and the questions
// that wait for Yes or No.

// The coach only uses a few things from Markdown, which are paragraphs, lists and bold.
const prose = (text) => text.split("\n").filter((line) => line.trim()).map((line) => {
  const item = /^\s*([-*•]|\d+\.)\s+/.test(line);
  const words = esc(line.replace(/^\s*(#+|[-*•])\s+/, "")).replace(/\*\*(.+?)\*\*/g, "<b>$1</b>");
  return `<p ${item ? 'class="item"' : ""}>${words}</p>`;
}).join("");

const BESIDE = { turn: 38, tilt: 34, away: 58, x: .08, y: -.1 };  // the view of the court next to the conversation
const COACH = [{ winner: true, shots: [[0, "serve", 1.6, 7.6], [2, "backhand", -2.6, -8.2], [1, "forehand_volley", -1.8, 2.8], [3, "forehand", 2.8, -8.6], [0, "forehand_lob", 2.4, 8.4], [2, "overhead", -2.2, -4.4], [1, "backhand_lob", -3.4, 8.2], [3, "backhand", 3, -8.4], [0, "forehand_volley", 2.2, 2.4], [2, "forehand_lob", -2.8, -7.6], [0, "smash", 1.6, 3.8]] }];

const chart = (c) => {
  const top = Math.max(...c.bars.map((b) => b[1])) || 1;
  return `<div class="chart"><h4>${esc(c.title)}</h4>${c.bars.map(([name, value, strong]) => `<div class="${strong ? "hot" : ""}">
    <span>${esc(name)}</span><i><u style="width:${value / top * 100}%"></u></i><b>${value.toFixed(1)}%</b></div>`).join("")}</div>`;
};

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
const part = (key, title, short, count, body) => `<details class="goals" data-part="${key}" ${(parts[key] ?? !matchMedia("(max-width:1000px)").matches) ? "open" : ""}><summary><span class="wide">${title}</span><span class="short">${short}</span>${count ? ` <small>${count}</small>` : ""}</summary>${body}</details>`;
const plan = (p, off) => `<div><details><summary>${onDay(p.day)}, against ${p.opponents.map(esc).join(" and ")}</summary><p>${esc(p.plan)}</p></details><button data-plan="${p.id}" ${off} aria-label="Delete the plan against ${p.opponents.map(esc).join(" and ")}">Delete</button></div>`;
const talk = (c, now, off) => `<div class="${c.id === now ? "now" : ""}"><button class="again" data-open="${esc(c.id)}" ${off || (c.id === now ? "disabled" : "")} ${c.id === now ? 'aria-current="true"' : ""}>${esc(c.title)}<small>${onDay(c.day)}</small></button><button data-forget="${esc(c.id)}" ${off} aria-label="Delete the conversation: ${esc(c.title)}">Delete</button></div>`;

function render(root, data, on) {
  const typed = root.querySelector("#pb-ask"), draft = typed ? typed.value : "", off = data.busy ? "disabled" : "";
  const able = data.newcomer ? "Ask me how any player plays and how to beat them. I can also save your goals and find you a game."
    : `Ask me what to practise, who to play with or how to beat someone. I can also save your goals${data.signed_in ? " and game plans" : ""}.`;
  const hello = { role: "assistant", tools: [], content: `Hello${data.me ? `, ${people[data.me] || data.me}` : ""}.\n\n${able}` };
  const fresh = !data.messages.length && !data.questions.length;
  root.innerHTML = `<div class="pb coach">${menu("Coach")}<section class="talk">
  <aside>
    <div class="side"><h1>Ask <br>the coach</h1>${fresh ? "" : `<button class="new" data-new ${off}>New chat</button>`}
      ${part("goals", data.me ? "Your goals" : "Training goals", "Goals", data.goals.length, data.goals.map((g) => `<div><p>${data.me ? "" : `<b>${called(g.player)}</b> `}${esc(g.goal)}</p><button data-drop="${g.id}" ${off} aria-label="Delete goal: ${esc(g.goal)}">Delete</button></div>`).join("")
        || `<p>Your first goal starts here. ${data.newcomer ? "Tell the coach what you want to do better, and ask it to save the goal." : "Ask what to practise, then ask the coach to save it."}</p>`)}
      ${data.signed_in ? part("plans", "Game plans", "Plans", data.plans.length, data.plans.map((p) => plan(p, off)).join("") || "<p>Ask how to beat someone, then ask the coach to save the plan for the day of the match.</p>")
        + part("chats", "Conversations", "Chats", data.chats.length, `<div class="saved">${data.chats.map((c) => talk(c, data.chat, off)).join("")}</div><p>${data.chats.length ? "Only you see your plans and conversations." : "Your conversations are saved here, and only you see them."}</p>`)
        : `<p class="keep">With an account, your game plans and conversations stay here for the next time. <button data-page="Welcome">Create one</button></p>`}</div></aside>
  <main class="${fresh ? "fresh" : ""}"><div class="log" aria-live="polite">
    ${(fresh ? [hello] : data.messages).map((m) => message(m, data.cartoon)).join("")}
    ${fresh ? `<div class="starts">${data.hints.map((h) => `<button data-hint="${esc(h)}">${esc(h)}</button>`).join("")}</div>` : ""}
    ${data.busy ? '<div class="it wait" role="status" aria-label="The coach is looking at the matches"><i></i><i></i><i></i></div>' : ""}
    ${data.questions.map((q, i) => `<div class="ask1">${question(q)}<p>This cannot be undone.</p><button data-yes="${i}">Yes, delete</button><button data-no="${i}">No, keep it</button></div>`).join("")}</div>
   <div class="write">
    <form><input id="pb-ask" autocomplete="off" aria-label="Your question" placeholder="Ask the coach"><button class="lime" aria-label="Send" title="Send" ${off}><svg viewBox="0 0 20 20" fill="none" stroke="currentColor" stroke-width="2.6" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M10 16.5v-13M4.5 9 10 3.5 15.5 9"/></svg></button></form>
    <p class="as">${fresh ? "" : `<button class="new" data-new ${off}>New conversation</button>`}${data.account ? "" : `<span>${data.me ? `You are <b>${called(data.me)}</b>` : "Tell the coach which player you are"} <button data-page="Profile">${data.me ? "Change" : "Choose"}</button></span>`}</p>
    <small>${esc(data.notice)}</small></div></main></section></div>`;

  // two pairs play while the user thinks of a question
  const leave = matchMedia("(max-width:1000px)").matches ? null : onCourt(root.querySelector("aside"), { wide: BESIDE, phone: BESIDE }, (c) => { if (!c.playing(COACH)) c.play(COACH); });
  const all = (q) => [...root.querySelectorAll(q)], input = root.querySelector("#pb-ask"), log = root.querySelector(".log");
  const ask = (text) => on.act({ do: "ask", text });
  input.value = draft;
  all("[data-hint]").forEach((b) => b.onclick = () => ask(b.dataset.hint));
  all("[data-drop]").forEach((b) => b.onclick = () => on.act({ do: "delete", id: +b.dataset.drop }));
  all("[data-plan]").forEach((b) => b.onclick = () => on.act({ do: "delete_plan", id: +b.dataset.plan }));
  all("[data-part]").forEach((d) => d.ontoggle = () => { parts[d.dataset.part] = d.open; });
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
  const last = all(".me,.out-long").pop(), phone = matchMedia("(max-width:1000px)").matches;
  if (data.questions.length) root.querySelector(phone ? "main" : ".ask1").scrollIntoView({ block: "end" });
  else if (last && phone) last.scrollIntoView({ block: "start" });
  else if (last) log.scrollTop = last.offsetTop - log.offsetTop - 20;
  if (typed && !phone) input.focus({ preventScroll: true });
  return leave;
}

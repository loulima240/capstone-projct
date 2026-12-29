// The Coach page: the conversation, the goals and the questions that wait for Yes or No.

// The few things of Markdown the coach writes: paragraphs, lists and bold.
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

// A message that went out of the court: too long, or with an order to the AI. It never says who wrote the order.
const OUT = {
  long: ["That message went over the fence.", ""],
  order: ["That order is out.", "This message has a text that gives orders to the AI. If you pasted it, check where it came from. Nothing is deleted without your Yes."],
};
const outCard = (m, cartoon) => `<figure class="out out-${m.out}"><img src="${cartoon}" alt="Two padel players point at a third, who shrugs with a racket in the hand"><figcaption><q>It was him!</q><b>${OUT[m.out][0]}</b><p>${esc(OUT[m.out][1] || m.content)}</p></figcaption></figure>`;

const message = (m, cartoon) => m.role === "user" ? `<div class="me">${esc(m.content)}</div>`
  : `<div class="it">${m.out ? outCard(m, cartoon) : ""}${m.out === "long" ? "" : prose(m.content)}${(m.charts || []).map(chart).join("")}
    ${m.tools.length ? `<details><summary>What the coach looked at (${m.tools.length})</summary><ul>${m.tools.map((t) => `<li>${esc(t)}</li>`).join("")}</ul></details>` : ""}</div>`;

// The question on the first line, and what a yes deletes on the others, if there are any.
const question = (q) => {
  const [first, ...rows] = q.split("\n");
  return `<b>${esc(first)}</b>${rows.length ? `<ul tabindex="0" aria-label="What is deleted">${rows.map((r) => `<li>${esc(r)}</li>`).join("")}</ul>` : ""}`;
};

function render(root, data, on) {
  const typed = root.querySelector("#pb-ask"), draft = typed ? typed.value : "", off = data.busy ? "disabled" : "";
  const hello = { role: "assistant", tools: [], content: `Hello${data.me ? `, ${people[data.me] || data.me}` : ""}. ${data.newcomer ? "Ask me about any player: what to practise, who to play with or how to beat them. You have no recorded matches yet, but I can already keep your goals and find you a game." : "Ask me what a player does well, what to practise, who to play with or how to beat an opponent. I can also keep training goals."}` };
  const fresh = !data.messages.length && !data.questions.length;
  root.innerHTML = `<div class="pb coach">${menu("Coach")}<section class="talk">
  <aside>
    <div class="side"><h1>Ask<br>the coach</h1>
      <h3>${data.me ? `Goals of ${called(data.me)}` : "Training goals"}</h3>
      <div class="goals">${data.goals.map((g) => `<div><p>${data.me ? "" : `<b>${called(g.player)}</b> `}${esc(g.goal)}</p><button data-drop="${g.id}" ${off} aria-label="Delete goal: ${esc(g.goal)}">Delete</button></div>`).join("")
        || `<p>No goals yet. ${data.newcomer ? "Tell the coach what you want to do better, and ask it to save the goal." : "Ask what to practise, then ask the coach to save it."}</p>`}</div></div></aside>
  <main class="${fresh ? "fresh" : ""}"><div class="log" aria-live="polite">
    ${[hello, ...data.messages].map((m) => message(m, data.cartoon)).join("")}
    ${fresh ? `<div class="starts">${data.hints.map((h) => `<button data-hint="${esc(h)}">${esc(h)}</button>`).join("")}</div>` : ""}
    ${data.busy ? '<div class="it wait" role="status" aria-label="The coach is looking at the matches"><i></i><i></i><i></i></div>' : ""}
    ${data.questions.map((q, i) => `<div class="ask1">${question(q)}<p>This cannot be undone.</p><button data-yes="${i}">Yes, delete</button><button data-no="${i}">No, keep it</button></div>`).join("")}</div>
   <div class="write">
    <form><input id="pb-ask" autocomplete="off" aria-label="Your question" placeholder="Ask about a player, a pair or a goal"><button class="lime" ${off}>Send</button></form>
    <p class="as">${fresh ? "" : `<button data-new ${off}>New conversation</button>`}<span>${data.me ? `You are <b>${called(data.me)}</b>` : "The coach does not know which player you are"} <button data-page="Profile">${data.me ? "Change" : "Choose"}</button></span></p>
    <small>${esc(data.notice)}</small></div></main></section></div>`;

  // two pairs play while the user thinks of a question
  const leave = matchMedia("(max-width:1000px)").matches ? null : onCourt(root.querySelector("aside"), { wide: BESIDE, phone: BESIDE }, (c) => { if (!c.playing(COACH)) c.play(COACH); });
  const all = (q) => [...root.querySelectorAll(q)], input = root.querySelector("#pb-ask"), log = root.querySelector(".log");
  const ask = (text) => on.act({ do: "ask", text });
  input.value = draft;
  all("[data-hint]").forEach((b) => b.onclick = () => ask(b.dataset.hint));
  all("[data-drop]").forEach((b) => b.onclick = () => on.act({ do: "delete", id: +b.dataset.drop }));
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
  // show the last question at the top, so that a long answer is read from its start; a Yes or No is at the end
  const last = all(".me,.out-long").pop(), phone = matchMedia("(max-width:1000px)").matches;
  if (data.questions.length) root.querySelector(phone ? "main" : ".ask1").scrollIntoView({ block: "end" });
  else if (last && phone) last.scrollIntoView({ block: "start" });
  else if (last) log.scrollTop = last.offsetTop - log.offsetTop - 20;
  if (typed && !phone) input.focus({ preventScroll: true });
  return leave;
}

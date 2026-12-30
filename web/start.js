// The Start page has three steps for someone who just created an account. The player's card fills up with
// each choice. We only send the choices to Python in the last step, so until then they are kept in
// root.chosen. What the person already chose in the Club comes in data.saved.

const DAYS = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"], TIMES = ["morning", "afternoon", "evening"];
const SIDES = { left: "Left side", right: "Right side", both: "Both sides" };
const MOODS = { friendly: "Friendly", competitive: "Competitive", training: "Training" };
const OPENS = [
  ["club", "Find a game", "Open one, or take a seat in the club."],
  ["coach", "Train with the coach", "Ask what to practise, and keep your goals."],
  ["results", "Keep my scores", "From a photo of the score sheet."],
  ["players", "See how others play", "Their best shots and who they win with."],
];

const smallWeek = (me) => `<div class="mini7" aria-hidden="true">${TIMES.map((time) => DAYS.map((day) => `<i class="${me.free.includes(`${day} ${time}`) ? "on" : ""}"></i>`).join("")).join("")}</div>`;
const inWords = (me) => cap([me.side && SIDES[me.side], me.mood && `${MOODS[me.mood].toLowerCase()} games`].filter(Boolean).join(", ") || "Your side of the court");
const initials = (name) => { const words = name.trim().split(/\s+/); return esc((words[0][0] + (words[1] ? words.at(-1)[0] : "")).toUpperCase()); };

const bigCard = (me) => `<div class="holder"><div class="card"><div class="face">
  <svg viewBox="0 0 400 560" aria-hidden="true" fill="none" stroke="#fff" stroke-opacity=".2" stroke-width="3"><path d="M40 -20V580M360 -20V580M40 130H360M200 130V430M40 430H360"/></svg>
  <div class="r"><b>New</b><span>in the club</span></div><i class="pball"></i><strong class="long ${me.name.length > 18 ? "tight" : ""}">${esc(me.name)}</strong><em>${inWords(me)}</em>${smallWeek(me)}</div></div></div>`;
const smallCard = (me) => `<div class="strip"><i class="who">${initials(me.name)}</i><div><b>${esc(me.name)}</b><small>${inWords(me)}</small></div>${smallWeek(me)}</div>`;

const chips = (name, choices, chosen) => `<div class="chips" role="group">${Object.entries(choices).map(([value, text]) => `<button data-set="${name}" data-value="${value}" aria-pressed="${value === chosen}">${text}</button>`).join("")}</div>`;
const half = (me, side) => {
  const here = me.side === side || me.side === "both";
  return `<button data-set="side" data-value="${side}" aria-pressed="${here}"><i class="who">${here ? initials(me.name) : "+"}</i>${cap(side)}</button>`;
};

const KEPT = "This is what you chose in the Club just now. Change it if you like, or go on.";

const STEPS = [
  (me) => `<h1 tabindex="-1">Take your side.</h1><p class="say">${me.saved.side ? KEPT : "Tap where you play. The net is in front of you."}</p>
    <div class="half"><hr>${half(me, "left")}${half(me, "right")}</div>
    <div class="sideby"><div><h3>Or</h3>${chips("side", { both: "I play both" }, me.side)}</div><div><h3>You like games that are</h3>${chips("mood", MOODS, me.mood)}</div></div>`,
  (me) => `<h1 tabindex="-1">When do you usually play?</h1><p class="say">${me.saved.free?.length ? KEPT : "Tap the times that usually suit you. The others see them on your card in Club, and you can change them there."}</p>
    <div class="week" role="group" aria-label="When you can play"><span></span>${DAYS.map((day) => `<b>${day}</b>`).join("")}${TIMES.map((time) => `<b>${cap(time)}</b>${DAYS.map((day) => `<button data-slot="${day} ${time}" aria-pressed="${me.free.includes(`${day} ${time}`)}" aria-label="${day} ${time}"></button>`).join("")}`).join("")}</div>`,
  () => `<h1 tabindex="-1">What comes first?</h1><p class="say">Choose one, and we show you how it works. Or go to the home page, and everything stays in the menu.</p>
    <div class="wants">${OPENS.map(([page, title, text]) => `<button data-first="${page}"><b>${title}</b>${text}</button>`).join("")}</div>`,
];

function render(root, data, on) {
  const { side = null, mood = null, free = [] } = data.saved;
  const me = root.chosen ??= { step: 0, side, mood, free, saved: data.saved };
  me.name = people[data.me] || data.me;
  const all = (q) => root.querySelectorAll(q);

  const draw = (focus) => {
    root.innerHTML = `<div class="pb start"><header><div class="logo"><i></i>PadelBuddy</div>
      <div class="dots3" role="img" aria-label="Step ${me.step + 1} of 3">${STEPS.map((_, i) => `<i class="${i <= me.step ? "on" : ""}"></i>`).join("")}</div>${me.step < 2 ? '<button class="plainb" data-skip>Skip</button>' : ""}</header>
      <main>${STEPS[me.step](me)}${smallCard(me)}</main>${bigCard(me)}
      <footer>${me.step ? '<button class="next" data-go="-1">Back</button>' : ""}${me.step < 2 ? '<button class="lime" data-go="1">Next</button>' : '<button class="next" data-first="home">Just take me to the site</button>'}</footer></div>`;
    all("[data-set]").forEach((b) => b.onclick = () => { me[b.dataset.set] = b.dataset.value; draw(`[data-value="${b.dataset.value}"]`); });
    all("[data-slot]").forEach((b) => b.onclick = () => {
      const slot = b.dataset.slot;
      me.free = me.free.includes(slot) ? me.free.filter((s) => s !== slot) : [...me.free, slot];
      draw(`[data-slot="${slot}"]`);
    });
    all("[data-go]").forEach((b) => b.onclick = () => { me.step += Number(b.dataset.go); draw("h1"); root.scrollIntoView(); });
    all("[data-first]").forEach((b) => b.onclick = () => {
      chooseTour(cap(b.dataset.first));  // Home has no tour, so there it only stops the help from opening by itself
      on.act({ do: "start", side: me.side, mood: me.mood, free: me.free, page: b.dataset.first });
    });
    root.querySelector("[data-skip]")?.addEventListener("click", () => on.act({ do: "skip" }));
    if (focus) root.querySelector(focus).focus();  // the keyboard stays where it was
  };
  draw();
}

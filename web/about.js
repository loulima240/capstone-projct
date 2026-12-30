// The About page: the purpose, how to start, what to keep in mind, how it works, the team and the partners.

// Each question comes with the phone in the same place of PHONES, in pages/about.py.
const WHY = [
  ["Where can I win more points?", "Every shot of a match has a place on the court and a result. Together they show what works and what to work on."],
  ["What should I practise?", "The coach looks up your numbers before it answers, and keeps the goals you agree on."],
  ["Who should I play with?", "See the partners you win most with, and who is free at the same time as you."],
];
const STEPS = [  // the first step is for people with an account, and NEW is for people without one
  ["Profile", "Say who you are", "Choose your name, and the other pages open on you."],
  ["Players", "Look at your game", "See your strong shots, what to practise next, and your best partner."],
  ["Coach", "Ask what to practise", "Write as you would to a coach. Ask for a plan against an opponent too."],
  ["Club", "Find a game", "Join an open game, or mark when you can play."],
  ["Results", "Bring your results", "Take a photo of the score sheet, check what was read and save it."],
];
const NEW = ["Welcome", "Create your account", "Your games, goals and results stay in your name. You can also look around without one."];
const KNOW = [
  ["You can start today.", "Club and Results are ready for you. The numbers and the court pictures come with your recorded matches."],
  ["The coach is an AI.", "It takes the numbers from the matches, but it can still be wrong. Use it to prepare, not as the last word."],
  ["Nothing is saved from a photo before you confirm.", "You see the scores first and can correct them."],
];
const HOW = [
  ["Our code<br>counts.", "It goes through every recorded shot, and works out what you do well and where there are more points to win."],
  ["The coach<br>explains.", "It looks up the numbers it needs, and tells you in plain words what they mean for your game."],
  ["You see it<br>on a court.", "Your shots appear in the place where you hit them, and you can watch the longest rallies of a match again."],
];
const US = [
  ["The same degree", "We are both finishing the Bachelor's Degree in Data Science at NOVA IMS, in Lisbon."],
  ["The same town", "We are both from Cascais, on the coast near Lisbon."],
  ["One final project", "PadelBuddy is our end-of-degree project, from 2026-2027. We had to build an app with an AI assistant that people can really use, and we chose padel."],
];
// The rally at the top is only to show the game. Each shot is [figure, shot, x, z] in metres, as in
// home.js.
const RALLY = [{ winner: true, shots: [[1, "serve", -1.8, 7.6], [3, "forehand", 2.6, -8.2], [1, "backhand_volley", -1.6, 2.6], [2, "backhand_lob", -2.8, -8.6], [0, "forehand", 2.8, 8.4], [3, "forehand_volley", 2, -2.6], [1, "backhand_lob", -3, 8.6], [3, "overhead", 1.8, -4.2], [0, "smash", 1.8, 3.6]] }];

const three = (parts) => parts.map(([title, text]) => `<div><h3>${title}</h3><p>${text}</p></div>`).join("");

// The logos move to the left and come back on the right. They are drawn 8 times, enough for a wide screen, and
// style.css moves them by half of that, so the end looks like the start. Only the first time is read out loud.
const logos = (partners) => Array.from({ length: 8 }, (_, i) => partners.map((p) =>
  `<a href="${esc(p.site)}" target="_blank" rel="noopener" ${i ? 'aria-hidden="true" tabindex="-1"' : ""}><img src="${p.logo}" alt="${p.symbol ? "" : esc(p.name)}">${p.symbol ? `<b>${esc(p.name)}</b>` : ""}</a>`).join("")).join("");

function render(root, data) {
  root.innerHTML = `<div class="pb about1"><section class="hero home">${menu("About")}
    <div class="front"><h1>Know your<br>own game</h1>
      <p>The score says who won. PadelBuddy helps you see why, and what to do about it.</p>
      <div class="go"><button class="lime" data-start>How to start</button><button class="next" data-team>Who we are</button></div></div>
    ${court3d()}</section>
  ${data.partners.length ? `<section class="helpers"><h2>In partnership with</h2>
    <div class="belt"><div>${logos(data.partners)}</div></div></section>` : ""}
  <section class="lines"><div class="in" data-in><h2>Three questions after every match.</h2>
    <div class="withapp turning"><div><div class="whys" aria-live="off">${three(WHY)}</div>
      <div class="pips" role="group" aria-label="The three questions">${WHY.map(([title]) => `<button aria-label="${title}"><i></i></button>`).join("")}</div></div>
      <div class="phones">${data.phones.map((p) => `<img src="${p.url}" alt="${esc(p.shows)}" width="520" height="1125">`).join("")}</div></div></div></section>
  <section class="more" id="start" tabindex="-1"><div class="in" data-in><h2>How to start.</h2>
    <ol class="path">${(signedIn ? STEPS : [NEW, ...STEPS.slice(1)]).map(([page, title, text], i) => `<li><button data-page="${page}"><i>${i + 1}</i><b>${title}</b><span>${text}</span><em>${page === "Welcome" ? "Join" : `Open ${page}`}</em></button></li>`).join("")}</ol>
    <div class="know">${three(KNOW)}</div></div></section>
  <section class="lines" id="how"><div class="in" data-in><h2>How it works.</h2><div class="trio">${three(HOW)}</div></div></section>
  <section class="mates" id="team" tabindex="-1"><div class="in" data-in><h2>The pair behind it.</h2>
    <div class="big duo">Afonso Lince<br><span>+</span> Lourenço Lima</div>
    <div class="know">${three(US)}</div></div></section>
  ${footer()}</div>`;
  const hero = root.querySelector(".hero"), watch = new ResizeObserver(turnable(hero, 28));
  watch.observe(root);
  const slide = (button, id) => root.querySelector(button).onclick = () => {
    const part = root.querySelector(id);
    part.scrollIntoView({ behavior: calm ? "auto" : "smooth" });
    part.focus({ preventScroll: true });
  };
  // One question at a time, and the phones turn until the one of that question is in front. The bar under the
  // question fills up (style.css), and when it is full the next question comes. With the pointer over it, it
  // waits, and after a click it stops. The bar has no animation for people who asked for less movement.
  const turning = root.querySelector(".turning"), questions = [...turning.querySelectorAll(".whys>div")];
  const pips = [...turning.querySelectorAll(".pips button")], phones = [...turning.querySelectorAll(".phones img")];
  const ask = (now) => {
    questions.forEach((q, i) => { q.classList.toggle("here", i === now); q.setAttribute("aria-hidden", i !== now); });
    pips.forEach((b, i) => b.setAttribute("aria-pressed", i === now));
    phones.forEach((p, i) => { p.dataset.place = ["front", "right", "left"][(i - now + 3) % 3]; });
  };
  const choose = (i) => { turning.classList.add("chosen"); ask(i); };
  pips.forEach((b, i) => {
    b.onclick = () => choose(i);
    b.firstChild.onanimationend = () => ask((i + 1) % 3);
  });
  phones.forEach((p, i) => p.onclick = () => choose(i));
  ask(0);
  slide("[data-start]", "#start");
  slide("[data-team]", "#team");
  const leave = onCourt(hero, { wide: { turn: -32, tilt: 24, away: 36, x: .2, y: .01 }, phone: { turn: -28, tilt: 38, away: 60, x: 0, y: -.15 } }, (c) => c.play(RALLY));
  return () => { watch.disconnect(); leave(); };
}

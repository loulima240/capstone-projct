// The Welcome page, with what a new player can do from the first day. The window to create the account is
// in account.js.

// Two rallies, only to show the game. Each shot is [figure, shot, x, z] in metres.
const OPENING = [
  { winner: true, shots: [[0, "serve", 1.8, 7.4], [2, "backhand_lob", -2.8, -8.4], [0, "overhead", 1.2, 4.6], [3, "backhand", 3, -8], [1, "forehand_volley", -2, 2.6], [2, "forehand", -2.4, -8.6], [1, "backhand_volley", -1.6, 2.4], [3, "forehand_lob", 2.6, -7.8], [0, "smash", 1.4, 4]] },
  { winner: true, shots: [[2, "serve", -1.8, -7.4], [1, "forehand", -2.6, 8.4], [2, "forehand_volley", -1.6, -2.6], [0, "backhand_lob", 2.8, 8.2], [3, "overhead", 1.8, -4.4], [1, "backhand", -3, 8], [3, "forehand_volley", 2, -2.4]] },
];

const LATER = ["Where on the court you hit each shot", "What to practise next, compared with the other players", "Who you win with, and against whom", "Your longest rallies, played again in 3D"];

function render(root, data, on) {
  const open = root.querySelector("dialog.account");
  if (open) {  // the form got an answer, so we keep what was written
    root.querySelector(".pb").classList.remove("going");
    open.answer(data.problem);
    return;
  }
  root.innerHTML = `<div class="pb welcome"><section class="hero home">${menu("Welcome")}
    <div class="front"><h1>Get in<br>the game</h1><p>Find people to play with today. When your matches are recorded, see how you really play.</p>
      <div class="go"><button class="lime" data-new>Create your account</button><button class="next" data-old>Sign in</button></div>
      <button class="plainb look" data-page="Home">Look around first</button></div>
    ${court3d('</div><div class="ball"><i></i></div><div>')}</section>
  <section class="begin"><div class="in"><h2 data-in>Start before your first recorded match.</h2>
    <div class="firsts">${START.map(([page, title, text]) => `<button data-page="${page}" data-in><h3>${title}</h3><p>${text}</p><em>See the ${page === "Club" ? "club" : page === "Coach" ? "coach" : "results"}</em></button>`).join("")}</div></div></section>
  <section class="later"><div class="in" data-in><div><h2>Then the court shows you what you missed.</h2><p class="lead-in">With recorded matches, your page fills with numbers. See what it looks like for a player who has them.</p>
      <button class="dark" data-page="Players">Open a player's page</button></div>
    <ul>${LATER.map((text) => `<li>${text}</li>`).join("")}</ul></div></section>
  <section class="ask joinin"><div class="in" data-in><h2>There is a seat for you.</h2><button class="lime" data-new>Create your account</button></div></section>${footer()}</div>`;
  root.querySelectorAll("[data-new]").forEach((b) => b.onclick = () => accountWindow(root, on, true, data.google));
  root.querySelector("[data-old]").onclick = () => accountWindow(root, on, false, data.google);
  const hero = root.querySelector(".hero"), watch = new ResizeObserver(turnable(hero));
  watch.observe(root);
  const leave = onCourt(hero, { wide: { turn: -38, tilt: 24, away: 33, x: .2, y: .02 }, phone: { turn: -32, tilt: 38, away: 60, x: 0, y: -.15 } }, (c) => c.play(OPENING));
  return () => { watch.disconnect(); leave(); };
}

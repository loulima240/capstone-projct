// The Welcome page: what a new player can do from the first day, and the window to create the account or sign
// in. While the name is typed, it appears on the player's card.

// two rallies, only to show the game: [figure, shot, x, z] in metres
const OPENING = [
  { winner: true, shots: [[0, "serve", 1.8, 7.4], [2, "backhand_lob", -2.8, -8.4], [0, "overhead", 1.2, 4.6], [3, "backhand", 3, -8], [1, "forehand_volley", -2, 2.6], [2, "forehand", -2.4, -8.6], [1, "backhand_volley", -1.6, 2.4], [3, "forehand_lob", 2.6, -7.8], [0, "smash", 1.4, 4]] },
  { winner: true, shots: [[2, "serve", -1.8, -7.4], [1, "forehand", -2.6, 8.4], [2, "forehand_volley", -1.6, -2.6], [0, "backhand_lob", 2.8, 8.2], [3, "overhead", 1.8, -4.4], [1, "backhand", -3, 8], [3, "forehand_volley", 2, -2.4]] },
];

const START = [
  ["Club", "Find your four", "Say when you can play, see who is free with you and take a seat in an open game."],
  ["Coach", "Set a goal", "Ask what a good player does, save your training goals and come back to them."],
  ["Results", "Keep your scores", "Take a photo of the score sheet. It is read for you, and you say what to save."],
];
const LATER = ["Where on the court you hit each shot", "What to practise next, compared with the other players", "Who you win with, and against whom", "Your longest rallies, played again in 3D"];

const playerCard = () => `<div class="holder"><div class="card"><div class="face">
  <svg viewBox="0 0 400 560" aria-hidden="true" fill="none" stroke="#fff" stroke-opacity=".2" stroke-width="3"><path d="M40 -20V580M360 -20V580M40 130H360M200 130V430M40 430H360"/></svg>
  <div class="r"><b>New</b><span>in the club</span></div><i class="pball"></i><strong class="long" id="pb-named">Your name</strong><em>Ready for the first match</em></div></div></div>`;

const GOOGLE = '<svg viewBox="0 0 48 48" aria-hidden="true"><path fill="#4285f4" d="M45 24.5c0-1.6-.1-2.8-.4-4H24v7.500h12c-.2 2-1.5 5-4.4 7l6.8 5.200C42.5 36.5 45 31 45 24.500z"/><path fill="#34a853" d="M24 46c5.9 0 10.9-2 14.5-5.300l-6.9-5.400c-1.8 1.3-4.3 2.2-7.6 2.2-5.8 0-10.7-3.8-12.5-9.100l-7.1 5.500C8 41 15.4 46 24 46z"/><path fill="#fbbc05" d="M11.5 28.400a13.6 13.6 0 0 1 0-8.700l-7.1-5.600a22 22 0 0 0 0 19.800z"/><path fill="#ea4335" d="M24 10.600c4.1 0 6.9 1.8 8.5 3.300l6.2-6C34.9 4.2 29.9 2 24 2 15.4 2 8 7 4.4 14.100l7.1 5.600c1.8-5.3 6.7-9.1 12.5-9.100z"/></svg>';

// The four windows: the title, the button and what they ask Python to do.
const WINDOWS = {
  sign_up: ["Create your account", "Create account"],
  sign_in: ["Welcome back", "Sign in"],
  send_code: ["A new password", "Email me a code"],
  use_code: ["Look at your email", "Save and sign in"],
};

// A window with a form. It stays open until Python answers: with what is wrong, or with another page.
function accountWindow(root, on, what, data, email = "") {
  const [title, button] = WINDOWS[what], isNew = what === "sign_up", first = isNew || what === "sign_in";
  const box = Object.assign(document.createElement("dialog"), { className: "finder sheet2 account" });
  const field = (label, rest) => `<label>${label}<input ${rest} required></label>`;
  const forgot = data.emails ? '<p class="other"><button type="button" class="plainb" data-to="send_code">Forgot your password?</button></p>'
    : data.google ? "<small>Forgot your password? If this email has a Google account, choose Continue with Google. Then choose a new password in Profile.</small>" : "";
  box.setAttribute("aria-labelledby", "pb-account");
  box.innerHTML = `<div class="${isNew ? "sides" : "one"}"><form><h2 id="pb-account">${title}</h2>
    ${first && data.google ? `<button type="button" class="google">${GOOGLE}Continue with Google</button><p class="or">or with your email</p>` : ""}
    ${what === "send_code" ? '<p class="or">We send a code to the email of your account. With it, you choose another password.</p>' : ""}
    ${what === "use_code" ? `<p class="or">If ${esc(email)} has an account, the code arrives in a minute. Look in the spam too. It works for 15 minutes.</p>` : ""}
    ${isNew ? field("Your name", 'name="name" minlength="3" maxlength="40" autocomplete="name"') : ""}
    ${field("Email", `name="email" type="email" maxlength="200" autocomplete="username" value="${esc(email)}" ${what === "use_code" ? "readonly" : ""}`)}
    ${what === "use_code" ? field("Code", 'name="code" maxlength="12" autocomplete="one-time-code" autocapitalize="characters" spellcheck="false" placeholder="ABCD-2345"') : ""}
    ${what === "send_code" ? "" : what === "sign_in" ? secretField("password", "Password", "current") : secretField("password", `${isNew ? "Password" : "New password"}, 8 characters or more`, "new")}
    <p class="wrong" role="alert"></p>
    <div class="does"><button class="lime">${button}</button><button type="button" class="shut">Close</button></div>
    ${what === "sign_in" ? forgot : ""}
    ${what === "use_code" ? '<p class="other">Nothing arrived after five minutes? <button type="button" class="plainb" data-to="send_code">Ask again</button></p>'
      : `<p class="other">${isNew ? "Already have an account?" : first ? "New here?" : "Remembered it?"} <button type="button" class="plainb" data-to="${what === "sign_in" ? "sign_up" : "sign_in"}">${what === "sign_in" ? "Create an account" : "Sign in"}</button></p>`}
    ${isNew ? `<small>Others see your name, never your email.${data.emails ? "" : " We do not send emails, so keep your password safe."}</small>` : ""}
    ${first ? '<small><button type="button" class="plainb private">What we keep about you, and why</button></small>' : ""}</form>${isNew ? playerCard() : ""}</div>`;
  root.querySelector(".pb").append(box);
  const form = box.querySelector("form"), named = box.querySelector("#pb-named"), send = form.querySelector(".lime");
  if (named) form.elements.name.oninput = (e) => { named.textContent = e.target.value.trim() || "Your name"; };
  const change = (to) => { box.close(); accountWindow(root, on, to, data, form.elements.email.value); };
  form.onsubmit = (e) => {
    e.preventDefault();
    if (send.disabled) return;
    send.disabled = true;
    send.textContent = "One moment...";
    box.querySelector(".wrong").textContent = "";
    on.act({ do: what, ...Object.fromEntries(new FormData(form)) });
  };
  box.answer = ({ problem, sent }) => {
    send.disabled = false;
    send.textContent = button;
    box.querySelector(".wrong").textContent = problem || "";
    if (sent && what === "send_code") change("use_code");
  };
  seeing(box);
  box.querySelector(".google")?.addEventListener("click", () => on.act({ do: "google" }));
  box.querySelector(".private")?.addEventListener("click", () => on.page("Privacy"));
  box.querySelector(".shut").onclick = () => box.close();
  box.querySelectorAll("[data-to]").forEach((b) => b.onclick = () => change(b.dataset.to));
  box.onclose = () => box.remove();
  box.showModal();
  if (what === "use_code") form.elements.code.focus();
}

function render(root, data, on) {
  const open = root.querySelector("dialog.account");
  if (open) {  // the answer to the form: what was written stays
    root.querySelector(".pb").classList.remove("going");
    open.answer(data);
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
  root.querySelectorAll("[data-new]").forEach((b) => b.onclick = () => accountWindow(root, on, "sign_up", data));
  root.querySelector("[data-old]").onclick = () => accountWindow(root, on, "sign_in", data);
  const hero = root.querySelector(".hero"), watch = new ResizeObserver(turnable(hero));
  watch.observe(root);
  const leave = onCourt(hero, { wide: { turn: -38, tilt: 24, away: 33, x: .2, y: .02 }, phone: { turn: -32, tilt: 38, away: 60, x: 0, y: -.15 } }, (c) => c.play(OPENING));
  return () => { watch.disconnect(); leave(); };
}

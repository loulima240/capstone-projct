// The window to create an account or sign in, for the Welcome page and for people who open a friend's
// link. While the person types the name, it appears on the player's card.

// what a new player can do from the first day: [page, title, text]
const START = [
  ["Club", "Find your four", "Say when you can play, see who is free with you and take a seat in an open game."],
  ["Coach", "Set a goal", "Ask what a good player does, save your training goals and come back to them."],
  ["Results", "Keep your scores", "Take a photo of the score sheet. It is read for you, and you say what to save."],
];

const playerCard = () => `<div class="holder"><div class="card"><div class="face">
  <svg viewBox="0 0 400 560" aria-hidden="true" fill="none" stroke="#fff" stroke-opacity=".2" stroke-width="3"><path d="M40 -20V580M360 -20V580M40 130H360M200 130V430M40 430H360"/></svg>
  <div class="r"><b>New</b><span>in the club</span></div><i class="pball"></i><strong class="long" id="pb-named">Your name</strong><em>Ready for the first match</em></div></div></div>`;

const GOOGLE = '<svg viewBox="0 0 48 48" aria-hidden="true"><path fill="#4285f4" d="M45 24.5c0-1.6-.1-2.8-.4-4H24v7.500h12c-.2 2-1.5 5-4.4 7l6.8 5.200C42.5 36.5 45 31 45 24.500z"/><path fill="#34a853" d="M24 46c5.9 0 10.9-2 14.5-5.300l-6.9-5.400c-1.8 1.3-4.3 2.2-7.6 2.2-5.8 0-10.7-3.8-12.5-9.100l-7.1 5.500C8 41 15.4 46 24 46z"/><path fill="#fbbc05" d="M11.5 28.400a13.6 13.6 0 0 1 0-8.700l-7.1-5.600a22 22 0 0 0 0 19.800z"/><path fill="#ea4335" d="M24 10.600c4.1 0 6.9 1.8 8.5 3.300l6.2-6C34.9 4.2 29.9 2 24 2 15.4 2 8 7 4.4 14.100l7.1 5.600c1.8-5.3 6.7-9.1 12.5-9.100z"/></svg>';

// The box to accept the terms, also on the page Agree. The links open in a new tab, so that the form stays.
const agreeBox = `<label class="agreed"><input type="checkbox" name="agree" value="yes" required><span>I have read the <a href="/privacy" target="_blank">Privacy page</a> and I accept the <a href="/terms" target="_blank">terms of use</a>.</span></label>`;

// The window with the form. It stays open until Python answers with an error or opens another page.
function accountWindow(root, on, isNew, google) {
  const box = Object.assign(document.createElement("dialog"), { className: "finder sheet2 account" });
  const field = (label, rest) => `<label>${label}<input ${rest} required></label>`;
  box.setAttribute("aria-labelledby", "pb-account");
  box.innerHTML = `<div class="${isNew ? "sides" : "one"}"><form><h2 id="pb-account">${isNew ? "Create your account" : "Welcome back"}</h2>
    ${google ? `<button type="button" class="google">${GOOGLE}Continue with Google</button><p class="or">or with your email</p>` : ""}
    ${isNew ? field("Your name", 'name="name" minlength="3" maxlength="40" autocomplete="name"') : ""}
    ${field("Email", 'name="email" type="email" maxlength="200" autocomplete="username"')}
    ${field(isNew ? "Password, 8 characters or more" : "Password", `name="password" type="password" minlength="8" maxlength="100" autocomplete="${isNew ? "new" : "current"}-password"`)}
    ${isNew ? agreeBox : ""}
    <p class="wrong" role="alert"></p>
    <div class="does"><button class="lime">${isNew ? "Create account" : "Sign in"}</button><button type="button" class="shut">Close</button></div>
    <p class="other">${isNew ? "Already have an account?" : "New here?"} <button type="button" class="plainb">${isNew ? "Sign in" : "Create an account"}</button></p>
    ${isNew ? "<small>Others see your name, never your email. We do not send emails, so keep your password safe: it cannot be recovered yet.</small>" : ""}
    ${isNew ? "" : '<small><button type="button" class="plainb private">What we keep about you, and why</button></small>'}</form>${isNew ? playerCard() : ""}</div>`;
  root.querySelector(".pb").append(box);
  const form = box.querySelector("form"), named = box.querySelector("#pb-named");
  if (named) form.elements.name.oninput = (e) => { named.textContent = e.target.value.trim() || "Your name"; };
  form.onsubmit = (e) => {
    e.preventDefault();
    const send = form.querySelector(".lime");
    if (send.disabled) return;
    send.disabled = true;
    send.textContent = "One moment...";
    box.querySelector(".wrong").textContent = "";
    on.act({ do: isNew ? "sign_up" : "sign_in", ...Object.fromEntries(new FormData(form)) });
  };
  box.answer = (problem) => {
    const send = form.querySelector(".lime");
    send.disabled = false;
    send.textContent = isNew ? "Create account" : "Sign in";
    box.querySelector(".wrong").textContent = problem || "";
  };
  box.querySelector(".google")?.addEventListener("click", () => on.act({ do: "google" }));
  box.querySelector(".private")?.addEventListener("click", () => on.page("Privacy"));
  box.querySelector(".shut").onclick = () => box.close();
  box.querySelector(".other button").onclick = () => { box.close(); accountWindow(root, on, !isNew, google); };
  box.onclose = () => box.remove();
  box.showModal();
}

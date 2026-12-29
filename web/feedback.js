// The page to report a problem or give an idea. `written` comes back from Python: what was sent, or what is wrong.
// Welcome is the name of a page in the code, and the site never shows it: the list says what the page is for.

const KINDS = [["problem", "Something is broken"], ["idea", "I have an idea"]];
const ASKS = { problem: ["What happened?", "What did you do, and what did you expect to see?"], idea: ["What is your idea?", "What would you like the site to do?"] };

function render(root, data, on) {
  const w = data.written, kind = w.kind || "problem";
  const form = `<form><div class="chips" role="group" aria-label="What is it about">${KINDS.map(([k, text]) => `<button type="button" data-kind="${k}" aria-pressed="${k === kind}">${text}</button>`).join("")}</div>
    <label>Where<select name="place">${data.places.map((p) => `<option value="${esc(p)}" ${p === w.place ? "selected" : ""}>${p === "Welcome" ? "Sign up or sign in" : esc(p)}</option>`).join("")}</select></label>
    <label><span class="asked"></span><textarea name="text" rows="4" minlength="5" maxlength="${data.max}" required>${esc(w.text || "")}</textarea></label>
    <p class="bad" role="alert">${esc(w.problem || "")}</p>
    <button class="dark">Send</button>
    <p class="mind">We do not save who you are, so we cannot answer. Please leave out names and other personal details. <button type="button" class="plainb" data-page="Privacy">Privacy</button></p></form>`;
  const thanks = `<div role="status"><h2>Thank you. We have it.</h2><p>Only our team reads what you wrote.</p>
    <button class="dark" data-again>Write another</button></div>`;
  root.innerHTML = `<div class="pb feedback"><section class="lines intro">${menu("Feedback")}<div class="in"><h1>Tell us what<br>went wrong</h1>
    <p>Found something broken, or thought of something better? Write it here. You do not need an account.</p></div></section>
    <section class="more"><div class="in">${w.sent ? thanks : form}</div></section>${footer()}</div>`;

  if (w.sent) { root.querySelector("[data-again]").onclick = () => on.act({ do: "again" }); return; }
  const box = root.querySelector("form"), kinds = [...box.querySelectorAll("[data-kind]")];
  const choose = (chosen) => {
    kinds.forEach((b) => b.setAttribute("aria-pressed", b.dataset.kind === chosen));
    [box.querySelector(".asked").textContent, box.elements.text.placeholder] = ASKS[chosen];
  };
  kinds.forEach((b) => b.onclick = () => choose(b.dataset.kind));
  choose(kind);
  box.onsubmit = (e) => {
    e.preventDefault();
    box.querySelector(".dark").disabled = true;  // one click, one report
    const { place, text } = Object.fromEntries(new FormData(box));
    on.act({ do: "send", kind: box.querySelector("[aria-pressed=true]").dataset.kind, place, text });
  };
}

// The window to report a problem or give an idea. It is a separate component, over the page. Any button
// with data-report sends "pb-report" to the document, and this file opens the window. If it is closed,
// the text stays there. Python answers in `answer`, with the number of the report and what is wrong, if
// there is something.

const KINDS = { problem: ["Something is broken", "What happened?", "What did you do, and what did you expect to see?"],
  idea: ["I have an idea", "What is your idea?", "What would you like the site to do?"] };
// The site never shows the names Welcome, Friend and Agree, so the list says what those pages are for.
const SAID = { Welcome: "Sign up or sign in", Friend: "The link of a friend", Agree: "Accept the terms" };
const option = (p) => `<option value="${p}">${SAID[p] || p}</option>`;

function create(data) {
  const box = Object.assign(document.createElement("dialog"), { className: "pb report" });
  box.setAttribute("aria-labelledby", "pb-report");
  box.innerHTML = `<form><h2 id="pb-report">Report a problem</h2>
      <div class="chips" role="group" aria-label="What is it about">${Object.entries(KINDS).map(([k, [text]]) => `<button type="button" data-kind="${k}">${text}</button>`).join("")}</div>
      <label><span class="asked"></span><textarea name="text" rows="4" minlength="5" maxlength="${data.max}" required></textarea></label>
      <label>Where<select name="place">${data.places.map(option).join("")}</select></label>
      <p class="bad" role="alert"></p>
      <div class="last"><p class="mind">We do not save who you are, so we cannot answer. Please leave out names and other personal details. <a href="/privacy" target="_blank">Privacy</a></p>
      <div class="does"><button type="button" class="shut">Cancel</button><button class="lime">Send</button></div></div></form>
    <div class="thanks" role="status" hidden><h2>Thank you. We have it.</h2><p>Only our team reads what you wrote.</p><button class="lime" data-close>Close</button></div>
    <button class="cross" aria-label="Close"><svg viewBox="0 0 20 20" fill="none" stroke="currentColor" stroke-width="2.6" stroke-linecap="round" aria-hidden="true"><path d="m4 4 12 12M16 4 4 16"/></svg></button>`;
  const $ = (q) => box.querySelector(q), form = $("form"), send = $("form .lime");

  const choose = (kind) => {
    box.kind = kind;
    box.querySelectorAll("[data-kind]").forEach((b) => b.setAttribute("aria-pressed", b.dataset.kind === kind));
    [, $(".asked").textContent, form.elements.text.placeholder] = KINDS[kind];
  };
  box.querySelectorAll("[data-kind]").forEach((b) => b.onclick = () => choose(b.dataset.kind));
  const waiting = (yes) => { send.disabled = yes; send.textContent = yes ? "Sending..." : "Send"; };

  box.open_ = () => {
    if (box.open) return;
    if (form.hidden || !form.elements.text.value) {  // a new report, about this page
      form.reset();
      choose("problem");
      form.elements.place.value = box.data.place;
      $(".bad").textContent = "";
      form.hidden = false;
      $(".thanks").hidden = true;
    }
    box.showModal();
    form.elements.text.focus();
  };
  box.answer = (answer) => {
    if (!box.number || answer?.number !== box.number) return;  // the answer to another report
    box.number = null;
    waiting(false);
    $(".bad").textContent = answer.problem || "";
    form.hidden = !answer.problem;
    $(".thanks").hidden = !!answer.problem;
    if (!answer.problem) $("[data-close]").focus();
  };
  form.onsubmit = (e) => {
    e.preventDefault();
    if (box.number) return;  // one click sends only one report
    box.number = Date.now();
    waiting(true);
    $(".bad").textContent = "";
    box.send({ number: box.number, kind: box.kind, place: form.elements.place.value, text: form.elements.text.value });
  };
  box.querySelectorAll(".shut,.cross,[data-close]").forEach((b) => b.onclick = () => box.close());
  box.onclick = (e) => { if (e.target === box) box.close(); };  // outside the window
  box.onkeydown = (e) => e.stopPropagation();  // so that / doesn't open the list of players
  return box;
}

export default function ({ data, parentElement, setTriggerValue }) {
  let box = parentElement.querySelector("dialog");
  if (!box) { box = create(data); parentElement.append(box); }
  box.data = data;
  box.send = (report) => setTriggerValue("report", report);
  box.answer(data.answer);
  document.addEventListener("pb-report", box.open_);
  return () => document.removeEventListener("pb-report", box.open_);
}

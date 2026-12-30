// The page that opens with a friend's link. It shows who sent the invitation and one button to say yes.
// Someone without an account creates it here (account.js), and then the two are friends. The button of a new
// account opens Home, which sends them to the first steps.
function render(root, data, on) {
  const open = root.querySelector("dialog.account");
  if (open && !data.me) {  // the form got an answer, so we keep what was written
    root.querySelector(".pb").classList.remove("going");
    open.answer(data.problem);
    return;
  }
  const name = called(data.host || ""), first = name.split(" ")[0], club = data.new ? '<button class="dark" data-page="Home">Set up my card</button>' : '<button class="dark" data-page="Club">Open the Club</button>';
  const [title, text, buttons] = {
    ask: [`Play padel<br>with ${first}`, `${name} invited you to PadelBuddy. ${data.me ? "Say yes" : "Create your account"} and you are friends: you see when the other is online and plan games together.`,
      data.me ? '<button class="dark" data-yes>Be friends</button>' : `<button class="dark" data-new>Join ${first}</button><button class="next" data-old>I have an account</button>`],
    friends: [`You and ${first}<br>are friends`, `${data.new ? "Say" : "In the Club, say"} where you play and when, so that ${first} can find a time for you both.`, club],
    own: ["This link<br>is yours", "Send it to the people you play with. When they open it and join, you are friends here too.", club],
    old: ["This link<br>has ended", "A link works for a week. Ask your friend for a new one, or come in and look around.", club],
  }[data.state];
  const at = (seat, inside, more = "") => `<div class="seat ${more}" style="left:${SEATS[seat][1]}%;top:${SEATS[seat][2]}%">${inside}</div>`;
  const player = (code) => `${face(code)}<b>${called(code).split(" ")[0]}</b>`;
  const you = data.state === "friends" ? at(1, player(data.me), "just") : data.state === "ask" ? at(1, '<i class="who">+</i><b>You</b>', "free") : "";
  root.innerHTML = `<div class="pb invited"><section class="you">${menu("Friend")}<div class="in youin"><div><h1>${title}</h1><p>${text}</p>
      <div class="go">${buttons}</div>${data.state === "ask" ? '<button class="plainb" data-page="Home">Look around first</button>' : ""}</div>
    <div class="nextup"><div class="lying">${LINES}${data.host ? at(0, player(data.host)) : ""}${you}</div></div></div></section>
    ${data.me ? "" : `<section class="firsts">${START.map(([, what, how]) => `<div><h3>${what}</h3><p>${how}</p></div>`).join("")}</section>`}${footer()}</div>`;
  // Google opens another page and this visit ends, so the browser keeps the link until the person is back
  // (common.js)
  const act = (action) => { if (action.do === "google") localStorage.setItem("padelbuddy-friend", data.code); on.act(action); };
  root.querySelector("[data-new]")?.addEventListener("click", () => accountWindow(root, { ...on, act }, true, data.google));
  root.querySelector("[data-old]")?.addEventListener("click", () => accountWindow(root, { ...on, act }, false, data.google));
  root.querySelector("[data-yes]")?.addEventListener("click", () => on.act({ do: "yes" }));
}
